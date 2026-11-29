# 跨片断言与跨段成功守卫

**守卫缩写和跨片守卫化简已实现，4090 复验仍未达到 1.5 倍墙钟门槛。** 冻结 SD 按 64 位等式 `n == 1/2/4/8` 拆片，基线进入 `n=4` 时，原前缀仍保留前两片的 919 条带守卫断言。`n=2` 第二段入口的 18,022 节点成功守卫缩成独立布尔常量，PTE 有限域事实和首段写后的 RAM 版本均保留。第二段写侧 PMP 为首段 **3.14 倍**。`n=4` 首段译址和写侧 PMP 完成，分别为 `n=2` 首段的 **2.61 倍**和 **1.64 倍**。`n=4` 首段 RAM 写入、第二至第四段及整组 `@298` 到限未观测。全矩阵 1,260 格逐格一致。 [本轮简报](brief-segment-carry3.md)

## 实施前方案

- 跨片查询复用活动臂事实。识别位向量常量的等式和不等式，并沿布尔守卫别名寻找已知的冲突。联合投影先化简普通断言的前件，再翻译仍需要的表达式。原断言继续用于求解、重放及出口义务。
- `Def::DefineConst` 将翻译后的 AST 放进符号绑定，读取时会取得表达式本身。成功帧跨循环回边时，以新声明的布尔常量 `s` 和等式 `s = G` 表示守卫。继续帧的条件使用 `Var(s)`。使用现成的独立片段组织者为它建立活动条件，较早事件仍留在原保存点。等式的右边通过前缀索引交给活动臂事实提取，且随事务回滚。等式左侧为新符号，定义可保留在共同前缀，供兄弟片和重放引用。保存点回滚会同时撤销声明、等式和由其得出的事实。
- 先对冻结基点运行三项 Rust 红测，覆盖互斥片带守卫读值等式、从 `s` 推导 `G` 中的值域和祖先回滚。用同一冻结 SD、同节点 `-T 32` 和 1200／1260 秒复验。性能门槛按简报的墙钟和单次调用代价，L7 只随矩阵做常规回归。

## 基线剖析

