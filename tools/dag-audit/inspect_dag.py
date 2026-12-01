"""汇总 DAG 形状，比较 SSA 语义项，生成覆盖性查询。"""
import csv
import json
from collections import Counter
from itertools import zip_longest

from smt import SYMBOL, assertion, commands, companion, parse


def read_dag(file):
    with file.open() as stream:
        dag = json.load(stream)
    if dag["schema_version"] != 3:
        raise ValueError("DAG JSON 需要 schema_version 3")
    return dag


def shape(file):
    dag = read_dag(file)
    guards = dag["guards"]
    state = dag["state"]
    summary = {
        "terminal": dag["terminal"],
        "certification": dag.get("certification", "checked"),
        "guards": len(guards),
        "dead": sum(row["dead"] for row in guards),
        "projected": sum(row.get("outcome") == "Projected" for row in guards),
        "branch_sites": [[*site, n] for site, n in sorted(
            Counter((row["function"], row["branch_pc"]) for row in guards).items())],
        "definitions": dict(Counter(row["kind"] for row in dag["definitions"])),
        "assert_sources": dict(Counter(row["source"] for row in dag["definitions"] if row["kind"] == "assert")),
        "inputs": sum(row["input_reference"] for row in dag["declarations"]),
        "pre": sorted(state["pre"]),
        "post": sorted(state["post"]),
        "changed": sorted(name for name, val in state["post"].items() if val != state["pre"].get(name)),
        "result_constructors": sorted(state["result"].get("possibilities", {}))
            if "ctor" not in state["result"] else [state["result"]["ctor"]],
        "memory": [[*kind, n] for kind, n in sorted(
            Counter((row["kind"], row["bytes"]) for row in state["memory"]).items())],
    }
    segments_file = companion(file, "segments", "json")
    events_file = companion(file, "events", "tsv")
    if segments_file.exists() != events_file.exists():
        raise ValueError("段信息和事件表须成对提供")
    if segments_file.exists():
        with segments_file.open() as stream:
            data = json.load(stream)
        if data["schema_version"] != 1:
            raise ValueError("段 JSON 需要 schema_version 1")
        with events_file.open() as stream:
            events = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
            summary["segments"] = []
            start = 0
            for index, segment in enumerate(data["segments"]):
                if (segment["index"], segment["parent"], segment["event_start"]) != (
                    index, index - 1 if index else None, start
                ):
                    raise ValueError("段边界或父段不一致")
                kinds = Counter()
                for event in range(start, start + segment["event_count"]):
                    row = next(events)
                    if int(row["trace_index"]) != event:
                        raise ValueError("事件序号不连续")
                    kinds[row["kind"]] += 1
                start += segment["event_count"]
                summary["segments"].append({**segment, "events": dict(kinds)})
            if next(events, None) is not None:
                raise ValueError("事件表长于段信息")
    return summary


class Terms:
    """共享结构项表。编号只用于比较，键保留真实运算和完整子项。"""

    commutative = {"and", "or", "=", "distinct", "bvor", "bvand", "bvxor", "bvadd", "bvmul"}

    def __init__(self):
        self.ids = {}
        self.nodes = []

    def key(self, item):
        index = self.ids.get(item)
        if index is None:
            index = len(self.nodes)
            self.ids[item] = index
            self.nodes.append(item)
        return index

    def read(self, expr, symbols):
        if isinstance(expr, str):
            if expr.startswith("#x"):
                return self.key(("bits", len(expr[2:]) * 4, int(expr[2:], 16)))
            if expr.startswith("#b"):
                return self.key(("bits", len(expr[2:]), int(expr[2:], 2)))
            return symbols[expr] if SYMBOL.fullmatch(expr) else self.key(expr)
        head, *args = expr
        op = self.read(head, symbols)
        items = [self.read(arg, symbols) for arg in args]
        if head in self.commutative:
            items.sort()
        if head == "not":
            child = self.nodes[items[0]]
            if isinstance(child, tuple) and child[0] == op:
                return child[1]
        if head in ("and", "or") and items and items[0] == items[-1]:
            return items[0]
        if head == "ite" and items[1] == items[2]:
            return items[1]
        return self.key((op, *items))


