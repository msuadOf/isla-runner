# 回边后的局部反证与 PMP 上界索引

**方案一的四步已实现，L18 的 12 格全部通过，冻结 SD 和 LOAD 的墙钟门槛均未达到。** 第四段四处 PMP 比较的普通断言访问降至 38,800 次，分别减少到旧版的 1/612 和 1/609。联合投影仍承担完整历史的访问成本。第四段相对首段为 2.93 倍和 2.90 倍，门槛为 1.50 倍。

| 方案步骤 | 交付结果 |
| --- | --- |
| 1. 标记继续帧 | 本地选片时建立第一段边界。回边记录片、逻辑臂、守卫缩写位置、原事件水位和绑定版本。继续帧在自己的保存点校验并激活标记，子调用继承，提交或回滚后恢复父层。 |
| 2. 本段先反证 | 用完整候选上界先检查目标，再访问已发布断言、本段后缀和活动守卫。只接受原循环能复现的反证。有幸存组合或无法构图时重走原查询。数值精确枚举继续使用全前缀。 |
| 3. 登记 PMP 上界 | 普通断言按默认空域、可能例外和必查项增量登记。比较键覆盖等式两侧、值和守卫缩写、掩码来源及连续置位区间。迟到的缩写使受影响前缀转为必查。 |
| 4. 按区间查询 | 在原查询水位之后合并命中位置与必查位置，去重后从新到旧执行原来的结构判定。命中恒空域可直接返回空集。保留未知、空域、有限候选的首项和顺序。 |

## 冻结输入

沿用 seg-account14 的冻结 IR、配置、指令和窗口定义。本机 scheduler，`-T 32`，程序限时 1,200 秒，运行器外限 1,215 秒，调度外限 1,230 秒。每个输入均在同一任务及同一调用收齐共享首段、两轮片第二段和四轮片后三段，每窗五笔 PTE 读取。SD 在 343.82 秒、LOAD 在 348.99 秒达到收集条件，运行器发出终止信号，未强杀。数据只覆盖这些译址窗。共享机负载会影响墙钟。[SD 命令与退出记录][sd-exit] · [LOAD 退出记录][load-exit] · [原分账][account]

| 输入与窗口 | 旧墙钟（秒） | 本版（秒） | 本版／首段 | PMP 普通断言访问 | 联合投影访问断言及绑定 | 原生子图未命中重算 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SD 共享首段 | 29.74 | 29.21 | 1.00 | 38,800 | 30,625 | 178,639 |
| SD 两轮片第 2 段 | 56.17 | 47.85 | 1.64 | 38,800 | 97,249 | 4,059,756 |
| SD 四轮片第 2 段 | 60.63 | 54.01 | 1.85 | 38,800 | 98,518 | 4,364,150 |
| SD 四轮片第 3 段 | 85.10 | 73.60 | 2.52 | 38,800 | 142,933 | 7,837,974 |
| SD 四轮片第 4 段 | 94.60 | 85.66 | **2.93** | 38,800 | 187,348 | 11,397,411 |
| LOAD 共享首段 | 29.75 | 28.91 | 1.00 | 38,800 | 30,625 | 178,791 |
| LOAD 两轮片第 2 段 | 52.98 | 47.36 | 1.64 | 38,800 | 95,275 | 4,042,909 |
| LOAD 四轮片第 2 段 | 60.10 | 52.85 | 1.83 | 38,800 | 98,377 | 4,364,619 |
| LOAD 四轮片第 3 段 | 78.98 | 78.20 | 2.71 | 38,800 | 143,497 | 7,771,144 |
| LOAD 四轮片第 4 段 | 93.67 | 83.70 | **2.90** | 38,800 | 188,617 | 11,203,293 |

PMP 计数只汇总 `pmpRangeMatch` 的 PC 4、7、14、21。第四段旧值为 SD 23,749,881、LOAD 23,640,863。联合投影第四段旧值为 167,795、169,064，本版分别为旧版的 **1.117、1.116 倍**。原生重算旧值为 11,170,733、11,015,497，本版分别为 **1.020、1.017 倍**。第四段墙钟分别少 8.94、9.97 秒，距离本版的 43.81、43.36 秒门槛仍很远。第四段 SD 的五次读取对应同一 RAM 版本，记录的形状为深度 6、6 次写、0 次汇合，LOAD 对应初始 RAM。两类访问计数的统计对象不同，应分别对照。[旧 PMP 计数][pmp-old] · [SD 窗口][sd] · [LOAD 窗口][load]

