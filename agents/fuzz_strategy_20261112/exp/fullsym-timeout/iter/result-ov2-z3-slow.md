# OV2 写日志下标比较与 Z3 第二对查询

**600 秒同窗内，LOAD 成功根 33 → 33，STORE 58 → 59。固定 LD 的第二对 Z3 检查耗时 6.77、4.48 秒，两次都低于 8.66 秒目标。** 候选为 Isla 私有分支 `perf/ov-z3-20261126@4150a70f`。本轮未观察到十倍加速。两场长窗的求解进程及其限时器均已退出。[逐场数据][summary]

**慢点在 Z3 的布尔和理论搜索。** OV2 用一个六位下标等式替代逐槽选择，减少了 439 个 AST 节点，也改变了可供传播的布尔条件。同一份 OV2 公式仅交换前提的安装顺序，第二对查询就从 3.79 增至 12.81 秒。本次重建 OV2 得到 6.74、8.08 秒，未稳定复现历史 14.89、14.46 秒。已有证据能定位耗时阶段和顺序效应，无法把历史两场的全部差额归给下标等式。[顺序对照][order] · [原始 OV2 报告](result-overlay-register.md)

## 600 秒根计数

| 指令 | OV2 同窗成功根 | 候选第 600 秒 | 候选退出时 | 候选启动／部分提交／拒绝／在途 | 求解进程退出时间 |
| --- | ---: | ---: | ---: | --- | ---: |
| LOAD | 33 | 33 | 33 | 38／2／0／3 | 604.45 秒 |
| STORE | 58 | 59 | 59 | 66／2／5／0 | 603.88 秒 |

基线采用上一轮已完成的两场 scheduler 产物，二进制来自 OV2 实现提交 `789f0760`。核对 `git diff --name-only 789f0760 832598ef`，两者仅差 `union_vector_tests.rs`。候选复用该场的 IR、配置、环境与参数，替换为本次无探针 release 二进制。本机 public-Super-Server，T64，不绑核，单路径限时 3,600 秒，程序 600 秒发 TERM，620 秒硬外限，scheduler 外限 680 秒。只计 `merge_root_end` 中 `outcome=success` 的根。共享机每项各跑一场，STORE 多 1 个根只作本窗实测。[基线版本和根记录][oldlong] · [候选命令][long]

scheduler 已派发两场，随后主控失联，两个代理均返回 125，原因是缺少最终证据。按完整命令核对本机求解进程，用 Linux pidfd 同时跟踪求解进程及其 `timeout`。以限时器的内核启动时刻为起点，两场均在第 600.001 秒以内取得日志字节位置。按该位置和最终文件分别计数，结果一致。两个限时器分别在 604.46、603.88 秒退出。调度 125 属于基础设施状态，求解进程的实际退出码未取得。[LOAD 退出观测][loadexit] · [STORE 退出观测][storeexit] · [调度及计数][summary]

## 固定 LD 的公式和耗时

在隔离源码副本上给 `c06bd9a4`、`832598ef` 和候选加入相同探针，重建后执行 LD `0x00033383`。使用冻结的 Sv39、S/U、PMP 关闭的场景，本机 T64，程序及路径各 90 秒，外限 115 秒。三版均为 task 275 在 `ztranslate@5` 的两对检查，第一对 UNSAT/UNSAT，第二对 SAT/SAT。每次从实际 `Z3_solver_check` 进入量到返回，导出耗时在计时区间之外。使用官方 Z3 5.4.0 `d6c9b4fbb`。[探针参数][cmd] · [冻结输入来源][ir]

| 版本 | 第二轮两次读的定义数 | 每问不同 AST 节点 | 本轮首场，未命中 + 命中 | 本轮复测，两问合计 | 历史两场合计 |
| --- | ---: | ---: | --- | ---: | --- |
| OV2 前 `c06bd9a4` | 256 | 6,115 | 7.78 + 2.76 = 10.54 秒 | — | 8.66、10.08 秒 |
| OV2 `832598ef` | 8 | 5,676 | 4.88 + 1.87 ≈ 6.74 秒 | 8.08 秒 | 14.89、14.46 秒 |
| 候选 `4150a70f` | 8 | 5,685 | 4.08 + 2.69 = 6.77 秒 | 4.48 秒 | — |

三版每问都是 245 条断言、736 个不同的 `ite`、56 个 `select`、0 个 `store`，最长连续 `ite` 链为 6。旧版有 64 + 63 个六位下标与常量的等式，OV2 用一个六位表达式间的等式表示读写命中；Z3 看到的两端分别是 `extract` 和 `bvnot`。两版相差的 439 个节点来自 126 个等式、125 个合取、62 个位向量常量、63 个否定和 63 个析取。候选将两个符号下标补到同宽，高位相等和最低位相等同时成立才命中。例如 2 和 3 的高位相同，最低位立即排除命中；0 和 2 的最低位相同，高位仍能排除命中。写守卫和最后写优先沿用原路径。新形状多 9 个 AST 节点。[公式统计][metrics] · [逐操作结构][shape] · [实现][code]

## 搜索与预处理

