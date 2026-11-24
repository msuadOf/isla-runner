# SymBits 原型与 LOAD 对照（2026-11-24）

**`levelMask` 夹具从 4 条完成路径减到 1 条。真实 LOAD 中，开启侧提前约 164 秒到达两个目标位置，600 秒内成功根数从 45 增到 46。两侧各完成两个 `vmem_read_addr@149` 根，完整 DAG 均未产出。** 开启侧 CPU 时间增加 3.6%，峰值 RSS 增加 7.8%。候选保留在 Isla `perf/symbits-20261124` 工作树，Git HEAD 为 `f3f3da2e`，开关缺省关闭。 [Sail 开关对照][sail-off] · [开启侧][sail-on] · [LOAD 关闭侧][off] · [开启侧][on]

## LOAD 探针

使用同一 release 二进制、同一冻结 RV64D IR 和 B-retry 配置，在 `public-Super-Server` 串行运行。`-T 64` 要求超出 4090 节点的 48 核配置，因此选本机。Sail-RISC-V 的冻结 IR 来源为 `2edce019`，VLEN128／ELEN64。配置沿用 P-G 对照的 B-retry 基线，两份运行配置只差 `sym_bits`。逐路径限时维持 3600 秒，两侧各用 600 秒程序窗口、620 秒 scheduler 外限。构建使用 Rust 1.93.1、Z3 5.4.0（`d6c9b4fbb`），Isla 基于 `f3f3da2e`。 [IR 来源](result-stage2-consumer-continuation.md) · [P-G 配置入口][pg] · [实际命令与配置][off-run] · [开启侧命令与配置][on-run]

| 指标 | 关闭 | 开启 |
| --- | ---: | ---: |
| 根开始／结束／成功 | 49／47／45 | 52／48／46 |
| 根结束为部分提交 | 2 | 2 |
| 首次到达 `translateDataAddr@6` | 358.17 秒 | 194.09 秒 |
| `translateDataAddr@6` 成功根 | 5 | 6 |
| 首次到达 `vmem_read_addr@149` | 372.17 秒 | 208.09 秒 |
| `vmem_read_addr@149` 成功根 | 2 | 2 |
| CPU 时间 | 4251.84 秒 | 4406.36 秒 |
| 峰值 RSS | 8.88 GiB | 9.57 GiB |
| 末次限时内快照的守卫具体值创建数 | 9,821 | 28 |
| 末次限时内快照的具体值消费者区域数 | 5,829 | 1,304 |
| scheduler 退出码／包装实际耗时 | 124／601.39 秒 | 124／601.41 秒 |

两个 `vmem_read_addr@149` 成功根均可按 task 276、279 配对。根内耗时分别为 116.25 → 97.33 秒、114.20 → 99.87 秒。表里的首次到达时间使用首次根事件及约 1 秒的采样上界。两项具体值计数覆盖整个执行过程的不同值类别，不能单独计作位宽分叉数。 [逐根结果][targets] · [统计脚本][summary-script]

| `uptime` | 关闭 | 开启 |
| --- | --- | --- |
| 开始 | 21:50:43，运行 20 天 2:25，负载 13.56／27.17／33.20 | 22:04:24，运行 20 天 2:39，负载 7.84／16.42／24.53 |
| 结束 | 22:00:44，运行 20 天 2:35，负载 24.92／25.16／28.75 | 22:14:26，运行 20 天 2:49，负载 42.66／34.80／29.36 |
| 运行中 1 分钟负载中位数 | 23.68 | 29.14 |

本次单对照同时观察到目标位置提前、具体值消费者区域减少，以及 CPU 和 RSS 增长。共享机负载有变化，首次到达时间只能描述这一对运行。两个长根已可同 task 比较，600 秒窗口已有差异，故按简报停在首档。内核拒绝了非特权 `perf` 事件访问，本轮缺少 `Z3_simplify` 占比。定长容器上的符号移位可能增加位爆破和内存成本，且当结构上界较松时会变宽。当前证据支持保留缺省关闭的独立候选。 [关闭侧原始日志][off-raw] · [开启侧原始日志][on-raw] · [采样权限记录][perf]

首批队列描述的任务标识含连字符，主控从它推导 clause 时拒绝了队列更新。补上显式 `clause = LOAD` 后两侧被同时派发，约 100 秒时取消。正式对照分两次单独提交。两项取消和两项正式限时退出均由 scheduler 确认，包装器与求解进程均已退出。 [首批取消][cancelled] · [最终调度记录][scheduler]

[pg]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/after-astra/run-load.py
[off]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-off-serial/summary.json
[on]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-on-serial/summary.json
[off-run]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-off-serial/
[on-run]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-on-serial/
[off-raw]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-off-serial/raw.log
[on-raw]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-on-serial/raw.log
[targets]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/target-roots.json
[summary-script]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/summarize-load.py
[perf]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/perf-permission.log
[cancelled]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/cancelled-overlap.json
[scheduler]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/sched-final.json

## 实现与源码核对

`[execution_limits.path_merge] sym_bits = true` 开启原型，缺省关闭。每个变长值保存 `cap` 位的 SMT 数据字和 128 位长度，只有低 `len` 位承载数据。容量来自源位宽或表达式结构上界，包含乘法和常量移位的区间推导。化简为常数的长度立即收束，零长度用原来的空位向量表示。区域内能合并的不同位宽用两条 ITE 选择数据和长度。已有严格合并仍决定不同定宽值能否在同一区域汇合。 [配置][config] · [表示][value] · [原语][word] · [合并][merge] · [区间推导][bounds]

