# 路径合并拒绝与成功对照回归

新增 20 对、共 40 个最小 Sail 场景。首次正式矩阵有 39 个场景通过全部 12 格，包括全部 20 个成功对照。每个 `-merges` 对照固定为一条正常路径、公共尾段 `finish` 执行一次，以及目标拒绝计数为零。零字节写是已定位的执行缺陷。在顺序 RAM 上，推演正确报出 `StateEffect/ZeroByteWrite`，普通执行在回放该写入时 panic，关闭合并也能独立复现。夹具保留零字节写应不改变任何字节的期望，按 FAIL 运行。

用原有通用与长跑配置对照。只有配置的现有行为不同才显式登记长跑期望。缺省下能直接触发的场景优先保留最小负载。catalog 中可汇合的例子登记零次拒绝，并另用不同寄存器引用触发 `IncompatibleState`、`UnionPayload` 和下标重试。新增目录及运行器说明如下。 [成对场景](../../.worktree/isla-failure-scenarios44-20261201/test/path-merge/scenarios/merge-failures/) · [运行器说明](../../.worktree/isla-failure-scenarios44-20261201/test/path-merge/README.md)

## catalog 更正

- Sail 的 `undefined : bits(8)` 产生符号值，另一臂写入定宽值后仍可汇合。相同构造子的异宽位向量也能汇合。不同的活跃寄存器引用产生 `IncompatibleState`，放入同一 `P` 后产生 `UnionPayload`。这两例都在公共续点按引用分成两组。
- 正常范围的符号位向量下标、顺序 RAM 的符号地址、带守卫的读写宽各能在公共续点合为一组，所列 `RetryOperand` 子原因均为零。改用向量选择两种寄存器引用时，通用配置产生 `Index`，拆片并重新汇合。长跑配置的同一站点产生 `UnknownDeferredMode` 并整区域回放。
- property 场景的全局状态配置缺省关闭，同深度 `(*ref R)` 写可以汇合。isarch 主入口启用全局状态记录，同一 `Loc::Addr` 的执行检查会拒绝。场景保持 property 缺省配置。 [入口配置对照](../../.worktree/isla-failure-scenarios44-20261201/test/path-merge/README.md) · [间接写检查](../../.worktree/isla-failure-scenarios44-20261201/isla-lib/src/executor.rs#L1062)
- 一臂直接 `exit` 会进入推演，执行时产生 `Exit`。有可固化的内层汇合时，仍以 `Exit` 结束该区域并保留前缀。调用不返回的 `halt` 或无条件抛异常的函数时，调用站点报 `RegionEscaped`。可能抛异常的函数内先遇到 `Arbitrary`，调用方的异常检查在普通执行中处理，`ExceptionCheck` 为零。
- 格式化已受守卫约束的符号值在通用配置内可完成。长跑配置的延后认证遇到 `UnknownDeferredMode` 并固化前缀。格式化动态位宽的例子在通用配置报 `RetryOperand/Scalar`，拆片后汇合，长跑配置报 `UnknownFiniteDomain` 并回放。断言示例的条件在错误臂内恒假，通用配置直接交付失败叶，长跑配置在出口认证时报 `SymbolicAssertion` 后回放。
- 拒绝位置用 Sail 生成的 IR 指令序号表示。每条拒绝按事件 ID 去重，避免把固化与向父区域传播计成两次。形状文件固定所有正常及错误路径的输入组，配置专用形状只覆盖长跑合并。检查逐输入返回值、后态及事件，随后比较合并与 off 的逐输入结果。Sail 采用降序向量，下标 0 取向量字面量右端。首轮按正序写入的 0／1 期望已按 Sail 的索引规则纠正。

## 逐对场景

每行对照都保留原场景触发点以外的 Sail 逻辑。路径数只计正常完成，有错误终态时另外列出。尾段次数按 Sail 的可达分组固定，即表中的正常组数。所有正常路径均返回布尔性质 `true`。

| 场景与对照 | 原场景触发条件、拒绝及处理 | 写死的路径与逐输入结果 | 对照改动及规格 | 实测（原／对照） |
| --- | --- | --- | --- | --- |
| `live-undefined-value` / `live-undefined-value-merges` | x=0 保留符号初值，x=1 写 0x12。 `IncompatibleState=0` | off 两组，合并一组。异或自身得到 0，另一输入为 0x12 | 初值换成 0。off 两组，逐输入值相同 | 12 PASS ／ 12 PASS |
| `distinct-register-references` / `distinct-register-references-merges` | 不同活跃引用，`IncompatibleState` 在 `prop@16` 一次，汇合分组 | off／合并两组。先写 R=0xA1、S=0xB2，x=0 读 R，x=1 读 S | 两臂选 R。off 两组，均读回 0xA1 | 12 PASS ／ 12 PASS |
| `union-payload-width` / `union-payload-width-merges` | `P` 携带 8／16 位载荷，`UnionPayload=0` | off 两组，合并一组。低八位分别为 0x12／0x34 | 第二臂载荷改成 8 位。off 两组，投影值相同 | 12 PASS ／ 12 PASS |
| `union-register-reference` / `union-register-reference-merges` | `P` 携带不同引用，`UnionPayload` 在 `prop@16` 一次，汇合分组 | off／合并两组。初始化 R、S 后按 x 各读对应寄存器，返回 0xA1／0xB2 | 两臂的 `P` 都带 R。off 两组，两输入均读 R | 12 PASS ／ 12 PASS |
| `branch-cycle-effect` / `branch-cycle-effect-merges` | x=1 推进周期，`StateEffect/static_primitive` 在 `prop@11` 一次，回滚 | off／合并各两组。周期后态为 0／1 | 周期原语换为空操作。off 两组，两输入均为 0 | 12 PASS ／ 12 PASS |
| `zero-byte-store` / `zero-byte-store-merges` | x=1 写零字节，`StateEffect/ZeroByteWrite` 在 `prop@22` 一次后回滚。普通执行 panic | 规格为两组，返回 x。x=0 向 0x1000 写入 0xA1，x=1 无字节写入。原场景全 12 格 FAIL | x=1 改写一字节 0xB2。off 两组，各写一次并返回 x | 12 FAIL ／ 12 PASS |
| `indirect-register-write` / `indirect-register-write-merges` | x=1 通过引用写 R。property 缺省 `StateEffect/IndirectWriteDepth=0` | off 两组，合并一组。各先写 R=0、再写 0xA1／0xB2，并读回相应值 | 间接写换成直接写。off 两组，事件及寄存器值相同 | 12 PASS ／ 12 PASS |
| `symbolic-vector-index` / `symbolic-vector-index-merges` | x=1 用 y 下标，`RetryOperand/Index=0` | off 按 x 两组，合并一组。x=0 返回 0xC3，x=1 按 y 返回 0xB2／0xA1 | 下标固定为 0。off 按 x 两组，x=1 返回 0xB2 | 12 PASS ／ 12 PASS |
| `symbolic-register-reference-index` / `symbolic-register-reference-index-merges` | x=1 用 y 选引用。通用 `RetryOperand/Index` 在 `prop@37` 一次，局部拆片后重合。长跑同站点 `UnknownDeferredMode` 一次，整区域回放 | off 和长跑合并为 x=0、x=1/y=0、x=1/y=1 三组。通用合并一组。x=0 无读并返回 0xC3，x=1 分别读回 R=0xA1／S=0xB2 | 下标固定为 0。off 按 x 两组，x=1 总是读 R | 12 PASS ／ 12 PASS |
| `symbolic-read-width` / `symbolic-read-width-merges` | x=1 按 y 读取 1／2 字节，`RetryOperand/ReadWidth=0` | off 三组，合并一组。先写 0xB2A1，x=1 读 0xA1 或 0xB2A1，低字节均为 0xA1 | 读宽固定 1。off 保留宽度选择的三组，x=1 仅读 0xA1 | 12 PASS ／ 12 PASS |
| `symbolic-read-address` / `symbolic-read-address-merges` | x=1 按 y 读 0x1000／0x1001，`RetryOperand/Address=0` | off 按 x 两组，合并一组。初始化后按地址读 0xA1／0xB2。x=0 只初始化 RAM | 地址固定为 0x1000。off 两组，x=1 仅读 0xA1 | 12 PASS ／ 12 PASS |
| `symbolic-write-width` / `symbolic-write-width-merges` | x=1 按 y 写入 1／2 字节，`RetryOperand/WriteWidth=0` | off 三组，合并一组。x=0 无写，x=1 写 0xA1／0xB2A1，返回 x | 宽度固定 1。off 按 x 两组，x=1 写 0xA1 | 12 PASS ／ 12 PASS |
| `direct-exit-branch` / `direct-exit-branch-merges` | x=1 直接退出，`NoJoin=0`，`Exit` 在 `prop@16` 一次并回滚 | off／合并均为 x=0 正常 0xA1，x=1 退出、后态为 0 | 退出换为空操作。两组 off 均完成，写回 0xA1／0xB2 | 12 PASS ／ 12 PASS |
| `nonreturning-call` / `nonreturning-call-merges` | x=1 调用 halt，`RegionEscaped` 在 `prop@16` 一次并回滚 | off／合并均为 x=0 正常 0xA1，x=1 退出、后态为 0 | halt 返回 unit。两组 off 均完成，写回 0xA1／0xB2 | 12 PASS ／ 12 PASS |
| `exception-check-after-call` / `exception-check-after-call-merges` | `ExceptionCheck=0`，`Arbitrary` 在 `maybe@16` 一次并回滚 | off／合并均为 x=0 正常 0xA1，x=1 留下 E(0xE1) 及后态 0 | maybe 正常返回。两组 off 均完成，写回 0xA1／0xB2 | 12 PASS ／ 12 PASS |
| `arbitrary-exception-return` / `arbitrary-exception-return-merges` | x=1 调用无条件抛出函数，`Arbitrary=0`，`RegionEscaped` 在 `prop@16` 一次并回滚 | off／合并均为 x=0 正常 0xA1，x=1 留下 E(0xE1) 及后态 0 | 抛出函数改为返回 unit。两组 off 均完成，写回 0xA1／0xB2 | 12 PASS ／ 12 PASS |
| `exit-after-inner-join` / `exit-after-inner-join-merges` | x=1 的内层汇合后退出，`Exit` 在 `prop@31` 一次，只固化前缀并回放退出点 | x=0 正常 0xA1。off 对 x=1 保留两个退出叶，合并为一个退出叶。后态仍按 y 为 0xB2／0xC3 | 退出改为返回已选值。三个 off 分组均完成 | 12 PASS ／ 12 PASS |
| `symbolic-assertion-in-arm` / `symbolic-assertion-in-arm-merges` | y 加其反码恒为 1。通用交付断言错误叶，拒绝为零。长跑在 `prop@16` 出口认证触发 `SymbolicAssertion` 一次并回放 | x=0 正常 0xA1，x=1 保留断言失败和后态 0。每个终态各一组 | 将断言条件改为 true。两组 off 正常完成，写回 0xA1／0xB2 | 12 PASS ／ 12 PASS |
| `deferred-symbolic-format` / `deferred-symbolic-format-merges` | 在内层汇合后格式化 x。通用拒绝为零，长跑在 `prop@30` 报一次 `UnknownDeferredMode` 并保留已合并前缀 | off 三组，通用合并一组，长跑按 x 两组。x=0 按 y 得 0x11／0x22，x=1 得 0x33 | 格式化常量 0。off 三组，逐输入值相同 | 12 PASS ／ 12 PASS |
| `incomplete-format-domain` / `incomplete-format-domain-merges` | 具体格式化 12／13 位零。通用在 `prop@36` 报 `RetryOperand/Scalar` 一次，拆片后汇合。长跑在同站点报 `UnknownFiniteDomain` 一次，整区域回放 | off 三组，通用合并一组，长跑保留三组。x=0 返回 0xA1，x=1 按 y 返回 0xB2／0xC3 | 格式化常量十二位零。off 两组，x=1 统一返回 0xB2 | 12 PASS ／ 12 PASS |

## 验证与提交

验证进行中。基于 Isla `a316974b`，用 Sail 0.20.1（`446fb477`）按场景生成 IR，复用官方 Z3。B64／B129、通用／长跑、off／recursive／flat 均纳入同一矩阵。完整矩阵分片调用上层 `make -C … test-path-merge`，每次 property 使用运行器固定的 `-T 2` 和单命令 30 秒外限。长任务通过共享 scheduler 在持有私有工作树和本机构建产物的节点执行。库测试使用缺省并发，保留 `--skip i128_to_i64`。 [调度队列](../../output/formal-2h35-20261201/scheduler/queue-status.json)
