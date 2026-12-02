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

## 第二轮：从 isarch 入口复现

上一轮对既有 clause 的归因需要更正。基线 `402a61ae` 的 `src/isarch_main.rs:709` 默认把 solve-state 函数体中的标准 Sail assert 改写成条件跳转与失败出口（`isla-lib/src/ir.rs:1722`）。一般输入不会经过 `pessimistic_assert`；直接绑定断言原语的 IR 则会经过。两种形状的缺陷不同。

新增最小 Sail 指令 CHECK 与 DIRECT。两者都检查一位输入 y 非零。CHECK 使用普通 Sail 语法，DIRECT 直接绑定悲观断言原语。基线通过真实 isarch CLI 的 12 次调用，逐一比较自由输入和固定编码 y=0、1，并显式切换 off 与合并模式。自由输入的目标是 1 个正常叶、1 个断言失败叶。CHECK 的 off 已达到目标，合并模式为 (1,0)，保留了正常叶却漏记失败叶。DIRECT 两种模式都是 (0,1)，丢失了本应正常的 y=1。固定 y 的八次调用均按预期结束。此红测区分了按单个输入运行与用一个符号输入覆盖全部可能值。

### 第二轮：48 格外限复验

沿用上一轮的 property 二进制，单进程按场景串行运行，产物写本机内存盘，每个子进程外限 100 秒。按场景、位宽、配置、模式四列与原差异表交叉核对，原来的 48 个外限失败全部转为 PASS；10 个涉及场景的全部 120 格也通过。复验支持上一轮为运行环境超时的判断。逐格证据为 `output/join-relocate51-20261201/r2-evidence/retry48.json.gz`。第一次在数据盘启动 scheduler 的控制器以 125 退出，以上结果来自重新调度的成功运行。

## 第二轮：断言分流与寄存器读取

真实 isarch CLI 的 CHECK、DIRECT 两种编码在修复后均通过 12 项检查。off 和合并模式下，自由输入产生一个正常叶、一个失败叶；固定 y=0 只有失败叶，固定 y=1 只有正常叶。对 DIRECT 自由输入的路径缓存另外用 Z3 逐叶重放：正常叶上 y=0 UNSAT、y=1 SAT；失败叶上 y=0 SAT、y=1 UNSAT。失败交付守卫取反也为 UNSAT。阶段提交原为 `8408197c`，同步主线后为 `439203ff`。查询统计、失败来源和共同尾段的处理在 `b4888446`。证据见 [CLI 绿测](../../output/join-relocate51-20261201/r2-evidence/assert-green.log.gz) 和 [缓存重放](../../output/join-relocate51-20261201/r2-evidence/guard.jsonl)。

组合场景的漏读来自 `isla-lib/src/executor/region_merge.rs:260`。原实现对同一寄存器前态只登记一次；遇到写后读或重复读时，提前返回也跳过了实际读取事件。`1f834969` 单独记录实际读取序号，互斥臂汇合时取各位置的最大序号，共同尾段继承该序号。`early-return-guarded-reference-format` 的 B64/B129、default/long、recursive/flat 共 8 个合并格全部 PASS，各 1 条正常路径；4 个 off 格各 9 条，均 PASS。每格核对 16 组输入。原反例 (0,0,0) 的写 R、S、S 后读 S、R，选中同一寄存器两次的输入也保留两次读取。没有修改此场景的期望或标记。符号向量下标与格式化消费来自 value-split51 的原提交；同步基点 `2a745675` 保留了两个正式测试提交及主线 `281b06ac`。合并运行器时保留主线对各轮普通断言读取数的检验。详见 [组合场景逐格结果](../../output/join-relocate51-20261201/r2-evidence/x1.json.gz)。

## 第二轮：四个真实 clause 的 120 秒对照

基线为第一轮交付版 `402a61ae`，候选只含本轮第一阶段断言修复。4090 同机同时，每侧 -T 32，程序限时 120 秒。全部按程序限时收尾并生成缓存。表中分别为正常叶、执行错误叶。错误均为 Sail 断言。每侧的全部缓存叶已用实际的 B129 和 Z3 5.4 独立重放。

