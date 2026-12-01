#!/usr/bin/env python3
"""命令行入口，将 isarch 导出的轨迹与独立参照连接起来。"""
import argparse
import json
import multiprocessing
import subprocess
import tarfile
import time
from pathlib import Path

from evaluate import Program
from inspect_dag import compare, coverage, read_dag, shape
from references import reference, select
from smt import companion


def output_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True))


def index_set(value):
    indices = {int(item) for item in value.split(",") if item}
    if any(i < 0 for i in indices):
        raise argparse.ArgumentTypeError("断言编号必须非负")
    return indices


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("需要正整数")
    return number


def byte(value):
    number = int(value, 0)
    if not 0 <= number <= 255:
        raise argparse.ArgumentTypeError("初始内存默认字节必须在 0 到 255 之间")
    return number


def decode_name(name):
    """与 Isla zencode 的 ASCII 字符映射一致。"""
    result = []
    pos = 1
    while pos < len(name):
        char = name[pos]
        pos += 1
        if char == "z":
            n = ord(name[pos])
            pos += 1
            if n <= 57:
                n -= 16
            elif n <= 70:
                n -= 23
            elif n <= 77:
                n -= 13
            elif n <= 83:
                n += 13
            elif n != 122:
                n += 39
            char = chr(n)
        result.append(char)
    return "".join(result)


def evaluate(args):
    constructors = {}
    if args.manifest:
        with args.manifest.open() as stream:
            names = json.load(stream)["names"]["symbols"]
        constructors = {i: decode_name(name) for i, name in enumerate(names) if name.startswith("z") and len(name) > 1}
    data = read_dag(args.dag)
    state, terminal = data["state"], data["terminal"]
    del data
    global program
    with companion(args.dag, "trace", "smt2").open() as stream:
        program = Program(state, stream, constructors, args.memory_array, args.default_byte, terminal)
    counts = {}
    ok = True
    with args.samples.open() as samples, args.output.open("x") as output:
        rows = map(json.loads, samples)
        if args.workers == 1:
            results = map(check, rows)
            pool = None
        else:
            pool = multiprocessing.get_context("fork").Pool(args.workers)
            results = pool.imap(check, rows)
        try:
            for row in results:
                status = row["status"]
                expected = "rejected" if row["expected_rejected"] else "match"
                ok &= expected == status
                counts[status] = counts.get(status, 0) + 1
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
                output.flush()
        finally:
            if pool:
                pool.terminate()
                pool.join()
    output_json({"counts": counts, "all_as_expected": bool(counts) and ok})
    return 0 if counts and ok else 1


def check(row):
    return program.check(row)


def native_query(z3, timeout, name, query):
    started = time.monotonic()
    argv = [z3, "-in", "-smt2"]
    try:
        run = subprocess.run(argv, input=query, capture_output=True, timeout=timeout)
        stdout, stderr = (data.decode(errors="replace") for data in (run.stdout, run.stderr))
        results = [line for line in stdout.splitlines() if line in ("sat", "unsat", "unknown")]
        status = results[0] if len(results) == 1 and run.returncode == 0 else "error"
        return {"query": name, "argv": argv, "result": status, "return_code": run.returncode,
                "seconds": time.monotonic() - started, "stdout": stdout, "stderr": stderr}
    except subprocess.TimeoutExpired as error:
        return {"query": name, "argv": argv, "result": "timeout", "return_code": None,
                "seconds": time.monotonic() - started,
                "stdout": (error.stdout or b"").decode(errors="replace"),
                "stderr": (error.stderr or b"").decode(errors="replace")}


def native_leaves(args):
    if args.archive and args.query:
        raise ValueError("分别通过 --archive 或 --query 提供死叶快照")
    if args.archive:
        with tarfile.open(args.archive) as archive, args.output.open("x") as output:
            names = args.member or sorted(member.name for member in archive.getmembers()
                                          if member.isfile() and member.name.endswith(".smt2"))
            rows = (native_query(args.z3, args.timeout, name, archive.extractfile(name).read()) for name in names)
            return save_native(rows, output)
    if not args.query or args.member:
        raise ValueError("需要 --archive [--member ...] 或至少一个 --query")
    with args.output.open("x") as output:
        return save_native((native_query(args.z3, args.timeout, str(path), path.read_bytes())
                            for path in args.query), output)


