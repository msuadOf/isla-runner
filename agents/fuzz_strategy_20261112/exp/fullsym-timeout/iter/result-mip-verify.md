# long11 缺 `mip` 回放与范围义务测试（2026-11-23）

## 结论

范围义务基线测试已修复，定向测试 1 项通过。long11 回放中，保留和删除前态 `mip` 的样本都被同一条路径接纳，但完整后态一致性不同。原样本一致，删字段后报告 1 条不一致：judge 将前后态 `mip` 都补为 `0x0`，原样本的期望后态是 `0x8`。路径、守卫及其余前后态一致。

## 范围义务测试

在 `.worktree/isla-mip-verify-20261123` 的 `fix/dedup-test-20261123` 上从 Isla `41adcf45` 开始。当前源码将测试放在 `isla-lib/src/smt/dedup/tests.rs`。基线执行 `cargo test -p isla-lib region_util_defer_range -- --test-threads=1`，退出 101。关闭延后证明时，输入 `wide == 5` 的安全转换成功，旧断言仍期待 `Z3Unknown`。这是 `21b1efa` 的精确有限域证明带来的行为。 [基线日志](../../../../../.worktree/isla-mip-verify-20261123/baseline-region-util-defer-range.log)

测试现在对 `enabled || safe` 期待 `Ok(Val::Symbolic(_))`，关闭延后证明且输入越界时期待 `Err(ExecError::Z3Unknown)`。只调整返回值和义务数量两处断言。第一次修正返回值后，义务数量断言实测得到 0，旧预期为 1。安全值已经证明可表示，只在 `enabled && !safe` 时期待登记一条义务。正常出口域、回滚和出口前 SMT 查询数的断言保持原样。再次执行 `cargo fmt` 和指定测试，1 项通过、0 项失败，`git diff --check` 通过。 [测试](../../../../../.worktree/isla-mip-verify-20261123/isla-lib/src/smt/dedup/tests.rs#L349) · [复跑日志](../../../../../.worktree/isla-mip-verify-20261123/fixed-region-util-defer-range-final.log)

## 样本来源与运行配置

- 使用 `.worktree/isla-translate-cache-20261122` 冻结的 release `isarch`（`fbc2250a`，包含 `3280f39d`）以及原重放的 Z3 5.4 loader。IR 是 long11 的 `artifacts/rv64d.ir`，配置为 B-retry 的 `judge/scenario.toml`。三项使用同一 `B-retry/cache/LOAD`，缓存为 schema 7、`partial`，含 189 条正常路径和 467 段。 [缓存清单](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/cache/LOAD/manifest.json) · [既有运行定义](../../../../../.worktree/isla-translate-cache-20261122/artifacts-mip-fix-validate-long11-20261123/run-judge.py)
- 通过 Rust isarch 的 `ISLA_EXPORT_SAMPLES` 导出，选第一条包含 `pre_registers.mip` 的完整 JSONL 记录。样本编号为 0，原路径签名 `169217436807776505` 在该缓存清单内。原样本含 150 个前态键，`mip.bits = 0x8`。副本含 149 个前态键，复查将该键和值加回后整个 JSON 对象与原样本相等。得到这对输入后，通过 scheduler 取消其余导出。 [原样本](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/with-mip/input.jsonl) · [删 `mip` 样本](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/without-mip/input.jsonl)
- 三项提交到共享 scheduler 的 `t1` 会话，固定 `public-Super-Server`、`-T 32`、`--timeout 900s`、调度外限 960 秒。用同目录临时文件和原子替换，在原 `resource-limits.json` 的 `jobs` 中合入三个新 ID 的 128 GiB 限额，保留原有条目。回放分别运行 `--check-samples`、`--check-samples-judge` 和 `--check-samples-report`。 [导出批次](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/batch-export.json) · [回放批次](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/batch.json) · [运行脚本](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/run-judge.py)

## 首轮回放与重试

两项首轮回放都完成了 189 条路径的校验和重建，随后在 judge 阶段报 `thread 'main' ... has overflowed its stack`。两份 `judged.jsonl` 都为空，均未写出报告。原栈软上限为 8 MiB。删 `mip` 侧在报错后继续等待系统收集转储，已向 scheduler 取消该项。 [含 `mip` 首轮日志](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/with-mip/raw.log) · [删 `mip` 首轮日志](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/without-mip/raw.log)

用新工作目录、新队列 ID 和逐字节相同的输入重跑。任务通过 `prlimit --stack=268435456:` 提高该进程树的栈软上限，两个 isarch 进程的 `/proc/<pid>/limits` 均确认 256 MiB。首次增栈重跑期间，scheduler 未能确认首轮删 `mip` 进程的退出，daemon 以 125 结束，并中断了两个正在读缓存的重试。核对相关进程均已退出、该队列没有在途任务后，按原有 `--continue-on-error --continue-on-timeout` 参数恢复 daemon，保留上一轮的 RSS 配置，并以新 ID 再提交同一对输入。最终重跑额外将该进程树的 core 限额设为 1 字节，以避免 Linux 再调起崩溃转储收集器。所有重跑沿用首轮程序限时、调度外限、节点、线程数和 RSS 限额。 [首次增栈批次](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/batch-stack256.json) · [恢复后批次](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/batch-stack256-retry.json) · [归档的 scheduler 结果](../../../../../scheduler/runtime/daemon/history/20261123-093348-26b6580d/results.jsonl)

新 daemon 启动后，本机预检仍被首轮删 `mip` 任务的未确认标记挡住。按 scheduler 手册核查原监督器、任务进程组、转储进程和任务工作目录后，将该条标记移入原任务证据目录。随后 scheduler 恢复本机派发，两项重跑均已启动。 [人工退出核对](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/without-mip/manual-exit-verification.json) · [scheduler 手册](../../../../../scheduler/README.md#L333)

## 最终回放

| 输入 | 接纳路径 | 后态一致 | 后态不一致 | judge 行数 | 退出码 | scheduler 耗时 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 含 `pre_registers.mip` | 1 | 1 | 0 | 1 | 0 | 482.863 秒 |
| 省略 `pre_registers.mip` | 1 | 0 | 1 | 1 | 0 | 483.254 秒 |

两份 `report.json` 的 `unaccepted_sample_ids` 均为空，均未报缺少前态寄存器。两条 judge 记录的路径签名均为 `169217436807776505`，40,808 项的守卫顺序、向量和赋值完全相同。逐字段复核发现，judge 记录只在前、后态的 `mip` 值上不同。原输入显式约束 `mip=0x8`，删除该约束后，`mip=0x0` 也可构成有效见证。judge 的 `post_unique=true` 检验的是补齐后的具体输入，报告的一致性检验仍使用提交的输入及其期望后态。两份报告的 `completed=false` 来自缓存的 `partial` 状态，两项 scheduler 结果均为 `finished`。 [含 `mip` 报告][with-report] · [删 `mip` 报告][without-report] · [含 `mip` judge][with-judge] · [删 `mip` judge][without-judge]

所有本次任务均已收尾，并按进程组和工作目录确认无遗留进程。scheduler 旧轮与新轮的任务结果保存在同一份证据里。源码改动保留在指定 Isla 工作树，Git 提交由 Claude 处理。 [调度结果](../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/scheduler-results.jsonl)

[with-report]: ../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/with-mip-stack256-retry/report.json
[without-report]: ../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/without-mip-stack256-retry/report.json
[with-judge]: ../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/with-mip-stack256-retry/judged.jsonl
[without-judge]: ../../../../../.worktree/isla-mip-verify-20261123/artifacts-mip-verify-20261123/without-mip-stack256-retry/judged.jsonl