| clause | 修复前 正常／错误 | 修复后 正常／错误 | 缓存重放 |
| --- | ---: | ---: | --- |
| VLSEGTYPE | 0／24 | 0／24 | 两侧各 24 叶可满足 |
| VSSEGTYPE | 0／24 | 0／24 | 两侧各 24 叶可满足 |
| VFWMACCBF16_VF | 3／1 | 3／1 | 两侧各 4 叶可满足 |
| VVTYPE | 173／4 | 101／4 | 分别 177、105 叶可满足 |

每侧全部 53 个错误检查点上，加入失败位置所用交付守卫的反面均为 UNSAT。四组都是标准 Sail 断言转换后的分支。这四组在该时间窗内没有新增错误叶；VVTYPE 候选比基线少得到 72 个正常终态，双方都有未完成路径，不能从这个数推断正常输入消失。普通 isarch 的标准断言和直接绑定原语的 IR 须分别评价。历史全库的正常域与错误域尚未逐输入重算。初次诊断尝试使用 B64、再一次链接到旧系统 Z3，均未计入；以独立重放文件 `*-guards.jsonl.gz` 为准。[现场压缩日志、两侧 manifest 摘要和逐叶重放](../../output/join-relocate51-20261201/r2-evidence/clause120/)

## 第二轮：完整矩阵，基于主线 281b06ac

在同一工作树先构建一次 B64 和 B129，然后 184 个 Sail 场景复用这对 property，逐场运行正式 Makefile 入口。所有 2,208 格均有结果，2,156 PASS、40 XFAIL、12 FAIL。对照 merge-tests53 正式基线的 2,172 格：原 PASS 的 1,944 格全部保持；148 格由 XFAIL 转 PASS，28 格由 FAIL 转 PASS。剩余 XFAIL 为周期、分支公告、调用中的间接写以及两个零字节存储场景；剩余 FAIL 全部来自并行 effects51 负责的 guarded-cycle-count-progress。新增的三个场景共 36 格全过。M1–M3、符号断言和指定组合场景全过。[逐格结果](../../output/join-relocate51-20261201/r2-evidence/grid-final-results.json.gz) · [与正式基线逐格对照](../../output/join-relocate51-20261201/r2-evidence/grid-final-comparison.tsv.gz)

进一步沿检查点的 SMT 定义追到 Sail 原条件：VLSEGTYPE、VSSEGTYPE 的 24+24 个错误叶分别到达 vext_mem_insts.sail 第 96、238 行的 EMUL 上界比较；VFWMACCBF16_VF 的 1 个错误叶到达 zvfbfwma_insts.sail 第 80 行的加宽 LMUL 上界；VVTYPE 的 4 个错误叶中，2 个到达 vext_control.sail 第 353 行的寄存器组末端上界，2 个到达第 354 行的对齐判定。两侧每个错误检查点加回对应的正向原条件均为 UNSAT。源位置以生成 IR 的 Sail-RISC-V 提交 `2edce019` 为准。[对照缓存中逐叶的源位置、表达式及证明](../../output/join-relocate51-20261201/r2-evidence/clause120/) · [重放程序](../../output/join-relocate51-20261201/r2-evidence/source_guard.rs)

基于 `084beb2f` 的版本 `13565782` 通过库测试（1,628 通过、0 失败、28 忽略，命令过滤既定 3 项）。未知求解结果的用例现在使用真实的 129 位有符号位串到 i128 的范围义务，仍验证出口回滚、逐路径丢弃以及原因计数；符号断言用例验证分流后的可满足覆盖。放宽事件顺序的寄存器测试验证两个互斥臂分别读取刚写入的值和前态。同版本 release 的 12 项 isarch CLI 检查再次全部通过。矩阵中原 PASS 的格只有 prefix-kept-after-midregion-failure 的 8 个合并格改变正常路径数（2→1）：并行的符号字符串实现让外层也能汇合，四组输入的输出和内外两次汇合记录都通过检查。[库测试](../../output/join-relocate51-20261201/r2-evidence/latest-lib-084.log.gz) · [构建和 CLI 测试](../../output/join-relocate51-20261201/r2-evidence/latest-binaries-084.log.gz)

