

## PMA 查询原进程与离线差距

**结论：已定位到足以造成这类几十倍差距的进程级 Z3 内存统计锁争用。32 个独立 Context 仍争同一把锁；拆成独立进程后，两份 n0 公式只慢约 1.8–2.1 倍，单进程 32 线程却慢几十倍。复用已有的统计计数原子读取候选后，两份原公式恢复到 0.803／0.535 秒，五轮各 160 次均 SAT。** 这不是必须依赖旧 RegionQuery lemma 才能出现的问题。

原 34.054／10.838 秒没有线程 CPU 记录，**不能追补“旧时间中锁占多少秒”的精确百分比**。本轮原进程补采的 59 份独立慢 PMA 查询，累计线程 CPU 的 **83.2% 在内核态**；同步重放 010 的短采样为 **93.9% 内核 CPU、86.3% 采样栈经过 `memory::get_allocation_size`**。这些比例属于不同实测范围，不能相加，也不能直接乘回旧 34 秒。PMP 开启的复杂查询另有真实计算成本，不能承诺同比消除。[详细报告](raw/pma-inprocess-gap-20261117/report.md)、[逐组表格](raw/pma-inprocess-gap-20261117/offline-summary.csv)。

### 原查询是否带着旧 solver 状态

原 n0 STORE 的两份记录如下；两者 `uses_main_solver=false`，检查前均为 0 个 scope：

| 查询 | solver | API Context | 执行线程 |
| --- | --- | --- | --- |
| 010 | `0x7b29d955b260` | `0x7b29da581190` | `ThreadId(372)` |
| 019 | `0x7b296049c780` | `0x7b29620e0430` | `ThreadId(469)` |

核对 `smt/query.rs`：这类事务外查询调用 `independent_query`，在**执行 solver 的同一个 API Context** 中新建 `Z3_solver`，复制全部前提及目标后调用普通 `Z3_solver_check`；没有复制主 solver 的搜索状态。事务内的 RegionQuery 才会复用旧 solver，不能仅看到“独立”两个字就混为一类。原日志没有主 solver 地址及区域类型，本轮补记 `main_solver`／`uses_region_solver`；新原进程 60 份慢目标中 59 份为 fresh、1 份为主 solver，区域 solver 为 0。

还核对了同版 Z3 的对象所有权：API `Z3_context` 主要持有 AST 管理器；每个 solver 持有自己的内部求解器及 `smt::kernel`。**共享 API Context 不代表继承另一 solver 的内部化布尔变量或 lemma**。AST／枚举等对象管理状态确实复用，但原缓存命中与历史检查序列没有导出，不能伪造其逐项占比；也不能把 Context 的累计 `rlimit-count` 读成该 solver 的历史检查次数。[源码核查与地址](raw/pma-inprocess-gap-20261117/source-audit.json)。

原统计也不支持“搜索工作增加 70 倍”：010 本次 `rlimit` 增量原生／离线为 **5592950／5650505**，decisions 为 **20994／20513**；019 对应工作计数约差 1.5 倍，仍远小于约 40 倍时间差。计数不是时间百分比。[原始工作量对照](raw/pma-inprocess-gap-20261117/original-vs-offline-work.json)。

### 原公式并发对照

全部计算通过 scheduler，只在 **4090** 执行；使用同一官方 `d6c9b4fbb`／5.4.0 库。atomic 行是明确另列的既有候选库，不替换系统安装。数字为已返回检查的墙钟中位数，单位秒：

| 调用形态 | n0 STORE-010 | n0 STORE-019 |
| --- | ---: | ---: |
| 单进程单线程 | 0.484 | 0.264 |
| 8 个独立进程 | 0.553 | 0.309 |
| 16 个独立进程 | 0.604 | 0.364 |
| 32 个独立进程 | 0.886 | 0.545 |
| 单进程 32 线程，各自 Context | 96／96 次到 30s 仍 Unknown | 6.721，160／160 SAT |
| 同上，仅换 atomic getter 候选库 | 0.803，160／160 SAT | 0.535，160／160 SAT |
| 同上，只准一个 check 同时执行 | 8.701，160／160 SAT | 4.580，160／160 SAT |
| 32 线程共享 Context，整个 API 区间加锁串行 | 0.519，160／160 SAT | 0.301，160／160 SAT |

