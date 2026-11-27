# 首次读绑定与 LOAD 化简

**首次读绑定降到 72,842 次，达到 10 万次目标。T32 同窗总化简为 739,003 次，仍比 203,938 次门槛多 535,065 次。** 在同一源码基点重新测量的参照为 955,733／241,928 次，总数变化 -22.7%，首次读变化 -69.9%。历史 2,039,386 次用于计算验收线，历史 1,064,969 次首次读来自另一场长根推进。三组运行的工作量与到窗时所在的根有差别。 [历史计数](result-incremental-rewrite.md) · [本次参照](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/base-window/sites.json) · [最终逐站点](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/checked-window/sites.json)

**本机 T64／600 秒两边都开始 54 个根、成功 47 个、部分提交 2 个。** 整场化简减少 8.3%，代入减少 5.3%，CPU 时间增加 3.9%。两个配置下都没有发布完整 LOAD DAG。功能回归通过。候选保留于 `.worktree/isla-first-read-simp-20261125`，基点 `4a98d3ce`，最终提交 `79ff2411`。[简报](brief-first-read-simplify.md)

## Carbon 原始数据复核

Carbon 的 60 秒 LOAD 基线有 128,554 次原生首次读，其中内部拼树触发 96,549 次（75.1%）。41,737 次输入输出指针相等（32.5%），另有 10,394 次发生扩展、比较或减法等语法改写（8.1%）。两类共约 40.6%，只有前一类保持同一 AST。小式筛选收到 160,889 次首次读，其中 117,724 次因含 ITE 被拒（73.2%）。Sv39 `ld` 两场各完成相同的五根，首次读 52,677→0，全进程化简 69,071→14,791，`translateAddrWithPBMT@13` 耗时 51.18→39.27 秒。固定 60 秒 LOAD 的 88.8% 增幅指 `DefineConst` 数量 162,497→306,805。[原型快照](../../../../../.worktree/isla-carbon-simp-20261125/artifacts/probe-source-backup) · [LOAD 基线](../../../../../.worktree/isla-carbon-simp-20261125/artifacts/baseline-load-60s-t64-v2/probe.json) · [Sv39 候选](../../../../../.worktree/isla-carbon-simp-20261125/artifacts/lazy-canon-v2-sv39-ld-45s-t64/probe.json)

按 540 次 LOAD 与两组各 192 次 Sv39 的原始记录汇总，924 次影子查询中 457 次证明不等式 UNSAT、467 次返回 UNKNOWN、0 次发现反例。两份启用 v2 的记录本身都没有执行影子查询。原型的抽检支持已证明的等价实例，结构消费者的行为还需独立回归。[LOAD 影子查询](../../../../../.worktree/isla-carbon-simp-20261125/artifacts/baseline-load-60s-t64-v2/probe.json) · [Sv39 第一组](../../../../../.worktree/isla-carbon-simp-20261125/artifacts/baseline-sv39-ld-45s-t64/probe.json) · [Sv39 第二组](../../../../../.worktree/isla-carbon-simp-20261125/artifacts/baseline-v3-sv39-ld-45s-t64/probe.json)

## 可合入的提交

私有分支 `perf/first-read-simp-20261125` 有四个提交，按顺序应用。提交结果已逐文件与冻结验收源码核对，实验二进制、日志和计数探针均在提交之外。

| 提交 | 可独立审查的改动 |
| --- | --- |
| `af55ec7f` | 叶子条件选择式复用守卫化简，保留对引用数敏感的行为 |
| `4f2c2709` | 构造零扩展高位切片、识别开放谓词、写回精确布尔字面量及原生断言按需读取 |
| `6aaa1d8f` | 已赋值位向量直接求值 |
| `79ff2411` | 有限域已赋值布尔根批量化简 |

没有新增 CLI 或 TOML 开关。`obsolete_incremental_rewrite_fields_are_rejected` 在最终 release 套件中通过，六个已移除的增量重写字段分别设为 `true` 和 `false`，12 种配置均报告带字段名的 `unknown field`。Sail 的 18 份路径导出也与参照逐项对照；I2 有两处守卫写法差异，独立求解确认其异或均为 UNSAT。 [Rust 日志](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/rust-with-ir.log) · [守卫对照](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/sail-guard-proof.json)

## 为什么不能合并所有中间读