对正常叶另作反向检查。VFWMACCBF16_VF 两侧各 3 个正常叶均留下了第 80 行的符号比较；在该比较的事件守卫下加上比较为假，两侧均为 3 次 UNSAT。VVTYPE 的基线有 7 个正常叶留下了第 353、354 行的两项比较，候选有 3 个，分别 14 次、6 次 UNSAT。其余正常叶未在迹中留有这两处的符号比较，记录为未观测；已验证它们各自的完整检查点都可满足。VLSEGTYPE 和 VSSEGTYPE 均未在窗口内交付正常叶。[正常叶源谓词重放](../../output/join-relocate51-20261201/r2-evidence/normal_guard.rs)

## 第二轮：冻结 600 秒，基于 084beb2f

在 4090 同机同时启动同一算例的基线和候选，各 -T 32；四份日志均非空，共 1,862 条有效记录。两侧均到 600 秒程序限时。SD 两侧完整交付相同的 5 个根区域，逐个为 229,902、44,505、46,139、370,034、1,005,510 步，合并成功计数 56,012→57,296。LOAD 同样交付 5 个相同根区域，依次 229,865、44,103、44,321、364,022、1,002,634 步，小区域合并成功计数 60,101→53,564（−10.9%）。同一窗口内 SD 推进量相近，LOAD 的已完成根区域一致，但小区域计数偏低，需在最新主线对照时再看耗时。四侧均无完整求解终态。[现场日志、运行元数据与逐区域统计](../../output/join-relocate51-20261201/r2-evidence/frozen/)

### 同步 effects51 后的版本与构建核查

`93ea3c22` 已包含共享测试的两个原提交及状态更新实现。七个本任务提交直接 rebase 到它上方的下标、格式化消费提交 `fc09dd6d`、`bc9d99b1`，后两项与前一版 value-split51 实现的补丁相同。工作分支目前是 `6c6bc00f`。未重复应用共享测试，未修改组合场景期望。

中间版本 `be287bfe` 的 release 复验出现与未修基线完全相同的三个失败。构建日志显示在同一 target 内先构建主线再构建候选时，候选只重建了外层二进制，未重建修改过的 isla-lib；该份候选二进制缺少之前正确 release 中的 split_assertion 符号。已撤回这次构建作为验收证据的资格。两侧仍只使用工作树内一份 target，切换源码前清空 release 产物，各自从头构建和检查 CLI。[发生误复用的构建与测试日志](../../output/join-relocate51-20261201/r2-evidence/e7-mixed-build.log.gz)

对 VVTYPE 交换两侧启动次序，在相同版本、配置和 120 秒窗口重跑，正常／错误叶为 130／4 → 143／4。两轮的正常终态数量变化方向相反，错误叶数和原条件检查一致。四项通用拒绝计数另见 084beb2f 对照。CSRImm 的 UnknownFiniteDomain 为 43,422→0，UnknownDeferredMode 为 32,998→317；RIVVTYPE 的两类拒绝分别保持 12 和 336。VSXSEGTYPE 的 IncompatibleState 维持 12，UnknownFiniteDomain 维持 32，RetryOperand 为 311→310；AMO 只有 ProgramStopped 191→190。全部按时间窗汇报。[VVTYPE 复验](../../output/join-relocate51-20261201/r2-evidence/vv-recheck/) · [四项完整拒绝计数](../../output/join-relocate51-20261201/r2-evidence/reject-final/counts.json)