限流行的墙钟**包括排队**，实际线程 CPU 中位数仅 0.527／0.277 秒；共享 Context 行的 check 计时不含取得外层 Context 锁的等待，不能把它当成并行吞吐。官方不支持同一 Context 同时执行多个 check，本轮没有作无锁并行实验。PMP 代表共享 Context 串行五轮需远超本组预算，未运行。

这里也修订简报中墙钟／CPU 的判据：**CPU≈墙钟仍可能主要是内核锁自旋，或 CPU 等待内存数据；不能直接判为 solver 状态改变。** 010 的 10 秒采样有 13599 个 CPU 样本，86.3% 栈经过统计 getter。原进程补采也看到 fresh 查询约 **16.97s 墙钟／1.82s 用户 CPU／14.18s 内核 CPU**；同位置另一次主 solver 查询约 **16.23s／16.02s／0.17s**，说明同一位置确实混着锁争用与真实计算两类成本。[采样](raw/pma-inprocess-gap-20261117/pmagap-thread32-cpu-profile-v4-profile-summary.json)、[原生逐查询资源](raw/pma-inprocess-gap-20261117/native-summary.json)。

其它对照的结论：

- **分配器不能通用消除此放大。** 010 的 arena=1／jemalloc／tcmalloc 均为 96／96 Unknown；019 的默认／arena=1／jemalloc／tcmalloc 中位数为 6.721／8.653／7.316／6.791s。PMP 代表的 jemalloc 有有限正向线索：30s 内 SAT 为 77／96，默认为 27／96，但都只完成三轮，不签稳定加速或整条 clause 收益。
- **外部内存压力不是产生 n0 放大的必要条件。** 另进程实际触碰保有 32GiB，RSS 记录约 32.013GiB，持续另分配触碰 64MiB；scope 为 56GiB，未触线上限／OOM。019 中位 6.687s，与无压力的 6.721s 接近；010 仍有大量超时。PMP 压力组 0／64 SAT，有退化迹象，不能排除带宽／内存影响。节点只有 62GiB 物理内存，保守选择 32GiB；本组**没有复现原 50–64GiB 触线回收环境**，不据此排除极端回收贡献。
- **逐条 push 本身没有复现 n0 的几十倍差距。** 按导出顺序对全部断言（含目标）逐条 push/assert，010 检查中位约 0.110s；PMP 代表约 12.700s，装配另约 1.201s，批量新 solver 检查为 10.243s。它没有恢复未导出的历史 check／lemma；PMP 原主 solver 的 assumptions 形态也不能据此称为原样重演。
- **PMP 开启代表仍有真实成本。** 单进程／8／16 进程为 10.243／13.110／17.810s；32 进程组有 37 SAT／60 Unknown，32 线程默认有 27 SAT／69 Unknown，atomic 有 7 SAT／89 Unknown，未见稳定同比改善。单线程并非亚秒，进程隔离也不能压平全部成本。

离线程序先 30s，不足者升 120s；scheduler 外限分别 50／140s，每 check 配置 30s，实际超时返回可因锁／不可立即中断阶段超过 30s，保留实测值。目标每组五轮，**仅 25 组完成五轮；其余明确按预算删失，没有补成 PASS**。41 个离线请求中，一个 30s 试探无返回；40 组共记录 3604 次检查，2686 SAT、918 Unknown、未见与原代表冲突的明确结果。[全部统计](raw/pma-inprocess-gap-20261117/offline-summary.json)、[结果一致性核对](raw/pma-inprocess-gap-20261117/result-consistency.json)。

### 一个最小通用候选：整条 LOAD 开／关

在指定工作树加入默认不限的 **`--smt-check-concurrency N`**，本轮用 1；只限制封装的三类 check 入口，同时保留完整约束、assumptions 和模型处理，push/assert／模型求值仍不受该许可限制。等待计入路径 SMT 墙钟，operation watchdog 拿到许可后才启动。它不含模型名、函数名或位置特判，没有新环境开关或 fallback。