def save_native(rows, output):
    counts = {}
    for row in rows:
        key = row["result"]
        counts[key] = counts.get(key, 0) + 1
        output.write(json.dumps(row, ensure_ascii=False) + "\n")
        output.flush()
    output_json(counts)
    return 0 if set(counts) == {"unsat"} else 1


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    sub = root.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("shape", help="输出形状摘要，也可对照两份导出")
    inspect.add_argument("dag", type=Path)
    inspect.add_argument("--against", type=Path)
    equiv = sub.add_parser("equiv", help="对齐声明并展开 SSA，比较两份路径关系")
    equiv.add_argument("left", type=Path)
    equiv.add_argument("right", type=Path)
    val = sub.add_parser("evaluate", help="在具体前态上求值并与参照 JSONL 比较")
    val.add_argument("dag", type=Path)
    val.add_argument("samples", type=Path)
    val.add_argument("output", type=Path)
    val.add_argument("--manifest", type=Path, help="构造子编号对应的缓存 manifest")
    val.add_argument("--memory-array", help="初始字节数组的 SMT 符号名")
    val.add_argument("--default-byte", type=byte, help="参照未列出的初始字节值")
    val.add_argument("--workers", type=positive, default=1)
    cover = sub.add_parser("coverage", help="生成覆盖性整体或逐条蕴含 SMT 查询")
    cover.add_argument("trace", type=Path)
    cover.add_argument("output", type=Path)
    cover.add_argument("--mode", choices=("overall", "per-assert"), default="overall")
    cover.add_argument("--keep", type=index_set, default=set(), help="保留为基约束的断言序号，逗号分隔")
    cover.add_argument("--targets", type=index_set, help="待检断言序号，缺省为全部非保留断言")
    cover.add_argument("--assumptions", type=Path, help="附加的 SMT-LIB2 基约束")
    leaves = sub.add_parser("native-leaves", help="用原生 Z3 逐条复核局部判死的检查点快照")
    leaves.add_argument("output", type=Path)
    leaves.add_argument("--z3", default="z3")
    leaves.add_argument("--timeout", type=positive, default=60)
    leaves.add_argument("--query", type=Path, action="append")
    leaves.add_argument("--archive", type=Path)
    leaves.add_argument("--member", action="append", help="归档内查询名，缺省取全部 SMT2")
    ref = sub.add_parser("reference", help="执行关闭路径合并的 isarch 参照运行")
    ref.add_argument("output", type=Path)
    for name in ("isarch", "ir", "config"):
        ref.add_argument("--" + name, type=Path, required=True)
    ref.add_argument("--clause", required=True)
    ref.add_argument("--instruction-bits")
    ref.add_argument("--prestate", action="append", default=[])
    ref.add_argument("--threads", type=positive, default=1)
    ref.add_argument("--timeout", type=positive, default=600)
    sample = sub.add_parser("sample", help="对参照 JSONL 做可重放分层抽样")
    sample.add_argument("output", type=Path)
    sample.add_argument("inputs", type=Path, nargs="+")
    sample.add_argument("--group", action="append", required=True, help="分层用的 JSON Pointer，可重复")
    sample.add_argument("--count", required=True, type=positive)
    sample.add_argument("--seed", required=True, type=int)
    sample.add_argument("--per-group", type=positive)
    return root


def main():
    args = parser().parse_args()
    match args.command:
        case "shape":
            result = shape(args.dag)
            if args.against:
                other = shape(args.against)
                result = {"left": result, "right": other,
                          "different_fields": [k for k in sorted(result.keys() | other.keys())
                                               if result.get(k) != other.get(k)]}
            output_json(result)
        case "equiv":
            result = compare(args.left, args.right)
            output_json(result)
            return 0 if result["equivalent"] else 1
        case "evaluate":
            return evaluate(args)
        case "coverage":
            extra = args.assumptions.read_text() if args.assumptions else ""
            output_json(coverage(args.trace, args.output, args.keep, extra, args.mode, args.targets))
        case "native-leaves":
            return native_leaves(args)
        case "reference":
            result = reference(args)
            output_json(result)
            return result["return_code"]
        case "sample":
            output_json(select(args.inputs, args.output, args.group, args.count, args.seed, args.per_group))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
