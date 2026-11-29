# 同片后续段的历史定义化简

**Rebase 后，SD 和 LOAD 的单次原生化简均达到 1.5 倍门槛，墙钟仍有超出。** SD `n=2` 第二段／共享首段为 **1.52 倍墙钟、1.05 倍单次代价**。LOAD `n=2` 为 **1.21 倍墙钟、0.91 倍单次代价**，第二段实际读出 **4 字节**。SD 的 `n=4` 四段都完成写入。两条指令到限时各自仍缺整组出口。全矩阵与 `f8838649` 的 1,284 格逐格一致。

「其它」的大头是 PMP 匹配条件和区间比较。第二段物理地址的定义会读首段写入的 TLB 条目和中断状态，Z3 在后续比较时反复遍历其原生子图。候选 `734a5699` 在回边缩写历史读条件和已写寄存器值，保留等式供投影和认证。按补充要求，正式 SD、LOAD 和全矩阵都在 `f8838649` 上重放两项修复后执行。分账仍使用 `4fc6865b`。

实验基点为 Isla `4fc6865b`，候选工作树为 `.worktree/isla-seg-defs5-20261129`，分支为 `perf/seg-defs5-20261129`。定义分账由 `9e17bc02` 移植到该基点，在独立探针工作树 `08a8bf2d` 加记 `DefineConst` 的源位置、执行帧 IR 指令、定义式与读出的原生 AST 节点。原生化简输入在每次调用内去重，按节点首次出现的定义来源分账。 [简报](brief-seg-defs5.md)

## 实验安排

冻结 SD `0x0020b023`，`-T 32`，程序限时 1200 秒、调度外限 1260 秒。以 `n=2` 第二段写侧 PMP 返回为提前终止点。共享调度器的 4090 有在途任务并预约 48 核。首次条目误用了只允许本机的 `t1` 会话，调度器以配置错误拒绝。改投 `t2` 后等满 30 分钟仍无资源，已取消该条目。本机按相同输入和限时完成定义站点补采，目标窗口返回后发 TERM。程序退出 124，包装器退出 0，调度器确认退出。墙钟使用实际节点。 [冻结任务](../../.worktree/isla-seg-defs5-20261129/artifacts/input-seg-defs5-account/task.json)

## Z3 化简调用的缓存范围