例如令 `a,b` 为 8 位，`p = (a-b == a+3)`，`q = (b == 253)`。先化简绑定 `p` 再化简 `p == q`，Z3 返回字面量 `true`。直接对整棵树化简只能得到复合等式，读取字面量得到未知。独立 Context 证明两式不等为 UNSAT。在 Carbon 原型上通过真实的 `define_const` 和 `branch_structural_bool` 重现了 `Some(true)` 与 `None` 的差别。缓存两个内层 ITE 的强引用也会改变外围 `extract` 是否下推。因而保留逐步归约及其精确根绑定，只对能单独证明的消费路径短路。[Carbon 分析与原型数据](../agy/carbon-first-read-simplify-1.md) · [最小位向量反例](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/literal-min.log) · [原型分步读取](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/carbon-staged-original.log) · [原型合并读取](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/carbon-staged-lazy.log) · [外层引用数反例](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/ite-cache-pins.log)

## 落地的改动

- 构造定义时，从零扩展结果中只取新增的高位，直接生成相应位宽的零。无效切片仍经原翻译检查。两臂都是叶子的条件选择式可复用选择条件的精确化简。守卫限于叶子、自由位向量或其切片与字面量的相等比较及否定等已覆盖形状。相同位宽和一位选择涉及 Z3 的额外改写，保留原生入口。整棵 ITE 不放入保活缓存。
- 分支只需要常量真值。自由位向量的非空切片与字面量比较时，总能取到使比较成立和不成立的输入，可以跳过绑定的首次化简。显式吸收元可写回已确定的布尔字面量。调用者的取反与重放保存的原式分别处理。无界模式下直接提交给原生求解器的断言可接受等价的绑定表达式。需要结构的缓冲断言及有界模式继续经过原入口。
- 有限域定义投影和标量求值在操作数已经赋值时，直接求出布尔值或位向量。算术图枚举中已赋值的一组布尔根用临时未解释函数 `f_batch` 包装，一次化简后按原位置拆开，最多每 32 根一组。涉及未赋值的共同守卫仍走原有结构判定。生产路径无新设置项。[冻结源码差异](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/source.patch) · [批量实现与独立证明](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/batch.rs)

## 同窗的首次读消费者

统计的是越过小式缓存、实际到达原生 API 的调用。420–1420 秒的本次参照中，构造下一条定义触发 207,216 次，占首次读 85.7%。构造操作数将绑定冻结，随后数据等号会查看操作数是否为 ITE，位宽与范围识别也会查看 AST。直接去掉这些读会改变后续判断。模型求值、原生断言只消费值；分支只消费真值；有限域与重放还会消费残余 AST 或节点身份。候选按实际消费入口的计数如下。

| 首次读消费者 | 本次最终窗口 |
| --- | ---: |
| `add_internal` | 56,498 |
| `structural_bool` | 14,377 |
| `start_transaction_with_guard` | 844 |
| `with_transaction_condition` | 844 |
| `structural_fits_i64` | 147 |
| `structural_i128` | 73 |
| `translate_projection_assertion` | 35 |
| `structural_int_bounds` | 18 |
| `project_finite_values` | 6 |
| **合计** | **72,842** |

首次读中，各项互斥归因如下。非 ITE 或有限预算 41,003 次、臂含复合式或 sort 28,544 次、复合守卫非等式 2,661 次、一位或同宽位向量 590 次、超出切片与常量比较 44 次。复杂臂及守卫可能出现分步识别出的新字面量。有限预算须保留原生的超时和失败行为。

## 最终窗口每个剩余站点

行号与列号取自临时插桩分支。表中说明当前仍需要的判定或尚未实现的安全短路；这些次数并非理论下界。