**为何局部反证没有缩短后段增长。** 两个输入的每个后续窗均有 35 次局部结清、60 次遇到幸存组合，另有 13,214 次目标无法构图。补充探针把本段尝试与完整查询的访问分开。每个后续窗本段尝试增加 19,553 次访问，完整查询在 SD 四轮片的后三段仍分别用了 78,965、123,380、167,795 次，LOAD 为 78,824、123,944、169,064 次。第四段完整查询的访问量与旧版相同。这里的完整查询合计还包含本来就需要精确枚举的请求。35 次结清不能按请求次数折算成原生重算收益。[SD 补充分账][sd-counts] · [LOAD 补充分账][load-counts]

| 每窗索引维护 | 共享首段 | 四轮片第 2 段 | 第 3 段 | 第 4 段 |
| --- | ---: | ---: | ---: | ---: |
| 新登记／撤销或发布移除／守卫包装后重分类（两个输入相同，重复计） | 294／28／2,622 | 307／32／2,897 | 307／32／2,897 | 307／32／2,897 |
| SD 窗口出口索引占用（字节） | 20,832 | 63,840 | 64,248 | 67,720 |
| LOAD 窗口出口索引占用（字节） | 20,832 | 63,488 | 63,872 | 67,320 |

占用按倒排表及守卫分类缓存容器的已分配容量估算。维护次数包含同一根多次包装。第一次候选的第四段 PMP 访问为 48,500 次，SD／LOAD 墙钟为 96.78／92.90 秒。上表墙钟与访问量使用包含掩码区间及守卫分类的定稿实现；维护与回读分拆另跑同输入采集。逐窗补丁和原始证据已归档。[验证目录][verify]

## L18 和回归

L18 对 32 个输入逐一核对四笔宽 1 的初始化写、接下来的 2 或 4 笔读、每笔的地址、数据、先后顺序及正常返回值 `n + 2 × popcount(x mod 2ⁿ)`。off 每格 20 条路径，recursive、flat 每格 1 条。B64、B129 的缺省与长跑配置均通过。夹具在 `walk_table` 内按段数拆片，两个比较保留为真实函数调用。[场景源码][l18] · [最终结果][l18-green]

在 `b5f437cf` 上只加只读观测，off 四格通过，八个合并格全部触发旧根访问判据。以 B64 长跑递归为例，四轮片两处比较在第 0–3 轮各读取 4、6、8、10 个不同普通根。定稿版两处均为 **0、0、0、0**。有限比较每轮实际排除一次 `Not(Bvsle(...))`，地址比较每轮分别发生 5、7、7、7 次上界请求，覆盖实际传入的地址符号，其结果为 `None`。按断言首次生成的序号追踪缩写展开、嵌套查询及索引维护。四轮片保存点开始提交后，整片重新发布单列；最后一轮尚在执行时重扫第一轮会触发 Python 回归。基线观测在候选首轮验证后补跑，两个版本的原始日志分别保存。[基线红测][l18-red] · [基线原始事件][red-events] · [候选原始事件][green-events]

| 验证 | 实测结果 |
| --- | --- |
| 上层运行 `make -C isla test-path-merge` | 基线 1,288 PASS、8 FAIL；定稿 1,300 PASS、8 FAIL。1,296 个共有格的状态、路径数、原生 Z3 查询数、反向诊断、错误及形状差异全部一致。L9 的诊断包含本机 Sail 源路径，统一工作树前缀后对整行 JSON 作了比较。8 个 FAIL 全部是 H5 已有的调用参数与拆片次数不符，故两个完整命令均退出 2。中途一次候选矩阵曾有 I1 编译失败，定稿完整矩阵已覆盖该场景。 |
| `cargo test --offline --locked -p isla-lib -- --skip i128_to_i64` | 1,573 项库单测通过，27 项忽略，按要求过滤 3 项。集成测试与文档测试通过。 |
| `python3 -m unittest discover -s test/path-merge` | 33 项通过，含新增的缺轮次、缺请求、目标或结果错误、未知来源、旧根访问及第四轮索引维护检查。 |
| `cargo fmt --all`、`cargo fmt --all -- --check` 及 `git diff --check b5f437cf..HEAD` | 均通过。 |

[逐格核对表][matrix] · [Rust 完整日志][lib] · [Python 结果][py]

PMP 单测先在旧扫描实测访问 387 个断言节点，索引版同例最多 3 个。另以独立递归参考实现逐项比较有序上界，覆盖掩码部分重叠、空域、守卫包装、缩写迟绑定、回滚和检查点重放。四轮反证红测第二轮读到下标 `[5,4,3,2,1,0]`，该轮起点为 4；绿测的局部访问不越界，结果与独立全前缀 solver 相同。共享零元／一元函数的旧冲突、早先义务、同址／异址下带守卫的 Store 均有回归。RAM 用例逐项对照完整枚举的值、顺序、精确标记及读值可满足性。义务前缀等价、导入和错误出口也沿用库和矩阵的既有覆盖；本次新增的义务用例直接检查的是早先错误仍可认证。[PMP 红测][bound-red] · [本段红测][local-red] · [Rust 用例][rust-tests]