冻结实验链接的 Z3 `d6c9b4fbb` 在 `src/api/api_ast.cpp:827` 的 `simplify` 中每次创建局部 `th_rewriter m_rw(m, p)`。同一次调用内可以复用共享子图的改写结果。跨调用复用 AST 的节点身份，仍会进入新一轮子图化简。Isla 的 `ConstBinding::ast` 已缓存首次读取的化简结果，后续把该结果作为更大表达式的子树时，Z3 会重新访问。基点的小表达式缓存仅覆盖满足结构条件的完整输入。 [基点结果](result-history-cost4.md) · [Z3 调用入口](https://github.com/Z3Prover/z3/blob/d6c9b4fbb/src/api/api_ast.cpp#L827)

对 `9e17bc02` 的既有 4090 采样按整个原生输入去重，`n=2` 第二段写侧 PMP 的 5,791 次调用来自 4,422 个输入根。重复根的首次与后续调用合计 7.85 秒，占该窗 27.26 秒的 28.8%，其中两个最常重复的根共 320 次、2.43 秒。这个比例是缓存整个输入的收益上界。其余调用可共享历史子图，完整输入仍各不相同。 [按原生输入根统计](../../.worktree/isla-seg-defs5-20261129/artifacts/history-cost4-root-revisits.json)

## 实现前的修复方案

本机在冻结 SD `n=2` 第二段取得完整化简窗口。前两段写侧 PMP 为 8.78／27.10 秒，单次原生化简为 0.515／3.109 毫秒，段间为 3.09／6.04 倍。历史定义以 PMP 范围比较、匹配状态和寄存器读取条件为主。读迹确认一条原始符号引用链。首段 `pmpCheck@128` 的 `s107901` 记录寄存器读取条件并集，第二段 `pmpCheck@80` 的 `s109741` 在合并读取记录时继续引用它。两者都记录在 `pmp_control.sail:123` 的合并站点。 [定义分账](../../.worktree/isla-seg-defs5-20261129/artifacts/top20.tsv) · [原始定义引用](../../.worktree/isla-seg-defs5-20261129/artifacts/definition-paths.txt)

在原有段间守卫缩写处，把继续帧携带的历史寄存器读取条件也缩写成布尔声明与无条件等式。它表示进入后续段之前已经发生的读，后续段扩充读取范围时直接引用缩写。相同历史条件共用一个缩写，字面量和已有独立布尔常量直接保留。继续使用 `PathConditions::guard_abbreviation` 保存等式右侧，让活动前提和读宽投影能沿原关系推理。旧的读取事件和已发布的合并记录继续引用原条件。读前态范围可以是符号值，不能把所有历史读取条件一律代成真。先用 Rust 测试固定回边继续帧的引用形状，再验证等式在出口、事务提交和回滚中的语义。对义务前缀的跨段引用追加归因，分别检查它是否仍进入目标 PMP 化简。

## 定义站点前 20 名

分账窗口包含 5,791 次原生化简、约 17.99 秒。符合「其它」并且可追到一次普通绑定读取的历史节点，前片 1,598 万次、估计 5.337 秒，本片前段 2,746 万次、估计 9.155 秒。表内份额以这 14.492 秒为分母。每次调用对自身输入 DAG 去重，按节点数量均分实测时间，再归到节点首次记录的定义站点。共享节点可能在本段重新构造后复用原生身份。份额是估计，既有绑定标签也会影响归属。 [窗口与定义明细](../../.worktree/isla-seg-defs5-20261129/artifacts/live-definitions.tsv) · [冻结 SD 计时](../../.worktree/isla-seg-defs5-20261129/artifacts/account-timings.json)

| 排名 | IR 指令 | Sail 源位置 | 定义的值 | 前片／前段估计秒 | 历史份额 |
| ---: | --- | --- | --- | ---: | ---: |
| 1 | `pmpCheck@80` | `pmp/pmp_control.sail:123` | PMP 匹配标签汇合值、未命中比较、读取条件并集 | 0.217／3.065 | 22.65% |
| 2 | `pmpCheck@83` | `pmp/pmp_control.sail:124` | PMP 部分命中标签比较 | 0.292／1.185 | 10.19% |
| 3 | `pmpRangeMatch@21` | `pmp/pmp_control.sail:52` | PMP 区间内判定的访问末端比较 | 0.146／0.596 | 5.12% |
| 4 | `pmpRangeMatch@7` | `pmp/pmp_control.sail:50` | PMP 区间外判定的访问末端比较 | 0.146／0.592 | 5.10% |
| 5 | `pmpRangeMatch@18` | `pmp/pmp_control.sail:52` | PMP 区间内判定的合取 ITE | 0.145／0.588 | 5.06% |
| 6 | `range_subset@11` | `core/range_util.sail:22` | PMA 区间包含判定的无符号比较 | 0.311／0.262 | 3.95% |
| 7 | `vmem_write_addr@79` | `sys/vmem_utils.sail:236` | 分段虚址加法的操作数符号扩展 | 0.459／0.000 | 3.16% |
| 8 | `pmpCheck@89` | `pmp/pmp_control.sail:124` | PMP 部分命中臂的返回标签 ITE | 0.145／0.292 | 3.01% |
| 9 | `pmpRangeMatch@14` | `pmp/pmp_control.sail:52` | PMP 区间内判定的访问起点比较 | 0.074／0.301 | 2.59% |
| 10 | `pmpRangeMatch@4` | `pmp/pmp_control.sail:50` | PMP 区间外判定的区间末端比较 | 0.073／0.300 | 2.57% |
| 11 | `pmpRangeMatch@8` | `pmp/pmp_control.sail:50` | PMP 区间外判定的析取 ITE | 0.073／0.300 | 2.57% |
| 12 | `pmpMatchAddr@43` | `pmp/pmp_control.sail:71` | TOR 地址反序时选择未命中的 ITE | 0.073／0.300 | 2.57% |
| 13 | `pmpMatchAddr@102` | `pmp/pmp_control.sail:89` | NAPOT 掩码转无符号整数 | 0.294／0.000 | 2.03% |
| 14 | `range_subset@17` | `core/range_util.sail:22` | PMA 区间包含判定的另一无符号比较 | 0.051／0.162 | 1.47% |
| 15 | `pt_walk@73` | `sys/vmem.sail:88` | 当前页表层的 VPN 切片及其边界定义 | 0.184／0.000 | 1.27% |
| 16 | `pt_walk@294` | `sys/vmem.sail:140` | 超级页对齐检查用的 PPN 低位 | 0.145／0.030 | 1.20% |
| 17 | `pmpReadAddrReg@130` | `pmp/pmp_regs.sail:85` | PMP 地址寄存器读值与清位掩码 | 0.153／0.000 | 1.05% |
| 18 | `pmpReadAddrReg@76` | `pmp/pmp_regs.sail:79` | PMP 地址寄存器读值与置位掩码 | 0.152／0.000 | 1.05% |
| 19 | `pmpMatchAddr@120` | `pmp/pmp_control.sail:92` | NAPOT 范围起点的字地址转字节地址 | 0.146／0.000 | 1.01% |
| 20 | `pt_walk@502` | `sys/vmem.sail:157` | 超级页物理页号拼接用的 VPN 低位 | 0.092／0.022 | 0.79% |

代码与原始符号引用区分了两种来源。首段的读条件 `s107901` 引用首段译址成功标签 `s101486` 和多轮 PMP 命中条件。第二段 `s109741` 继续拿它做寄存器读条件并集。当前段前置 PMA 义务也通过 `s115841` 引用首段页表条件 `s61911`，发生在目标 PMP 窗口前。目标窗 17.99 秒中，约 8.69 秒来自分支结构判定、6.98 秒来自定义翻译，义务前缀扫描在此窗的原生化简累计为 0。 [读条件并集](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_engine.rs#L1212) · [义务前缀](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/smt/deferred_assertions.rs#L400) · [原始符号边](../../.worktree/isla-seg-defs5-20261129/artifacts/definition-paths.txt)

前片归因也包含共享的原生子图。例子是前片 `pt_walk@73` 的 `s942` 和第二段同站点重新计算的 `s109398`。第二段定义中操作数为本段的 `s109388`、`s109088`、`s109387`，而图里仍有首次由 `s942` 登记的节点。PMP 寄存器掩码也会从共用的初始寄存器符号重建。该结果支持沿真实读取条件引用切断历史，不能把全部「前片」权重都解释成上一片结果透传。Sail 当前循环每段从虚址基值加上 `offset * bytes` 后重新译址；本样本未发现第二段 PMP 以首段物理地址直接作为比较实参。 [符号依赖脚本](../../.worktree/isla-seg-defs5-20261129/artifacts/definition-paths.py) · [分段源代码](../../sail-riscv/model/sys/vmem_utils.sail#L233)

## 实现与单测

候选 `7e169b46` 在进入下段的继续帧上缩写历史寄存器读条件。相同表达式只产生一份声明和等式，布尔字面量和原生简单原子保留。回边现有挂起点增加一次调用，原因是该点已能区分同片下一段和其他回跳，也能让缩写声明与继续帧一起受当前事务管理。并行任务涉及的 `ir/regions/loop_control.rs` 未改动。 [继续帧接入](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L404) · [读条件缩写](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge.rs#L172) · [原子判定](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/smt.rs#L3719)

`cargo test --locked -p isla-lib --lib loop_back_edge_abbreviates_historical_register_read_guards` 在基点以“继续帧仍直接展开上一段的读取条件”失败。在候选通过，验证了读取序列、原条件、后续读取并集、认证、提交重放和外层回滚。Python 22 项通过，`cargo fmt --all` 和格式检查通过。 [Rust 单测](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge/loop_control_tests.rs#L146) · [红测](../../.worktree/isla-seg-defs5-20261129/artifacts/red-read-guard.log) · [绿测](../../.worktree/isla-seg-defs5-20261129/artifacts/green-read-guard.log) · [Python](../../.worktree/isla-seg-defs5-20261129/artifacts/python-candidate.log)

## Rebase 前第一项候选的回归

- 从候选上层运行 `make -C isla test-path-merge`，输出在数据盘。通用缺省、长跑、B64 与 B129 的 1,260 格与 `4fc6865b` 逐格一致。两版均为 1,240 PASS、8 XFAIL、12 TODO。 [逐格比较](../../.worktree/isla-seg-defs5-20261129/artifacts/matrix-comparison.json) · [矩阵日志](../../.worktree/isla-seg-defs5-20261129/artifacts/matrix.log)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 退出 0。1,555 项库单测通过，27 项忽略，3 项过滤。54 项集成测试和 3 项文档测试通过。Python 22 项通过，格式检查通过。Rust 1.93.1，Sail 0.20.1，Z3 `d6c9b4fbb`。 [库测试日志](../../.worktree/isla-seg-defs5-20261129/artifacts/lib.log) · [Python 日志](../../.worktree/isla-seg-defs5-20261129/artifacts/python.log) · [格式检查](../../.worktree/isla-seg-defs5-20261129/artifacts/fmt.log)

## 物理地址链的复查与第二项实现方案

第一项候选的 SD `n=2` 两段写侧 PMP 为 7.67／21.70 秒，单次化简约 0.425／2.453 毫秒。两项都超过 1.5 倍。回边实录共有 17 项读条件，其中 13 项是符号引用。用这 13 个符号的原生根剪去基点 DAG 下方子图，只能直接去掉估计 0.009 秒。Z3 可能已把较早的析取展开，因此这是按原生节点身份可直接截断的部分。真实复验同样表明这处缩写只覆盖部分增加量。 [回边读条件](../../.worktree/isla-seg-defs5-20261129/artifacts/read-guards-at-sd-first-boundary.jsonl) · [剪图估计](../../.worktree/isla-seg-defs5-20261129/artifacts/read-guard-cut-estimate.txt)

最重的原生输入包括向上扩展和反复比较的第二段物理地址 `s150022`。原始定义依赖锥包含 27,550 个本片前段定义。到首段的直接入口是 TLB 填充时保存的 `s93898`（条目匹配键）、`s93843`（VPN）、`s93842`（页掩码）、`s94014`（有效条件），以及首段 `checked_mem_write@25` 合并的中断状态 `s108841`、`s108842`。第二段 `lookup_TLB@17` 和 `match_TLB_Entry` 读取前一轮的 TLB 状态，页表读取的 CLINT 路径消耗中断状态。最终 PMP 用本段译址结果做地址比较，因而间接从这些已写回的值读入旧定义。 [最重的化简输入](../../.worktree/isla-seg-defs5-20261129/artifacts/root-definitions.tsv) · [符号依赖锥](../../.worktree/isla-seg-defs5-20261129/artifacts/definition-cones.txt)

第二项处理继续帧中已经写入的寄存器值。用带相同类型的声明及等式缩写其非原子的符号分量，保留原符号和旧事件。按寄存器写足迹选择输入，不点名 Sail 寄存器。有限域定义查询沿缩写读取右侧，保留汇合选择关系。重点测试跨段寄存器复用、范围推导、认证和回滚。活动臂可由现有汇合选边特化已证分量，其余分量保留原等式语义。

第二项候选 `bed50d0e` 对继续帧写足迹中的寄存器分量建立类型相同的声明和等式，新符号保留 Sail 位向量标记与原汇合选择信息。有限域定义查询从等式右侧追踪原符号。活动臂内只有对应寄存器表示换成缩写，原始写入事件和既有寄存器值仍可重放。 [回边接入](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L406) · [写入值缩写](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge.rs#L1862) · [类型与等式](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/smt.rs#L3739) · [投影索引](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/smt/finite_domain/prefix_index.rs#L676)

`loop_back_edge_abbreviates_written_register_values` 在 `7e169b46` 以继续帧仍读取原值失败。新候选通过，覆盖向量内构造子的字段、未写入寄存器、唯一有限域候选、类型标记、出口认证、提交重放和回滚。首次绿测把单候选上界误要求为已认证集合，调整后以唯一候选检查投影，并由出口义务单独认证原值等式。第一项读条件单测同时通过。 [Rust 单测](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge/loop_control_tests.rs#L252) · [红测](../../.worktree/isla-seg-defs5-20261129/artifacts/red-written-values.log) · [绿测](../../.worktree/isla-seg-defs5-20261129/artifacts/green-written-values-r2.log)

第一项候选的 SD 到限进入 `n=4` 第三段并完成 4 笔 PTE。至限时已有 `n=1`、`n=2` 单片 `@298`，整组缺测。`n=4` 第一、二段译址为 92.13／175.86 秒，写侧 PMP 为 12.55／34.29 秒。第一项 LOAD 排队项在新候选构建时取消，冻结 LOAD 复验使用最终候选。 [第一项 SD 计时](../../.worktree/isla-seg-defs5-20261129/artifacts/sd-read-guards-timings.json)


## Rebase 与正式复验的口径

`f8838649` 已包含配置修正 `edc514af`、常量原语 `cbceeaab` 和首段公共译址。生产提交 rebase 无文本冲突，`git range-diff` 逐项确认两份补丁内容一致。候选当前为 `d3207f79`（读条件）和 `734a5699`（写入值）。`resume` 的 `retry.shared` 分支继续负责恢复首段拆片槽，回边负责历史值缩写。旧候选 `bed50d0e` 的 SD 先行数据只用于定位，旧 LOAD 在开始后取消，旧矩阵等待项取消。正式矩阵同确切基点 `f8838649` 对照。 [Rebase 后恢复分支](../../.worktree/isla-seg-defs5-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L333)

首段写侧／读侧 PMP 在共享调用里实际只执行一次。在 `vmem_write_addr@95` 或 `vmem_read_addr@138` 恢复出的各片都引用这一次首段测量，后续段统计各自的重新译址和 PMP。按冻结 SD 1200／1260 秒、LOAD 600／630 秒，程序保持 `-T 32`。 [首段共享](result-shared-prefix5.md)

## Rebase 后冻结 SD

本机 `public-Super-Server`，`-T 32`，程序／调度限时 1200／1260 秒。共享前缀含 5 笔 PTE，译址 34.72 秒，首段写侧 PMP 只执行一次。表中的比值均以该次写侧 PMP 为分母。原生化简是窗口内的累计原生时间除以实际调用数。 [冻结参数](../../.worktree/isla-seg-defs5-20261129/artifacts/input-seg-defs5-rebased-sd/task.json) · [SD 计时](../../.worktree/isla-seg-defs5-20261129/artifacts/sd-rebased-timings.json)

| 片与段 | 译址秒 | 写侧 PMP 秒 | 墙钟比值 | 原生化简次数 | 毫秒／次 | 单次比值 | RAM 写入时刻 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `n=2` 第 2 段 | 97.80 | 10.26 | 1.52 | 5,771 | 0.431 | 1.05 | 217.69 秒 |
| 共享首段 | 34.72 | 6.76 | 1.00 | 6,089 | 0.410 | 1.00 | 见下文 |
| `n=4` 第 2 段 | 153.12 | 15.26 | 2.26 | 5,811 | 0.446 | 1.09 | 466.97 秒 |
| `n=4` 第 3 段 | 187.40 | 8.29 | 1.23 | 5,641 | 0.490 | 1.20 | 743.14 秒 |
| `n=4` 第 4 段 | 276.64 | 8.80 | 1.30 | 5,771 | 0.503 | 1.23 | 1147.05 秒 |

各片 `n=1/2/4` 从 `@95` 恢复并分别在 63.02／74.36／241.39 秒完成首写，单片 `@298` 在 63.51／219.10／1149.69 秒。程序到限前进入 `n=8`，该片未写入，整组 `@298` 缺测。程序退出 124，包装器退出 0。所有已测后续段的单次代价都低于 1.5 倍。墙钟在 `n=2` 第二段和 `n=4` 第二段超过门槛。共享节点负载影响墙钟。 [SD 站点](../../.worktree/isla-seg-defs5-20261129/artifacts/sd-rebased/sites.jsonl)


## Rebase 后冻结 LOAD

`public-4090server`，`-T 32`，程序／调度限时 600／630 秒。在 `vmem_read_addr@138` 拆片，公共译址 48.56 秒。下表以共享首段为分母。 [冻结参数](../../.worktree/isla-seg-defs5-20261129/artifacts/input-seg-defs5-rebased-load/task.json) · [LOAD 计时](../../.worktree/isla-seg-defs5-20261129/artifacts/load-rebased-timings.json)

| 片与段 | 译址秒 | 读侧 PMP 秒 | 墙钟比值 | 原生化简次数 | 毫秒／次 | 单次比值 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 共享首段 | 48.56 | 8.91 | 1.00 | 5,961 | 0.608 | 1.00 |
| `n=2` 第 2 段 | 134.32 | 10.76 | 1.21 | 5,771 | 0.555 | 0.91 |
| `n=4` 第 2 段 | 209.70 | 17.46 | 1.96 | 5,799 | 0.632 | 1.04 |

`n=2` 两段分别在 107.25／305.29 秒各读出唯一 **4 字节**，该片无读宽拆分。单片 `@277` 在 `n=1/2` 分别为 92.07／306.67 秒。`n=4` 首段在 335.31 秒读出 2 字节，第二段到限前完成读侧 PMP。整组 `@277` 缺测。程序退出 124，包装器退出 0。 [LOAD 站点](../../.worktree/isla-seg-defs5-20261129/artifacts/load-rebased/sites.jsonl)

## Rebase 后回归与提交

- 从上层运行 `make -C isla test-path-merge`，分别验证精确基点 `f8838649` 和候选 `734a5699`。通用缺省、长跑、B64 和 B129 共 1,284 格逐格一致。两版均为 1,264 PASS、8 XFAIL、12 TODO。 [逐格比较](../../.worktree/isla-seg-defs5-20261129/artifacts/matrix-rebased-comparison.json) · [基点矩阵](../../.worktree/isla-seg-defs5-20261129/artifacts/matrix-f8838649/results.json) · [候选矩阵](../../.worktree/isla-seg-defs5-20261129/artifacts/matrix-rebased/results.json)
- 候选运行 `cargo test --locked -p isla-lib -- --skip i128_to_i64`，1,557 项库单测、54 项集成测试、3 项文档测试通过。库单测忽略 27 项、过滤 3 项。`python3 -m unittest discover -s test/path-merge` 的 22 项通过。`cargo fmt --all`、格式检查和 `git diff --check` 通过。两个回边单测也包含在候选库测试中。 [库测试](../../.worktree/isla-seg-defs5-20261129/artifacts/lib-rebased.log) · [Python](../../.worktree/isla-seg-defs5-20261129/artifacts/python-rebased.log) · [格式检查](../../.worktree/isla-seg-defs5-20261129/artifacts/fmt-rebased.log)
- Rust 1.93.1，Sail 0.20.1 `446fb477`，Z3 5.4.0 `d6c9b4fbb`。正式候选测量源码为候选加站点探针 `aeaaa9c5`。SD 本机和 LOAD 4090 均跑到各自程序限时，窗口证据覆盖请求的段内指标。所有本任务调度项都有已确认的终态。 [队列终态](../../.worktree/isla-seg-defs5-20261129/artifacts/scheduler-final.json) · [提交对应](../../.worktree/isla-seg-defs5-20261129/artifacts/rebase-range-diff.txt)
- 私有分支 `perf/seg-defs5-20261129` 基于 `f8838649`。读条件缩写 `d3207f79`，已写寄存器值缩写 `734a5699`。归因探针 `08a8bf2d` 独立于候选。
