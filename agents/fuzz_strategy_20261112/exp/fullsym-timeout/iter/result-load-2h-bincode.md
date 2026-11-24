# 合入后全符号 LOAD 两小时 bincode 实验

## 结果

**本轮未产出可交给 fuzz loop 的缓存。** Isla `0d6431cc` 的全符号 LOAD 在 1,981.984 秒（约 33 分钟）因执行线程栈溢出收到 `SIGABRT`。日志记录 6 条已检查正常终态、0 条错误叶。进程在探索期间退出，6 条终态只留下计数，未发布完整或 partial DAG。读回和抽样 judge 缺少缓存输入。 [退出记录][exit] · [Isla 日志][raw] · [调度结果][scheduler-result]

| 核查项 | 实测结果 |
| --- | --- |
| 实际运行 | 北京时间 2026-11-24 05:39–06:12，`public-Super-Server`，仅派发一次 |
| 退出 | isarch `-6`，scheduler `134 / error`，`execution_confirmed=true`，程序限时和调度外限均未触发 |
| 崩溃 | `thread '<unknown>' (631589) has overflowed its stack`，随后 `fatal runtime error: stack overflow, aborting`。日志无 `panicked at`、`PATH_LIMIT_PANIC` 或 `SOLVER_PATH_DROP` |
| 末次探索快照 | 已收集 6 条正常终态，另有 5 个活跃任务，队列为 0。无探索结束统计 |
| 内存 | 末次 isarch `VmHWM` 为 12,053,124 KiB（11.49 GiB），未触发 96 GiB RSS 限额 |
| 产物目录 | 600／1200／1800 秒及退出时分别为 233.23／247.14／259.91／262.34 MB，未触发 120 GB 磁盘阈值 |
| 发布 | `cache/LOAD` 目录缺失，manifest 缺失，bincode 文件 0 个、0 字节 |

最后的诊断是 `prelude/prelude.sail:90:29` 的标量范围检查。区域尝试 `64393` 的末次快照位于 `add_to_TLB@54`，但线程退出时缺少调用栈，确切溢出点尚未定位。此前两条 `set_X@31` 的 `UnknownDeferredMode` 已进入 `verified_prefix_candidate`，任务随后继续探索。 [原始诊断][raw]

## 受测版本和配置

- 父仓 `e78b9961` 固定 Isla `0d6431ccef9619a82d1f43c5bfaa73853c962d55`。阶段 1、阶段 1b 和最少路径数分组都在该提交的历史中。独立工作树分支为 `perf/load2h-20261124`。在简报指定的共享构建缓存中重跑 `cargo build --locked -j 16 --release --bin isarch`，随后复制产物到本次实验目录。实测动态链接官方 Z3 5.4.0（`d6c9b4fbb`）。 [构建日志][build]
- 复制 1800 秒参考命令使用的冻结 `rv64d.ir`，避免依赖旧工作树的符号链接。历史来源为 Sail 0.20.1（`446fb477`）、Sail-RISC-V `2edce019` 的 RV64D／VLEN128／ELEN64。源 IR 的 SHA-256 只作来源记录。 [原命令][prior] · [来源记录][origin] · [本轮 IR 记录][ir]
- 使用参考场景 B-retry，TOML 逐项比对确认只新增十个值为 `true` 的 `partial_commit_*` 字段。CLI 开启 `--symbolic-scalar-resolver=true`，保留 `--tastic default --path-merging` 和逐路径 `--timeout 3600s`。步数、嵌套、片段、fork 和深度均沿用原配置的不限值。缓存数据仅写 `bin`，另有发布用 manifest 和诊断。 [本轮配置][config] · [本轮实参][argv]
- `--solver-on-unknown panic` 保留。源码对区域内符合开关的 Z3 查询失败先产生区域拒绝，因此在其归属单条探索路径前可做局部化。归属单一路径的真实 Z3 未判定仍由 panic 策略处理。选择 `--on-path-timeout dead` 处理既有 3600 秒逐路径预算，超时进入执行错误统计。这样其他路径仍可收尾和发布 partial 缓存。逐路径预算与内部错误处理沿用原实现。 [区域分支][region] · [逐路径 Z3 策略][solver]
- 程序限时 7200 秒，scheduler 外限 7500 秒，`-T 64`。每 600 秒记录产物目录大小，超过 120,000,000,000 字节即停止。求解日志和发布产物连续 30 分钟无进展时停止。省略栈采样和 Z3 注入观测器，使用 scheduler 的 RSS 和 Isla 自带诊断。isarch 在探索返回后发布路径缓存。若整场到限时仍在探索，TERM 会收尾诊断，当时的驻留路径没有原生快照入口。 [采集器][wrapper] · [队列项][batch] · [监控记录][monitor]
- 本轮采集器继承进程栈限额，并且未显式设置 `RUST_MIN_STACK`。复核发现，参考 1800 秒和阶段 1b 的采集器在启动子进程前都把 `RLIMIT_STACK` 软限设为 64 MiB。这一启动条件差异未在参考 argv 中显示。Isla 的探索任务由 `scope.spawn` 启动，未对实际溢出线程记录栈大小或调用栈，无法判定两者关系。 [参考采集器][prior-wrapper] · [探索线程][worker] · [本轮任务环境][task]

