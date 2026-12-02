# 简报：补齐循环出口三类回归场景（sol high，2026-12-02）

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-loop-exit-tests-20261202`，分支 `test/loop-exit-tests-20261202`，基于 isarch `dbd933e4`。
- **可写范围**：只写这个工作树、它的分支和 `scheduler/runtime/`。
- **报告和产物**：写在 `codex-out/`。
- **构建或运行前**：先 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`；使用 here-document；rebase；合并到 isarch；改 Isla 引擎源码（本任务只写测试）。

## 输入

先读方案和三个 Sail 草稿，都在 `agents/path_merge_calibration_20261128/loop-exit-tests/`：

- `plan.md`
- `loop-exit-ordered-tail.sail`
- `loop-register-order.sail`
- `loop-early-exit-ordered.sail`

再读运行器的写法约定：`test/path-merge/README.md`，以及现有场景 `scenarios/state-events/register-ram-order.sail`（`ordered_events` 下的访问序列写法）和 `scenarios/loops/bounded-early-exit.sail`。

## 要做的

1. **落地三个场景**：把三个草稿放进 `test/path-merge/scenarios/loops/`，按运行器的格式补全。
   - `expected_outcomes` 穷举全部有限输入，每个值都按 Sail 语义手工推导，不能照抄运行结果。
   - 开了 `ordered_events`，事件序列按严格顺序写；寄存器写入的写法参照运行器支持的格式。
   - `join_probes`、`expect_paths_*`、`.off.shape`、`.shape` 一并写好。
2. **自检触发**：用 `--merge-diagnostics detail` 运行每个场景，确认开启合并时实际出现了目标拒绝子原因：
   - `StateEffect/LoopExitShape`；
   - `StateEffect/LoopRegisterOrder`；
   - `StateEffect/LoopExitPrefix`。

   没触发就调整夹具，但要保留场景的意图。报告里列出每个场景实际触发的子原因和日志位置。
3. **当前达不到理想合并时**：开启合并的理想分组是 `[["*"]]`。若达不到，就按 README 在 `capability_xfails` 里登记实际的精确分组，并注明拒绝子原因。逐输入结果必须全部正确，不许改期望去迁就实现。
4. **顺带补形状文件**：给这几个场景补 `.off.shape`：
   - `loops/unsigned-field-endpoint`、`loops/loop-split-shared-exit`；
   - `merge-everything/early-return-reference-width-format`、`mixed-terminal-guards`、`overlapping-writes-readback`；
   - `values/symbolic-level-mask`。

   缺 `.shape` 的场景，能写就写。补不了的说明原因。
5. **验证**：
   - 新场景先用 `PATH_MERGE_FILTER` 单跑，覆盖 B64、B129，以及通用缺省和长跑配置；
   - 再跑全矩阵 `make -C <工作树> test-path-merge`（6–8 片并行，只构建一次），不得新增 FAIL；
   - 运行器单测 `test_run_scenarios.py` 通过。
6. **提交**：一个提交，说明写成 `test(path-merge): 中文描述`。

## 审查意见

Claude 可能会通过 steer 转来 Astra 的审查意见。收到后在同一轮里一并修改。

## 规则

- 长任务交给 scheduler，节点优先 4090，`-T 32`。不留脱离会话的进程。
- 单步 30 分钟没有进展就停下汇报。
- 报告写到 `codex-out/result-loop-exit-tests70.md`，中文。先写结论，再逐个场景写：触发的子原因、逐输入期望的推导、当前合并分组、PASS／XFAIL；最后写矩阵结果和提交号。
