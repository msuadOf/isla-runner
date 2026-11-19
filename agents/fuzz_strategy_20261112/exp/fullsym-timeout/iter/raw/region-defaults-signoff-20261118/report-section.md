

## 区域默认值语义签收

**2026-11-18：d9491ef9 的新默认与显式旧默认均通过 PMP=2 两输入有限语义签收。** 两侧 sample0 均未接纳，sample1 均恰好接纳一次、guard_unique/post_unique 均为真；148个前态寄存器、147个后态寄存器、前后各1条内存记录、终态、result、ret_val、isa_state，以及按顺序对齐的99个守卫赋值，均与 owed-verify 已签收结果一致，两侧彼此也一致。**本次两侧最大区域深度均为12，没有触发16层上限或8192步回退，因此未验证越过旧边界的新增路径，也不签放宽预算的收益。** 探索仍为partial，有限签收不等于完整DAG或全域等价。

[任务简报](brief-region-defaults-signoff.md) · [提交前计划与选择](raw/region-defaults-signoff-20261118/plan.md) · [版本与预算](raw/region-defaults-signoff-20261118/provenance.json) · [退出审计](raw/region-defaults-signoff-20261118/exit-audit.json)。

### 受测条件与实际调度

受测工作树 `.worktree/isla-region-util-20261118`，提交 `d9491ef9e4a2defb131f0e3a7810a45f9b5c6c4c`，跟踪源码干净。核对构建使用该树独立 `target-region`、release、`RUST_MIN_STACK=67108864`、官方 Z3 d6c9b4fbb／5.4.0；本轮cargo构建31.84秒完成，运行显式loader和官方库链接，与两份任务共用同一程序。没有重算哈希或把二进制身份当成语义门。

沿用 owed-verify 的本机任务、原LOAD指令 `0x00008103`、原IR和两份完整r4输入。基础配置副本内容与冻结参照一致，只在实验scenario副本添加新结构 `[execution_limits.path_merge]`；新默认**完全省略**max_merge_depth和step_budget，旧默认只多两字段16／8192。defer_exit_check、lazy_z3_scope、witness_eval开启；defer_range_proofs、defer_ctor_checks显式false；solver的no_smt及两个跳查询开关沿用关闭默认，没有CLI覆盖。两输入内容相同已核对，无前态具体化增量。

两项都固定本机 `public-Super-Server`、T32、逐路径30秒、程序900秒、TERM后最多5秒收尾、scheduler外限1000秒、96GiB user scope、MemorySwapMax=0。900秒为上限，两项均在上限前自然返回partial的退出码1；scheduler因此记outcome=error，不能把签收PASS写成完整求解成功。

本机已有带watch-queue、continue-on-timeout、continue-on-error的正式主控，使用append_queue追加，不争抢owner锁。该主控本机配置没有启用memory_guard，所以仅本轮任务argv显式包裹96GiB systemd scope，未修改共享节点配置、线程数或他路任务。`scheduler.conf`是提交时配置快照，实际主控位置见provenance。首次队列解析拒绝相对可执行名，修为绝对路径；随后r1两项因本机不自动stage inputs、缺少启动文件而各0.26秒返回127，均未进入模型。r2在新cwd逐项链接声明输入后重提，失败证据保留，没有覆盖或计入有效实验。

[最终任务数组](raw/region-defaults-signoff-20261118/batch.json) · [原启动失败](raw/region-defaults-signoff-20261118/startup-failures.json) · [解析拒绝](raw/region-defaults-signoff-20261118/submission-rejection.json) · [输入与配置核对](raw/region-defaults-signoff-20261118/input-config-checks.json) · [构建日志](raw/region-defaults-signoff-20261118/build.log) · [运行库列表](raw/region-defaults-signoff-20261118/runtime_linker-version.txt)。

### 有限比较与资源证据