## 调度

共享 daemon 和其 driver 均已退出，历史状态为 125。旧 controller 在解析既有队列时读取不到 `.worktree/isla-loop-shapes-20261123/target/pf-load-600/task.json`，旧批次还记录 proxy 缺少最终证据。按 scheduler README 使用前台单项批次。新队列项为 `load2h-bincode-20261124`，会话 `t1`，队列及 CLI 均固定 `public-Super-Server`。通过实验专用配置设置单项 RSS 限额。共享 daemon、旧队列和 owner 锁保留。 [调度说明][scheduler] · [新批次日志][scheduler-log]

新批次已结束，节点预约归零，核对了 isarch、监督器及其进程组的退出。按简报保留单次探索的结果。本轮无源码修改或 Git 提交。 [调度收尾][scheduler-ended] · [节点终态][scheduler-status]

## 缓存读回和抽样 judge

计划缓存绝对路径为 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h/cache/LOAD`。本轮该路径未创建。以下命令需已有发布的 `manifest.json`、bincode 段和路径文件。抽样使用同一 IR、同一配置和缓存导出的 JSONL 样本。读回和 judge 的进程栈软限沿用 long11 的 256 MiB 回放设置。 [Isla CLI][cache-cli] · [long11 回放](result-mip-verify.md#首轮回放与重试)

```bash
load_run=/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h
export LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib
mkdir -p "$load_run/validation"
cd "$load_run/validation"

prlimit --stack=268435456: --core=0 -- "$load_run/isarch" \
  -A "$load_run/rv64d.ir" -C "$load_run/scenario-B-retry.toml" \
  -T 32 --tastic default --path-merging --symbolic-scalar-resolver=true \
  --path-cache-read "$load_run/cache/LOAD" --path-cache-encoding bin \
  solve-state --clause=LOAD

# 导出样本时，在上面的读回命令前设置 ISLA_EXPORT_SAMPLES=samples.jsonl。
prlimit --stack=268435456: --core=0 -- "$load_run/isarch" \
  -A "$load_run/rv64d.ir" -C "$load_run/scenario-B-retry.toml" \
  -T 32 --tastic default --path-merging --symbolic-scalar-resolver=true \
  --path-cache-read "$load_run/cache/LOAD" --path-cache-encoding bin \
  --check-samples samples.jsonl --check-samples-limit 3 \
  --check-samples-report check-report.json \
  --check-samples-judge judged.jsonl solve-state --clause=LOAD
