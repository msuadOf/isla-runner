## resident judge 分批恢复

**实现和限定回归完成，内存观测明显下降；接纳及全部前后态字段与历史一致，但历史整行字节检查未通过，按最保守停止口径收尾，未签整体严格验收。** 本机一次 T32／PMP=2 两输入 judge 扫描 4260 条路径，分 134 批，峰值在驻 solver 为 32；scope 采样峰 **7.355 GiB**，历史参照为 68.816 GiB。sample0 未接纳，sample1 唯一接纳且 guard_unique／post_unique 为真。唯一字面差异是两次探索的守卫记录编号；未更改输出编号来追平历史，未投 4090、不提交／合并／push。

### 设计与实现

指定工作树 `.worktree/isla-resident-batch-20261118`，分支 `perf/resident-batch-restore-20261118`，起点 `caa1b0843063cecae4f1bd1c3159eea524b0e58a`，开始时干净；未触碰共享合并历史工作树。实施前先核对 ResidentPath 保存点、SamplePath／SampleChecker 与合并枚举调用链，写出[一页设计](raw/resident-batch-20261118/plan.md)。

每条路径保存 checkpoint、路径前后态／内存事件、合并记录、签名和纯定义；native Context／Solver 可以按需恢复。guard_unique／post_unique 的反例查询只依赖当前路径及输入；跨路径唯一性由同一个 SampleChecker 的全局计数维护，第二条路径接纳同一输入仍报错。因此无须保存跨路径后态或另建指纹协议。

普通 resident 按签名排序后分批，默认批大小等于 `-T`；`--judge-resident-batch-size N` 覆盖 `[execution_limits].judge_resident_batch_size=N`，只接受正整数，不读取环境变量。每批沿用原来的并行恢复、逐输入 barrier 和 judge_only，完成全部输入后释放 solver、join 线程并销毁 Context，再处理下一批。所有路径均参与扫描，不在首次接纳后跳过后续路径。显式批大小不能与 fast／fuzz 混用；旧 fast 未实施本优化。

源码改动集中在 resident、样本参数传递、CLI／配置和 fuzz 选项互斥；独立测试文件保存夹具。总增删约 402 行（含测试和 CLI 文档），低于约 800 行停止阈值。批间计数断言为零，日志保留逐批恢复／判定明细与最终累计墙钟、solver 峰值。[补丁](raw/resident-batch-20261118/implementation.patch)、[新增测试源码](raw/resident-batch-20261118/resident_tests.rs)、[有限自审](raw/resident-batch-20261118/review.md)。保存路径及其事件记录仍占内存；本改动只限制恢复出的 solver 数，不能宣称进程内存与路径数无关。

### TDD 与限定验证

先写调用新批参数的失败测试，缺少参数接口时编译失败；实现后通过，再补实际守卫、寄存器／内存／返回及参数传递验证。固定同一批 checkpoint，默认／1／2／全量输出行逐字节相等，报告相等；单接纳、零接纳和最后一条路径跨批重复接纳都已覆盖，实际 solver 计数峰值不超过批大小。

| 检查 | 结果 |
| --- | --- |
| 新 resident 夹具 | 3 PASS，收尾单独复验仍 3 PASS |
| 区域 | 118 PASS、5 既有忽略 |
| 去重／义务 | 14 PASS |
| 转储 | 7 PASS |
| 配置 | 原有 59＋新增 1，共 60 PASS |
| 原有 CLI | 3 PASS |
| isarch exec | 76 PASS＋原有 7 项缺 rv64d.ir 失败，失败名单一致 |
| release、cargo fmt --check、git diff --check | PASS |

没有把 exec 整组记为通过，也未补放 IR 改写既有失败。独立 `CARGO_TARGET_DIR`，64 MiB Rust 栈，Rust／Cargo 1.93.1、官方 Z3 d6c9b4fbb／5.4.0。实际命令见 [验证入口](raw/resident-batch-20261118/verify-final.py)、[结果](raw/resident-batch-20261118/final-checks.json)、[前后计数与失败名](raw/resident-batch-20261118/regression-comparison.json)、[最终 3 项测试](raw/resident-batch-20261118/resident-final-test.log)、[来源](raw/resident-batch-20261118/provenance.json)。

### 本机真实对照

