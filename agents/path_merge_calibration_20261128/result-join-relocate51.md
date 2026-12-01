# 汇合点后移、终止臂与符号断言

M1–M3 的 15 个定向场景全部通过，共 180 格。提前返回可以在函数出口合并，显式退出、不返回调用和未捕获异常能独立交付，其余正常臂共享尾段。不同寄存器引用及联合载荷在解引用后可以合并。另行指定的组合场景仍有寄存器读事件缺失，本任务未达到整体交付条件。

## 实现与适用范围

工作分支为 `perf/join-relocate51-20261201`，isarch 基线为 `d77c384c`。正式运行器与场景的原提交 `6db9e1af`、`d0ce68b2` 均在提交历史中。以下行号以分支头 `402a61ae` 为准。

- `0a237968` 复用 `isla-lib/src/executor/region_merge.rs:2343` 的普通执行交付和带守卫出口。真正终止的臂不再阻止其他臂进入公共续接。对没有普通后支配点的全终止形状允许使用函数出口。原有异常过滤、严格顺序和真实无出口循环仍按原约束处理。嵌套两层提前返回及另一臂调用后返回使用正式测试分支的场景。
- `78a6d8df` 修复直接符号断言，见下一节。
- `402a61ae` 在 `isla-lib/src/ir/regions.rs:878` 按类型识别引用及含引用的联合载荷，在第 917、940 行根据后支配关系和后续读取移动闭合无环区域的结束位置。采用后移方案，是因为引用仍有效时可以沿用普通执行已有的寄存器读写和事件记录。复制、别名与调用均参与分析。收集器仍可见、IR 已不再读取的局部槽可用已有的带守卫值保存。新增 `values/scoped-register-reference-read`。不按函数或寄存器名识别场景。
- 旧的独立引用拒绝场景更新为成功合并。正式 M1–M3 场景只移除已通过的已知缺口登记。逐输入值、事件、失败归属以及正式组合场景的期望均保留。NoJoin、RegionEscaped、IncompatibleState、UnionPayload 的上述实例得到处理；四类拒绝在任意程序中的消除未获证明。

## 直接断言的逐输入结果

旧版普通执行有同一缺陷。`isla-lib/src/primop.rs:390` 的 `pessimistic_assert` 用临时谓词查询断言能否为假。有反例便返回 AssertionFailure，失败检查点却只有进入该臂的约束。因此在 x=0 臂执行 assert(y != 0) 时，失败叶同时覆盖了 y=0 和 y=1。

`isla-lib/src/executor.rs:3256` 在启用失败观测时分流，`isla-lib/src/executor/region_engine.rs:150` 分别保存失败守卫和正常续行的成功守卫，区域内复用错误臂缓存及认证。`assertion-with-normal-join` 的 8 组输入逐一匹配：只有 (0,0) 进入失败叶，(0,1) 正常返回 out=0x01、A=0xA1，x=1、2、3 的六组输入均正常。B64/B129、default/long、off/recursive/flat 的全部 12 格通过。

`src/property/paths.rs:107` 的 property 路径观测会启用该分流，所以 off 和合并模式都受到修复。常规 isarch clause 未开启此观测，仍按原有悲观断言语义处理；本修改没有重算或认证全部历史 clause 结果。曾用 property 的失败叶枚举逐输入结论时，需要按修复后的分支复核。

## 尚未通过的组合场景

正式基线中 `early-return-guarded-reference-format` 的通用合并模式在 `isla-lib/src/primop_util/merge_terms.rs:17` 的排序推断中触发第 35 行的 unreachable，退出 101。候选上同一场景未再崩溃。off 的 4 格均通过（9 条路径）。通用合并配置均产生 1 条路径，long 配置均产生 5 条。8 个合并格仍全部 FAIL。

具体反例是 (x,y,v)=(0,0,0)。off 依次写 R、S、S，随后读 S、R；通用合并只记录三次写，long 只保留读 R。该输入的返回值和寄存器终值一致，访问轨迹有可观察差异。另有格式化操作数重试。日志见 `output/join-relocate51-20261201/matrix-integrated/matrix-5.log` 第 125–169 行。未放宽事件、路径或重试期望。仍需修复推测执行中的读事件保存，并核对格式化及下标消费；该场景避开了原崩溃点，通用排序函数的部分匹配仍存在。

## 验证与证据

以下相对路径以根仓为起点。产物目录为 `output/join-relocate51-20261201/`。定向回归为 `draft2/results.json`。正式场景合入前的既有矩阵为 `matrix/results.json`，1,848 格全部通过。最终库测试使用 `cargo test -p isla-lib -- --skip i128_to_i64`，退出成功，见 `final-build-test/run.log`。已运行 `cargo fmt --all` 和 `git diff --check`。

09:00–09:20 用户配额耗尽，首次构建调度以 125 结束，该次记录不计入验收。释放空间后重建并重新记录红测、候选结果和库测试。后续在工作树内共用一份 cargo target，探针日志流式 gzip。正式集成矩阵的第 3 分片在中午被调度终止，不能将缺失的格子算作通过。冻结对照和矩阵明细见下。

集成后实际取得 1,824/2,184 格，1,684 PASS、60 XFAIL、80 FAIL，另外 360 格缺少分片汇总。相对正式基线已有 88 格 XFAIL 转 PASS（另有断言 12 格 FAIL 转 PASS），新增作用域场景 12 格 PASS。原有 PASS 变 FAIL 的 48 格报告的是 30 秒外限；正式运行未成功复验这些格。其余失败包括原有符号字符串谓词、cycle count 以及上文的组合场景。每格状态及路径变化见 `matrix-integrated/changes.tsv`，原始行见 `matrix-integrated/partial-results.json`。

探针均由 scheduler 同机同时比较 isarch 与候选，双方均用 -T 32。120 秒档 RIVVTYPE 完成时间 87→85 秒，UnknownFiniteDomain 均为 12，RetryOperand 均为 336。VSXSEGTYPE 双方到限，UnknownFiniteDomain 均为 32，IncompatibleState 均为 28，RetryOperand 均为 320，ProgramStopped 192→174。AMO 双方到限，ProgramStopped 201→207。CSRImm 首轮被外限终止，另在 4090 重试。冻结 SD 和 LOAD 程序限时 600 秒；LOAD 被外限终止，两边的压缩日志均为 0 字节。冻结性能“不变慢”未通过验收。调度与日志分别见 `final-probes/` 和 `csr-retry/`。

4090 上直接读取完整压缩日志的最终统计：CSRImm 两侧均到限，耗时 130→131 秒，UnknownFiniteDomain 66,661→61,131，UnknownDeferredMode 35,712→35,576，ProgramStopped 5,507→6,433，StateEffect 1,353→1,353。冻结 SD 两侧均到限，耗时均为 609 秒，ProgramStopped 均为 11，未得到完整求解耗时。
