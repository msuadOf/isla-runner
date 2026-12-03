#!/usr/bin/env python3
"""按样本里的页表项字节独立判定页表遍历走到了 sail-riscv 的哪个分支，再分层抽样。

判定只用样本前态与读到的内存，不读 DAG。适用于 S 态、对齐的单次访问。
"""

import argparse
import collections
import json
from pathlib import Path

from load_exit_cases import ACCESS, OK, PAGE, complete_registers, result_kind

PAGE_FAULT_CLASSES = ("V=0", "W=1 且 R=0", "保留位非零", "非叶保留编码", "0 级仍是非叶", "叶保留编码",
                      "超页未对齐", "权限：S 态访问 U 页", "权限：不可读", "A 位需更新")
EXTENSION = "扩展位 N/PBMT/RSW 非零"
PTE_UNREAD = "页表项读取失败"
TRANSLATED = "翻译成功"


def bits(value):
    return int(value["bits"] if "bits" in value else value["struct"]["bits"]["bits"], 2)


def classify(row):
    pre = row["pre_registers"]
    satp, address, mstatus = bits(pre["satp"]), bits(pre["x1"]), bits(pre["mstatus"])
    memory = {item["address"]: item["value"] for item in row["pre_memory"]}
    levels = {8: 3, 9: 4}[satp >> 60]
    base = (satp & ((1 << 44) - 1)) << 12
    for level in range(levels - 1, -1, -1):
        slot = base + ((address >> (12 + 9 * level)) & 511) * 8
        if any(slot + i not in memory for i in range(8)):
            return PTE_UNREAD, level
        pte = sum(memory[slot + i] << (8 * i) for i in range(8))
        v, r, w, x, u, a, d = ((pte >> i) & 1 for i in (0, 1, 2, 3, 4, 6, 7))
        n, pbmt, rsw, reserved = pte >> 63, (pte >> 61) & 3, (pte >> 59) & 3, (pte >> 54) & 31
        ppn = (pte >> 10) & ((1 << 44) - 1)
        if not v:
            return "V=0", level
        if w and not r:
            return "W=1 且 R=0", level
        if reserved:
            return "保留位非零", level
        if n or pbmt or rsw:
            return EXTENSION, level
        if not (r or w or x):
            if d or a or u:
                return "非叶保留编码", level
            if level == 0:
                return "0 级仍是非叶", level
            base = ppn << 12
            continue
        if level and ppn & ((1 << (9 * level)) - 1):
            return "超页未对齐", level
        if u and not (mstatus >> 18) & 1:
            return "权限：S 态访问 U 页", level
        if not (r or (x and (mstatus >> 19) & 1)):
            return "权限：不可读", level
        if not a:
            return "A 位需更新", level
        return TRANSLATED, level
    raise AssertionError("页表遍历必须在 0 级结束")


def expected_kinds(name):
    if name in PAGE_FAULT_CLASSES:
        return {PAGE}
    if name == PTE_UNREAD:
        return {ACCESS}
    if name == TRANSLATED:
        return {OK, ACCESS}
    return {OK, ACCESS, PAGE}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("samples", type=Path, nargs="+")
    parser.add_argument("--per-class", type=int, default=2)
    args = parser.parse_args()
    picked, taken = [], collections.Counter()
    for file in args.samples:
        total, wrong = collections.Counter(), collections.Counter()
        for line in file.open():
            row = json.loads(line)
            name, level = classify(row)
            kind = result_kind(row["result"])
            total[(name, kind)] += 1
            if kind not in expected_kinds(name):
                wrong[(name, kind)] += 1
            key = (file, name, kind)
            if taken[key] < args.per_class:
                taken[key] += 1
                picked.append({**complete_registers(row), "sample_id": len(picked),
                               "case": file.parent.parent.name, "class": name, "level": level, "kind": kind})
        print(f"== {file.parent.parent.name}: 参照样本 {sum(total.values())}，与独立判定矛盾 {sum(wrong.values())}")
        for (name, kind), count in sorted(total.items()):
            print(f"  {name:<22} {kind:<22} {count}")
        for key, count in wrong.items():
            print("  矛盾:", key, count)
    with args.output.open("w") as stream:
        for row in picked:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"抽取样本 {len(picked)} 条")


if __name__ == "__main__":
    main()