提交前固定：节点 `public-Super-Server`、T32、逐路径 30 秒、包装 900 秒／TERM 后 5 秒、scheduler 外限 1000 秒，scope／RSS 96 GiB、swap 0。沿用历史签收的完整 IR、PMP=2 配置与两份完整 r4 输入；用 CLI 开启 lazy scope＋defer＋witness 及相同诊断，默认批大小无显式覆盖。不改基础配置、Sail 或 IR。历史 68.816 GiB 按 brief 作参照，不重跑关闭侧；功能配置对应，源码版本及实际探索路径数分别记录，不把历史结果改署新版本。

仅提交一次实际模型执行；scheduler 先等待原节点 owner 释放后启动，未绕过预约。程序 511.35 秒，scheduler 511.815 秒确认退出 1；scope 正常退出且 OOM／oom_kill 为 0。返回 1 来自探索 partial／213 条逐路径超时，不是包装到期或 judge 判定错误；另保留 3 条模型异常。

| 项目 | 历史延迟作用域签收 | 本次分批恢复 |
| --- | --- | --- |
| 保留并完整扫描的路径 | 2810 | 4260 |
| 探索墙钟 | 332.617 s | 407.967 s |
| 恢复墙钟 | 17.845 s | 各批累计 43.966 s |
| 两输入判定墙钟 | 25.547 s | 各批累计 30.259 s |
| resident 总墙钟 | 历史未单列 | 84.179 s |
| 峰值在驻 solver | 全部路径同时保留 | 32，134 批 |
| scope 采样峰 | 68.816 GiB | 7.355 GiB |

8520 次 bind 恰为 4260×2，134 批均恢复并判完，没有跳过零接纳输入或已接纳后的路径。恢复累计时间包括线程／Context 创建；resident 总时间另外覆盖批后 Context 销毁和日志等开销。探索路径数及运行条件不同，不推性能加速比或每路径内存模型。实测表明该窗口内更多路径仍可在低峰值内存下完成判定，不证明任意输入／规模都低于 62 GiB。

[阶段与计数](raw/resident-batch-20261118/local-summary.json)、[scope 内存曲线](raw/resident-batch-20261118/local-memory.csv)、[scope 观察](raw/resident-batch-20261118/local-scope-observations.jsonl)、[scope 日志](raw/resident-batch-20261118/scope-journal.txt)、[完整任务与预算](raw/resident-batch-20261118/local-task.json)。

### 一致性检查、停止原因与未验证项

接纳报告与历史完全一致；sample1 的路径签名、99 位守卫取值向量、guard_unique／post_unique、148 个前态寄存器、147 个后态寄存器、前后内存各 1 项，以及 terminal／result／ret_val／isa_state 等全部 Sample 字段相同。守卫赋值按各自行内 guard_order 对齐后也完全相同。没有发现接纳或后态的语义反例。[逐字段证据](raw/resident-batch-20261118/semantic-comparison.json)。

但真实历史行 **65906 字节，本次 65888 字节**，`guard_order` 和 `guard_assignment` 的记录编号不相等，例如首编号历史 45、本次 48。因此历史整行字节／全部字面字段门为 FAIL；不能因后态一致就把这个要求标成 PASS。[完整编号反例](raw/resident-batch-20261118/historical-byte-difference.json)。

源码核对：`region_merge.rs` 原有 `NEXT_RECORD` 是全进程 AtomicUsize，在探索及循环折叠时分配编号；resident 在整个探索结束后运行，本轮未改编号分配代码。这解释了跨次探索编号不稳定的来源，但本轮没有同一批真实 ResidentPath 的原全量／分批双运行，不能用解释替代该项实测。相同 checkpoint 的合成夹具逐字节一致仅签该夹具。

按最保守停止口径，保留原始编号与未提交候选，不为追平历史改输出语义，不再提交实验。4090 当时也被其它会话的运行／排队任务占用；本轮未投 4090，因此没有真实 62 GiB 节点完成结论。下一步可固定同一批真实 ResidentPath 做全量／分批精确对照，或另行确定跨探索记录编号的比较口径；这些未在本轮实施。

所有本任务请求、scheduler、观察器均已退出，scope inactive／ControlGroup 为空，观察到的本任务进程无残留，预约／在途均 0。[退出审计](raw/resident-batch-20261118/exit-audit.json)。完整 DAG、所有超时路径、全输入域等价、共享合并历史候选与本优化叠加、fast 模式及 4090／62 GiB 实测均未验证。不提交、合并或 push，Git 操作留 Claude。