| 路径 | 处理 |
| --- | --- |
| `zeros`、`ones`、`not_bits` | 用 SMT 位向量运算构造低位掩码。Sail 库中的 `sail_ones` 也能通过 `not_vec(sail_zeros(n))` 使用原型。 |
| `zero_extend`、`sign_extend`、`sail_truncate`、`sail_truncateLSB`、`subrange`、`slice` | 用数据字调整宽度、移位或提取，再按长度收束。符号扩展从实际最高位取符号。 |
| `append`、`and/or/xor_bits`、`add/sub_bits`、`add/sub_bits_int`、`eq/neq_bits` | 拼接按右侧实际长度移动左侧。加减后遮掉进位或借位。需要相同长度的原语保留范围检查。 |
| `shiftl`、`shiftr`、`arith_shiftr`、`shift_bits_left/right`、`length`、`sail_unsigned/sail_signed` | 保留整数负移位反向语义和转换溢出检查。长度原语直接读取长度符号。 |
| 具体化边界 | 读内存仍枚举具体字节数，写内存在发事件前收束数据位宽。寄存器写回、顶层返回、宿主向量分配、`Monomorphize` 和字符串转换沿用具体化。未接入的原语（如 `clz/ctz` 和机器整数转换 `@signed(64)`）也在执行前处理。无可表示的结构容量时，生成或扩展走现有长度枚举。 |

源码与设计表有两处需要区分。普通 `slice` 允许越界补零，因此结果容量可以大于源容量。具体零长位向量的符号扩展补零，因此动态符号位的取法也覆盖零长。局部 `Instr::Init` 和 `Copy` 仍可保存 `Ty::AnyBits` 值，写架构寄存器时才收束；嵌套纯包装的返回可以携带变长值。 [切片][slice] · [B64 符号扩展][sign] · [执行器][executor]

真实模型的 `add_to_TLB` 先计算 `level * (if 'v == 32 then 10 else 9)`，再构造 `levelMask`。夹具测试 RV64 的乘 9 分支，输入层级为 0、1、2、3，期望得到固定宽度的 VPN，分别清掉低 0、9、18、27 位。实际模型热点还包括 `pt_walk` 的页号拼接与 `access_within` 的掩码。 [模型 TLB 源码][tlb] · [夹具][fixture]

## 验证

- 独立 Z3 上下文重放 SMT 定义。逐一固定输入宽度 0、1、2、3，参照由关闭开关的定宽原语计算。检查长度、低位结果与高位清零的差异，29 组原语／形式共 116 项为 UNSAT。另测了三路汇合和长度相加后收束回 3 位。 [测试][primitive-tests]
- 边界夹具核对字符串、`Monomorphize`、架构寄存器、顶层返回、内存事件和宿主向量分配。缓存测试核对 JSON 与 bincode 能读回数据和长度两个符号。 [边界测试][bound-tests] · [缓存测试][cache-tests]
- Sail 0.20.1（`446fb477`）和 B64。I1–I6 在 `sym_bits` 关闭和开启两组各通过 18 项。`levelMask` 在关闭区域合并、递归和平铺三种模式均从 4 条完成路径降到 1 条，四个输入层级的观测均通过。 [关闭组][sail-off] · [开启组][sail-on]
- Rust 命令为 `cargo test --release -j 8 -p isla-lib -p isla --no-fail-fast -- --test-threads=6 --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。首轮的 `isla` 有七个测试缺工作树根目录的 `rv64d.ir`，链接同一份冻结 IR 后复跑，`isla` 302 项通过，`isla-lib` 1402 项通过、25 项忽略、1 项按要求过滤，其余集成和文档测试通过。 [首轮][rust-first] · [复跑][rust-final]
- `cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。启用开关的 `make solve-MRET` 以 T32、单路径 30 秒、外限 45 秒退出 0，产出 2 条用例。 [格式][fmt] · [MRET][mret]

配置测试先以开关字段缺失失败，再通过。原语、汇合和边界夹具也先写测试，有些初轮失败来自测试初始化或导入错误，未留下每阶段独立的行为红测日志。`levelMask` 的关闭组明确复现了“期望 1 条，实际 4 条”，开启组达到期望。 [配置红测][config-red] · [Sail 行为红测][sail-red]

[config]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/config/path_merge.rs#L168
[value]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/ir.rs#L292
[word]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/primop/sym_bits.rs
[merge]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/primop_util.rs#L929
[bounds]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/smt/no_smt.rs#L94
[slice]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/primop.rs#L1759
[sign]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/bitvector/b64.rs#L270
[executor]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/executor.rs
[tlb]: ../../../../../sail-riscv/model/sys/vmem_tlb.sail#L131
[fixture]: ../../../../../.worktree/isla-symbits-20261124/test/path-merge/scenarios/A23-symbolic-level-mask.sail
[primitive-tests]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/primop/sym_bits/tests.rs
[bound-tests]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/executor/tests/region_consumer_tests.rs#L519
[cache-tests]: ../../../../../.worktree/isla-symbits-20261124/isla-lib/src/executor/path_cache/value.rs
[sail-off]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/sail-off.md
[sail-on]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/sail-on.md
[rust-first]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/rust-release.log
[rust-final]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/rust-release-final.log
[fmt]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/fmt.log
[mret]: ../../../../../.worktree/isla-symbits-20261124/output/log/MRET.log
[config-red]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/stage1-red.log
[sail-red]: ../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/sail-expected-one-red.log