在独立诊断场中，只在 OV2 的第二对 C API 检查期间按求解线程 CPU 时间每 10 毫秒取调用栈。两问共 777 个样本，758 个（97.6%）包含 `smt::context::bounded_search`。其中 344 个在布尔约束传播 `bcp`，另有 323 个在其他传播路径。采样场两问花 7.79 秒。历史首测中，OV2 的决策数从 235,980 降至 190,655，墙钟却从 8.66 升至 14.89 秒；单看决策数同样解释不了耗时。[采样按函数汇总][profile] · [C API 检查前后计数][summary]

从三个版本本次运行分别导出第二对的全部断言，沿用已核对的枚举名和数组名消歧。在同版 `z3 -T:35 -st -in` 中每问新建进程，外限 45 秒。下表取 Z3 自报的 `:time`，单位为秒，两问相加；前三列均为 SAT。末列单独执行 tactic，用来估计指定预处理的成本。现场已有事务前缀和搜索历史，两种时间口径分别列出。[SMT-LIB][smt] · [命令及 Z3 统计][offline]

| 版本 | 默认 check | simplify → smt | simplify → solve-eqs → smt | 仅 simplify → solve-eqs → bit-blast |
| --- | ---: | ---: | ---: | ---: |
| OV2 前 | 2.39 | 4.40 | 9.05 | 0.53 |
| OV2 | 2.82 | 4.48 | 2.32 | 0.52 |
| 候选 | 3.17 | 5.31 | 5.30 | 0.54 |

再用同一 Z3 进程依次重放固定的四份 OV2 公式，按相同前缀保留 scope。原顺序的第二对有 1,485 万次传播；成对交换相邻前提，保留每问最后的目标后，传播增至 3,235 万次，时间从 3.79 增至 12.81 秒。两种顺序的两个 SAT 模型都逐条通过原始 245 条断言。另一组固定输入上，仅把六位比较改成高位和最低位分别比较，第二对为 5.73 → 5.19 秒；把它展开成 64 个槽号的析取为 9.37 秒。采集统计的顺序对照中，拆位为 4.98 秒，原式为 3.79 秒。局部改写的收益会随求解历史变化。验收沿用现场探针的两场结果。选用拆位比较，是因为它直接保留原模型，可对全部输入证明等价，且两场现场均达到门槛。[固定公式形状对照][controlled] · [顺序对照及模型校验][order]

## 语义和回归

- TDD 红测在 OV2 上失败于“写日志的符号读应单独比较最低位”，候选通过。测试在真实汇合、跨函数读取和回滚后核对结果；边界 0、63 和固定伪随机输入分别检查命中、未命中、关闭守卫。独立 Z3 检查前提 SAT，再证明对全部 64 × 64 对合法下标及两种守卫取值，新结果、旧逐槽读和预期结果无差异。最后一次同下标写入优先仍通过。[红测][red] · [绿测][green] · [测试源码][test]
- Rust release 使用 `--locked --offline`，`isla-lib` 合计 1,469 项通过、27 项忽略，仅排除已知的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。`isla` 库 306 项、`isarch` 26 项通过。六组集成测试 38 项通过，另有 SMT 契约 1 项通过。初跑有七项编码测试找不到根目录的 `rv64d.ir`；接入同一冻结 IR 后重跑。名称过滤多覆盖的另两项单独补跑通过。`cargo fmt --all -- --check` 和提交差异的空白检查通过。[Rust 全集][rust] · [两项补跑][two] · [集成测试][integration]
- Sail 区域汇合全集 B64、B129 各 234 项通过，各有 3 个 D2 TODO；仓内 I1–I7 均通过。冻结的补充 I7、I8 在两种位宽的关闭／递归／平铺模式分别为 2／2／2、4／4／4，与基线一致；递归、平铺仍未达到夹具期望。Sail property 每种位宽各 166 项通过，既有 `linearize_slice.unsat.sail` 和 `source_region_foreach_match.unsat.sail` 仍失败。[逐场日志][valid] · [既有失败对照](result-overlay-register.md)
- `make solve-MRET THREADS=64 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=55s` 完成，2 条用例，0 错误、0 超时、0 未完成路径。[MRET 输出][mret]

[summary]: raw/ov2-z3-slow-20261126/summary.json
[oldlong]: ../../../../../.worktree/isla-overlay-reg-20261126/artifacts/long/summary.json
[ir]: ../../../../../.worktree/isla-long-1125b-20261125/artifacts/input-provenance.txt
[order]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/offline/order-permuted.log
[long]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/long
[loadexit]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/long/LOAD/observation.json
[storeexit]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/long/STORE/observation.json
[cmd]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/probe/repeat-lowbit/meta.json
[metrics]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/probe/metrics-lowbit.log
[shape]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/offline/shape-candidate.txt
[profile]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/profile/ov2-profile.json
[offline]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/offline
[smt]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/probe/normalized
[controlled]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/offline/controlled-ov2-split1.log
[red]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation/red.log
[green]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation/green.log
[rust]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation/rust-final.log
[two]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation/rust-two.log
[integration]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation/integration.log
[valid]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation
[mret]: ../../../../../.worktree/isla-ov-z3-20261126/artifacts/validation/mret/output/rv64_zMRET.json
[code]: ../../../../../.worktree/isla-ov-z3-20261126/isla-lib/src/primop_util/overlay_vector.rs#L79
[test]: ../../../../../.worktree/isla-ov-z3-20261126/isla-lib/src/executor/tests/union_vector_tests.rs#L618
