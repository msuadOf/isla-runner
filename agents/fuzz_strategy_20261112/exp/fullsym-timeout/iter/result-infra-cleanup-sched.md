# 2026-11-24 磁盘清理与 scheduler 主守护恢复

**磁盘清理删除 7 个 Cargo 构建目录，清理窗口内 `/data1` 可用空间净增 12.60 GiB。** 删除目录清理前占用 21.54 GiB。收尾复查可用 220.08 GiB，距 400 GiB 目标还差 179.92 GiB。这轮保留全部 Git 检出、分支、证据和受保护路径。

**scheduler 主守护已恢复。** 13:08 确认 PID `2354647` 正在运行，最近错误为 `null`。旧主控因一项已结束任务的 `task.json` 路径失效而崩溃。随后 `run_remote.py` 把缺少最终证据的在途 `t1` 项报为 125，留下 1 项旧的 `running` 快照。正规的启动流程已归档旧运行，保留全部 6 项未出结果但明确取消的队列条目。两项独立前台批次在恢复后仍在运行。

## A. 磁盘

均为北京时间。可用空间为 `df -B1 /data1` 的字节数换算，`df` 统计整个 Btrfs 挂载点，受并发写入、延迟回收和共享区块影响。

| 时点 | 时间 | 可用 GiB | 使用率 |
| --- | --- | ---: | ---: |
| 开始盘点 | 12:44 | 214.45 | 95% |
| 删除前 | 约 12:59 | 205.75 | 95% |
| 删除完成 | 约 13:01 | 218.35 | 95% |
| 清理后复查 | 约 13:05 | 224.52 | 94% |
| 本轮收尾 | 13:08 | 220.08 | 95% |