| 原生入口 | 次数 | 当前剩余原因 |
| --- | ---: | --- |
| 首次读绑定（含内部选择条件） | 72,842 | 见上表及分步、引用数反例。 |
| `smt/finite_domain/rewrites.rs:193:33` · `narrow` | 262,324 | 联合替换的两代缓存及已赋值求值未命中。重建后的残余还要用于后续候选比较，需保留其真值与结构。 |
| `smt/finite_domain.rs:675:33` · `project_finite_definition` | 209,693 | 已有部分输入被替换，直接求值未给出结果。这里依次识别位向量字面量和布尔值。布尔输入也可能在第一遍才暴露常量，不能笼统删掉第一遍。对位向量的第二次布尔探测仍有按 sort 消除的空间。 |
| `smt/finite_domain/projection.rs:91:48` · `project_assertion` | 97,275 | 候选已代入，局部折叠未证明真值；同一残余还会进入后续投影。 |
| `smt/finite_domain/rewrites.rs:234:20` · `simplified` | 28,675 | 两代缓存和 ground 求值均未提供结果，需要为复杂残余同时保存真值和 AST。再次化简改变字面量已有反例。 |
| `smt/finite_domain.rs:828:70` · `project_finite_values` | 18,513 | 目标锚点被候选替换后，需验证目标是否为具体位值，或检查候选相等守卫。未知结果会影响有限域是否成立。 |
| `smt/finite_domain.rs:675:62` · `project_finite_definition` | 13,902 | 已有部分输入被替换，直接求值未给出结果。这里依次识别位向量字面量和布尔值。布尔输入也可能在第一遍才暴露常量，不能笼统删掉第一遍。对位向量的第二次布尔探测仍有按 sort 消除的空间。 |
| `smt/no_smt.rs:70:14` · `structural_bool` | 9,646 | 直接字面量、显式吸收项、开放原子与已有缓存不足以确定本次分支，需保留原分支判定。 |
| `smt/dedup.rs:49:31` · `check_sat_with_for_branch` | 9,639 | 延后或跳过求解时仍须辨别必死分支。开放原子以外的条件不能一律返回未知。 |
| `smt/finite_domain.rs:812:27` · `project_finite_values` | 6,144 | 目标锚点被候选替换后，需验证目标是否为具体位值，或检查候选相等守卫。未知结果会影响有限域是否成立。 |
| `smt/arithmetic.rs:99:21` · `extended_source_width` | 5,216 | 需证明拼接确实是相同输入的扩展，才能缩窄乘法；直接结构比较未命中。 |
| `smt/rewrite.rs:135:14` · `sign_extension_parts` | 1,754 | 需核对拼接高位是否确实重复源符号位，再改写有符号边界。 |
| `smt/finite_domain/arithmetic.rs:250:49` · `build_definition` | 1,184 | 有限域算术图中的守卫决定选取哪条定义。 |
| `smt/finite_domain.rs:589:38` · `compute_finite_domain` | 857 | 已列候选须读成具体位向量，符号残余不能当数字。 |
| `smt/finite_domain/arithmetic.rs:884:41` · `combined_values` | 622 | 组合候选的部分赋值需要排除矛盾；未完全赋值的残余不属于已赋值布尔根的批处理范围。 |
| `smt/arithmetic.rs:23:28` · `is_power_of_two_or_zero` | 327 | 掩码结果决定能否安全使用余数改写；宽常量可进一步用整数位运算处理。 |
| `smt/no_smt.rs:117:15` · `structural_int_bounds` | 116 | 有符号区间依赖化简后的扩展、拼接或常量形状。 |
| `smt/finite_domain/arithmetic.rs:611:34` · `scalar_definition_upper` | 99 | 标量上界枚举逐个提取位向量常量并去重；仍为表达式的候选需要先确定具体值。 |
| `smt/no_smt.rs:164:13` · `structural_i128` | 93 | 读取具体整数前须确定数字及位宽，可另行为已经是字面量的输入短路。 |
| `smt/finite_domain.rs:455:59` · `finite_domain_bool` | 67 | 候选代入后判定守卫，未证明时有限域仍需区分真、假、未知。 |
| `smt/finite_domain/arithmetic.rs:856:62` · `combined_values` | 14 | 组合候选的部分赋值需要排除矛盾；未完全赋值的残余不属于已赋值布尔根的批处理范围。 |
| `smt.rs:3911:13` · `check_sat_with_strategy` | 1 | 检查前的断言预处理，当前路径保留原生处理和失败语义。 |
| **总计** | **739,003** | |

## 计数边界与 T64 验收

两场 T32 对照固定 CPU 0–31、程序／外限 1500／1560 秒、计数区间 420–1420 秒。最终在 Rust 调用原生 API 前通过 `#[track_caller]` 计数，不保活被观测的 AST。窗口关闭后取快照。独立 LD_PRELOAD 累计数按窗口两端相邻监控点给出区间 **737,608–741,343**。较早一场候选的周期快照只记到 761,549 次，低于 C API 监控允许的下界，因此另存该场诊断，采用窗口关闭后的最终计数。参照探针在原生返回后归因，所报 955,733 次位于 C 计数相邻采样允许的区间内。启动和信号收尾的调用只计入整场。T32 最终场限时前开始 54 个根、成功 47 个、部分提交 2 个。[最终窗口命令](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/checked-window/argv.json) · [C 计数监控](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/checked-window/monitor.jsonl) · [初次候选快照](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final-window/sites.json)

