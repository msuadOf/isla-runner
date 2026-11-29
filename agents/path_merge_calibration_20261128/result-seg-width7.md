# 拆片恢复具体化段宽，定下标取位复用范围事实

## 结论

全符号 STORE 短测中，SD 和 SW 的首片分别恢复为 8 和 4 字节，SD 的双段片恢复为 4 字节。候选在 `clint_store@454` 实际执行 3 次取位，标量重试从 3 次降到 0。相同输入下，`@38` 平均独占时间从 5.806 秒降到 0.146 秒，约为原来的 1/40。重定基点到 `465f3313` 后再次执行 3 次取位，标量重试仍为 0，`@38` 平均独占时间为 0.089 秒。这些 `@38` 尝试的原生 SAT 检查均为 0。 [基线诊断](result-clint-admit6.md) · [短测提取](../../../../tmp-codex/seg-width7-20261129.TpcliW/clint-summary.json)

冻结 SD 的四种段宽依次为 8、4、2、1 字节。`n=1/2/4` 到达单片 `@298`，`n=8` 在 1180.55 秒完成首写，第二段到限。冻结 LOAD 的 `n=1/2` 到达单片 `@277`，`n=4` 读完前两段后到限。两个整组汇合出口均未观测到。 [SD 计时](../../../../tmp-codex/seg-width7-20261129.TpcliW/sd-timings.json) · [LOAD 计时](../../../../tmp-codex/seg-width7-20261129.TpcliW/load-timings.json)

## 实现