```

记录受阻项为执行线程栈溢出。独立诊断可先核对实际工作线程栈大小并捕获溢出的调用链，再决定是显式设置工作线程栈，还是修复溢出位置的递归。本轮没有追加探针或重跑。

## 第二次

**将 isarch 进程栈软限设为 64 MiB 后，LOAD 仍在 1,957.984 秒（约 32 分 38 秒）因执行线程栈溢出退出。** 日志记录 6 条已检查正常终态、0 条错误叶。完整和 partial 缓存均未发布，读回和抽样 judge 缺少输入。 [退出记录][second-exit] · [调度结果][second-result] · [原始日志][second-raw]

| 核查项 | 第二次实测 |
| --- | --- |
| 调度 | 北京时间 2026-11-24 06:24–06:57，`public-Super-Server`，队列 `load2h-bincode-stack64-20261124`，派发一次 |
| 版本与限额 | 直接复用首跑 Isla `0d6431cc` 的二进制、IR 和 TOML，argv 逐字节相同。`-T 64`，逐路径 3600 秒，程序／调度外限 7200／7500 秒，RSS 上限 96 GiB |
| 启动条件 | 采集器在启动 isarch 前将 `RLIMIT_STACK` 软限设为 `67108864` 字节。`/proc` 核对软限为 64 MiB、硬限为 unlimited，core 软硬限均为 0。stderr 完整保留在 `raw.log` |
| 退出 | isarch `SIGABRT`（`-6`），scheduler `134 / error`，`execution_confirmed=true`。未触及限时、RSS 或磁盘上限，scheduler 预约已归零，相关进程均已退出 |
| 末次探索快照 | 6 条已检查正常终态，0 条错误叶，0 条 Sail 异常终态。另有 5 个活跃任务、0 个排队任务。日志无探索结束或缓存发布阶段记录 |
| 资源 | scheduler 最后采样 RSS 11.78 GiB。600／1200／1800 秒及退出时产物目录分别为 27.64／39.73／53.99／56.02 MB。第二次的目录复用首跑输入，目录体积不含二进制和 IR |
| 缓存 | `cache/LOAD` 未创建，无 `manifest*`，bincode 0 个文件、0 字节 |
| 语义验证 | 读回未执行，抽样 judge 未执行，均缺少本次发布的缓存 |

采集器按参考 1800 秒运行设置进程栈，其余探索设置沿用首跑。运行没有重编，也没有修改源码、追加探针或提交 Git。独立前台 scheduler 批次仍只使用指定节点。 [采集器][second-wrapper] · [实参][second-argv] · [进程限额][second-limits] · [队列项][second-batch] · [磁盘检查][second-monitor] · [调度收尾][second-ended]

### 崩溃前的位置

第二次日志第 279691 行是 `prelude/prelude.sail:90:29` 的 `scalar_range_check`，其中符号 `87177` 有 3 个候选、1 个越界，根区域尝试为 `64350`。第 279651 行的末次快照将它关联到任务 `278`、入口 `vmem_read_addr@149`，当前位置为 `add_to_TLB@54`。该任务最内层快照是尝试 `110175`，入口 `translate_TLB_miss@129`，同样位于 `add_to_TLB@54`。冻结 IR 把该 Sail 位置映射到 `sail_zero_extend` 调用。紧随诊断的 stderr 报告线程 `696524` 栈溢出。 [第二次诊断与快照][second-raw] · [IR][first-ir-source]

首跑尝试 `64393` 也对应任务 `278`、`add_to_TLB@54`，最后留下相同源位置、符号号及候选计数。两轮证据将排查范围收窄到 `add_to_TLB@54` 附近的零扩展范围检查。日志没有溢出线程的调用栈或该线程的实际栈大小，具体 Rust 溢出帧仍未确定。64 MiB 的进程软限已生效，仍复现了故障。 [首跑诊断][raw] · [标量诊断位置][scalar-source]

### 第二次缓存入口

计划缓存绝对路径为 `/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts/load2h-stack64/cache/LOAD`。该路径在本次运行后不存在。若该位置已有正式发布的缓存，可在独立验证目录用以下同版命令读回。 [Isla CLI][cache-cli]

```bash
artifact_root=/data1/baiyifan/workplace/isla-runner/.worktree/isla-load2h-20261124/artifacts
input_dir="$artifact_root/load2h"
cache_dir="$artifact_root/load2h-stack64/cache/LOAD"
test -f "$cache_dir/manifest.json" && \
  LD_LIBRARY_PATH=/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib \
  prlimit --stack=268435456: --core=0 -- "$input_dir/isarch" \
  -A "$input_dir/rv64d.ir" -C "$input_dir/scenario-B-retry.toml" \
  -T 32 --tastic default --path-merging --symbolic-scalar-resolver=true \
  --path-cache-read "$cache_dir" --path-cache-encoding bin \
  solve-state --clause=LOAD
