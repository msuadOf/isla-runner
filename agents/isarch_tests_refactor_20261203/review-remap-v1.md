# path-merge 场景重映射表 v1 审核报告

**建议保留九组，修订后再迁移。** v1 完整覆盖了 11 个旧目录中的 208 个 `.sail`，每个源文件恰好出现一次，208 个目标文件名全局唯一。逐个核对 Sail 函数体、`intent`、逐输入结果和汇合点探针后，建议 **26 个场景调整归属，20 对正式对照中的 8 对调整命名，另有 20 个单项名称值得改清楚。两份重复夹具可以删减，保留较强判据后共 206 个场景。** 这些数字分别按归属、命名和删减计，有交集。

**迁移前有一项实际阻塞。** 我把 v1 的目标目录名和文件名在内存中交给当前运行器的 `read_scene`，保留原文件内容和配套形状文件。208 项中有 3 项被直接拒绝。另有 34 项因离开 `merge-everything` 而改变运行器选用的能力检查分支。仅移动文件会改变测试的含义。具体位置见第 1 节。

本报告基于 Isla `6788d433` 的工作区源码和本次提供的映射表。审核全程只读，未运行 isarch 或矩阵。下文的分组数、结果值和探针次数均来自源码与判据，没有新增运行 PASS 结论。[映射表](../isarch_tests_refactor_20261203/remap-v1.md) · [场景字段说明](../../isla/test/path-merge/README.md)

## 1. 分组定义

**保留 `memory`、`widths`、`references` 三个独立目录，将 `registers` 改名为 `effects`。** 内存场景需要区分地址、字节数、数据、访问顺序及 RAM 读回。位宽场景要区分原始长度、切片端点和扩展结果。引用场景还要核对实际选中了哪个寄存器。三者都有独立的错误表现，分别查找更直接。周期、宿主打印和分支目标公告可以与直接寄存器效应共用 `effects`。

| 建议目录 | 归类依据 | v1 数量 | 修订并去重后 |
| --- | --- | ---: | ---: |
| `branches` | 分叉结构、汇合位置、片段就绪顺序、不可达边及出口可行性 | 24 | 16 |
| `terminals` | 提前 `return` 如何回到调用方，或 `exit`、异常、失败断言如何与正常续接分流 | 28 | 25 |
| `loops` | 轮数、回边、逐轮守卫、提前离开、拆片与再汇合，以及有限递归展开 | 34 | 33 |
| `values` | 值和局部绑定的合并，包括等宽位向量、有限域整数、结构、向量与一般 union | 21 | 26 |
| `strings` | 活跃字符串的相等性、分组、最后一次使用、格式化和文本消费 | 19 | 26 |
| `widths` | 原始位长、动态切片或扩展决定结果，也包括必须证明切片等宽的情况 | 20 | 17 |
| `references` | 引用的选择、携带、作用域和解引用决定读写对象 | 18 | 17 |
| `effects` | 直接寄存器状态与事件、周期计数、宿主打印、平台公告等非访存效应 | 16 | 17 |
| `memory` | 内存和设备访问的地址、宽度、数据、顺序、条件发生和读回 | 28 | 29 |
| **合计** | | **208** | **206** |

多能力场景按**哪个差异会让这一项的专有判据失败**来归类。例如 `reached-print-in-arm` 打印常量，检查可达宿主效应如何影响分组，归 `effects`。`print-concatenated-symbolic-string` 把同一符号文本送给打印和相等比较，还要识别缺少前缀的文本，归 `strings`。同理，函数提前 `return` 可以正常回到调用方，应在 `terminals` 的说明里与终止整个执行的 `exit()` 分开解释。

v1 的说明还需修正两点。

