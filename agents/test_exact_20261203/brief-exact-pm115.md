# path-merge 运行器：参考字段全部接入判定 exact-pm115（sol high，2026-12-03）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-exact-pm115-20261203`，分支 `test/exact-pm115-20261203`，基于合并分支 `merge/batch2-20261203`（`3ca9ae07`，含 ite-depth112 与 vmem 第二轮，即将快进到 isarch）。

规则（必读）：`/data2/baiyifan/workplace/isla-runner/AGENTS.md` 的“回归测试期望一律写死”一节。盘点清单：`/data2/baiyifan/workplace/isla-runner/agents/test_exact_20261203/audit-haiku.md` 第一节（行号是盘点时的，先按源码核对）。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。产物、日志、venv 放工作树内（`codex-out/`、`.tmp/`、`output/`），不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`。`codex-out/` 不进提交。中文。**只改 `test/path-merge/` 下的运行器、README 和场景期望，不改 Isla 引擎。**

## 问题

`test/path-merge/run_scenarios.py` 里很多写成确切值的字段，不符时只写进 `result.diagnostics["reference_differences"]`（或 `reference_paths`、`merge_records_reference`），状态只看 `errors`／`assertions`／`capability_failures`。结果是计数对不上，场景照样报 PASS，输出也不打印。涉及：`expect_paths_unmerged`、`expect_paths_merged`、`long_merged.paths`、`report_native_checks`、`expect_rejections`、`expect_root_rejections`、`expect_local_rejections`、`read_data_ite`、`refutation_windows`、`expect_merge_records`、`symbolic_loop_decisions`、`decided_read_ite_refs`、`loop_entries`。

## 要做的

1. **先写红测**（`test_run_scenarios.py`）：对上面每个字段，各构造一个期望与实测不符的夹具，断言场景状态为 FAIL、错误信息里有字段名、期望值和实测值。现有代码下这些测试应失败。
2. **运行器改判定**：
   - 删掉 `reference_differences`、`reference_paths`、`merge_records_reference` 这条“只记录”的通道；`record_diagnostic` 改为把错误追加到 `result.errors`；`verify_rejections` 的不符、`loop_result` 的 errors／assertions／capability_failures、`expect_merge_records` 的比较结果都并入 `result.errors`（`capability_failures` 若有 xfail 语义，确认 loop 字段不会被误当成 xfail）。
   - `expect_paths_*`、`long_merged.paths` 与实测 `result.count` 精确相等，不等即 FAIL。
   - `report_native_checks` 的 `count` 改为判据，精确相等。
   - 所有字段一律精确相等，不引入区间或容差。
3. **跑全矩阵，逐个处理新暴露的不符**：`make -C <工作树> test-path-merge PATH_MERGE_PYTHON=<工作树>/.tmp/venv/bin/python PATH_MERGE_OUTPUT_DIR=<工作树>/output/path-merge-scenarios`（本机，不用 scheduler）。对每个 FAIL：
   - 查明原因（看提交历史：哪次引擎合入改变了这个数，例如 `git log -S` 或对照该字段最后一次修改的提交），**确认新数是语义正确的、原因可以说清**，再更新期望值；
   - 原因说不清、或看起来像真缺陷的，**不要改期望**，把场景标 `status = "xfail"` 并写 `reason`，在报告里单列，交 Claude 决定；
   - 数量多时按原因归组处理，不要逐个凭感觉改。
4. **补缺字段**：8 个缺 `expect_paths_*` 的场景（`terminals/mixed-terminal-guards`、`strings/early-return-reference-width-format`、`references/register-index-rounds`、`memory/misaligned-access-{split,regions,policy,boundary}`、`memory/overlapping-writes-readback`），从 Sail 控制流推出确切值写上，再与实测核对。
5. **清理**：`widths/translate-result.sail:7`、`branches/five-leaves-ready-order.sail:10` 是 ready 场景却留着 `reason` 注释，过时的删掉，仍有意义的改写成普通说明。
6. **README**（`test/path-merge/README.md`）：把这些字段的说明从“诊断／参考／只供参考”改为“判据，精确相等，不等即 FAIL”。

## 验收

- `.tmp/venv/bin/python -m unittest discover -s test/path-merge` 全过（含新红测转绿）。
- 全矩阵（B64、B129）0 FAIL；xfail 场景逐个列在报告里。
- 再故意把一个场景的 `expect_paths_merged` 改错跑一次，确认 FAIL，然后改回（只在报告里记录，不提交）。

## 停止条件与报告

- 总时长上限 4 小时；单步 30 分钟没有进展就停下汇报。
- 提交：`test(path-merge): 参考字段全部接入判定`、`test(path-merge): 按实测更新过时的期望计数`（附原因）、`docs(path-merge): 判据字段说明改为精确相等`。不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告写到 `codex-out/result-exact-pm115.md`：先写结论（接入了哪些字段，暴露多少处不符，几处更新期望、几处标 xfail），再按原因分组列出每处“场景 / 字段 / 原期望 → 实测 / 原因（对应提交）”。