`6c6bc00f` 的清洁 release 构建在日志中分别显示了主线和本工作树的 isla-lib 编译，实际 isarch 的 12 项断言检查全部通过。正式矩阵已经产出的三个指定场景均为 12/12 PASS。按 `93ea3c22` 的 28 个已知 FAIL 精确交叉，断言 12、格式化位串比较 12、组合场景 4 全部转绿，组合场景余下 4 个已知缺口合并格也全部转绿。`56b6f7fd` 的源码树与 `93ea3c22` 完全相同，使用前者已有的 2,232 格逐格结果作对照。最终版参考位置为 `src/isarch_main.rs:712` 的标准断言改写、`isla-lib/src/ir.rs:1746` 的真假选择、`isla-lib/src/executor.rs:3269` 和 `isla-lib/src/executor/region_engine.rs:150` 的直接原语分流，以及同文件第 79、99 行的区域失败交付。前态与实际访问的区分在 `isla-lib/src/executor/region_merge.rs:260`。[构建及 CLI](../../output/join-relocate51-20261201/r2-evidence/clean93-build-cli.log.gz) · [三个正式场景的 36 格](../../output/join-relocate51-20261201/r2-evidence/three-cases-93.json.gz)

## 93ea3c22 上的正式验收

`6c6bc00f` 的 187 个场景、2,244 格全部 PASS，无缺格。原有 2,056 个 PASS 全保持，148 个 XFAIL、28 个 FAIL 全部转为 PASS，新增的作用域引用场景另有 12 个 PASS。旧 PASS 中只有格式化前缀场景 8 个合并格的正常路径数发生预期变化（2→1）。所有场景复用同一对 property 二进制，场景配置按官方 Makefile 运行。[全矩阵](../../output/join-relocate51-20261201/r2-evidence/grid93-results.json.gz) · [逐格对照](../../output/join-relocate51-20261201/r2-evidence/grid93-comparison.tsv.gz)

另外重放五个场景的逐输入终态、寄存器值和原始访问迹，共 456 条记录，包括正式目录中三个调用 assert 的场景。每种位宽和配置下均对照 off、recursive、flat。直接断言的八组输入中，只有 (0,0) 失败，(0,1) 正常并保留 A=0xa1 和 out_value=0x01，其余六组正常。组合场景的反例 (0,0,0) 在三种模式均依次写 R、S、S，再读 S、R。[逐输入实际结果](../../output/join-relocate51-20261201/r2-evidence/grid93-concrete.json.gz)

缺省并发的库回归通过，1,632 通过、0 失败、28 忽略，按简报过滤 3 项；另外 3 项文档测试通过。`cargo fmt --all --check`、`git diff --check` 均通过。[库回归](../../output/join-relocate51-20261201/r2-evidence/lib93.log.gz)

4090 被另一调度主控持续占用；两个尚未启动的冻结项已取消，改由本机 scheduler 运行，取同一算例两侧同机同时的 600 秒窗口。每侧 -T 32，程序限时 600 秒，单组外限 685 秒。此处只计实际启动并留下日志的运行。

本机同窗对照的四个进程均正常写出结果，共 2,444 行诊断。SD 的五个完整根区域与主线逐一相同，第五个完成时间 233.41→235.53 秒，小区域合并成功数 120,041→119,062（−0.82%）。LOAD 的五个根区域也逐一相同，第五个完成时间 231.39→232.02 秒，小区域合并成功数 116,149→117,581（+1.23%）；前四个 LOAD 区域候选均提前约 0.8–0.9 秒。双方同一算例的进程启动相差不到 1 毫秒。600 秒内均未完成整条指令。为核对 SD 的小幅差异，另行交换双侧启动次序并单独运行一组，不同时运行本任务的 LOAD。[逐阶段墙钟及计数](../../output/join-relocate51-20261201/r2-evidence/frozen93-local/comparison.json)

### 最终版本的真实 clause

在本机以 `93ea3c22 → 6c6bc00f` 对照，仍用同一 IR、配置、-T 32 与 120 秒窗口。正常／错误叶分别为 VLSEGTYPE 0／24 → 0／24，VSSEGTYPE 0／24 → 0／24，VFWMACCBF16_VF 4／1 → 4／1，VVTYPE 217／4 → 223／4。四条指令的错误叶数量均未变化。VVTYPE 首次随探针的 35 秒缓存诊断只读完两侧各 51、54 个检查点，单独重放的结果另记。[最终版本运行元数据与压缩日志](../../output/join-relocate51-20261201/r2-evidence/clause93-local/)