| 项目 | 新默认（不限深度、步数预算关闭） | 显式旧默认（16／8192） |
| --- | --- | --- |
| scheduler实际耗时（秒） | 507.602 | 293.166 |
| 探索耗时（秒） | 382.116 | 238.607 |
| 保存并判定的路径数 | 3025 | 1567 |
| resident批数／峰值solver数 | 95 / 32 | 49 / 32 |
| 全部输入×路径bind次数 | 6050 | 3134 |
| 恢复累计墙钟／判定累计墙钟（秒） | 37.664 / 52.081 | 14.808 / 20.637 |
| resident全程墙钟（秒） | 108.548 | 41.934 |
| scope峰值（GiB） | 4.940 | 3.952 |
| 进程最大RSS（GiB） | 4.798 | 3.868 |
| 最大区域深度／准入时活动事务深度 | 12 / 22 | 12 / 22 |
| nesting_limit／step_budget回退 | 0 / 0 | 0 / 0 |
| 逐路径超时／模型异常 | 268 / 3 | 296 / 3 |
| 程序退出码／探索状态 | 1 / partial | 1 / partial |
| OOM／残留进程 | 0 / 0 | 0 / 0 |

复用 owed-verify 的analyse.py，仅增加其本机与4090结果为直接参照，原有关闭侧、普通历史模型、lazy／共享历史／resident分批签收参照仍保留。两侧均扫描完所有保存路径与两份输入，bind总数分别为路径数的两倍；恢复批数、判定批数和最终报告一致。全部必需字段比较通过。普通历史模型按其原规则比较执行状态和唯一性，不要求普通执行具有相同合并结构。

两侧与owed参照的路径签名、guard_vector、守卫数量和按序赋值也相同。不同次探索的守卫记录编号字面不同；按简报按guard_order对齐赋值，未改输出追平编号。每个寄存器和每条内存记录的比较结果另存独立JSON。

[新默认全部检查](raw/region-defaults-signoff-20261118/new-summary.json) · [旧默认全部检查](raw/region-defaults-signoff-20261118/old-summary.json) · [两侧互比](raw/region-defaults-signoff-20261118/cross-default-comparison.json) · [新默认各参照逐字段](raw/region-defaults-signoff-20261118/new-field-comparison.json) · [旧默认各参照逐字段](raw/region-defaults-signoff-20261118/old-field-comparison.json) · [新默认逐寄存器／内存](raw/region-defaults-signoff-20261118/new-per-entry-comparison.json) · [旧默认逐寄存器／内存](raw/region-defaults-signoff-20261118/old-per-entry-comparison.json)。

深度来自开启summary诊断后每次真实区域尝试累积的最终 `region_depth_summary`，新默认最终snapshot33／旧默认19；不是由调用栈深度猜测。两侧最大区域12、最大调用27；诊断的事务22是在准入时采集，不冒充所有事务内部的全程峰值。最终MERGE_STATS均没有nesting_limit或step_budget失败项。3025与1567的路径数量差异出现在受逐路径墙钟预算影响的两次独立探索，不能归因预算放宽带来的新增覆盖或性能提升。

[新默认深度与合并统计](raw/region-defaults-signoff-20261118/new-depths.json) · [旧默认深度与合并统计](raw/region-defaults-signoff-20261118/old-depths.json) · [正式scheduler四请求结果](raw/region-defaults-signoff-20261118/scheduler-results.json)。

### 未验证项与收尾

- 新默认268条、旧默认296条逐路径超时，两侧各3条模型异常；没有完整DAG、全域覆盖或全域等价结论。
- 此PMP=2窗口未超过16层，旧默认侧未触发8192步回退；更深区域、超8192步路径、PMP=64及任意深度的栈安全未由本轮签收覆盖。不追加与简报无关的长档或候选修复。
- 两个延后证明候选保持关闭，未签开启侧；没有修改源码、模型、IR或现用配置，没有提交、合并、push或移动gitlink。
- 共4个执行请求全部确认退出（2次启动127、2次实际模型执行1）；本任务两scope均inactive、ControlGroup为空、已采样模型PID均不存在、cwd无残留进程，OOM0、在途0。共享主控保留供其它会话使用。

复核命令（均针对已经完成的产物，不会重跑模型）：

```sh
python3 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/region-defaults-signoff-20261118/analyse-final.py new
python3 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/region-defaults-signoff-20261118/analyse-final.py old
```