- 从循环站点追踪段数、同源返回字段和直接整数商。对同源字段，按每条正常返回边检查原宽度与两个返回值的关系。除法限制有效乘积的范围，支配返回的精确乘积断言保证整除。正常返回边也识别 `solve-state` 把断言降成跳转后的形状。拷贝、字段和整数转换沿定义关系追踪。 [槽位分析](../../.worktree/isla-seg-width7-20261129/isla-lib/src/ir/regions/loop_control/segment_width.rs#L20) · [分段关系证明](../../.worktree/isla-seg-width7-20261129/isla-lib/src/ir/regions/loop_control/segment_width.rs#L100)
- 恢复前读取当前路径已知的原宽度，必要时在单个候选的原守卫下读取已有的有限域事实，再回滚该临时作用域。只有原宽度与段数为正、能整除且结果可表示时才装入具体段宽，证明不足时保留原槽。普通拆片安装局部槽，共享前缀将同一结果用于恢复槽及其拷贝。原片守卫、转换与断言义务继续随原事务认证。 [普通恢复](../../.worktree/isla-seg-width7-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L332) · [共享恢复](../../.worktree/isla-seg-width7-20261129/isla-lib/src/executor/region_merge/loop_control/shared_prefix.rs#L113)
- 对 `SymBits` 的具体下标，用活动范围事实或长度定义的结构下界证明下标有效，从承载位向量提取 1 位。条件不足时，二元原语入口继续原有的位宽具体化和边界处理。快路径没有增加 Z3 查询。`executor.rs` 只调整了二元原语预处理，`811d3cff` 的构造子分支判定保留。 [范围事实](../../.worktree/isla-seg-width7-20261129/isla-lib/src/smt/finite_domain/scalar.rs#L696) · [接入](../../.worktree/isla-seg-width7-20261129/isla-lib/src/executor.rs#L3180) · [提取一位](../../.worktree/isla-seg-width7-20261129/isla-lib/src/primop.rs#L2600)

## 全符号 STORE 短测

沿用 `clint-admit6` 的冻结 IR、TOML 和 Z3，本机 `-T 32`，程序 120 秒、外限 135 秒。候选 123.09 秒退出 124，峰值 RSS 约 2.19 GiB。基线为 `734a5699` 的 110 秒诊断档，首次候选为 `811d3cff` 加两项修复和站点探针。统计同一站点的完成尝试，5.806／0.146 秒为各 3 次的平均值，最大值为 6.359／0.163 秒。共享节点负载可能影响墙钟。 [原始日志](../../../../tmp-codex/seg-width7-20261129.TpcliW/clint-final/raw.log) · [命令与退出](../../../../tmp-codex/seg-width7-20261129.TpcliW/clint-final/timing.txt)

三次共享前缀分别在 58.07、60.05、66.20 秒回到 `vmem_write_addr@95`。随后 task 274 在 70.35 秒执行 `@454`，task 273 在 79.45 和 94.22 秒执行它。task 273 的第二片在 80.48 秒安装 4 字节，覆盖了双段片内的取位。 [段宽和取位时刻](../../../../tmp-codex/seg-width7-20261129.TpcliW/clint-summary.json)

用 `465f3313` 上的最终候选重跑同一短档，129.18 秒退出 124，峰值 RSS 约 2.47 GiB。SD 和 SW 的首片仍为 8 和 4 字节，SD 双段片仍为 4 字节。`@454` 在 57.29、61.70 和 71.48 秒执行，三次均无标量重试。`@38` 独占时间平均 0.089 秒、最大 0.093 秒。此轮同时包含 prefix-share8 的前缀改动。 [最终候选日志](../../../../tmp-codex/seg-width7-20261129.TpcliW/clint-465/raw.log) · [命令与退出](../../../../tmp-codex/seg-width7-20261129.TpcliW/clint-465/timing.txt)

## 冻结 SD 与 LOAD

沿用 seg-defs5 的固定指令输入、IR、TOML、Z3 和计时窗口。两个长档在本机 scheduler 上以 `-T 32` 运行，分别使用 1200／1260 秒和 600／630 秒。启动后保持 `fd0a2cf2` 冻结。LOAD 原定 4090，该节点预检持续报告由另一控制器占用，远端队列取消后改用本机。SD 首个本机队列项未在工作目录预置输入，包装器退出 2。第二个队列项预置相同输入后成功启动。 [基线输入与数据](result-seg-defs5.md) · [SD 清单](../../../../tmp-codex/seg-width7-20261129.TpcliW/sd-run/task.json) · [LOAD 清单](../../../../tmp-codex/seg-width7-20261129.TpcliW/load-run/task.json) · [远端取消](../../../../tmp-codex/seg-width7-20261129.TpcliW/scheduler-load/queue-status.json)

译址用时从该段入口计至 `translate_TLB_miss` 返回，PMP 单次代价按该窗口的原生化简耗时除以调用数。RAM 时刻与汇合时刻均从探针计时起点计算。共享首段译址和 PMP 实际只执行一次，表中只在第一行列出。

### SD

`@95` 依次恢复 8、4、2、1 字节。前三片在 59.05、242.44、1103.02 秒到达单片 `@298`。`n=8` 首段在 1180.55 秒写入 RAM，1182.30 秒进入第二段，程序在该段到限。整组 `@298` 缺测。Isla 在 1204.68 秒退出 124，scheduler 包装器退出 0。相比同节点 seg-defs5，`n=2` 第二段写入从 217.69 秒变为 240.73 秒，`n=4` 第四段写入从 1147.05 秒变为 1100.57 秒。本次同机还有其他任务，墙钟会随负载波动。 [SD 计时](../../../../tmp-codex/seg-width7-20261129.TpcliW/sd-timings.json) · [队列终态](../../../../tmp-codex/seg-width7-20261129.TpcliW/scheduler-final.json)

| 片和段 | 译址秒 | 写侧 PMP 秒 | 原生化简次数 | 毫秒／次 | RAM 写入时刻 |
| --- | ---: | ---: | ---: | ---: | --- |
| `n=1` 第 1 段，共享 | 31.22 | 6.03 | 6,089 | 0.414 | 58.56 秒 |
| `n=2` 第 1 段 | 共用 | 共用 | 共用 | 共用 | 69.12 秒 |
| `n=2` 第 2 段 | 125.09 | 9.64 | 5,771 | 0.431 | 240.73 秒 |
| `n=4` 第 1 段 | 共用 | 共用 | 共用 | 共用 | 265.01 秒 |
| `n=4` 第 2 段 | 147.15 | 13.32 | 5,805 | 0.466 | 481.72 秒 |
| `n=4` 第 3 段 | 174.15 | 7.55 | 5,641 | 0.480 | 741.14 秒 |
| `n=4` 第 4 段 | 245.93 | 7.91 | 5,771 | 0.479 | 1100.57 秒 |
| `n=8` 第 1 段 | 共用 | 共用 | 共用 | 共用 | 1180.55 秒 |
| `n=8` 第 2 段 | 到限 | 缺测 | 缺测 | 缺测 | 缺测 |
| `n=8` 第 3–8 段 | 未进入 | 缺测 | 缺测 | 缺测 | 缺测 |

### LOAD

`@138` 依次恢复 8、4、2 字节。前两片分别在 69.41、225.35 秒抵达各自的 `@277`。到 600 秒限时，`n=4` 已读完前两段，第三段已记录 5 笔 PTE。该片的 `@277`、`n=8` 及整组 `@277` 缺测。程序退出 124，scheduler 包装器退出 0。基线 LOAD 在 4090，本次在本机，表中的绝对时间用于本次过程记录。 [LOAD 计时](../../../../tmp-codex/seg-width7-20261129.TpcliW/load-timings.json)

| 片和段 | 译址秒 | 读侧 PMP 秒 | 原生化简次数 | 毫秒／次 | RAM 读取时刻 |
| --- | ---: | ---: | ---: | ---: | --- |
| `n=1` 第 1 段，共享 | 37.79 | 7.52 | 5,961 | 0.486 | 68.89 秒，8 字节 |
| `n=2` 第 1 段 | 共用 | 共用 | 共用 | 共用 | 80.18 秒，4 字节 |
| `n=2` 第 2 段 | 98.25 | 11.23 | 5,771 | 0.459 | 224.25 秒，4 字节 |
| `n=4` 第 1 段 | 共用 | 共用 | 共用 | 共用 | 246.96 秒，2 字节 |
| `n=4` 第 2 段 | 157.67 | 12.72 | 5,793 | 0.419 | 468.79 秒，2 字节 |
| `n=4` 第 3 段 | 到限 | 缺测 | 缺测 | 缺测 | 缺测 |
| `n=4` 第 4 段及 `n=8` | 未进入 | 缺测 | 缺测 | 缺测 | 缺测 |

## 红绿测试

- 基点在 `n=1` 无法为共享恢复槽取出唯一 8 字节。候选的普通安装与共享安装对 `n=1/2/4/8` 都得到定长切片。逐片证明段宽和取位结果与原符号定义等价，并检查未知宽度槽保持原值。静态测试还覆盖分支合流后直接求商、断言降为跳转以及缺失精确乘积证明时拒绝特化。 [红测](../../../../tmp-codex/seg-width7-20261129.TpcliW/red-width-r2.log) · [普通与共享恢复测试](../../.worktree/isla-seg-width7-20261129/isla-lib/src/executor/region_merge/loop_control/shared_prefix.rs#L293) · [定义关系测试](../../.worktree/isla-seg-width7-20261129/isla-lib/src/ir/regions/loop_control/segment_width.rs#L190)
- 位宽为符号且活动守卫提供 `len >= 8` 时，下标 0 得到与直接提取相同的 1 位，位宽具体化调用计数为 0。负下标、仅有该下界时的下标 8、及回滚守卫后的下标 0 都继续原边界路径。 [红测](../../../../tmp-codex/seg-width7-20261129.TpcliW/red-bit.log) · [取位测试](../../.worktree/isla-seg-width7-20261129/isla-lib/src/primop/sym_bits/tests.rs#L446)

## 最终基点回归

- 从上层运行 `make -C isla test-path-merge`，比较 `465f3313` 基线的 B64／B129、缺省／长跑矩阵。1,296 格的结果形状、状态和原生查询计数逐格一致，均为 1,276 PASS、8 XFAIL、12 TODO。 [逐格比较](../../../../tmp-codex/seg-width7-20261129.TpcliW/matrix-comparison-465.json) · [候选矩阵](../../../../tmp-codex/seg-width7-20261129.TpcliW/matrix-465/results.json) · [基线矩阵](../../.worktree/isla-prefix-share8-20261129/artifacts/matrix/results.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 通过 1,564 项库单测、54 项集成测试和 3 项文档测试。库单测忽略 27 项、过滤 3 项。Python 22 项通过，`cargo fmt --all`、格式检查和提交差异检查通过。使用 Rust 1.93.1、Sail 0.20.1 `446fb477`、Z3 5.4.0 `d6c9b4fbb`。 [库测试](../../../../tmp-codex/seg-width7-20261129.TpcliW/lib-465.log) · [Python 测试](../../../../tmp-codex/seg-width7-20261129.TpcliW/python-465.log) · [退出状态](../../../../tmp-codex/seg-width7-20261129.TpcliW/regression-465-status.txt)

## 提交

私有分支 `perf/seg-width7-20261129` 以 `465f3313` 为最终基点，两个生产补丁重定基点时无冲突，`range-diff` 显示内容相同。段宽恢复为 `a71bd32a`，定下标取位为 `a491b13c`。冻结长跑继续使用已启动的 `fd0a2cf2`，最终短测使用 `a491b13c`。重定基点后的探针在出口前缀合取处同时保留了新版未化简定义和原有的探针分账。 [提交对应](../../../../tmp-codex/seg-width7-20261129.TpcliW/range-diff-465.txt) · [冻结探针](../../../../tmp-codex/seg-width7-20261129.TpcliW/probe-final.patch) · [最终短测探针](../../../../tmp-codex/seg-width7-20261129.TpcliW/probe-465.patch)

构建用独立的 `/tmp` 路径。起步时该文件系统余量不足，Cargo 目标目录通过符号链接放在数据盘以免占满共享 `/tmp`。构建目录和二进制已清理，保留命令、探针补丁、日志和结果。