T64 不限核，冻结 RV64D IR、B-retry 配置、Z3 5.4.0 `d6c9b4fbb`、默认 tactic、逐路径 3600 秒、程序／外限 600／635 秒。参照用已验证的等源码合并构建，候选用三层改动的无站点插桩 release 构建，两边均用 C API 计数器。CPU 为进程 CPU 秒，共享机负载可使差异波动。根数来自发停止信号前的最后一次监控；两场的七个 `vmem_read_addr@149` 中均有两个在限时内成功。停止后出现的拒绝记录不计入成功。[参照计数](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/t64-base/exit.json) · [候选计数](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final-600/exit.json) · [候选根事件](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final-600/roots.jsonl) · [冻结 IR 来源](result-load-2h-bincode.md)

| T64／600 秒 | 基点 | 候选 |
| --- | ---: | ---: |
| 根开始／成功／部分提交 | 54／47／2 | 54／47／2 |
| `Z3_simplify` | 1,514,746 | 1,389,035 |
| `Z3_simplify_ex` | 0 | 0 |
| `Z3_substitute` | 6,582 | 6,235 |
| CPU 秒 | 3,945.91 | 4,099.37 |
| 峰值 RSS（GiB） | 8.73 | 8.16 |

## 验证与复现

| 检查 | 结果 |
| --- | --- |
| 随机选择式 | 同一固定随机流 768 组逐项核对原生 AST，并用独立求解器证明不等为 UNSAT。首次读原生调用 768→8。保留旧的 768 组联合改写对照。[红测](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/red.log) · [绿测](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/green2.log) |
| 构造、消费与批量 | 高位零切片、开放切片、根字面量写回、原生断言矛盾、分步布尔识别及引用数反例均通过。批量 24×32 个位置逐项核对，每组原生调用 32→1，在独立 Context 中逐组证明。已赋值位向量投影夹具为 125→0。[消费回归](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/consumer-green2.log) · [断言回归](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/assert-green.log) · [批量回归](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/batch-green.log) · [投影回归](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/project-green.log) · [写回回归](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/writeback-green.log) |
| release Rust 套件 | `cargo test --offline --locked --release -j12 -p isla-lib -p isla --lib --bin isarch --no-fail-fast -- --test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。isla-lib 1,448 通过、26 忽略、1 项已知失败按简报过滤；isla 库 303 通过，isarch 26 通过。最初 7 项编码测试缺 IR，按仓库约定临时链接同一冻结 IR 后全部通过。[全库日志](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/rust-with-ir.log) |
| 区域臂与格式 | `cargo test --release -p isla-lib --lib region_arm_runtime_tests -- --test-threads=1` 为 29 通过、1 忽略；`cargo fmt --all -- --check` 和 `git diff --check` 通过。[区域臂日志](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/arms.log) |
| Sail I1–I6 | Sail 0.20.1 `446fb477`、B64、`-T 2`，关闭、递归和平铺合并共 18 项通过。与合并基线逐项比较，16 份路径相同；I2 递归和平铺各有一份守卫文本变化，完整守卫的异或均为 UNSAT，其他可见字段相同。[两份守卫的独立复核](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/fr/sail-guard-proof.json) · [逐模式路径数](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/sail.log) |
| MRET | `make -o build-isarch solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s`，冻结 IR，退出 0、2 条用例、0 错误。[make 日志](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/mret.log) · [生成结果](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/final/mret/output/rv64_zMRET.json) |

首轮无站点 T64 在高 I/O 等待期间仅获得 7.19 CPU 秒、没有根入场；同段 Sail 编译与 MRET 在外限到达。上述功能验收和 T64 表均取后续成功启动的最终构建。LOAD 由受监控执行器到限收尾，最终 T64 硬停止后回收进程。T32 热点定位和 T64 整场计数分开解读。[早期启动异常记录](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/candidate-600/exit.json) · [运行器](../../../../../.worktree/isla-first-read-simp-20261125/artifacts/run-load.py)

## 后续项

1. 有限域联合候选 `narrow` 仍有 262,324 次，优先调查部分赋值后重建的复合残余。
2. 定义投影 `project_finite_definition` 仍有 223,595 次，其中取位向量 209,693 次、随后的布尔探测 13,902 次。需要区分还可能化为字面量的输入与可按 sort 排除的调用。

两项合计 485,919 次，占最终窗口的 65.8%。本轮在此收口。