def normalize(value, terms, symbols):
    if isinstance(value, list):
        return [normalize(item, terms, symbols) for item in value]
    if not isinstance(value, dict):
        return value
    if "smtlib" in value:
        return {"term": terms.read(parse(value["smtlib"]), symbols), "type": value["type"]}
    return {k: normalize(v, terms, symbols) for k, v in value.items()}


def relation(file, terms):
    dag = read_dag(file)
    dag.pop("definitions")
    dag.pop("declarations")
    dag["state"].pop("ret_val", None)
    for row in dag["guards"]:
        row.pop("record_id", None)
    symbols = {}
    declarations = []
    assertions = []
    enums = []
    with companion(file, "trace", "smt2").open() as stream:
        for line in commands(stream):
            if line.startswith("(assert "):
                assertions.append(terms.read(parse(assertion(line)), symbols))
                continue
            kind, name, *parts = parse(line)
            if kind in ("declare-datatypes", "declare-datatype"):
                enums.append((kind, name, *parts))
                continue
            if name in symbols:
                raise ValueError(f"主迹重复声明 {name}")
            if kind == "define-const":
                symbols[name] = terms.read(parts[1], symbols)
            elif kind in ("declare-const", "declare-fun"):
                declaration = (kind, *parts)
                symbols[name] = terms.key(("input", len(declarations), declaration))
                declarations.append(declaration)
            else:
                raise ValueError(f"不支持的主迹命令 {kind}")
    return {
        "assertions": sorted(assertions),
        "enums": sorted(enums, key=repr),
        "declarations": declarations,
        "guards": normalize(dag["guards"], terms, symbols),
        "terminal": dag["terminal"],
        "certification": dag.get("certification", "checked"),
        **normalize(dag["state"], terms, symbols),
    }


def compare(left, right):
    terms = Terms()
    a, b = relation(left, terms), relation(right, terms)
    diff = {}
    for key, first in a.items():
        second = b[key]
        if first == second:
            continue
        if isinstance(first, list):
            absent = object()
            diff[key] = [i for i, (x, y) in enumerate(zip_longest(first, second, fillvalue=absent)) if x != y]
        elif isinstance(first, dict):
            diff[key] = [k for k in sorted(first.keys() | second.keys())
                         if k not in first or k not in second or first[k] != second[k]]
        else:
            diff[key] = [key]
    return {"equivalent": not diff, "terms": len(terms.nodes), "differences": diff,
            "counts": {k: len(v) for k, v in a.items() if isinstance(v, (dict, list))}}


def coverage(trace, output, keep, extra, mode, targets=None):
    """共用基约束的整体反例式或逐条蕴含式。断言编号从零开始。"""
    if trace.resolve() == output.resolve():
        raise ValueError("覆盖查询不能覆盖主迹")
    obligations = {}
    seen = set()
    with trace.open() as stream, output.open("x") as query:
        number = 0
        for line in commands(stream):
            if line.startswith("(assert "):
                if number in keep:
                    seen.add(number)
                else:
                    if targets is None or number in targets:
                        obligations[number] = assertion(line)
                    number += 1
                    continue
                number += 1
            query.write(line + "\n")
        if keep != seen or targets is not None and targets != obligations.keys():
            raise ValueError("断言编号越界或待检项同时出现在基约束中")
        query.write(extra + "\n")
        if mode == "overall":
            body = "(and true" + "".join(f" {value}" for value in obligations.values()) + ")"
            query.write(f"(assert (not {body}))\n(check-sat)\n")
        else:
            for index, body in obligations.items():
                query.write(f'(echo "assert {index}")\n(push 1)\n(assert (not {body}))\n(check-sat)\n(pop 1)\n')
    return {"mode": mode, "assertions": number, "kept": sorted(keep), "targets": list(obligations)}
