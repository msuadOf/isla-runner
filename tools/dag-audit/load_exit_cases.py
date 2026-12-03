#!/usr/bin/env python3
"""按 sail-riscv 中 LOAD（ld）每个出口原因构造限定前态，做不合并参照实跑。

每个用例在基础配置上追加初态约束。预期终态依据 Sail 源码手写，与 DAG、isarch 无关。
内存保持符号，页表用例由参照运行自行枚举页表项取值。
"""

import argparse
import collections
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OK = "Retire_Success"
ACCESS, PAGE, ALIGN = "E_Load_Access_Fault", "E_Load_Page_Fault", "E_Load_Addr_Align"


def reg(name, value, width=64):
    return f"= {name} #x{value:0{width // 4}x}"


def pmp_off(first):
    return [f"= ((_ extract 4 3) pmpcfg_n[{i}].bits) #b00" for i in range(first, 64)]


NO_MPRV = ["= ((_ extract 17 17) mstatus.bits) #b0"]
PMP_NONE = pmp_off(0)
PMP_ALL = ["= pmpcfg_n[0].bits #x1f", reg("pmpaddr_n[0]", 0x003FFFFFFFFFFFFF), *pmp_off(1)]
BARE = [reg("satp", 0)]
SV39 = [reg("satp", 0x8000000000080000)]


def case(name, privilege, constraints, expect, sail):
    return {"name": name, "privilege": privilege, "constraints": NO_MPRV + constraints,
            "expect": sorted(expect), "sail": sail}


def machine(name, address, expect, sail):
    return case(name, "Machine", PMP_NONE + [reg("x1", address)], expect, sail)


CASES = [
    machine("ram_aligned", 0x80000000, [OK], "mem.sail checked_mem_read → read_ram"),
    machine("ram_misaligned", 0x80000001, [OK], "split_misaligned 拆 8 次，RAM 区域 NoFault"),
    machine("clint_mtime", 0x3800BFF8, [OK], "platform.sail clint_load MTIME"),
    machine("clint_unmapped", 0x38000008, [ACCESS], "platform.sail clint_load <not-mapped>"),
    machine("pma_hole", 0x39002000, [ACCESS], "mem.sail pmaCheck 区域不可读"),
    machine("pma_no_region", 0x0100000000000000, [ACCESS], "mem.sail pmaCheck matching_pma=None"),
    machine("mmio_misaligned", 0x10000001, [ACCESS], "mem.sail misaligned 区域 AccessFault"),
    case("pmp_locked_deny", "Machine",
         ["= pmpcfg_n[0].bits #x98", reg("pmpaddr_n[0]", 0x003FFFFFFFFFFFFF), *pmp_off(1), reg("x1", 0x80000000)],
         [ACCESS], "pmp_control.sail 锁定表项拒绝 M 态读"),
    case("pmp_s_no_match", "Supervisor", BARE + PMP_NONE + [reg("x1", 0x80000000)],
         [ACCESS], "pmp_control.sail 无匹配且非 M 态"),
    case("pmp_s_allow", "Supervisor", BARE + PMP_ALL + [reg("x1", 0x80000000)],
         [OK], "pmp_control.sail 匹配且允许"),
    case("va_noncanonical", "Supervisor", SV39 + PMP_ALL + [reg("x1", 0x0000800000000000)],
         [PAGE], "vmem.sail PTW_Invalid_Addr"),
    case("page_table_in_hole", "Supervisor", [reg("satp", 0x8000000000039002)] + PMP_ALL + [reg("x1", 0x40000000)],
         [ACCESS], "vmem.sail read_pte 失败 → PTW_No_Access"),
    case("sv39_walk", "Supervisor", SV39 + PMP_ALL + [reg("x1", 0x40000000)],
         [OK, ACCESS, PAGE], "vmem.sail pt_walk 各步"),
    case("sv48_walk", "Supervisor", [reg("satp", 0x9000000000080000)] + PMP_ALL + [reg("x1", 0x40000000)],
         [OK, ACCESS, PAGE], "vmem.sail pt_walk Sv48"),
    case("sv39_walk_misaligned_pbmt", "Supervisor",
         SV39 + PMP_ALL + [reg("x1", 0x40000001), "= ((_ extract 62 62) menvcfg.bits) #b1"],
         [OK, ACCESS, PAGE, ALIGN], "misaligned_pma_check pbmt=NC → AlignmentFault"),
]