同最终 `isarch-gap-v2`、同官方库／完整配置／环境、T32／4090；逐路径预算 180s，包装墙钟 190s，scheduler 240s。唯一参数差异为限流开关：[配置对拍](raw/pma-inprocess-gap-20261117/online-config-audit.json)。

| 190s 窗口 | 关闭 | 开启 N=1 |
| --- | ---: | ---: |
| PMP 64 轮提交 | 32 | 32 |
| 已返回 `range_subset:22` 检查 | 26 | 3 |
| 上述已返回检查墙钟中位 | 69.964s | 49.276s |
| 完整落盘的目标资源样本 | 26 | 2 |
| RSS 观测峰 | 20.215GiB | 9.351GiB |
| normal／SailException 终态日志 | 1／10 | 0／5 |
| 整条 clause 完成 | 否 | 否 |

**N=1 没有过整条 clause 的收益门槛，保留默认关闭。** 目标位置的已返回样本更少、前提／路径不同，不能用中位数 70→49 秒签纯加速比；较低 RSS 同样伴随更少下游推进。关闭侧 26 份目标资源样本的内核 CPU 仅占累计线程 CPU 约 0.26%，证明完整 PMP 配置的这些查询主要仍在做用户态计算。末次返回事件与诊断落盘数可能因收尾中断不同，不把未落盘或未返回的 CPU 填零。

n0 补采仅诊断：600 次目标检查已返回，60 份目标资源样本、其中 59 份 fresh 的累计内核 CPU 占比 83.2%；总导出达到通用上限 512 后停止取资源样本，没有按源位置筛选执行，也不把这 60 份当作全部 600 份的无偏抽样。

### 验证、收尾及未验证项

指定分支 `fix/fullsym-pma-query-20261117@ef1fc4e1`，五文件未提交：[源码边界](raw/pma-inprocess-gap-20261117/source.json)、[完整补丁](raw/pma-inprocess-gap-20261117/candidate.patch)、[局部自审](raw/pma-inprocess-gap-20261117/review.md)。慢查询资源仍由默认关闭的既有 CLI 启用，复用 `CLOCK_THREAD_CPUTIME_ID`，增加用户／内核 CPU、RUSAGE_THREAD 上下文切换与大小缺页、check 前后全进程 RSS；RSS 不分摊给某个 solver。

TDD 先红后绿，最终 **8 项 dump、2 项许可、116 区域（另 5 忽略）、14 去重／义务、fmt、release 通过**。最后诊断字段变化后又补了同源 116／14；没有扩大测试。初始区域测试因漏设既有 64MiB 线程栈溢出，原失败保留；正确栈设置后通过。[命令与受测环境](raw/pma-inprocess-gap-20261117/verification.json)、[最终区域](raw/pma-inprocess-gap-20261117/closure-region.log)、[最终去重义务](raw/pma-inprocess-gap-20261117/closure-dedup.log)。

准备失败如实保留：一次任务 JSON 写读竞争使未启动的矩阵退出 125；n0 首次漏登记 `base-frozen.toml` 相对 include，在读配置时退出，补输入后才有一次真实 STORE 运行。没有重跑两项 LOAD，没有干预他路 owner／队列或重启共享 daemon。**45 个实际请求全部退出确认、retrieval complete、OOM 0、无清理残留或 unresolved；未派发的旧条目已标取消，无本路在途。** [退出审计](raw/pma-inprocess-gap-20261117/exit-audit.json)、[未启动条目](raw/pma-inprocess-gap-20261117/unstarted-cancelled.json)、[实施计划](raw/pma-inprocess-gap-20261117/plan.md)。

通用方向是保留 T32 并减少 Z3 统计读取锁，而不是靠不断重建 Context；既有 atomic getter 库只作本轮离线原因验证，未部署。jemalloc 的 PMP 有限线索需要独立复验。若要精确恢复旧增量历史，需另加有界的每次 check／目标及 push/pop 序列记录，现有最终 SMT 无法补回。**旧 70 倍的逐秒分摊、真实高压回收贡献、PMP 开启的整条加速／语义、LOAD／STORE 完整 DAG 各 ≤2h 均未验收。** 本轮不提交、不合并、不 push，不改基础配置、Sail 模型、其它工作树或共享 Z3 安装。