- **合并预期的依据。** 208 项中有 **90 项**同时省略 `must_merge` 和 `must_not_merge`。目录说明应让读者先看 `join_probes` 的输入分组，再看 `expected_outcomes` 的终态、值和事件。例如 `merge-failures/reached-print-in-arm` 的 `finish` 在合并模式仍分两组，`incompatible-union-payload` 的 `decode` 也分两组。不能把原批次概括成每项都应合成一条。
- **目录与运行器的耦合。** `comparison-guarded-merge`、`sequential-top-level-product`、`top-level-dead-string-split` 显式写了旧 `group`，按 v1 路径读取均失败。后两项还显式写了 `id`，改文件名时也要同步。`finite_merge_capability` 直接判断 `merge-everything`，影响原目录全部 34 项的元数据要求、状态处理或结果字段。`validate_loop_metadata` 又限制 `read_data_ite`、`decided_read_ite_refs` 等字段只能出现在 `loops`。建议把这些能力检查由显式字段决定，并保留现有诊断。尤其是下节建议移到 `memory` 的 `decided-merge-condition`，直接搬会在读取时失败。以上判断可在读取阶段验证。[目录与元数据校验](../../isla/test/path-merge/run_scenarios.py#L195) · [能力分支](../../isla/test/path-merge/run_scenarios.py#L232) · [文件名与显式字段校验](../../isla/test/path-merge/run_scenarios.py#L289) · [状态处理](../../isla/test/path-merge/run_scenarios.py#L1360)

## 2. 逐项归属

下表列出建议调整的全部 **26 项**。场景用原目录和原文件名定位，现状列为 v1 拟放的目录。其余场景可沿用 v1 归属，其中两份按第 4 节去重。`registers` 整组改称 `effects` 单独计，不算作逐项移动。

| 原场景 | v1 → 建议 | 源码与判据依据 |
| --- | --- | --- |
| `merge-everything/conditional-branch-announcement` | `branches` → `effects` | 只有 `x=1` 调用 `branch_announce(64, target)`。要保留的是该输入独有的公告及其完整目标。 |
| `join-grouping/four-register-reads` | `branches` → `effects` | 四个叶子各读一次 `R`，`register_reads` 明确要求每个输入恰有一次有效读，读值还进入 `path_z`。多一次或漏一次读都能独立暴露错误。 |
| `control/read-call` | `branches` → `effects` | 一臂经 `getR()` 读，另一臂直接读，函数入口和每个输入的 `R` 读取次数都受检查。 |
| `control/write-call` | `branches` → `effects` | 一臂经 `put`、另一臂直接写 `R`，检查调用守卫、写事件和最后读回值。`pure-call` 可留在 `branches` 作无状态调用的参照。 |
| `join-grouping/i64-bridge` | `branches` → `values` | 三个片段携带 `3`、`unsigned(y)`、`7`。消费者必须在对应守卫下取对整数，切片长度始终为三位。 |
| `join-grouping/four-fragments` | `branches` → `strings` | `x` 决定高位，`y` 独立决定 `left/right`。一次 `project_label` 必须保留两个活跃字符串与高位的组合。 |
| `join-grouping/overlap` | `branches` → `strings` | 四叶携带 `b,c,c,d`。两个来源的 `c` 应有相同投影，另外两个标签仍可区分。 |
| `incompatible/two-level-inner-incompatible` | `branches` → `strings` | `merge_concrete_values=false` 时，三个出口按活跃的 `p/q` 分两组。应与开启具体值合并的 `inner-live-string-labels` 同目录。 |
| `incompatible/four-level-middle-incompatible` | `branches` → `strings` | 最内层同标签可以汇合，中间层的 `p/q` 要分开。与 `nested-live-string-labels` 对照，能直接解释同一分支树为何有不同分组。 |
| `incompatible/sequential-top-level-product` | `branches` → `strings` | 第二个区域按仍活跃的 `s2` 分两组，另检查逆序就绪。与 `sequential-live-string-labels` 并排最容易看出配置差别。 |
| `incompatible/coi-independent-assertion` | `terminals` → `branches` | `assume(scratch != 0)` 的独立约束须穿过汇合，最终性质再次检查它。排除 `x=255` 后，255 个可达输入均正常完成。 |
| `merge-failures/unsatisfiable-region-exit` | `terminals` → `branches` | `x=1` 的两臂分别加入与自身守卫矛盾的假设，两个输入被排除。登记的是区域出口认证 `ExitUnsat`，Sail 中没有 `exit()`。 |
| `merge-failures/no-join-unreachable-loop` | `loops` → `branches` | `while true` 所在边不可达，但它改变外层分支的静态汇合分析。四个输入都不执行循环体，`finish` 的合并预期为两组。 |
| `width/translate-result` | `terminals` → `widths` | Bare 正常提前返回 `Ok(0)`。其余模式要证明 `w <= length(addr)`，再按 32、39、48、57 位切片并符号扩展。元数据明确记载原差距发生在位宽断言处，五个出口均正常。 |
| `loops/decided-merge-condition` | `loops` → `memory` | 整份 Sail 无循环。进入 `StepOk` 后读 `0x3000`，已确定的成功守卫应从读值中消去，输入高位仍须能选择 `0x11/0x22`。 |
| `global-state/event-only-conditional-write` | `registers` → `memory` | 唯一的候选效应是 `platform_write_mem`。未安装顺序 RAM 回调时，选中臂仍须发布一笔一字节内存写事件。 |
| `symbolic-width/split-store-loop` | `memory` → `loops` | 同一输入决定 `(段数, 每段字节数)`。`begin_segments`、`observe_segment` 记录 1、2、4 轮及逐轮下标，三个循环出口共用一次尾段。 |
| `width/descending-index` | `widths` → `loops` | 固定倒序执行第 1、0 轮，每轮按 `level * stride + 1` 索引字符串表。`loop_entries` 记录两轮各一次，数据没有动态位宽。 |
| `loops/register-index-rounds` | `loops` → `references` | 固定三轮，`round_written` 每轮按四个寄存器槽分组，同槽的两种增量一起到达。变化的是引用目标，各输入的轮数相同。 |
| `values/mixed-bits` | `widths` → `values` | 两臂均为 `bits(1)`，区别是字面量 `0` 与符号位 `y`。应与 `equal-symbol`、`two-symbols` 相邻。 |
| `width/mapping-width` | `widths` → `values` | `mapping` 返回 32、39、48、57 四个整数。调用为 `slice_width(6, w)`，变化量 `w` 是被切的数据，切片宽度固定为 6。 |
| `width/match-width` | `widths` → `values` | 同一组整数由 `match` 返回，也以固定六位投影。应与 `mapping-width` 一起移动，保留两种整数生产方式的对照。 |
| `state-events/let-scope` | `registers` → `values` | 两臂各自定义同名局部 `b`，在离开作用域时交付不同表达式。`out_value` 只负责观测。 |
| `state-events/local-reassign` | `registers` → `values` | `var v` 起初等于 `y`，两臂分别赋 `not_vec(v)` 和 `0`，公共续接消费覆盖后的局部值。 |
| `merge-failures/incompatible-union-payload` | `values` → `strings` | 标签始终是 `Text`。关闭具体值合并后，`"short"` 和 `"long"` 要分两次进入 `decode`。与 `values/union-string` 的正常合并行为可放在一起看。 |
| `merge-everything/early-return-reference-width-format` | `references` → `strings` | 正常臂均写入并读回 `0xAB`，随后四位与八位文本必须分别识别。`probe_after_format` 要求三个正常输入一起到达，`finish` 再接入提前返回的第四个输入。 |

两个容易混放的场景建议维持 v1。`early-return-guarded-reference-format` 留在 `references`，因为第一次按 `x` 选引用写，随后又按独立的 `y` 选引用读，最终结果能暴露读错对象。`translate-store-exit` 留在 `memory`，因为错误臂不写，成功臂要按输入发出 1、2、4 字节的实际写事件。它的文件名可按第 5 节修正。

## 3. 成对场景的改名

原目录中共有 **20 对** `X` / `X-merges`。v1 已将 **20 对全部放在同一组**。建议改动以下 8 对，主要解决三种歧义：`removed` 没说替代操作，`return` 容易让人误以为存在显式提前返回，`symbolic` 有时掩盖了守卫已经确定其值。

| 原场景主名 | v1 名称 | 建议名称 | 两侧实际差别 |
| --- | --- | --- | --- |
| `arbitrary-exception-return` | `arm-exception-uncaught` / `arm-exception-removed` | `conditional-arm-call-throws-uncaught` / `conditional-arm-call-returns-unit` | 调用方只在 `x=1` 调用 `raise_e()`。被调函数一侧 `throw(E(0xE1))`，另一侧正常返回 `()`。 |
| `exception-check-after-call` | `call-exception-raised` / `call-exception-removed` | `callee-branch-throws-uncaught` / `callee-branch-returns-unit` | 调用方总是调用 `maybe(x)`，选择抛出还是返回的分支位于被调函数内部。新名也能与上一对区分。 |
| `direct-exit-branch` | `arm-exit` / `arm-exit-removed` | `direct-arm-exit` / `direct-arm-fallthrough` | `x=1` 分别执行 `exit()` 或 `()`；后者继续到 `finish`。 |
| `exit-after-inner-join` | `exit-after-inner-join` / `return-after-inner-join` | `after-inner-join-exit` / `after-inner-join-fallthrough` | 对照侧以 `selected` 结束表达式，再执行 `finish`，源码没有显式 `return`。两侧都有内层探针，但它在写 `out_value` 的前后位置不同。 |
| `symbolic-assertion-in-arm` | `arm-assertion-symbolic` / `arm-assertion-true` | `arm-assertion-symbolic-false` / `arm-assertion-literal-true` | 一位 `y` 与其反码之和恒为 1，所以第一侧的 `!= 1` 在整个活动臂恒假。第二侧直接 `assert(true)`。 |
| `deferred-symbolic-format` | `format-after-inner-join-symbolic` / `format-after-inner-join-constant` | `inner-join-format-guarded-zero` / `inner-join-format-literal-zero` | `bits_str(x)` 只在 `x=0` 臂内执行。两侧实际格式化的值都是零，区别是臂守卫确定的零与字面量零。 |
| `branch-cycle-effect` | `arm-cycle-advance` / `arm-cycle-pure` | `arm-cycle-tick` / `arm-cycle-noop` | 一侧调用 `tick(())`，另一侧执行空操作 `()`；两侧随后都读周期计数。 |
| `zero-byte-store` | `store-zero-byte` / `store-one-byte` | `arm-store-zero-bytes` / `arm-store-one-byte` | 只有 `x=1` 的候选写从零字节改为一字节，`x=0` 在两侧都写一字节。`arm-store` 把变化范围说清楚。 |

其余 **12 对**的 v1 后缀与实际操作一致，建议保留。

| v1 主干 | 两侧差别 |
| --- | --- |
| `arm-call-{nonreturning,returning}` | 同一调用位置，`halt()` 分别执行 `exit()` 或返回 `()`。 |
| `arm-reference-{distinct,same}` | 汇合后解引用，两臂分别选择 `R/S` 或都选择 `R`。 |
| `format-width-{symbolic,constant}` | 格式化实参分别为按输入选择的 12/13 位零和固定 12 位零。 |
| `register-write-{indirect,direct}` | 同一函数中分别通过 `(*ref R)` 或直接对 `R` 赋值。 |
| `live-value-{undefined,zero}` | 局部初值分别为 `undefined` 和 `0x00`，另一臂都覆盖为 `0x12`。 |
| `read-address-{symbolic,constant}` | 活动臂的实际读地址分别为 `0x1000 + y` 和 `0x1000`。 |
| `read-width-{symbolic,constant}` | 活动臂的读宽分别为 `width(y)` 和 `1`，常量侧仍保留宽度选择语句。 |
| `write-width-{symbolic,constant}` | 活动臂的实际写宽分别由 `y` 选择或固定为一字节。 |
| `reference-index-{symbolic,constant}` | 引用向量分别取 `refs[unsigned(y)]` 和 `refs[0]`。 |
| `vector-index-{symbolic,constant}` | 普通数据向量分别取 `data[unsigned(y)]` 和 `data[0]`。 |
| `union-payload-width-{distinct,same}` | 同一 `P` 构造子的两臂分别携带 8/16 位或 8/8 位数据。 |
| `union-reference-{distinct,same}` | 同一 `P` 构造子的两臂分别携带 `ref R/ref S` 或均携带 `ref R`。 |

还有一个影响解读的细节。`deferred-symbolic-format`、`incomplete-format-domain`、`symbolic-register-reference-index`、`symbolic-read-width` 这四对都只在原侧登记了额外的内层或操作后探针。后缀描述的是**受测操作**的差别，两侧探针覆盖也应各自保留。

## 4. 重复与可删

**有两份可以删减。** 两组各自的 Sail 主体一致，`.off.shape` 与 `.shape` 也分别一致。保留哪一份由较强的运行配置或逐输入判据决定。

| 场景 | 现状 | 建议与理由 |
| --- | --- | --- |
| `join-grouping/five-labels` 与 `join-grouping/five-leaves-ready-order` | 同一棵五叶树，同一组八个输入、输出和 `project_label` 分组。后者另设 `reverse_region_ready=true`。 | **保留 `five-leaves-ready-order`，删 `five-labels`。** 运行器先执行正序，再额外执行逆序，保留项已经覆盖原项。 |
| `merge-failures/distinct-register-references` 与 `merge-everything/guarded-register-reference-read` | 两者都在 `R=0xA1, S=0xB2` 后选引用并执行 `finish(*chosen)`。读写事件、探针和拒绝次数预期相同，后者还逐输入核对 `R/S` 后态。 | **保留后者的完整内容，使用 `arm-reference-distinct` 作为唯一目标名**，与 `arm-reference-same` 相邻。这样删除一份夹具，同时保留较强判据和正式对照关系。 |

以下近似项建议保留。前两行是简报点名的两组。

| 场景 | 建议与源码差别 |
| --- | --- |
| `symbolic-width/symbolic-read-size` 与 `merge-failures/symbolic-read-width` | **都留。** 前者在全部 512 个 `(mode, byte)` 输入上都读，未启用顺序 RAM，读值经 `assume` 与输入字节关联，检查完整的 16 位零扩展。后者先把 `0xB2A1` 写入顺序 RAM，`x=0` 跳过读，`x=1` 才按 `y` 读一或两字节，两种读宽都只输出低字节 `0xA1`，另有读后探针。`symbolic-read-width-high-byte` 再补上直接可见的高字节 `0x00/0xB2`。 |
| `values/union-width` 与 `merge-failures/union-payload-width` | **都留。** 前者解包 4/8 位 `P`，直接检查 `length(b)==8`，提前统一扩宽会改变结果。后者解包 8/16 位 `P`，零扩展后仅取低八位，检查 `0x12/0x34` 和 `observe` 入口分组。`union-guarded-payload-width` 同时把长度和低字节编码进结果，也值得保留。 |
| `symbolic-width/symbolic-write-size` 与 `merge-failures/symbolic-write-width` | **都留。** 前者每个输入都写，按宽度截取 `0xABCD`。后者另有无写入的 `x=0` 臂，能发现写事件丢失守卫。 |
| `symbolic-width/split-store-loop` 与 `loops/split-count-then-remerge` | **同组保留。** 前者在当前函数中循环，记录入口段数以及每一轮的段数和下标。后者经 `write_segments` 跨调用进入循环，核对循环出口和调用方两个汇合点，并登记符号回边计数诊断。 |
| `two-level-inner-incompatible` / `inner-live-string-labels`，`four-level-middle-incompatible` / `nested-live-string-labels`，`sequential-top-level-product` / `sequential-live-string-labels`，`no-over-merge-distinct-labels` / `three-live-string-labels` | **四组都留。** 每组前者显式关闭 `merge_concrete_values`，活跃字符串将观察点分为两组或三组；后者要求一次共同续接。删除任一侧都会丢失一种配置下的行为。 |
| `state-events/register-order` 与 `merge-everything/opposite-register-write-order` | **都留。** 前者换序时两个寄存器的最终值也随 `x` 改变。后者在两个臂都写 `R=a, S=b`，只交换顺序，能隔离独立写的顺序效应。 |
| `merge-failures/zero-byte-store` 与 `merge-everything/zero-byte-store-preserves-ram` | **都留。** 前者区分有写事件和空写；后者还断言空写成功，并从预先写入 `0x5E` 的地址读回旧值。 |
| `global-state/callee-indirect-register-write` 与 `merge-everything/indirect-write-in-callee` | **都留。** 前者两臂都写 `R`，比较直接写与跨调用间接写；后者只有一臂写，另一臂必须保留初值 `0x5E`，写入数据还随输入变化。 |
| `deferred-symbolic-format` 与 `prefix-kept-after-midregion-failure` | **都留。** 两者均在内层汇合后格式化受守卫约束的零。后者还在格式化前写 `prefix_value`，逐输入核对该寄存器后态，并显式开启前缀部分提交相关选项。 |
| `assertion-with-normal-join` 与 `guarded-assertion-with-normal-join` | **都留。** 两者失败输入相同，一侧直接 `assert(y != 0)`，另一侧先按 `y` 分支，再 `assert(false)`。这区分了符号断言与显式分支产生失败叶的两条执行路径。 |
| `union-bridge` 与 `union-other-tree` | **都留。** 逐输入结果相同，分支树不同。一侧先判断产生 `Q()` 的输入，另一侧先判断产生 `P("a")` 的输入；共同投影检验交换判断顺序后分组是否一致。 |
| `bounded-early-exit` 与 `loop-first-set-return` | **都留。** 一个检查三轮、四个出口并记录 `walk` 的符号入口；另一个检查四轮、五个出口和不同的未命中返回值。 |

## 5. 命名

v1 的 208 个目标文件名均符合小写连字符格式，**全局无重名，未发现批次名、日期或计划编号**。`five`、`four`、`i64` 等表示叶子数、嵌套层数或整数类型，可以保留。第 3 节解决正式对照的命名，下面 20 个单项名称解决另一个问题：读者仅看文件名时，能否知道代码实际检查什么。

| 现名 | 建议名 | 理由 |
| --- | --- | --- |
| `loop-arm-arbitrary` | `loop-arm-uncaught-exception` | 实际执行 `throw(E(0xE1))`，且异常未捕获。 |
| `unreachable-reset` | `short-circuited-reserved-call` | `false` 短路跳过的是 `reserved(...)` 调用；源码没有执行 reset。 |
| `prefix-kept-after-midregion-failure` | `guarded-zero-format-preserves-prefix-write` | 当前场景要求格式化后合为一条，并保留前缀写入；旧名会让人寻找当前并未要求发生的失败。 |
| `top-level-dead-string-split` | `overwrite-dead-string-at-join` | 汇合后立即用 `"done"` 覆盖旧字符串，探针要求所有输入一起到达。 |
| `sequential-top-level-product` | `sequential-live-string-groups` | 第二个区域按仍活跃的 `s2` 分两组，文件名里的 `product` 容易让人预期四个组合分别交付。 |
| `no-over-merge-distinct-labels` | `three-distinct-live-label-groups` | 四个来源按 `p/q/s` 分成三组，同为 `q` 的两个来源可以汇合。 |
| `fewest-paths-equivalent-fragments` | `group-live-labels-before-last-use` | `encode_label` 调用时按标签分两组，调用后字符串失活。 |
| `incompatible-union-payload` | `union-string-payload-strict` | 载荷类型为字符串，分开交付有明确的配置条件。 |
| `mapping-width` | `integer-return-from-mapping` | 动态量是映射返回的整数，消费者取固定六位。 |
| `match-width` | `integer-return-from-match` | 与上一项成自然对照，差别在整数从 `match` 返回。 |
| `coi-independent-assertion` | `join-preserves-independent-assumption` | 源码用 `assume` 引入独立约束，最终性质检查它是否保留。 |
| `decided-merge-condition` | `ram-read-after-decided-guard` | 明确检查的是成功守卫已定后的 RAM 读值。 |
| `union-width` | `union-payload-length-test` | 解包后只消费原始长度。 |
| `union-guarded-payload-width` | `union-payload-length-and-data` | 同时观察长度和内容，可与只查长度、只取低字节的两项区分。 |
| `symbolic-read-size` | `unconditional-variable-width-read` | 突出每个输入都读，与只在活动臂读取的正式对照区分。 |
| `symbolic-write-size` | `unconditional-variable-width-write` | 突出每个输入都写，与带跳过臂的写宽对照区分。 |
| `union-bridge` | `union-tree-unit-arm-first` | 分支树先判断单位载荷 `Q()` 的输入。 |
| `union-other-tree` | `union-tree-payload-arm-first` | 分支树先判断带字符串载荷 `P("a")` 的输入，可独立理解 `other` 指的差别。 |
| `overlap` | `overlapping-string-label-sets` | 明确重叠的是两臂的字符串标签集合。 |
| `translate-store-exit` | `translation-error-skips-store` | `TErr(e)` 正常 `return e`，没有 Sail `exit()`；可观察差别是错误臂跳过内存写。 |

将第 3 节和本节建议名称一并代入、按第 4 节去重后，**206 个目标文件名仍全部唯一，20 对正式对照仍全部同组**。迁移时可沿用这份清单，同时更新三个显式目录字段，并让能力检查脱离旧目录名。这样改完目录后，原有探针、逐输入结果和诊断仍各有归处。