def write_config(base, case, directory):
    text = base.replace('allowed = ["Machine", "Supervisor", "User"]', f'allowed = ["{case["privilege"]}"]')
    assert text != base or case["privilege"] is None, "基础配置缺少特权级列表"
    rows = "".join(f"    {json.dumps(c)},\n" for c in case["constraints"])
    assert "initial = [\n" in text
    text = text.replace("initial = [\n", "initial = [\n" + rows, 1)
    file = directory / "config.toml"
    file.write_text(text)
    return file


def result_kind(result):
    """参照样本的返回值归类为 Retire_Success 或异常名。"""
    if result["ctor"] == OK:
        return OK
    assert result["ctor"] == "Memory_Exception", result
    exception = result["value"]
    for value in exception["struct"].values():
        if isinstance(value, dict) and "ctor" in value:
            return value["ctor"]
    raise ValueError(f"无法识别的返回值 {result}")


def complete_registers(row):
    """参照路径没读过的寄存器不在样本里：前态取零，后态须保持不变。"""
    zero = {"bits": "0" * 64}
    for name, value in (("mip", {"struct": {"bits": zero}}), ("mtime", zero)):
        if name not in row["pre_registers"]:
            row["pre_registers"][name] = value
            row["post_registers"].setdefault(name, value)
    return row


def run(case, args):
    directory = args.output / case["name"]
    directory.mkdir(parents=True, exist_ok=True)
    config = write_config(args.config.read_text(), case, directory)
    command = ["python3", str(HERE / "audit.py"), "reference", str(directory / "ref"), "--isarch", str(args.isarch),
               "--ir", str(args.ir), "--config", str(config), "--clause", "LOAD", "--instruction-bits", "0x0000b103",
               "--threads", "8", "--timeout", str(args.timeout)]
    subprocess.run(command, capture_output=True, text=True, check=False)
    samples = directory / "ref/samples.jsonl"
    rows = [json.loads(line) for line in samples.read_text().splitlines()] if samples.is_file() else []
    kinds = collections.Counter(result_kind(row["result"]) for row in rows)
    return case, rows, kinds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    for name in ("isarch", "ir", "config"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--jobs", type=int, default=7)
    parser.add_argument("--per-kind", type=int, default=3, help="每个用例每种终态抽取的样本数")
    parser.add_argument("--only", help="只运行名称包含该子串的用例")
    args = parser.parse_args()
    for name in ("output", "isarch", "ir", "config"):
        setattr(args, name, getattr(args, name).resolve())
    args.output.mkdir(parents=True, exist_ok=True)
    cases = [c for c in CASES if not args.only or args.only in c["name"]]
    picked = []
    summary = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for case_, rows, kinds in pool.map(lambda c: run(c, args), cases):
            taken = collections.Counter()
            for row in rows:
                kind = result_kind(row["result"])
                if taken[kind] < args.per_kind:
                    taken[kind] += 1
                    picked.append({**complete_registers(row), "sample_id": len(picked), "case": case_["name"], "kind": kind})
            match = sorted(kinds) == case_["expect"]
            summary.append({"case": case_["name"], "sail": case_["sail"], "expect": case_["expect"],
                            "reference": dict(kinds), "reference_matches_expect": match})
            print(f"{'一致' if match else '不一致'} {case_['name']}: 预期 {case_['expect']} 实跑 {dict(kinds)}", flush=True)
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    with (args.output / "picked.jsonl").open("w") as stream:
        for row in picked:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"抽取样本 {len(picked)} 条")


if __name__ == "__main__":
    main()
