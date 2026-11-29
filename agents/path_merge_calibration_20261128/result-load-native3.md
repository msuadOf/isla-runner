# 冻结 LOAD 在 `checked_mem_read@6` 的原生 SMT 查询

**这次查询在 `63df97b2` 已存在。** 4090 同场对照里，旧版在 407.11 秒发出查询，`2d082383` 在 340.90 秒发出查询。两次均是 `n=2` 首段的前缀交付组可行性检查。上游的读取宽度投影漏掉了已求出的共享移位值，留下 29 个允许候选。私有候选 `7cc8ae47` 复用该值后，4090 的 LOAD 在 347.28 秒完成 `n=2` 首段 RAM 读取，目标查询发出次数为 0。第二段推进到读侧 PMP，第二段 RAM 读取和 `@277` 汇合到限未达。SD 在 883.80 秒完成第二段 RAM 写入，与 `2d082383` 的 877.49 秒同量级。 [任务简报](brief-load-native3.md) · [历史窗口](result-segment-growth2.md#load-复验)

## 同输入对照

在基于 Isla `2d082383` 的工作树 `.worktree/isla-load-native3-20261129` 使用私有分支 `perf/load-native3-20261129`。两版分别从 `63df97b2` 与 `2d082383` 构建，复用上一轮站点探针。两份独立冻结文件在每臂启动前核对 SHA-256，探针事件还带有构建时写入的版本号。输入是原 RV64D IR、原场景 TOML 和 LOAD `0x0000b103`，两臂均为 `-T 32`，程序／调度限时 420／450 秒。IR 使用既有来源记录 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。 [冻结配置与摘要](../../.worktree/isla-load-native3-20261129/artifacts/input-native3-compare/parameters.json) · [IR 来源](result-ptwalk-return.md#实验配置)

4090 两臂分别读取独立冻结的二进制文件，启动日志显示两份摘要均匹配。两臂进入目标查询后取消该项，调度退出 143。以下时刻从首条探针起算，开始事件在导出公式和调用 FFI 之前发出。队列先等待并行 SD 的节点控制权。首次派发在 Python 3.10 上因摘要校验接口不可用而退出，分块读取并计算 SHA-256 后重派成功。 [远端摘要与启动日志](../../.worktree/isla-load-native3-20261129/artifacts/remote-compare/stdout.log) · [首次派发](../../.worktree/isla-load-native3-20261129/artifacts/sched-compare/queue-status.json) · [重派记录](../../.worktree/isla-load-native3-20261129/artifacts/sched-remote-r2/queue-status.json)

| 4090 双臂 | `n=1` 单片 `@277` | `n=2` 首段开始 | 前缀交付组查询开始 | 已发布断言／假设 |
| --- | ---: | ---: | ---: | ---: |
| `63df97b2` | 134.57 秒 | 134.62 秒 | 407.11 秒 | 73／578 |
| `2d082383` | 128.92 秒 | 128.94 秒 | 340.90 秒 | 73／578 |

两个基点在同一台机器上都发出该查询。本机定位补测也得到相同入口，发出时刻分别为 212.74 和 206.76 秒。 `2d082383` 改动的是联合有限域投影的断言化简。两版同样留下 29 个范围内候选，触发切点的宽度缺口早于该改动。 [4090 旧版计时](../../.worktree/isla-load-native3-20261129/artifacts/remote-compare/63df97b2-timings.json) · [4090 基点计时](../../.worktree/isla-load-native3-20261129/artifacts/remote-compare/2d082383-timings.json) · [本机旧版计时](../../.worktree/isla-load-native3-20261129/artifacts/local-63df97b2-timings.json) · [本机基点计时](../../.worktree/isla-load-native3-20261129/artifacts/local-2d082383-timings.json)

## 查询定位

`checked_mem_read@6` 处理 PMP 和 PMA 检查结果。该区域的 RAM 分支进一步进入 `sail_mem_read@78`。读取宽度是 `s471`，经过 Sail 的 `2 ^ count_trailing_zeros(addr)`、合并选择和两次位宽转换。循环入口已为 `s468` 加入 `n=2` 的选择条件。段数及读宽在转换前共用相同的移位结果。基点对宽度保留 65 个候选，其中 36 个越界。剩下 29 个允许候选时，`resolve_scalar_choice` 标记 `requires_checked_replay`，由 `fork_symbolic_value` 拒绝当前推演指令并保留切点。切点由 `checked_mem_read@13` 向外传播到 `@6`。 [Sail 拆分定义](../../sail-riscv/model/sys/vmem_utils.sail#L82) · [范围重试入口](../../.worktree/isla-load-native3-20261129/isla-lib/src/executor/symbolic_length.rs#L690)

两版栈均为 `prefix_commit::certify_groups → check_region_prefix_candidate → check_sat_with_strategy → Z3_solver_check_assumptions`，日志用途为 `prefix_group_certification`。前缀保存点后的新义务为 0 条。Z3 在已有前缀、缓冲断言和该组到达守卫下检查可满足性。两版分别导出 280,573,503 和 270,947,121 字节，都是 651 条断言，含作为断言保存的 578 条假设。两份假设文本逐字节一致。主要输入有 RAM 字节数组 `k!00`、枚举值 `k!1010` 和 64 位输入 `k!10`、`k!1220`。公式含页表读取、PMP 和 PMA 守卫。首笔 PTE 的读取结果在 SMT-LIB2 中对应 `k!76710`。 [查询栈](../../.worktree/isla-load-native3-20261129/artifacts/input-native3-local/2d082383/query-9.stack) · [体量与声明](../../.worktree/isla-load-native3-20261129/artifacts/query-shape.json) · [原始 SMT-LIB2](../../.worktree/isla-load-native3-20261129/artifacts/input-native3-local/2d082383/query-9.smt2)

原生序列化器把两个枚举构造子与数组、位向量常量打印成同名，并把枚举类型的声明和引用打印成不同名称。重放文件修正类型名，并为两处冲突的枚举构造子改名。Z3 已解析重放文件的 651 条断言。 [可解析公式](../../.worktree/isla-load-native3-20261129/artifacts/input-native3-local/2d082383/query-9.replay.smt2) · [解析记录](../../.worktree/isla-load-native3-20261129/artifacts/query-replay-parse.log)

## 方案与实现

先写同形 Rust 红测。它复用真实尾零数原语，以 128 位移位、有符号整除、两个合并选择及窄化和符号扩展构造段数、宽度。活动前提为外层段数与内层 RAM 选择。基点在 `n=2` 留下 29 个允许候选。

有限域图已在每个组合中求出中间移位值。此前 `Graph::retain_guarded` 代回的是目标、枚举输入和已经求出的布尔值。独立重算段数时，遇到尾零数定义中未具体化的地址就无法继续。选择复用当前组合已经算出的中间位向量，再用同一结构化简检查活动前提。只有使守卫为假的组合才被排除。原保存点、拒绝和出口认证规则继续生效。相同段数前提与不同 RAM 假设在各自保存点内有效。 [实现](../../.worktree/isla-load-native3-20261129/isla-lib/src/smt/finite_domain/arithmetic.rs#L347)

`7cc8ae47` 下同一测试随保存点切换，在 `n=1/2/4/8` 分别将读宽确定为 8／4／2／1 字节，原生检查计数为 0，也无需经求解器重放。单测在 `2d082383` 初版红测与 `63df97b2` 的最终测试源码中均失败于 `n=2` 的候选数。提交只涉及 `arithmetic.rs` 和测试。 [单测](../../.worktree/isla-load-native3-20261129/isla-lib/src/smt/finite_domain/tests.rs#L1757) · [基点红测](../../.worktree/isla-load-native3-20261129/artifacts/red-ctz.log) · [旧版红测](../../.worktree/isla-load-native3-20261129/artifacts/red-final-source.log) · [绿测](../../.worktree/isla-load-native3-20261129/artifacts/library.log)

## 回归

- 从上层执行 `make -C isla test-path-merge`，输出放数据盘。两套配置、两种位宽的 1,260 格与 `2d082383` 逐格一致，共 1,240 PASS、8 XFAIL 和 12 TODO。 [逐格比对](../../.worktree/isla-load-native3-20261129/artifacts/matrix-comparison.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 退出 0。1,548 个库单测通过，27 个忽略，3 个过滤，集成测试及 doctest 同样通过。Rust 1.93.1、Sail 0.20.1、Z3 `d6c9b4fbb`。 [库测试](../../.worktree/isla-load-native3-20261129/artifacts/library.log)
- `python3 -m unittest discover -s test/path-merge` 的 22 项通过。`cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。 [Python 测试](../../.worktree/isla-load-native3-20261129/artifacts/python.log)

## 冻结复验

### 4090 长档

候选 LOAD 和 SD 在同一调度项并发执行，均为 `-T 32`。程序／外限为 LOAD 600／630 秒和 SD 1200／1260 秒。两臂均通过 `7cc8ae47` 二进制摘要核验。 [远端启动与收尾](../../.worktree/isla-load-native3-20261129/artifacts/remote-verify/stdout.log) · [调度终态](../../.worktree/isla-load-native3-20261129/artifacts/sched-remote-r2/queue-status.json)

| 4090 候选的 `n=2` | 首段 | 第二段 |
| --- | ---: | ---: |
| LOAD 段入口 | 123.65 秒 | 348.61 秒 |
| LOAD 页表返回时刻 | 214.10 秒 | 551.50 秒 |
| LOAD 读侧 PMP | 220.81–233.24 秒，用时 12.43 秒 | 573.93 秒进入，到限时仍在运行 |
| LOAD 实际 RAM 读出 | 347.28 秒，4 字节 | 到限未达 |
| SD 实际 RAM 写入 | 310.88 秒 | 883.80 秒 |

LOAD 的 `n=1` 单片在 123.62 秒到达 `@277`。从首片入口到程序限时，探针记录的原生检查为 0。第二段完成五笔 PTE 和页表返回。读侧 PMP 在 573.93 秒进入，最后一条站点时间为 598.80 秒。因此第二段 PMP 已观测约 24.87 秒，完整耗时和段间比值缺测。本机复验测得 2.57 倍。第二段实际 RAM 读取、`n=2` 单片及整组 `@277` 到限未达。LOAD 程序按限时退出 124。 [LOAD 计时](../../.worktree/isla-load-native3-20261129/artifacts/remote-verify/load-timings.json) · [站点事件](../../.worktree/isla-load-native3-20261129/artifacts/remote-verify/load/7cc8ae47/sites.jsonl)

SD 第二段入口使用首段写后 RAM 版本 111183，第二次写入发布版本 170159。第二段在 883.80 秒写入，较 `2d082383` 的 877.49 秒晚 6.31 秒，约 0.72%。达到 877 秒量级，计时受共享负载波动影响。观察到第二次写入后发 TERM，程序受控退出 124，双臂包装器退出 0。 [SD 计时](../../.worktree/isla-load-native3-20261129/artifacts/remote-verify/sd-timings.json) · [历史基点](result-segment-growth2.md#sd-复验)

### 本机补测

本机短档以 `-T 32` 和 330／360 秒检查候选进度。第一段于 208.01 秒从 RAM 读出 4 字节，208.70 秒进入第二段。两事件前无目标查询。保留短档现场后取消该项，继续同一节点的 LOAD／SD 并发复验。长档程序／外限为 LOAD 600／630 秒、SD 1200／1260 秒。 [短档日志](../../.worktree/isla-load-native3-20261129/artifacts/input-native3-local-verify/7cc8ae47/raw.log) · [长档调度](../../.worktree/isla-load-native3-20261129/artifacts/sched-local/queue-status.json)

本机长档中，LOAD `n=2` 首段在 230.59 秒读出 4 字节，231.37 秒进入第二段。两段读侧 PMP 分别用 10.095 和 25.961 秒，段间比值为 **2.57**。第二段完成五笔 PTE、页表返回和读侧 PMP。到限前推进到 `checked_mem_read@6` 内的宽度投影，程序退出时记录 29 个待经求解器重放的候选。从首片 `@94` 开始到程序停止，探针记录的原生检查为 0。第二段 RAM 读取、`n=2` 单片和整组 `@277` 均未到达。已到达 `n=1` 单片 `@277`，时刻为 79.60 秒。 [LOAD 计时](../../.worktree/isla-load-native3-20261129/artifacts/local-verify-load-timings.json) · [LOAD 原始日志](../../.worktree/isla-load-native3-20261129/artifacts/input-native3-verify-local/load/7cc8ae47/raw.log)

SD `n=2` 首次和第二次 RAM 写入分别在 192.18 和 **500.44 秒**，第二段入口沿用首段写后的 RAM 版本 111185，第二次实写发布版本 170164。第二段写入后主动发 TERM，两次写入前原生检查为 0。500.44 秒满足 877 秒量级的预算，历史基点 877.49 秒来自 4090。计时差异包含节点和共享负载影响。 [SD 计时](../../.worktree/isla-load-native3-20261129/artifacts/local-verify-sd-timings.json) · [同配置的历史基点](result-segment-growth2.md#sd-复验)

| 本机候选 `7cc8ae47` 的 `n=2` | 首段 | 第二段 |
| --- | ---: | ---: |
| LOAD 段入口 | 79.61 秒 | 231.37 秒 |
| LOAD 段入口至页表返回 | 62.72 秒 | 124.61 秒 |
| LOAD 读侧 PMP | 10.095 秒 | 25.961 秒 |
| LOAD 实际 RAM 读出 | 230.59 秒 | 到限未达 |
| SD 实际 RAM 写入 | 192.18 秒 | 500.44 秒 |
