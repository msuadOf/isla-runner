# 缺失前态寄存器按无约束处理（2026-11-22）

## 结论

实现已完成：样例省略某个路径前态寄存器时，普通 judge、带 judge 输出的路径检查和快档分类均不再报“缺少前态寄存器”。已有 `SamplePath::bind` 仍只绑定样例明确给出的前态；`concretize_judged` 在同一 SMT 模型上调用 `materialize`，因 `set_complete_model(true)` 在完整见证中补齐省略的寄存器。

long11 B-retry 的真实缓存重放尚未得到 judge 结论。按简报指定的 `public-Super-Server` 提交后，worker 连续返回 `Errno 11: Resource temporarily unavailable`；任务未启动、未读缓存，随后主动停止等待项。因此接纳数、不一致数和 `judged.jsonl` 行数均为未测，不能将本轮写为语义 PASS。

## 改动

工作树：`.worktree/isla-sample-missing-pre-20261122`，起点 Isla `017fd324538230bced906e743837c30f0903073f`，未做 Git 写操作。

- 删除 `isla-lib/src/executor/samples.rs` 中 `SamplePath::judge` 与 `SampleChecker::check_path_with_judge` 的完整前态键集预检。
- 检索同一错误文本后，另删除 `isla-lib/src/executor/sample_fast.rs::SamplePath::classify` 的快档预检；否则具备静态充分条件的缓存路径仍会拒收部分样例。
- 未改 `SamplePath::bind`、`concretize_judged` 或 `materialize`，没有硬编码 `mip`、固定值或随机补值。

## TDD 与本地验证

先将原“缺键应报错”用例改为新契约，红测实际得到 `Type error: 缺少前态寄存器：x`。实现后：

- 新用例用 `x < 4` 的路径约束和缺失 `x` 的样例，断言 judge 接纳并输出 `x`，且具体值仍小于 4。
- 同一用例显式提供 `x = 0xff`，断言路径不接纳，确认已提供字段仍是约束。
- 快档用例清空前态后，断言快档与普通 judge 生成同一完整见证，且补出 `x`。
- `cargo fmt --check`、`git diff --check` 通过。
- `cargo test -p isla-lib samples`：31 passed、0 failed、1 ignored（该项需要外部 IR）。
- `cargo build --release --bin isarch` 通过。

构建只报告了既有的两处 `unused_mut` 和一处测试宏的 `unused_unsafe` 警告；本次改动未新增警告。

## long11 缓存重放

准备的命令使用新 release `isarch`，复用 B-retry 的 `rv64d.ir`、`judge/scenario.toml`、`cache/LOAD` 和 `judge/input.jsonl`，指定 `-T 32`、`--path-cache-encoding bin`、`--check-samples`、`--check-samples-judge` 与 `--check-samples-report`。程序单路径限时保留历史的 1,200 秒；scheduler 外限为 600 秒，节点固定 `public-Super-Server`。

调度记录显示：

- `preflight.json`：`native worker: [Errno 11] Resource temporarily unavailable`；
- `status.json`：唯一任务始终为 `WAITING`，节点 `online=false`、`reserved=0`；
- 停止后 `results.jsonl`：`return_code=130`、`cancelled=true`、`execution_confirmed=true`、`node=null`、`outcome=interrupted`；
- 没有创建 `B-retry/judged.jsonl` 或 `B-retry/report.json`，故不编造行数或接纳／不一致数。

运行定义、调度日志和停止证据位于 `.worktree/isla-sample-missing-pre-20261122/artifacts/mip-fix-20261122/`。恢复节点后可直接以其中的 `task.json` 和 `run-judge.py` 重投同一 600 秒任务；无需重建二进制或改动缓存。

## long11 缓存回放：提交未执行（历史）与 RSS 提前终止（2026-11-23）

### 结论

下面的“未执行”结论只适用于 daemon 重启前。任务随后实际启动，但在缓存读取和校验后被 scheduler 的 32 GiB RSS 限额终止；它没有进入可产生 judge 输出的完成状态。

`report.json` 未生成，`judged.jsonl` 为 0 字节。因此通过数为 0、失败数为 0、未完成数为 1；这三个数表示没有得到样本判定，而不是该样本通过。无法确认缺少 `mip` 的样本不再被拒绝，真实缓存回放仍未验收。

### 提交未执行的历史状态

这次输入本身满足验证目标：`judge/input.jsonl` 只有 1 个样本，含 148 个前态寄存器字段，明确不含 `mip`。运行仍应检验该样本不再被“缺少前态寄存器”拒绝。

### 已提交的运行定义和阻塞证据

- 队列项 `mip-missing-pre-validate-long11-20261123` 已由 `python3 scheduler/scripts/append_queue.py --batch` 追加，使用 `.worktree/isla-long11-20261121/artifacts/` 的 `rv64d.ir`、`B-retry/cache/LOAD`、`judge/scenario.toml` 和 `judge/input.jsonl`。
- 命令为 `--check-samples`、`--check-samples-judge` 和 `--check-samples-report`，`-T 32`、程序限时 600 秒、scheduler 外限 660 秒、RSS 限额 64 GiB。固定 `public-Super-Server`，因为缓存和输入以该节点的本地绝对路径提供；任务入口为绝对路径 `/usr/bin/env`。
- 使用 `.worktree/isla-translate-cache-20261122` 的 release `isarch`。该树为 `isarch@fbc2250a`，已包含 `fix/sample-missing-pre-20261122@3280f39d`。
- 提交后两个新任务均未出现在 `scheduler/runtime/daemon/run/queue-status.json`。`ready.json` 的 daemon PID `3210471` 已不存在，`progress.json` 停在 2026-11-22 20:46:48，controller 最后报 `sqlite3.OperationalError: database is locked`。新证据目录 `.worktree/isla-translate-cache-20261122/artifacts-mip-fix-validate-long11-20261123/` 未生成 `B-retry/`、`judged.jsonl` 或 `report.json`。

该状态已被以下实际运行结果取代；本轮仍未绕过 scheduler，也未保留脱离 scheduler 的进程。

### 现行运行结果

队列项 `mip-missing-pre-validate-long11-20261123` 在 `public-Super-Server` 实际运行 245.767 秒。scheduler 记录 `execution_confirmed=true`，但因“本任务 RSS 超过 32GiB”发送 SIGTERM，最终 `return_code=143`、`outcome=rss_resource_terminated`。这与任务文件登记的 64 GiB RSS 限额不一致；本记录只报告 scheduler 实际执行的 32 GiB 限额，不推测其原因。

`raw.log` 显示缓存 manifest 用时 0.598 秒，读取 189 条路径／467 段用时 167.443 秒，缓存校验再用 48.921 秒并于启动后 220.703 秒完成。随后没有 `report.json`，`B-retry/judged.jsonl` 为 0 字节，日志没有“缺少前态寄存器”或 `mip` 拒绝记录。由于样本检查没有产出结果，这不能证明样本未被拒绝，只能排除本轮已输出该错误。

输入仍是 1 个含 148 个前态寄存器字段、明确缺少 `mip` 的样本。完成其 `--check-samples` 判定需要一次能越过缓存读回和校验、并写出 `report.json`／`judged.jsonl` 的受限运行；本回合按要求不再提交新任务。
