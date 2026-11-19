# 具体值合并缺省开启

Isla `perf/concrete-default-on-20261119@203da29d` 已默认合并带守卫的具体字符串和 I64。显式 `merge_concrete_values = false` 或 `--merge-concrete-values=false` 可关闭。基于任务开始时的 `isarch@adfd96bc`，生产代码与运行二进制对应 `e07b02bf`，分支头另含内层失败测试夹具调整。寄存器访问顺序沿用缺省忽略。

## 消费者修复

- A3 的原实现已经能合并字符串，但比较指令要求具体字符串，随即再分成两条路径。现在 `eq_string` 根据原守卫直接生成符号布尔结果。A3 在 B64、B129 的递归和平铺共四项实测均由 XFAIL 转为 XPASS，移除标记后全部 PASS。D1 显式关闭该功能，继续验证两个字符串兼容组。Rust 内层失败模块显式关闭具体值合并，继续检查失败如何在祖先区域中传播。`nested_merge_` 保留关闭合并时的基准路径断言和 S1 的完整守卫覆盖检查。
- LOAD 在 `satp_mode_width_forwards` 能合并 39、48、57 等 I64 后，执行到 `sys/vmem.sail:390` 的切片。高端点已经有穷尽的上界集合，残余约束尚未认证，旧切片重试因此报告 `symbolic_value_enumeration`。切片现在在所有候选均满足原语边界时沿完整路径条件重试。45 次枚举错误已变为 45 次结构候选。区域中两个宽度都可能时交回普通执行分开重试，记录为 `retry_operand`。回归用 39／57 位切片核对守卫及越界候选。
- 开启侧直接尝试已有兼容组。显式关闭时仍按所有片段共有的活跃字符串槽分桶，以避开可预知的合并拒绝。

## 验证

Rust 1.93.1，Sail 0.20.1（`446fb477`），官方 Z3 5.4.0（`d6c9b4fbb`）。Rust 库测试、property 和 isarch 均直接链接 `libz3.so.5.4`，运行时从官方库目录解析。基线使用未修改的 `adfd96bc` 源码，保留独立的测试二进制。 [命令、构建、链接及测试日志](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/)

| 验证 | 最终结果 |
| --- | --- |
| Rust 串行 `region` | 269 通过、20 忽略，相对基线新增失败 0 |
| Rust 内层失败模块与切片 | 分别 15、8 项通过，相对内层失败模块基线新增失败 0 |
| 有限域、配置、执行限制和 CLI 配置 | 分别 12、64、33、9 通过 |
| B64／B129 的 `nested_merge_` | 54 项通过 |
| B64／B129 的路径合并场景 | 42 PASS、6 TODO（D2 在两个位宽的三种模式），退出 0 |
| `cargo fmt --all --check`、`git diff --check`、isarch release | 通过 |

Rust 以 `cargo test --locked --features smt-thread-interrupt -p isla-lib --lib --no-run` 构建，在 `isla-lib` 目录启动测试二进制，传入对应过滤词和 `--test-threads=1`。isarch CLI 配置由 `cargo test --locked --features smt-thread-interrupt -p isla --lib --no-run` 构建，使用 `region_options` 过滤。两个 property 程序用 `cargo build --locked --features smt-thread-interrupt --bin isla-property --bin isla-property129` 构建，随后运行 `ruby test/run_tests.rb --property-filter '^nested_merge_'` 和 `python3 test/path-merge/run_scenarios.py --bitvector both`，两条命令均传入实际的 `--property-bin-dir`。isarch 使用 `cargo build --locked --release --features smt-thread-interrupt --bin isarch`，设置 `CARGO_PROFILE_RELEASE_DEBUG=0`。 [区域基线日志](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/baseline/region-frozen.log) · [最终区域日志](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/final/region.log) · [场景结果](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/delivery/scenes.md)

## PMP=2 两输入签收

沿用原 `rv64d.ir`，来源 SHA-256 为 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`。固定 LOAD 指令 `0x00008103`，使用既有签收的完整两行 r4 前态。本机 T32，逐路径限时 450 秒。首次使用延迟出口检查、延迟 Z3 作用域和见证求值的配方，程序／外限 900／915 秒，902.31 秒退出 124，仍在探索。重试采用既有调用效应与位宽签收配方，沿用调用效应延后、有限域枚举和异常过滤。输入逐字节与 r4 一致，程序／外限 600／615 秒。 [首轮命令和日志](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/candidate/judge/) · [签收命令和日志](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/final/judge/)

最终 481.51 秒，峰值 RSS 1.392 GiB。judge 判完全部 24 条保留路径。样例 0 接纳 0 次，样例 1 唯一接纳，活动守卫和后态均唯一。与增量撤销版及三个候选组合版的既有签收相比，148 个前态寄存器、147 个后态寄存器、前后内存、ISA 状态、终态、结果和返回均逐字段一致。内部路径签名不同，活动守卫记录数为 93／95。调用效应配方的历史签收还导出了 `mip`、`mtime`，两者前后均与冻结前态一致，共有状态一致。最终探索因逐路径限时返回 1，本轮签收限于两份输入在保留路径上的结果。 [逐字段比较](../../../../../../../.worktree/isla-concrete-default-20261119/output/concrete-default/final/judge/prior-comparisons.json)

## 原 IR 全符号 LOAD 观察

沿用能到达 `satp_mode_width_forwards` 的既有探针配置。本机 T32、PMP=64、无 SMT，启用调用效应延后及有限域枚举。各轮为逐路径 1200 秒、程序 120 秒、外限 135 秒，均退出 124。先运行旧缺省，随后运行新缺省。首轮开启后暴露切片枚举错误，因此修好后增加一次同配置复测。三个窗口使用同一份 IR 和 TOML，均省略具体值开关。机器同时有其它任务，表中只记录各窗口实测。 [处理后计数](probe-metrics.json) · [探针配置](../../../../../../../.worktree/isla-load-inflight-20261119/artifacts/probe.toml)

| 指标 | 旧缺省关 | 新缺省开，切片修复前 | 最终缺省开 |
| --- | ---: | ---: | ---: |
| `satp_mode_width_forwards` 的 `incompatible_state`（PC 1／6／11） | 45（15／15／15） | 0 | 0 |
| 总 `incompatible_state` | 45 | 51 | 51 |
| `union_payload` | 0 | 0 | 0 |
| `smt_error` | 0 | 99 | 0 |
| `retry_operand` | 0 | 0 | 99 |
| 所有区域根成功 | 24 | 172 | 177 |
| `translateAddr@13` 根成功 | 0 | 0 | 0 |
| 峰值 RSS（GiB） | 2.280 | 1.783 | 1.867 |

最终 51 次状态不兼容来自 `get_satp@31` 的 32／64 位向量宽度不同。切片回退与总计数均包含嵌套区域的结果。完整全符号 LOAD DAG 仍待验。本任务命令均已退出。本轮仅提交任务分支。
