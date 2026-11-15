"""在 scheduler 提供的目录中检查冻结源码或生成严格 IR。"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import time


root = Path.cwd()
for name in ("tools", "model"):
    with tarfile.open(root / (name + ".tar")) as archive:
        archive.extractall(root, filter="data")
tools = root / "tools"
output = root / "generated"
output.mkdir()
metadata = json.loads((root / "metadata.json").read_text())
(output / "tmp").mkdir()
environment = dict(os.environ, SAIL_DIR=str(tools / "share"), TMPDIR=str(output / "tmp"),
                   PATH=str(tools / "bin") + os.pathsep + os.environ["PATH"])
command = [str(tools / "lib/ld-linux-x86-64.so.2"), "--library-path", str(tools / "lib"),
           str(tools / "sail.bin")]
if metadata["phase"] == "red":
    command += ["--just-check"]
else:
    command += ["-plugin", str(tools / "plugin.cmxs"), "-isla",
                "--isla-output-dir", str(output), "-o", "rv64d"]
    for function in ("encdec_compressed_forwards", "encdec_compressed_forwards_matches",
                     "encdec_compressed_backwards", "encdec_compressed_backwards_matches",
                     "get_F", "set_F", "set_V", "riscv_f16ToI16", "riscv_f16ToUi16",
                     "riscv_f32ToI16", "riscv_f32ToUi16", "test_misaligned_access_policy"):
        command += ["--isla-preserve", function]
command += ["-D", "SYMBOLIC", "--strict-var", "--strict-bitvector", "--strict-exponentials",
            "--require-version", "0.20.1", "--memo-z3-path", str(output / "sail_smt_cache"),
            "--all-modules", "--config", str(root / "config.json"), "riscv.sail_project"]
if (root / "cache-seed").exists():
    import shutil
    shutil.copy2(root / "cache-seed", output / "sail_smt_cache")
start = time.monotonic()
with (output / "generation.log").open("w") as log:
    result = subprocess.run(command, cwd=root / "model", env=environment,
                            stdout=log, stderr=subprocess.STDOUT)
metadata.update(command=command, exit_code=result.returncode, seconds=time.monotonic() - start)
ir = output / "rv64d.ir"
if ir.exists():
    metadata["ir_sha256"] = hashlib.sha256(ir.read_bytes()).hexdigest()
(output / "generation.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({key: metadata[key] for key in ("phase", "exit_code", "seconds")}), flush=True)
# 构建结果保存在 generation.json；编排正常结束，避免预期 RED 终止共享队列。