```

样本导出和 `--check-samples` 沿用首跑记录中的命令，用 `input_dir` 指向首跑输入，并将 `--path-cache-read` 改为本节的 `cache_dir`。结果以原生读回和 judge 报告为准。 [抽样命令](#缓存读回和抽样-judge)

[build]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/build.log
[exit]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/exit.json
[raw]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/raw.log
[prior]: ../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/argv.txt
[prior-wrapper]: ../../../../../.worktree/isla-stage1-resolver-20261123/artifacts/load1800-certified/sample-load.py#L85
[origin]: result.md#带-smt-长跑最新-isarch还原版-ir
[ir]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/ir-source.sha256
[config]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/scenario-B-retry.toml
[argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/argv.txt
[region]: ../../../../../isla/isla-lib/src/executor/region_merge.rs#L248
[solver]: ../../../../../isla/isla-lib/src/executor/stats/solver_failures.rs#L65
[wrapper]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/run-load.py
[worker]: ../../../../../isla/isla-lib/src/executor.rs#L1424
[task]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/task.json
[batch]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/batch.json
[monitor]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/monitor.jsonl
[scheduler]: ../../../../../scheduler/README.md#显式通用命令任务2026-11-12
[scheduler-log]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/scheduler.log
[scheduler-result]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/scheduler-run/results.jsonl
[scheduler-ended]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/scheduler-run/ended.json
[scheduler-status]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/scheduler-run/status.json
[cache-cli]: ../../../../../isla/specs/isarch-cli.md#fuzz
[second-exit]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/exit.json
[second-result]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/scheduler-run/results.jsonl
[second-raw]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/raw.log
[second-wrapper]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/run-load.py
[second-argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/argv.txt
[second-limits]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/isarch-limits.txt
[second-batch]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/batch.json
[second-monitor]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/monitor.jsonl
[second-ended]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-stack64/scheduler-run/ended.json
[first-ir-source]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h/rv64d.ir#L7701
[scalar-source]: ../../../../../isla/isla-lib/src/smt/finite_domain/scalar.rs#L374

## 第三次（栈修复后，2026-11-24）

**LOAD 跑完探索并发布了 bincode 缓存，但缓存是 partial，不是完整 DAG。** Isla `33d18fcc`（定义链代入改为迭代）在 `public-Super-Server` 跑到 5927 秒（约 99 分钟）后退出，退出码 1，没有再出现线程栈溢出，峰值 RSS 15.4 GiB。缓存 manifest 已发布，`completeness: partial`，含 6 条正常终态路径、21 个片段，`execution_error_paths` 与 `unfinished-paths` 均为 0。

- 缺口：manifest 记 10 条路径超时（`SpeculativeRejectReason::PathTimeout`，`execution-timeouts` 10），日志的合并统计另有 4 次 `UnknownDeferredMode`。5 个根（task 273–280 一带的 `vmem_read_addr@149`）各耗约 5100 秒后被拒绝。所以缓存里是“能完成的 6 条”，被超时丢掉的部分没有。
- 缓存位置：`.worktree/isla-load2h-20261124/artifacts/load2h-defchain/cache/LOAD`（`manifest.json`、`paths.bin` 169 MB、`segments.bin` 25 MB，bincode）。
- 读回已验证：`--path-cache-read cache/LOAD --path-cache-encoding bin --path-cache-recompute-facts`，6 条路径、21 个片段读回，`dto_equal: true`，约 8 秒。命令（在上述目录里，`LD_LIBRARY_PATH` 指向官方 Z3）：

```bash
./isarch -A rv64d.ir -C scenario-B-retry.toml -T 8 --path-merging --path-cache-read cache/LOAD --path-cache-encoding bin --path-cache-recompute-facts solve-state --clause=LOAD
```

- 未做：没有用 `--check-samples` 对样本再确认（`sampled-paths: 0`）；缓存按 IR 与配置 `scenario-B-retry.toml` 生成，换 IR 或配置后要重新确认有效性。