删除前的 `df -h /data1`。

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.5T  206G  95% /data1
```

删除后的 `df -h /data1`。

```text
Filesystem      Size  Used Avail Use% Mounted on
/dev/bcache0    3.7T  3.5T  219G  95% /data1
```

### 删除清单

所有条目都通过提交祖先关系检查，表中 HEAD 均已并入 Isla `isarch@8523b83e`。各目录通过 Cargo 缓存布局及元数据核验，目录内无 Git 跟踪文件、单独的实验记录或挂载点，目录所属工作树的源码和构建配置无本地修改。scheduler 当前与历史记录、本机可读的进程命令行、环境、工作目录、打开文件及映射、工作区证据软链接均未命中。删除前再次核对队列、Git 和占用。

| 删除路径 | 占用 GiB | 所属 HEAD |
| --- | ---: | --- |
| `.worktree/isla-z3-tests-20261119/target-baseline` | 9.36 | `49c1c05e` |
| `.worktree/isla-z3-tests-20261119/target-candidate` | 6.14 | `49c1c05e` |
| `.worktree/isla-range-narrow-20261121/target-check` | 3.22 | `d8deb5c3` |
| `.worktree/isla-timeout-account-20261121/target-release` | 1.10 | `f3f349ec` |
| `.worktree/pathmerge-all-20261110/isla/target` | 0.99 | `a38c5e02` |
| `.worktree/isla-z3-tests-20261119/target-release` | 0.62 | `49c1c05e` |
| `.worktree/isla-z3-tests-20261119/target-negative` | 0.11 | `49c1c05e` |

### 保留项与空间上限

- 三仓共核对 98 个额外检出，主线分别为父仓 `master@814e40e1`、Isla `isarch@8523b83e`、Sail-RISC-V `isarch@569a6306`。没有一个同时满足合入、无引用、无本地内容和无证据的整树清理条件，移除检出 0 个，删除分支 0 个。
- 盘点和复查分别读取 1079 与 1084 份 `queue.json`、`batch.json`、`task.json`、`argv.json` 等运行文件，并扫描 scheduler 当前与历史文本、检查有效软链接。工作树名被队列或运行文件引用时，对应构建目录一并保留。阶段 1、阶段 1b 命中主队列或运行清单。 `timeout-iter` 系列虽有已并入的 HEAD，仍有未提交的源码，所用构建一起保留。
- `.worktree/isla-load2h-20261124/` 全树约 3.06 GiB，阶段 4 约 3.66 GiB，拒绝原因分类工作树约 3.90 GiB，阶段 1b 的 `artifacts/` 约 1.90 GiB，均保留。T2 的工作树及产物、共享构建 `.worktree/unknown-taxonomy-artifacts/target-merge`、`target-isarch-check`、`isla/target` 和父仓 `float`、`memory` 分支通过复查。
- `agents/` 约 163 GiB，保留其报告和证据。其他大项包括 `.worktree/isla-quickfail-20261110`（19.61 GiB，本地诊断及运行产物）、`.worktree/integration-run-20261110`（16.34 GiB，有队列和运行证据）、`.worktree/json-reason-names-20261123-artifacts`（7.09 GiB，验证证据）和 `.worktree/seg-fix-20261112`（6.59 GiB，有 scheduler 引用及本地文件）。
- 没有更多构建目录同时满足本轮条件。若保留清单继续生效，达到 400 GiB 还需从本轮范围之外取得约 180 GiB。另一个可选范围是安排独立回合重新评估目前受保护、占用约 255 GiB 的 `isla/target`。

至少 1 GiB 的其他构建目录按清理前 `du` 占用列出。表内大小表示目录占用，不表示可独占回收的空间。

| 保留路径 | 占用 GiB | 主要依据 |
| --- | ---: | --- |
| `isla/target` | 255.24 | 简报保护项 |
| `.worktree/isla-stage1-resolver-20261123/target` | 13.83 | scheduler 引用 |
| `.worktree/isla-timeout-iter-proof/target-iter-proof` | 9.23 | 工作树有未提交源码 |
| `.worktree/target-isarch-check` | 9.10 | 简报保护项 |
| `.worktree/isla-timeout-iter-subset/target-iter-subset` | 9.09 | 工作树有未提交源码 |
| `target-ablation` | 7.63 | 简报保护项 |
| `.worktree/isla-stage1b-pe-poison-20261123/target` | 7.10 | scheduler 引用 |
| `.worktree/unknown-taxonomy-artifacts/target-merge` | 5.73 | 简报保护项 |
| `.worktree/isla-concrete-default-20261119/output/concrete-default/target` | 5.37 | 证据子树 |
| `.worktree/isla-fflagscond-20261112/round2/target` | 4.81 | scheduler 引用 |
| `.worktree/isla-timeout-iter-defer/target-iter-defer` | 4.59 | 工作树有未提交源码 |
| `.worktree/isla-timeout-iter-query/target-iter-query` | 4.59 | 工作树有未提交源码 |
| `.worktree/isla-stage1b-pe-poison-20261123/target-prefix` | 4.54 | scheduler 引用 |
| `.worktree/isla-timeout-iter-memory/target-iter-memory` | 4.52 | 工作树有未提交源码 |
| `.worktree/isla-timeout-iter-undo/target-iter-undo` | 4.50 | 工作树有未提交源码 |
| `.worktree/isla-timeout-iter-probe/target-iter-probe` | 4.50 | 工作树有未提交源码 |
| `.worktree/isla-stage1b-pe-poison-20261123/target-nested` | 4.09 | scheduler 引用 |
| `.worktree/isla-category-20261124/target` | 3.80 | 简报保护项 |
| `.worktree/target-fuzz-initobs-20261119` | 3.43 | 简报保护项 |
| `target-judge-cost` | 2.96 | 简报保护项 |
| `.worktree/target-fuzz-witness-20261119` | 2.94 | 简报保护项 |
| `.worktree/isla-pmpcheck-cost2-20261119/artifacts/baseline-source/target` | 2.90 | 证据子树 |
| `.worktree/isla-stage4-20261124/target` | 2.88 | 简报保护项 |
| `.worktree/isla-stage1b-pe-poison-20261123/target-causes` | 2.25 | scheduler 引用 |
| `.worktree/unknown-taxonomy-artifacts/target-stage1` | 2.23 | 无已登记工作树可确认构建归属 |
| `.worktree/isla-ctor-unpack-20261118/target-ctor` | 2.07 | scheduler 引用 |
| `.worktree/isla-stage1b-pe-poison-20261123/target-poison` | 2.04 | scheduler 引用 |
| `.worktree/isla-stage1b-pe-poison-20261123/target-causes-green` | 1.82 | scheduler 引用 |
| `.worktree/target-fuzz-domain-20261119` | 1.71 | 简报保护项 |
| `.worktree/target-fuzz-loop-20261119` | 1.70 | 简报保护项 |
| `.worktree/target-fuzz-ptrecord-20261119` | 1.63 | 简报保护项 |
| `.worktree/isla-concrete-default-20261119/output/concrete-default/baseline/source/output/concrete-default/target` | 1.23 | 证据子树 |
| `.worktree/isla-loops-calls-20261119/artifacts/loops-merge/baseline-src/target` | 1.16 | 证据子树 |
| `.worktree/isla-stage1b-pe-poison-20261123/artifacts/probe/baseline-src/target` | 1.11 | 简报保护项 |
| `.worktree/isla-long6-20261121/target` | 1.10 | scheduler 引用 |
| `.worktree/isla-long7-20261121/target` | 1.10 | scheduler 引用 |
| `.worktree/isla-load-1800-20261123/target` | 1.10 | scheduler 引用 |
| `.worktree/isla-long5-20261121/target` | 1.10 | scheduler 引用 |
| `.worktree/isla-errorleaf-memory-20261121/artifacts/baseline-src/target` | 1.09 | 证据子树 |
| `.worktree/isla-joinplan-20261119/artifacts/profile/source/target` | 1.09 | 证据子树 |
| `.worktree/isla-timeout-iter-undo/target-iter-undo-cold` | 1.09 | 工作树有未提交源码 |
| `.worktree/isla-pmpcheck-cost2-20261119/artifacts/profile-source/target-plain` | 1.09 | 证据子树 |
| `.worktree/isla-pmpcheck-cost2-20261119/artifacts/profile-source/target` | 1.08 | 证据子树 |
| `.worktree/isla-na4-prestate-20261121/artifacts/pmp2-baseline/target` | 1.08 | 证据子树 |

## B. scheduler 主守护

### 旧守护退出过程

1. 守护进程 `1828845`、driver `1828980` 和主控 `1829265` 均已退出。旧 run 在 11 月 24 日 01:53:51 写入 `controller_return_code=1`、`return_code=125`，01:55:25 监督器记下同一退出码。 [旧运行退出记录](../../../../../scheduler/runtime/daemon/history/20261124-130704-525be798/ended.json)
2. 主控日志先记录本机任务的 SQLite `database is locked`。该任务线程在写 `STARTING`、随后尝试记录失败时都遇到该错误。主控自身随后在 `current_queue_entries → normalize → clause_of` 重读队列时抛出 `FileNotFoundError`。缺失文件是 `.worktree/isla-loop-shapes-20261123/target/pf-load-600/task.json`，对应 `pf-loop-shapes-load-600-t64-20261123`，会话 `t1`。该项此前已确认退出 0，描述文件在本轮清理开始前就已缺失，缺失操作来源未核实。SQLite 锁报错和缺失文件是日志里两处不同异常。 [旧主控日志](../../../../../scheduler/runtime/daemon/history/20261124-130704-525be798/controller.log) · [队列标准化](../../../../../scheduler/native/queue.py) · [主控重读逻辑](../../../../../scheduler/native/live.py)
3. 最后报 125 的提交是 `stage1-resolver-load1800-v6-1800-t64-20261123`，会话 `t1`，旧预约节点 `public-Super-Server`，作业 `afbd746b8cfc47598e677eb28291fc94`。代理记录主控失联。作业与 attempt 记录停在 `RESERVED`，作业没有最终结果文件，driver 补记 `outcome=unknown`、`execution_confirmed=false` 和 `proxy 缺少最终证据`。这就是旧快照的唯一 `running`，对应进程已不存在，旧工作负载本身是否执行仍缺最终证据。旧状态的 64 核为快照中的预约，当前主守护无该项预约。 [旧结果表](../../../../../scheduler/runtime/daemon/history/20261124-130704-525be798/results.jsonl) · [旧队列快照](../../../../../scheduler/runtime/daemon/history/20261124-130704-525be798/queue-status.json) · [作业状态](../../../../../scheduler/runtime/daemon/history/20261124-130704-525be798/jobs/afbd746b8cfc47598e677eb28291fc94/state.json)
4. 手动 `--batch` 报的 `未知会话，请核对 sessions.toml：t1` 是入队配置检查。旧守护用 `scheduler/nodes.conf`，同目录 `scheduler/sessions.toml` 已登记 `t1`，旧记录也实际完成过该会话任务。本次 125 来自上述进程和结果链。 [会话解析](../../../../../scheduler/native/sessions.py) · [driver 的 125 生成处](../../../../../scheduler/scripts/run_remote.py)

### 恢复与核对

启动前检查了 `git status --porcelain=v1 --untracked-files=all -- scheduler`，无暂存、未暂存或非忽略未跟踪项，收尾复查仍为空。A 阶段以父仓 `814e40e1` 盘点，B 阶段启动时父仓因并行的 P-F／P-G 结果合入已到 `229051e1`，两版 scheduler 源码一致。队列原有 65 项。启动前留存原队列和结果表副本，逐项核对正规入口的保留规则。59 项 ID 已在旧结果表中，包括引用缺失路径的任务和写有 125 的在途项。余下 6 项全部已有 `cancel: true`，任务描述通过现有校验。节点 owner 锁会拒绝抢占两个独立前台批次。沿用旧后端和错误处理选项，显式传入仓库的会话配置。 [正规入口和归档规则](../../../../../scheduler/README.md) · [启动代码](../../../../../scheduler/scripts/sched_ctl.py)

```sh
python3 scheduler/scripts/sched_ctl.py start --config scheduler/nodes.conf --sessions-config scheduler/sessions.toml --continue-on-timeout --continue-on-error --startup-wait 40
python3 scheduler/scripts/sched_ctl.py status
```

- `start` 成功，新守护 PID `2354647`、主控 PID `2354960`。13:08 的 `status` 显示 `运行中`、身份 `running`、最近错误 `null`，队列 `cancelled=6`。新主控无活跃或待派发任务，恢复验证覆盖进程和队列状态。
- 程序将旧 run 移入 `scheduler/runtime/daemon/history/20261124-130704-525be798`，旧 `results.jsonl` 与启动前副本逐字节一致。正规启动从活动队列移出 59 项已有结果的 ID，剩余 6 项原内容和顺序一致，队列仍开放。此次未手工清队列、未重派旧任务。 [旧运行归档](../../../../../scheduler/runtime/daemon/history/20261124-130704-525be798/)
- 启动前后的进程和运行文件确认 LOAD profile retry（`public-Super-Server`，主控 `2117010`）及 STORE 对照（`public-4090server`，主控 `1569229`）均继续运行。新主守护的预检记录了这两个节点 owner 暂不可用。 [LOAD 前台批次](../../../../../.worktree/isla-load2h-20261124/artifacts/load-profile/retry/scheduler-run/) · [STORE 前台批次](../../../../../.worktree/store-600-same-config-20261124/scheduler-run/) · [新主守护预检](../../../../../scheduler/runtime/daemon/run/preflight.json)

本轮操作未编辑 `STATUS.md` 或 scheduler 源码，未创建 Git 提交。
