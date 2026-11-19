## 合并历史共享

**结论：通用共享表示与LOAD内存对照已完成，但关键PMP=2两输入judge触及96GiB scope OOM；按brief停止，语义门未过，候选尚不具备合入验收条件。** 最终100秒LOAD的末次快照RSS从11.08降至7.85GiB，记录载荷深复制栈由2.319GiB／22.03%降至采样未观察到。正常终态仍为0，没有完整DAG，不宣称LOAD／STORE两小时目标已达。

### 设计与源码范围

仅修改指定 `.worktree/isla-shared-merge-history-20261118`、`perf/shared-merge-history-20261118`，基线 `caa1b084`，共11文件／661行增删（含新增测试），不改事务语义，不新增开关。按brief不提交、合并、push或移动gitlink，模型、基础配置和其它工作树保持原状。[实施前一页设计](raw/shared-merge-history-20261118/plan.md)、[本轮补丁](raw/shared-merge-history-20261118/shared-merge-history.patch)、[限定自审](raw/shared-merge-history-20261118/review.md)。

- `MergeHistory` 是由 `Arc` 持有的不可变叶段、连接与区间。在帧／freeze／unfreeze／循环前沿的克隆中，合并历史只复制根引用；两臂合并直接连接各自相对base的后缀。修改编号、父记录或臂时，仅重建变化后缀，未变前缀继续共享。
- `value_symbols`、`input_symbols`、整段 `single_arm_reads` 和 `memory_reads` 分别共享。读取值、访问路径和守卫保留原字段及顺序；重命名记录不会深复制读取载荷。需要写根符号集合时只复制该集合。
- 连续切片只在原枚举／resident／path-cache消费边界建立并缓存，执行和统计走分段迭代。缓存镜像字段及顺序未变；ExecuteAs携带新的历史根。事务保存与回滚仍使用原帧快照，不改Solver／作用域／条件逻辑。
- 逻辑出现次数继续增长，不能去重或丢弃。本轮证明历史根克隆O(1)、唯一读取载荷线性及稀疏位置修改的容量线性；重命名所需的位置元数据仍可以随逻辑出现次数增长，未宣称所有物理内存线性或完整DAG已经收敛。

完整文件:行号清单见[基线](raw/shared-merge-history-20261118/record-sites-before-complete.txt)与[最终](raw/shared-merge-history-20261118/record-sites-final-complete.txt)。主要入口是 `executor/frame.rs` 的两个帧、clone／freeze／unfreeze／new_call／历史恢复；`region_merge.rs` 的提交发布、finish_region、merge_states、fold_loop_exit；`merge_record.rs` 的依赖发布与JSON输出；`merge_enumeration.rs`／`merge_components.rs`／`merge_glue.rs`／`sample_fast.rs`／`sample_dag.rs`／`sample_mutation.rs`／`samples.rs` 的枚举与judge；`path_cache/path.rs`／`validate.rs` 的镜像与校验；`stats/memory_stats.rs` 的逻辑分账；`src/isarch/{exec,resident,samples}.rs` 的终态保留、恢复和读取。清单同时覆盖现有回归测试。

### TDD与限定验证

[克隆红测](raw/shared-merge-history-20261118/red.log)先在原Vec表示下失败；共享后通过。首版探针又发现 `into_iter().skip().collect()` 会原位复用整段临时Vec容量，导致一个变化记录仍保留大缓冲区；新增[容量红测](raw/shared-merge-history-20261118/red-capacity.log)在64次更新保留2798槽时失败，改为drain并显式shrink_to_fit后通过≤256槽检查。首版60／100秒数据保留为修订证据，不转署最终实现。

| 检查 | caa1b084基线 | 最终版 |
| --- | --- | --- |
| 原区域回归 | 118通过／5忽略 | 118通过／5忽略 |
| 去重／义务 | 14通过 | 14通过 |
| 转储 | 7通过 | 7通过 |
| 配置 | 59通过 | 59通过 |
| CLI | 3通过 | 3通过 |
| 执行入口 | 76通过／7缺IR失败 | 76通过／同7项缺IR失败 |
| 新共享测试 | 原克隆红测失败 | 4通过 |
| root path-cache定向 | 未额外运行 | 7通过 |

四项新测试覆盖帧克隆修改隔离与冻结恢复、32轮模拟后缀折叠对旧Vec参考逐字段／逐顺序一致（528逻辑出现、32份唯一读取载荷）、8字节历史根及2048前缀的共享、稀疏修改容量。实际64轮前沿的关系、ID唯一性及父记录存在，以及内层提交／外层回滚和拒绝恢复，由原118项回归覆盖。未用新增忽略绕过失败。

`cargo fmt --check`、`git diff --check`、最终release构建通过；限定自审发现的大容量保留问题在同轮修复。工具链Rust／Cargo 1.93.1、64MiB测试栈、官方Z3 d6c9b4fbb／5.4.0、独立target。实际命令及版本见 [verify-final.py](raw/shared-merge-history-20261118/verify-final.py)、[最终检查](raw/shared-merge-history-20261118/final-checks.json)、[前后计数与失败名核对](raw/shared-merge-history-20261118/regression-comparison.json)、[来源记录](raw/shared-merge-history-20261118/provenance.json)。7项失败均为工作树缺 `rv64d.ir` 的既有失败，未把整组记为全通过。

### 同配置内存对照

两侧为本轮重新构建的干净caa1b084 release及最终共享release；同完整IR、`raw/merge-iterate-20261116/inputs/current.toml`、LOAD、T32、本机 `public-Super-Server`、单项顺序执行、64GiB scope／swap=0。defer／lazy／witness和进度诊断全部改用当前CLI传入，没有Isla环境功能开关。tcmalloc为外部512KiB存活采样；judge另沿用默认allocator。

