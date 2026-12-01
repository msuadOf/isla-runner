"""运行关闭路径合并的独立参照，并按输入指定的字段分层抽样。"""
import json
import os
import random
import subprocess
import time
from collections import defaultdict, deque


def reference(args):
    inputs = [args.isarch.resolve(), args.ir.resolve(), args.config.resolve()]
    output = args.output.resolve()
    output.mkdir()
    command = [str(inputs[0]), "-A", str(inputs[1]), "-C", str(inputs[2]),
               "-T", str(args.threads), "--no-path-merging", "--solver-on-unknown", "panic",
               "--program-timeout", str(args.timeout), "solve-state", "--clause", args.clause,
               "--timeout", f"{args.timeout}s"]
    if args.instruction_bits:
        command.extend(["--instruction-bits", args.instruction_bits])
    for binding in args.prestate:
        command.extend(["--prestate", binding])
    env = {**os.environ, "ISLA_EXPORT_SAMPLES": str(output / "samples.jsonl")}
    started = time.monotonic()
    with (output / "run.log").open("w") as log:
        result = subprocess.run(command, env=env, cwd=output, stdout=log, stderr=subprocess.STDOUT)
    report = {"argv": command, "return_code": result.returncode, "seconds": time.monotonic() - started}
    (output / "run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return report


def field(row, pointer):
    if not pointer.startswith("/"):
        raise ValueError(f"分层键需要 JSON Pointer，收到 {pointer!r}")
    for part in pointer[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        try:
            row = row[int(key)] if isinstance(row, list) else row[key]
        except (IndexError, KeyError, TypeError, ValueError) as error:
            raise KeyError(pointer) from error
    return row


def strata(row, pointers):
    return tuple(json.dumps(field(row, key), sort_keys=True, ensure_ascii=False) for key in pointers)


def select(inputs, output, group, count, seed, per_group):
    buckets = defaultdict(list)
    for file in inputs:
        with file.open() as stream:
            for line in stream:
                row = json.loads(line)
                row.setdefault("_source", f"{file.name}#{row['sample_id']}")
                buckets[strata(row, group)].append(row)
    rng = random.Random(seed)
    pending = deque()
    for key in sorted(buckets):
        rows = sorted(buckets[key], key=lambda row: (row["sample_id"], row["_source"]))
        rng.shuffle(rows)
        pending.append((key, iter(rows[:per_group])))
    if count > sum(min(len(rows), per_group or len(rows)) for rows in buckets.values()):
        raise ValueError(f"分层上限内的样本不足 {count} 条")
    picked = defaultdict(int)
    with output.open("x") as stream:
        position = 0
        while position < count:
            key, rows = pending.popleft()
            row = next(rows, None)
            if row is None:
                continue
            row["sample_id"] = position
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            picked[key] += 1
            position += 1
            pending.append((key, rows))
    return {"selected": position, "strata": [{"key": key, "selected": picked[key], "available": len(buckets[key])}
                                              for key in sorted(buckets)]}