通用 120 秒探针中 CSRImm 主线到限时有 354 个正常叶，候选约 119 秒完整结束，有 491 个正常叶，双方执行错误为零。其 UnknownFiniteDomain 拒绝 43,757→0，UnknownDeferredMode 25,069→318，StateEffect 1,238→1,431，ProgramStopped 5,072→0。RIVVTYPE 的 UnknownFiniteDomain、RetryOperand 和 ProgramStopped 分别维持 12、336 和 2。VSXSEGTYPE 的 IncompatibleState、UnknownFiniteDomain、RetryOperand 分别维持 28、32、320，ProgramStopped 191→175。AMO 只出现 ProgramStopped，340→354。数值包含同时集成的符号值消费实现。[完整拒绝计数](../../output/join-relocate51-20261201/r2-evidence/rejects93-local/counts.json)

最终四个 clause 的独立复验已覆盖全部缓存叶。每侧的 53 个错误叶均为 SAT，加入原 Sail 比较为真均为 UNSAT，加入相反交付守卫也均为 UNSAT。全部正常叶的完整检查点也为 SAT。VFWMACCBF16_VF 双侧各有 4 个正常叶直接保留该处的符号比较，均排除了其反面；VVTYPE 的基线有 4 个正常叶、候选有 6 个正常叶可重放两项源比较，分别 8 次、12 次 UNSAT。其余正常叶未观测到相应符号比较。[逐叶证明，文件名以 complete-guards 结尾](../../output/join-relocate51-20261201/r2-evidence/clause93-local/) · [重放程序](../../output/join-relocate51-20261201/r2-evidence/verify-both.rs)

第二组 SD 交换启动次序并单独运行，五个区域的步数仍然相同，第五个完成时间 232.93→244.46 秒，小区域成功数 111,719→110,794（−0.83%）。这次和上次均有小幅延迟。读取序号表此前在复制每个推测访问记录时整表复制，汇合时还会逐项遍历两臂；后续试验让未变的计数表由两臂共享，在真正写入或合并不同计数时才复制。[第二次 600 秒 SD](../../output/join-relocate51-20261201/r2-evidence/sd93-isolated/comparison.json)

`8c73001f` 在 `isla-lib/src/executor/region_merge.rs:144` 让未读取寄存器的帧不分配计数表，已读取的帧按写时复制共享；`isla-lib/src/executor/region_engine.rs:1391` 在两臂仍然指向同一张表时直接复用，其他情况只更新计数更大的一侧。按寄存器及字段路径计数、每次增加一、分叉汇合取最大值的规则均保留。120 秒短档 SD 第四个根区域完成时间从主线 116.91 秒降至 101.98 秒；LOAD 前三个根区域均完成，第四个主线在 115.44 秒完成，候选在该窗口仍未交付。已进入按算例单独进行的 600 秒对照。[短档逐区域计时](../../output/join-relocate51-20261201/r2-evidence/cow-short/comparison.json)

写时复制版本单独运行的 600 秒 SD 对照中，五个相同根区域分别在 58.38→56.16、63.34→61.45、69.78→68.05、119.28→118.14、308.11→303.86 秒完成。小区域成功数 102,333→103,721（+1.36%），修正前两次观察到的 SD 延迟在当前版本未复现。两侧分别写出 580、558 行日志，均按程序限时收尾。[最终 SD 逐阶段对照](../../output/join-relocate51-20261201/r2-evidence/cow-sd/comparison.json)

最终 LOAD 的五个根区域完成时间为 41.45→41.46、45.43→45.34、50.44→50.69、112.95→110.17、299.17→283.57 秒；合并成功数 103,383→105,218（+1.77%）。两侧分别有 561、596 条日志。两项冻结测试在 600 秒窗口内均完成相同的五个根区域，最终版本均更早完成第五个，窗口内合并成功数也均增加。两个较早的 LOAD 区域分别晚 0.01、0.25 秒；整条指令未在窗口内求解结束。[最终 LOAD 逐阶段对照](../../output/join-relocate51-20261201/r2-evidence/cow-load/comparison.json)