先60秒程序／70秒包装／120秒scheduler外限，两侧均实际运行。基线只到第57轮，故追加100秒程序／110秒包装；基线外限160秒、最终外限130秒，实际程序都在约101秒被既定墙钟终止，未触外部外限。基线160秒是任务生成初版多留的收尾，后续已收紧，不重跑程序。首次60秒有一项CLI诊断参数拼写错误、启动即退出；有效基线为 `before-60s-r1`，未把错误启动计为模型运行。没有升115秒或两小时。

| 指标 | 基线100秒 | 最终100秒 |
| --- | --- | --- |
| 最后堆/RSS采样时刻 | 91.644秒 | 92.608秒 |
| RSS | 11.082GiB | 7.852GiB（约少29.1%） |
| 采样存活堆 | 10.525GiB | 6.533GiB |
| 其中记录载荷clone栈 | 2.319GiB／22.03% | 未观察到／0采样占比 |
| 其中Z3 | 4.906GiB | 4.678GiB |
| 末约30秒RSS斜率 | 11.224GiB/min | 0.044GiB/min |
| 完整64轮提交 | 32 | 32 |
| 这些提交的时间范围 | 73.329–89.912秒 | 35.589–52.044秒 |
| 已保留终态 | 18个SailException／正常0 | 3个SailException／正常0 |
| 已结束根range_subset成功 | 2 | 24 |
| 完整DAG | 无 | 无 |

60秒档完整64轮提交为基线0、最终32；最终更早进入下游求解，因此60秒RSS较高不能单看墙钟断言退化。100秒档两侧均完成这32次提交，仍不能视为其它全部工作量相同，异步调度和求解阶段不同。斜率只是本窗口，不能推出长期内存收敛或整条clause加速倍数。终态均为模型异常，样本较少不等于正常覆盖改善。

![RSS与存活堆分账](raw/shared-merge-history-20261118/memory-comparison.png)

[全部曲线、根区域分布和逻辑分账](raw/shared-merge-history-20261118/comparison.json)及 [基线详单](raw/shared-merge-history-20261118/before-100s-analysis.json)／[最终详单](raw/shared-merge-history-20261118/final-100s-analysis.json)保留完整数据。`--memory-stats`仍按逻辑出现重复计共享载荷，排除区域工作栈等对象，绝不能与Z3相加当RSS；例如最终活动帧逻辑1.481GiB、检查点0.317GiB、solver容器1.584GiB，活动32、队列82、终态3。它们不是唯一物理对象分摊。采样堆和RSS另有allocator空闲、metadata及映射差，未强行归零。

### PMP=2语义门

最终源码只运行了一项开启侧judge：本机T32／96GiB、逐路径30秒、包装900秒／scheduler外限1000秒，默认allocator；两输入、PMP=2配置及defer／lazy／witness与指定历史签收一致，功能改用CLI。

407.608秒保存3683条路径，31.332秒完成全部求解器恢复，随后在判定阶段迅速增长并触及**96GiB scope上限**。systemd记录约484.822秒墙钟及 `Result=oom-kill`；scheduler任务485.837秒确认退出143，controller约500秒收尾。这不是900秒墙钟到期。恢复后的常驻求解器和后续判定仍存在大内存压力，本轮没有堆采样，不能把96GiB全部归给Z3或某个Rust字段，也不能仅由3683比历史2810更多路径解释全部增量。

`judged.jsonl` **0行**，没有 `JUDGE_RESIDENT_REPORT`。因此不能说sample0已确认未接纳，也不能说sample1已唯一接纳或后态一致；没有得到可比较的后态或语义反例。比较状态明确为“未完成／scope OOM”，不把缺行当成语义不一致反例，也不签PASS。探索保留路径不等于完整DAG，OOM没有生成最终探索summary。

证据：[本轮任务](raw/shared-merge-history-20261118/final-judge-15m-task.json)、[有限语义门状态](raw/shared-merge-history-20261118/semantic-comparison.json)、[scope journal](raw/shared-merge-history-20261118/judge-scope-journal.txt)、[scope逐点数据](raw/shared-merge-history-20261118/final-judge-15m-scope.jsonl)。本轮在原简报规定的96GiB条件下实际尝试了必需语义门；因明确OOM停止条件，不再加内存、延时或追加judge。

后续推荐单独处理resident按路径或有界批次恢复、判完释放，只常驻并行度内的solver，同时保留全路径扫描、接纳计数及唯一性判定；再按原两输入复验。也可先保留候选不合入，待该资源问题解决。本轮不实施这项调度改变。

### 交付与剩余范围

本轮8项scheduler请求均已有终态，进程组为空、scope inactive／ControlGroup为空，无本路在途或待确认清理；7项非judge请求无OOM，judge有1次scope OOM。首个错误启动只作为准备失败，其余6项LOAD窗口均实际运行；所有窗口均按预算结束，不把124或143写成完整DAG成功。详见[退出审计](raw/shared-merge-history-20261118/exit-audit.json)。

最终源码、补丁及小结保留交Claude处理Git；未提交、合并或push。补丁反向 `git apply --check`通过；当前因语义门资源失败，不建议直接合入。完整DAG／STORE／无SMT长档／两小时收敛、全输入域等价以及默认allocator下的长跑收益均未验证；本轮只运行brief要求的LOAD内存窗口和两输入语义门。PMA／必需查询拒绝仍存在，不删守卫或路径来降低资源。
