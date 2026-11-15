"""只编排定向回归命令；样本生成和 judge 均由 Rust isarch 执行。"""
import json
from pathlib import Path
import subprocess
import sys
import time


root = Path.cwd()
scenario, clause = sys.argv[1:]
widths = [8] if scenario.endswith("-hit") or scenario in ("pma-page", "policy") else [2, 4, 8]
records = []
try:
    for width in widths:
        directory = root / "cases" / str(width)
        directory.mkdir(parents=True)
        prefix = [str(root / "lib/ld-linux-x86-64.so.2"), "--library-path", str(root / "lib"),
                  str(root / "runner"), str(root / "model.ir"), str(root / "config.toml"),
                  scenario, clause, str(width)]
        record = {"width": width, "commands": []}
        for mode in (["policy"] if scenario == "policy" else ["export", "judge"]):
            start = time.monotonic()
            command = prefix + [mode]
            with (directory / (mode + ".log")).open("w") as log:
                process = subprocess.run(command, cwd=directory, stdout=log, stderr=subprocess.STDOUT)
            record["commands"].append({"argv": command, "exit_code": process.returncode,
                                       "seconds": time.monotonic() - start})
            assert process.returncode == 0, f"{scenario}/{clause}/{width} {mode} 失败"
        if scenario != "policy":
            samples = [json.loads(line) for line in (directory / "samples.jsonl").read_text().splitlines()]
            assert len(samples) == 1, "定向访问须恰好生成一个终态样本"
            sample = samples[0]
            expected = ("E_SAMO_Addr_Align" if clause == "STORE" else "E_Load_Addr_Align") if scenario.startswith("nc") else (
                ("E_SAMO_Access_Fault" if clause == "STORE" else "E_Load_Access_Fault")
                if scenario in ("device", "io", "io-hit") else "Retire_Success")
            assert expected in json.dumps(sample["result"]), (expected, sample["result"])
            assert sample.get("terminal", "Normal") == "Normal", "不得把模型内部异常当访存异常"
            if expected != "Retire_Success":
                # fault 只能读页表，不能先读写被拒绝的数据地址。
                assert all(0x80010000 <= cell["address"] < 0x80011000
                           for cell in sample["pre_memory"] + sample["post_memory"]), sample["pre_memory"]
                if scenario.endswith("-hit"):
                    assert not sample["pre_memory"], "TLB 命中不应遍历页表"
            check = json.loads((directory / "check.json").read_text())
            assert not check["unaccepted_sample_ids"] and not check["inconsistent"], check
            assert all(row["accepted_paths"] == row["consistent_paths"] == 1 and row["inconsistent_paths"] == 0
                       for row in check["samples"]), check
            judged = [json.loads(line) for line in (directory / "judged.jsonl").read_text().splitlines()]
            assert len(judged) == 1 and judged[0]["guard_unique"] and judged[0]["post_unique"], judged
            record.update(expected=expected, result=sample["result"], ret_val=sample["ret_val"],
                          check=check, pre_memory=sample["pre_memory"],
                          guard_unique=judged[0]["guard_unique"], post_unique=judged[0]["post_unique"])
        records.append(record)
    result = {"pass": True, "scenario": scenario, "clause": clause, "records": records}
except Exception as error:
    result = {"pass": False, "scenario": scenario, "clause": clause,
              "error": repr(error), "records": records}
(root / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({key: value for key, value in result.items() if key != "records"}, ensure_ascii=False), flush=True)