冻结 SD 使用已有 RV64D IR、`scenario.toml` 和指令 `0x0020b023`。两轮均指定 `public-4090server`、`-T 32`，程序限时 1200 秒、调度外限 1260 秒。站点沿用上一轮，另按执行线程记录翻译次数、原生化简和 `Rewrites::narrow` 累计时间。CPU 栈以 `perf record -e cpu-clock:u -F 49 --call-graph dwarf,8192 --clockid mono` 采样。时间列含探针开销，节点为共享节点。 [冻结输入来源](result-ptwalk-return.md#实验配置) · [基线任务](../../.worktree/isla-seg-carry3-20261129/artifacts/input-carry3-base/task.json)

- **跨片**。`n=4` 首段入口在 927.97 秒。缓冲里仍有 919 条带守卫断言和 15 条 RAM 读值等式。`n=2` 进入时已有 300 条断言和 5 条读值等式，均来自 `n=1`。到 `n=4` 时，可从布尔合取的位向量等式直接归属 `n=2` 的有 619 条断言、10 条读值等式，源码表达式合计 33,046 节点。`n=1` 的入口分支由 `DefineConst` 包成布尔变量，变量的定义是同一组 `n == k` 等式。后续余集还保留已排除值的否定条件。基线联合投影先翻译普通断言，再查看外层守卫，不能利用位向量等式跳过前片断言。`n=1`、`n=2` 结束时，最后记录的义务登记序号分别是 209 和 646。`n=4` 首段已观测的 262.80 秒译址窗口中，12,838 份 CPU 样本里有 6,128 份经过 `translate_exp`，6,439 份经过 `Z3_simplify`，两组可重叠。探针按调用入口分账，两片各自占用的独占 CPU 时间缺测。 [片守卫与站点](../../.worktree/isla-seg-carry3-20261129/artifacts/measures-base.json) · [部分译址窗口采样](../../.worktree/isla-seg-carry3-20261129/artifacts/perf-base-with-partial.json)
- **跨段**。首段成功后的条件由继续臂合取上层条件与本地分支条件，再以存活到达条件的析取汇合。`branch_arm` 追加条件，`PreparedFold` 为汇合条件发布普通定义，Z3 读取定义时展开原生表达式。`n=2` 在 `@231` 和第二段 `@72` 的活动守卫均为 18,022 原生节点。首段写后 RAM 版本 111184 用于第二段。本轮两段的写侧 PMP 为 11.73／40.65 秒，墙钟比值 **3.47**。翻译调用为 95,235／96,261，`Z3_simplify` 平均每次 0.66／4.52 毫秒，比值 **6.86**。`translate_exp` 栈下 173／898 份 CPU 样本中，有 168／894 份经过 `ConstBinding::ast`。写侧 PMP 的 `Rewrites::narrow` 增量为零。`clint_store` 到 RAM 写入窗口中，`narrow` 平均每次 1.47／4.71 毫秒。两段这几个窗口的实际 SMT check 增量均为零。 [指令站点](../../.worktree/isla-seg-carry3-20261129/artifacts/timings-base.json) · [调用栈](../../.worktree/isla-seg-carry3-20261129/artifacts/perf-base.json)

基线 `n=1` 和 `n=2` 到达各自的 `@298`。`n=4` 首段完成 5 笔 PTE 读取，第五笔在 1149.33 秒，程序退出 124 时还在页表返回阶段。上轮相同代码无 perf 的 `n=4` 首段译址／写侧 PMP 为 249.61／20.18 秒，可作历史对照。 [本轮到限](../../.worktree/isla-seg-carry3-20261129/artifacts/timings-base.json) · [历史候选](result-segment-growth2.md#sd-复验)

## 实现

- `isla-lib/src/smt/finite_domain/scalar.rs:194` 的 `ArmFacts` 在活动臂内识别位向量相等、不等和布尔别名。守卫全假时，普通断言整体可略去。缓存与臂条件一同清除。`isla-lib/src/smt/finite_domain/arithmetic.rs:783` 在翻译前应用这个判定，`isla-lib/src/smt/finite_domain/prefix_index.rs:757` 按需缓存仍在使用的原式。其它投影入口仍能读取完整断言缓存。
- `isla-lib/src/executor/region_merge/loop_control.rs:337` 保存拆片调用的函数、深度和循环头，供嵌套区域继承。已选控制量的一片跨该循环的回边时，在同一逻辑臂下交给现有片段队列一个继续帧。之前的事件照常提交保存点，继续帧以新布尔常量作为活动条件。初版按当前区域判断回边，冻结 SD 第二段入口的守卫仍为 18,022 节点。取证后取消初版，修订为继承拆片的原始边界。 [初版现场](../../.worktree/isla-seg-carry3-20261129/artifacts/evidence-candidate-r2.jsonl)
- `isla-lib/src/smt.rs:3701` 声明独立布尔常量并记录 `s = G`。等式的选择关系仍供已合并 RAM 和数据选边，原生翻译 `Var(s)` 时保留常量本身。`isla-lib/src/smt/transaction.rs:962` 保留新符号的无条件定义。`isla-lib/src/smt/finite_domain/prefix_index.rs:320` 和 `:381` 随事件加入和撤销缩写索引。有限域事实、布尔前件和范围推导仍可读取 `G` 的分量。

## 4090 复验

候选与基线使用同一份冻结 SD 输入和同一组站点计数，均为 `public-4090server`、`-T 32`、1200／1260 秒，均开启 perf。表内为墙钟秒数，空格用 `—` 表示在程序限时内未取得。共享节点的负载会影响计时。 [基线计时](../../.worktree/isla-seg-carry3-20261129/artifacts/timings-base.json) · [候选计时](../../.worktree/isla-seg-carry3-20261129/artifacts/timings-candidate.json)

| 片及段 | 基线译址 | 候选译址 | 基线写侧 PMP | 候选写侧 PMP | 基线入口至 RAM 写入 | 候选入口至 RAM 写入 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `n=1` 首段 | 55.82 | 54.28 | 10.85 | 9.32 | 131.13 | 125.41 |
| `n=2` 首段 | 94.05 | 92.52 | 11.73 | 12.48 | 192.94 | 194.37 |
| `n=2` 第二段 | 217.89 | 206.98 | 40.65 | 39.23 | 585.31 | 530.09 |
| `n=4` 首段 | — | 241.15 | — | 20.43 | — | — |

- `n=2` 的缩写在 333.04 秒写入，第二段在 333.08 秒开始，入口活动守卫为一个原生布尔常量。第二段仍以首段实写版本 111181 的后继 111182 开始。译址返回与写侧 PMP 入口的活动守卫重新增至 13,377 和 24,011 节点。写侧 PMP 两段均未发出实际 SMT check，`Z3_simplify` 调用为 5,771／5,791 次，单次 0.66／4.29 毫秒，相差 **6.47 倍**。第二段写侧 PMP 样本中有 836 份命中 `ConstBinding::ast`。`clint_store` 到 RAM 写入由 217.23 秒降至 187.82 秒，仍有 16,038 次 `Rewrites::narrow`，单次从 4.71 毫秒降至 2.79 毫秒。 [候选计数](../../.worktree/isla-seg-carry3-20261129/artifacts/measures-candidate.json) · [候选 CPU 栈](../../.worktree/isla-seg-carry3-20261129/artifacts/perf-candidate.json)
- **跨片门槛仍未达。** `n=4` 首段在 866.81 秒进入，完成 5 笔 PTE 读取，译址及写侧 PMP 分别于 1107.96 和 1148.17 秒完成。从 `n=1`、`n=2` 的首段分别比较，译址墙钟比值是 **4.44／2.61**，PMP 墙钟比值是 **2.19／1.64**。原生化简单次代价的比值分别是 **6.59／3.14** 和 **1.39／1.21**。`n=4` 译址仍有 6,292 份 CPU 样本经过 `ConstBinding::ast`。前片原式继续留在前缀供历史认证，互斥普通断言的跳过只作用于联合有限域投影。 [候选计数](../../.worktree/isla-seg-carry3-20261129/artifacts/measures-candidate.json) · [候选 CPU 栈](../../.worktree/isla-seg-carry3-20261129/artifacts/perf-candidate.json)
- `n=1`、`n=2` 单片分别于 137.48 和 866.70 秒到达 `@298`。`n=4` 首段尚未写入 RAM，第二至第四段和 `n=8` 均未开始。整组 `@298` 未交付。程序按限时退出 124，调度包装器退出 0，未记录内存超限。初版在观测到缩写未触发后取消，最终候选和本机补测均已收尾。 [程序退出](../../.worktree/isla-seg-carry3-20261129/artifacts/candidate-final/stdout.log) · [4090 调度终态](../../.worktree/isla-seg-carry3-20261129/artifacts/sched-verify-r3/ended.json) · [初版调度终态](../../.worktree/isla-seg-carry3-20261129/artifacts/sched-base/ended.json) · [本机补测终态](../../.worktree/isla-seg-carry3-20261129/artifacts/sched-pmp-smoke/ended.json)

性能验收的剩余问题是 `ConstBinding::ast` 读取定义时的原生化简，以及有限域投影以外的前缀消费。继续定位可以分别记录后段新生成定义、旧 RAM 版本及旧断言的化简代价，确定哪部分在缩写生效后仍重复处理。当前证据只能按调用入口归因。

## 验证记录

三项单测在 `2d082383` 上分别因前片读等式未略去、缩写作用域无法提取 PTE 事实、跨边界缺失活动事实而失败。候选通过同三项测试，并在缩写下结构认证 PTE 位决定的宽度、验证回退后约束与符号均已恢复。Python 22 项和格式检查通过。 [红测](../../.worktree/isla-seg-carry3-20261129/artifacts/red.log) · [绿测](../../.worktree/isla-seg-carry3-20261129/artifacts/green-final.log) · [Python](../../.worktree/isla-seg-carry3-20261129/artifacts/python.log)

- `make -C isla test-path-merge` 由上层目录执行，输出保存在数据盘。候选与 `2d082383` 的通用缺省、长跑、B64、B129 共 1,260 格逐格一致。两版均为 1,240 PASS、8 XFAIL、12 TODO。L7 保留 8 格 XFAIL。 [逐格比较](../../.worktree/isla-seg-carry3-20261129/artifacts/matrix-comparison.json) · [完整输出](../../.worktree/isla-seg-carry3-20261129/artifacts/matrix-output-r3/results.json)
- `cargo test --locked -p isla-lib -- --skip i128_to_i64` 退出 0。库单测 1,547 通过、27 忽略、3 过滤，集成测试 54 项和文档测试 3 项通过。Rust 1.93.1、Sail 0.20.1 `446fb477`、Z3 `d6c9b4fbb`。 [库测试](../../.worktree/isla-seg-carry3-20261129/artifacts/library-r3.log)
- 本机补充探针用 `-T 32`，程序／调度限时为 420／450 秒。4090 排队期间先核对实际挂接点。`@292 → @72` 位于 `@106` 的嵌套区域。原守卫的外层 `Exp` 有 10 个节点，缩写后的活动守卫在第二段入口为一个原生布尔常量。上一段写后版本 111182 沿用到第二段。程序到达入口后收到 TERM，按预期退出 124。这一补测用于确认缩写和 RAM 衔接。 [边界站点](../../.worktree/isla-seg-carry3-20261129/artifacts/measures-boundary.json) · [计时](../../.worktree/isla-seg-carry3-20261129/artifacts/timings-boundary.json) · [调度终态](../../.worktree/isla-seg-carry3-20261129/artifacts/sched-regression/ended.json)

本机随后用同一候选跑到第二段写侧 PMP，`-T 32`、360／390 秒，无 perf。`n=2` 首段／第二段的译址为 52.26／116.37 秒，写侧 PMP 为 7.62／22.93 秒，PMP 比值 **3.01**。写侧原生化简为 5,771／5,791 次，单次 0.43／2.58 毫秒，约 **6.01 倍**。第二段从独立布尔常量进入，译址返回时活动守卫已增至 13,377 节点，PMP 入口为 24,011，基线对应 PMP 入口为 28,464。这个探针确认了守卫在后续求值中再次增长，不能用入口体积推断性能门槛。 [逐站计数](../../.worktree/isla-seg-carry3-20261129/artifacts/measures-pmp-smoke.json) · [本机计时](../../.worktree/isla-seg-carry3-20261129/artifacts/timings-pmp-smoke.json)

实施提交 `9b7ba5af`，Isla 私有分支 `perf/seg-carry3-20261129`，父提交 `2d082383`。
