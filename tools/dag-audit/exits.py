#!/usr/bin/env python3
"""从 DAG 返回值倒推全部出口：有哪些终态值，每个值在哪些 Sail 位置被引入。

返回值是带判别式的构造子树，判别式经层层 ite 选出常量。这里沿定义链收集常量叶，
对每个常量记录“首次把它放进选择”的条件在 Sail 里的来源。只读结构，不调用求解器。
"""

import argparse
import collections
import json
import re
from pathlib import Path

import smt

LOCATION = re.compile(r"([\w/.-]+\.sail) (\d+):\d+ - (\d+):\d+")


def location(text):
    match = LOCATION.search(text or "")
    if not match:
        return "无源码位置"
    path = match[1]
    for root in ("model/",):
        if root in path:
            path = path.split(root, 1)[1]
    lines = match[2] if match[2] == match[3] else f"{match[2]}-{match[3]}"
    return f"{path}:{lines}"


class Dag:
    def __init__(self, file):
        self.data = json.loads(Path(file).read_text())
        self.definitions = {}
        self.sources = {}
        for row in self.data["definitions"]:
            if row["kind"] != "define_const":
                continue
            node = smt.parse(row["smtlib"])
            self.definitions[node[1]] = node[3]
            self.sources[node[1]] = row["source"]

    def origin(self, condition):
        """穿过纯缩写和取反，找到真正做判断的定义位置。"""
        seen = set()
        while isinstance(condition, str) and condition in self.definitions and condition not in seen:
            seen.add(condition)
            body = self.definitions[condition]
            if isinstance(body, str):
                condition = body
            elif body[0] == "not" and isinstance(body[1], str):
                condition = body[1]
            else:
                return location(self.sources[condition])
        return "输入或自由声明"

    def leaves(self, symbol):
        """返回 {常量: 引入它的判断位置集合}。非选择、非常量的项原样记为叶。"""
        found = collections.defaultdict(set)
        visited = set()
        pending = [(symbol, None)]
        while pending:
            term, introduced = pending.pop()
            if isinstance(term, str) and term in self.definitions:
                if term in visited:
                    continue
                visited.add(term)
                pending.append((self.definitions[term], introduced))
            elif isinstance(term, tuple) and term and term[0] == "ite":
                where = self.origin(term[1])
                pending.append((term[2], where))
                pending.append((term[3], where))
            else:
                found[str(term)].add(introduced or "直接定义")
        return found


def constructor_names(manifest):
    """判别式常量等于符号表下标。"""
    symbols = json.loads(Path(manifest).read_text())["names"]["symbols"]
    return {index: symbol for index, symbol in enumerate(symbols)}


def decode(name):
    return name[1:].replace("zz5", "_").replace("z5", "_") if name.startswith("z") else name


def walk(value, path):
    """列出返回值里所有判别式节点和它声明的构造子。"""
    if isinstance(value, dict):
        if "discriminant" in value:
            yield path, value["discriminant"]["smtlib"], value["possibilities"]
        for key, child in value.items():
            if key != "discriminant":
                yield from walk(child, f"{path}.{key}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dag")
    parser.add_argument("--manifest", required=True, help="DAG 来源缓存的 manifest.json")
    args = parser.parse_args()
    dag = Dag(args.dag)
    names = constructor_names(args.manifest)
    print("终态:", dag.data["terminal"], " 守卫记录:", len(dag.data["guards"]))
    for path, discriminant, possibilities in walk(dag.data["state"]["result"], "result"):
        print(f"\n== {path} 声明的构造子: {sorted(possibilities)}")
        found = dag.leaves(discriminant)
        for constant, sites in sorted(found.items()):
            match = re.fullmatch(r"#x([0-9a-f]+)", constant)
            label = decode(names.get(int(match[1], 16), constant)) if match else constant[:60]
            print(f"  {label}  引入位置 {len(sites)} 处")
            for site in sorted(sites):
                print(f"      {site}")


if __name__ == "__main__":
    main()