## 提交和集成

交付分支 `perf/seg-scope20-20261129` 以用户指定的 `b5f437cf` 为直接基底。原集成点 `a6217a3d` 与它的树相同。私有分支已按功能整理为三个提交，两个优化各自携带 Rust 回归，第三个提交包含 L18、观测和运行器单测。

| 提交 | 主要实现（路径相对 Isla 子模块） |
| --- | --- |
| `2274cde3` PMP 普通断言索引 | `isla-lib/src/smt/finite_domain/bound_index.rs:103` 分类，`:242` 按区间求交；`prefix_index.rs:438` 撤销，`:549` 在守卫包装后重建变动后缀。 |
| `2e3d2ce1` 继续帧与本段反证 | `isla-lib/src/executor/region_merge/loop_control.rs:461` 建立回边标记，`region_merge.rs:1444` 恢复；`smt/finite_domain.rs:478` 校验保存点，`finite_domain/prefix_index.rs:825` 保留原逆序下标；`finite_domain/arithmetic.rs:778` 先局部反证再按需要回读。 |
| `a9da0e27` L18 逐轮回归（HEAD） | `isla-lib/src/executor/stats/proof_observations.rs` 记录来源、请求和访问，`test/path-merge/run_scenarios.py:838` 校验实测事件，`test_run_scenarios.py:39` 覆盖观测判据。 |

交付时 `isarch` 为 `bf1a85fa`，与指定基底从 `f41ed31b` 分叉，各自含 7、3 个独有提交。为保留指定基底，在独立 detached worktree 上将三项集成提交及三项任务提交重放到最新 `isarch`，解决了两个分支都在同一 Rust 测试文件末尾增补用例的冲突，保留双方用例。随后叠加 `native-share15` 的 `e5202c81` 和 `h5-split20` 的 `386edd4e`，兼容性检出为 `ccca0bac`。在此检出，37 项匹配 `segment_` 的 Rust 单测及 H5、L18 共 24 格全部通过。冻结结果与完整矩阵均归属于上表的交付分支。[兼容性场景日志][compat]

数据盘用户配额曾阻断构建，指定工作树路径因此链接到本机 NVMe 的 Git worktree。各 Cargo target 位于对应 worktree 内。逐窗、逐格、红绿日志及调度记录另存于仓库的输出目录。主工作区交付本报告，代码留在私有分支。[验证目录][verify]

[account]: result-seg-account14.md
[pmp-old]: result-native-share15.md
[verify]: ../../output/seg-scope20-20261129/verification/
[sd-exit]: ../../output/seg-scope20-20261129/verification/sd-final-exit.json
[load-exit]: ../../output/seg-scope20-20261129/verification/load-final-exit.json
[sd]: ../../output/seg-scope20-20261129/verification/sd-final-windows.jsonl.gz
[load]: ../../output/seg-scope20-20261129/verification/load-final-windows.jsonl.gz
[sd-counts]: ../../output/seg-scope20-20261129/verification/sd-counts-windows.jsonl.gz
[load-counts]: ../../output/seg-scope20-20261129/verification/load-counts-windows.jsonl.gz
[l18]: ../../.worktree/isla-seg-scope20-20261129/test/path-merge/scenarios/L18-round-private-table.sail
[l18-green]: ../../output/seg-scope20-20261129/verification/l18-end.log
[l18-red]: ../../output/seg-scope20-20261129/verification/l18-baseline-red.log
[red-events]: ../../output/seg-scope20-20261129/verification/l18-baseline-red-recursive.log.gz
[green-events]: ../../output/seg-scope20-20261129/verification/l18-end-recursive.log.gz
[matrix]: ../../output/seg-scope20-20261129/verification/matrix-comparison.tsv
[lib]: ../../output/seg-scope20-20261129/verification/all-final.log.gz
[py]: ../../output/seg-scope20-20261129/verification/python-final.log
[compat]: ../../output/seg-scope20-20261129/verification/compat-scenes.log
[bound-red]: ../../output/seg-scope20-20261129/bound-red-run/clients/36e3af59dab243f88a5c05075c5c4785/console.log
[local-red]: ../../output/seg-scope20-20261129/local-red-run/clients/662709c9ee3a4cdb81f9f5d2e1f119b5/console.log
[rust-tests]: ../../.worktree/isla-seg-scope20-20261129/isla-lib/src/smt/finite_domain/arithmetic_tests.rs

时间记录：代码、实验、队列收尾和证据归档均在 22:11 前结束。报告于 22:28 落盘，较按 18:21 起算的四小时上限迟约七分钟。
