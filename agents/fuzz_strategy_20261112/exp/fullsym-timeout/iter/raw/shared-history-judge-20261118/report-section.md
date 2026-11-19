## 共享合并历史语义签收

**2026-11-18：两输入的有限语义签收 PASS。** 使用共享合并历史最终冻结 `isarch-final`，本机190GiB上限下完成一次PMP=2 judge：sample0未接纳，sample1恰好接纳一次，`guard_unique=true`、`post_unique=true`；148个前态寄存器、147个后态寄存器、前后内存、终态、`result`和`ret_val`，与关闭侧、历史普通执行模型及此前lazy签收逐字段完全相同。scope峰值111.471GiB，OOM=0。本结论补齐前轮因96GiB OOM未完成的这两输入签收，保留此前失败原文；不签全域等价或完整DAG。

### 受测版本、输入与调度

- 程序直接使用 `raw/shared-merge-history-20261118/isarch-final`，未重编译或替换。来源分支 `perf/shared-merge-history-20261118`，收尾只读核对HEAD为 `bd10b9de0565a9f48e5e8d17bea2a08c9119e3c7`、工作树干净；冻结程序的构建来源仍以原轮记录为准。未用哈希作语义有效性门槛。
- 以原 `final-judge-15m-task.json` 为模板，功能argv、环境、IR、PMP=2 scenario、base配置、官方Z3 5.4.0及两份实际r4输入逐项沿用；功能开关defer/lazy/witness仍全部由CLI指定，没有功能环境变量。实际读取两输入与r4源文件解析后完全相同。见[来源核对](raw/shared-history-judge-20261118/provenance.json)、[任务](raw/shared-history-judge-20261118/task.json)。
- 节点 `public-Super-Server`，物理247.443GiB；提交前可用194.868GiB，满足190GiB，所以采用brief首选，不降为170GiB。保留[预检](raw/shared-history-judge-20261118/preflight.json)和他人进程快照。
- **提交前预算：T32、逐路径30秒、包装900秒、scheduler外限1000秒。** `MemoryMax=204010946560`、RSS轮询上限同为190GiB、`MemorySwapMax=0`，不传`MemoryOOMGroup`。scheduler的`worker_applied`事件及scope实读均确认资源值。只新建本目录资源配置副本，基础配置不变。
- 共享daemon已退出，依brief使用scheduler前台批次，不重启daemon；带 `--continue-on-timeout --continue-on-error`，只选本机，不干预其它owner、队列或任务。

复现本次提交方式（本轮已经结束，不应为签收重复运行）：

```sh
python3 scheduler/scripts/run_remote.py \
  --config agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/shared-history-judge-20261118/scheduler.conf \
  --batch agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/shared-history-judge-20261118/batch.json \
  --run-dir agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/shared-history-judge-20261118/scheduler-run \
  --continue-on-timeout --continue-on-error
```

### 阶段、资源与逐字段证据

| 观测 | 本次结果 |
| --- | --- |
| 探索 | 386.879秒，保存3935条路径 |
| 全部求解器恢复 | 37.827秒 |
| 两输入judge | 59.763秒；sample0为32.865秒，sample1为26.898秒 |
| scheduler确认任务耗时 | 518.199秒；未触900秒包装或1000秒外限 |
| scope峰值／采样RSS峰值 | 111.471／111.076GiB |
| GNU time的进程RSS峰值 | 111.163GiB；swap为0 |
| scope memory.events | oom=0、oom_kill=0、oom_group_kill=0 |
| judge输出 | 1行，仅sample1，前后状态唯一 |
| 探索状态／进程返回 | partial／1；222条execution-timeout、3条模型异常 |

进程返回1、scheduler记录`outcome=error`，均如实保留；探索并非完整PASS。两输入判定报告已经完整写出，不因scheduler批次返回0把整条LOAD改记为通过。3935条保存路径全部恢复，并各自对两输入完成判定；没有新增workaround或模型异常过滤。

逐字段比较沿用前次`field-comparison.json`做法，三个参照均无差异：

| 字段 | 数量 | 关闭侧／历史模型／前次lazy签收 |
| --- | --- | --- |
| pre_registers | 148 | 全部相等 |
| post_registers | 147 | 全部相等 |
| pre_memory／post_memory | 各1 | 全部相等 |
| terminal／result／ret_val | 全部字段 | 全部相等 |

[逐字段对照](raw/shared-history-judge-20261118/field-comparison.json)、[阶段与判定汇总](raw/shared-history-judge-20261118/summary.json)、[内存曲线数据](raw/shared-history-judge-20261118/scope-memory.csv)、[scope日志](raw/shared-history-judge-20261118/scope-journal.txt)和完整原始输出保存在 `raw/shared-history-judge-20261118/`。

### 准备失败、退出与验收范围

首次调度因我漏建本地command_task声明的输入链接，0.369秒返回127，未启动isarch、scope或judge；完整证据保留在 `startup-failure/`。按既有准备方式补齐只读链接后重新提交启动请求，实际judge仅运行一次，没有重放已运行的实验。

两份scheduler请求均`execution_confirmed=true`、输出in_place、进程组无成员且无待清理标记；本次scope inactive、ControlGroup为空，scheduler无unresolved attempt，前台controller与观察进程都已退出。[退出审计](raw/shared-history-judge-20261118/exit-audit.json)。未改源码、模型、IR、基础配置，未做Git提交、合并或push；文档只追加本轮报告与状态摘要。

**范围仅限本窗口完成探索的路径和这两份输入。** sample0零接纳不证明它在全输入域不可达；222条超时路径、3条模型异常、完整PMP=64场景、其它输入及完整DAG、全域语义等价均未签收。本轮未实施resident内存优化，111GiB峰值也不证明较小内存窗口可完成；不由不同保存路径数推导内存缩放规律或性能加速比。
