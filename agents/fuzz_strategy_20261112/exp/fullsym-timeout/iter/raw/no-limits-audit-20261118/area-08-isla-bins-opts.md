# 区域 08 审计报告 · Isla 其它二进制与公共选项

**核对到 28 项探索限制或信息裁减行为，其中 17 项在对应入口缺省生效，11 项需要显式选择模式或配置。** 最直接的三项都在 `isla-property`，仍硬编码为每个循环回跳 **1,000 次**、路径控制流深度 **1,000,000**、同一分支点 fork **1,024 次**。`isla-property129` 的入口没有注入这三项。共享初始化还有两处会在多条成功路径间覆盖绑定，可能在指令探索开始前就丢掉初态。

**报告文件未写入。** 当前会话的文件系统为只读，目标目录存在但不可写。以下是可原样保存到 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-08-isla-bins-opts.md` 的报告正文。审计使用 Isla 实际 checkout `f983744c0ceee3803eb01c956ddb29e408873f22`，工作树干净。父仓 `be74d420` 固定的 Isla gitlink 为 `0bc1af751bcabbf81f9bfda44be613b9a0168160`，两者之间只改了 `agents/guides.md`。本次结论来自静态核对，未运行 Cargo 或 `isarch`。

区域 08 的 28 项均仍有代码。另确认共享层原来写死的 **8,192 步**和 **16 层**两项缺省已经去除，单独记录，避免与其它区域重复计数。保留项有 **2 项时间或内存硬限制**、**4 项诊断行为**。另列 2 项导出格式限制及输入、协议边界。计数合并了同一机制的多个调用点。标为「缺省条件生效」的项目，在输入满足该条件时无需额外开启限额。

## 探索限制与去除方案

除表中明确标出的共享入口外，其余项目均**不在 isarch 路径上**。litmus 项影响线程路径组合、候选事件或读自关系见证。`isla-execute-function` 的合并项影响汇合信息能否交给收集器。共享初始化项可能影响后续 isarch DAG 的根状态。

| 文件:行号 | 名称或键 | 现在的值与生效状态 | 限制及影响 | 去除方案 |
|---|---|---|---|---|
| `isla/src/property.rs:73–77` | `max_backjumps_per_loop` | **1,000，缺省生效** | 回跳超过上限就终止该路径，后续轮次的后态和属性反例无法进入收集器 | 删除入口的 `.with_max_backjumps_per_loop(1000)` |
| `isla/src/property.rs:73–77` | `max_path_depth` | **1,000,000，缺省生效** | 累计控制流推进达到阈值后再推进会截断路径。此处计控制流推进，和区域合并嵌套层数无关 | 删除 `.with_max_path_depth(1_000_000)` |
| `isla/src/property.rs:73–77` | `max_forks_per_branch` | **1,024，缺省生效** | 静态分支点在同一路径内达到 fork 上限后，后续需分叉的执行会被截断。三项共同继承 `on_limit_reached=Truncate`，截断以执行错误返回 | 删除 `.with_max_forks_per_branch(1024)`。三个 setter 去掉后直接使用 `TaskState::new()` |
| `isla/src/execute-function.rs:71–75,118–120,204–217` | `--path-merging` | **缺省关闭**。无显式规则时走 `Off`，开关打开后可走 `Adaptive` | 入口缺省跳过路径合并，收集器看到独立终态。路径仍可全部执行，但缺少合并得到的守卫和汇合表示 | 这个入口缺省启用合并，保留显式关闭。区域内 `Adaptive` 的拒绝阈值由区域审计处理 |
| `isla/src/axiomatic.rs:321–334`、`isla/isla-axiomatic/src/run_litmus.rs:293–296,364–370` | `--pc-limit`、`--pc-limit-mode` | 上限缺省 `None`。模式缺省 `error`，显式可选 `discard`。**缺省不触发** | 计同一个架构 PC 的指令公告次数。超限后报错结束该测试，或丢弃受限路径，使这些路径无法参与线程间组合 | 保留限额入口，缺省继续为 `None`。显式设置 `discard` 时把结果标为部分完成，并带出丢弃数 |
| `isla/src/footprint.rs:317–322,496–498,605–607`、`isla/src/execute-function.rs:89–94,166–168,225–226` | `--kill-at` | 名单空，**缺省不触发** | 命中函数和可选上下文时，以 `ExecError::Stopped` 结束该路径 | 保留显式调试选项，缺省空 |
| `isla/src/footprint.rs:323–328,496–498,605–607`、`isla/src/execute-function.rs:95–100,166–168,225–226` | `--stop-at` | 名单空，**缺省不触发** | 命中时记录抽象事件，以 `Poison` 作为提前终态，省去被调函数及后续路径 | 保留显式调试选项，缺省空。输出标明提前结束 |
| `isla/src/opts.rs:108,402–404`、`isla/src/footprint.rs:342–347`、`isla/src/execute-function.rs:158–164`、`isla/src/axiomatic.rs:265–272` | `--fork-assertions` 与断言模式 | 公共重写缺省关闭。footprint、axiomatic、litmus-dump、client 默认乐观，execute-function 和两款 property 默认悲观。**缺省生效** | 乐观模式在可满足时只继续真臂，漏掉可行失败臂。悲观模式在假臂可满足时整条报错，可行真臂也失去后续。显式改写能保留两臂。isarch `solve-state` 和 `fuzz` 已在 `isarch_main.rs:650–655` 补做普通函数的改写 | 完整探索入口缺省使用同一套断言分叉。属性验证入口同时核验失败臂仍使验证失败。初始化块的断言覆盖需单独核对，当前转换只遍历 `Def::Fn` |
| `isla/isla-lib/src/init.rs:82–125,249–256` | 顶层 `let` 收集 | 每个名字一个共享槽，由成功回调覆盖。**缺省条件生效，共享入口** | `start_single` 可以执行多个分叉，但收集器依次写同一槽，也未保存各终态的路径约束。存在不同成功值时，后续执行只得到最后写入的值 | 初始化结果保留守卫与绑定，使用合并表示，或把不同初态分别交给后续探索。只在证明值相等时折叠 |
| `isla/isla-lib/src/init.rs:141–183,257–266` | 模型寄存器初始化收集 | 启用模型初始化且没有显式配置值时，每寄存器只留最后一次成功写入。普通 CLI 和 isarch 缺省使用模型初始化。**缺省条件生效，共享入口** | 多条初始化路径有不同写回时，只保留一份值和对应初态，先前路径的信息未传给后续执行 | 与顶层 `let` 一起保留路径守卫及值。显式 `registers.defaults` 和 `-I` 作为用户指定初态处理 |
| `isla/isla-axiomatic/src/run_litmus.rs:280–281`、`isla/isla-lib/src/executor/task.rs:125–137`、`isla/isla-lib/src/executor.rs:1621–1637` | `zero_announce_exit` | 通用 `TaskState::new()` 为 `true`。litmus 显式取 ISA 配置，配置缺省 `false`，如 `isla/configs/riscv64.toml:5` 显式为 `true`。**通用入口缺省生效，共享机制** | 零编码公告直接退出，跳过后续事件。若该运行约定把零编码当结束标记，这是测试协议。若零编码是待探索输入，该设置会裁掉它的解码或异常后续 | 完整探索入口显式设 `false`。把零编码结束约定留给依赖它的 litmus 或协议入口，以显式配置启用 |
| `isla/src/axiomatic.rs:178,410`、`isla/isla-axiomatic/src/run_litmus.rs:778–830` | `--exhaustive`、`rf` 枚举 | **缺省生效**。每个线程路径组合只执行一次外部 Z3 查询，SAT 时只回调一个见证 | 同一组合下，其它可满足的读自关系 `rf` 没有见证。显式 exhaustive 用已见关系的边生成阻塞条件，继续找 `rf`，直到 UNSAT 或错误 | 完整模式缺省枚举 `rf`。保留明确命名的单见证模式。核对阻塞条件是否恰好排除已见关系，并区分枚举完成与提前停止 |
| `isla/src/axiomatic.rs:307,657`、`isla/isla-axiomatic/src/run_litmus.rs:404–415` | `--ifetch` | 缺省关闭，`ignore_ifetch=true`。**缺省生效** | 从交给 axiomatic 内存模型的路径事件中筛掉取指内存事件，候选缺少这些事件及依赖它们的关系 | 完整事件模式缺省保留取指。需要忽略取指的模型以显式模式选用 |
| `isla/src/axiomatic.rs:311–319`、`isla/isla-axiomatic/src/run_litmus.rs:561–566`、`isla/isla-axiomatic/src/axiomatic.rs:643–725` | `--remove-uninteresting=all/safe` | 缺省 `None`，**缺省不触发** | 删除保证读自初始状态的地址翻译事件。`safe` 在同一翻译中发现感兴趣事件时保留整组 | 保留显式约简，缺省继续为 `None` |
| `isla/src/axiomatic.rs:309–310`、`isla/isla-axiomatic/src/run_litmus.rs:568–570`、`isla/isla-axiomatic/src/axiomatic.rs:732–811` | `--merge-translations`、`--merge-split-stages` | 缺省 `None`，**缺省不触发** | 把多个基事件表示为一个 axiomatic 候选事件，改变内存模型可见的事件粒度。分阶段设置仅在启用该转换时生效 | 保留显式表示转换，缺省继续保留原事件粒度 |
| `isla/src/axiomatic.rs:134–150,501–523,553` | `--only-group` | 缺省 `None`，**缺省不触发** | 显式指定后只运行一个测试组，其余输入不会执行。这是批任务分片 | 缺省运行全部组，保留显式分片 |
| `isla/isla-axiomatic/src/run_litmus.rs:283–290`、`isla/isla-lib/src/executor/task.rs:75–84`、`isla/isla-lib/src/executor.rs:982–1007` | litmus 中断编号缩窄 | `n as u8`，至多 **256 个不同编号**。**缺省条件生效** | 第 257 项会和第 1 项共用编号。若前项已在该路径触发，后项可能被当作已触发而跳过，后续少了该中断引起的状态。另有同一位置多条中断的顺序语义，需用独立用例确认 | 中断编号及已触发记录统一改为 `usize`，保持一条声明一个身份。单独核对同 PC 的多中断语义 |
| `isla/isla-axiomatic/src/axiomatic.rs:79–84`、`isla/isla-axiomatic/src/run_litmus.rs:420–437,442–451` | 候选笛卡尔积总数 | 用 `usize` 乘出总数，并按总数预分配两个队列。**缺省条件生效** | 乘积溢出可触发报错或得到回绕值，随后误判空候选或在灌入队列时失败。预分配也会在开始候选求解前消耗整批内存 | 让候选迭代器按需交给工作线程，队列容量只控制并发缓冲。统计总数单独处理溢出，统计字段不参与候选停止 |
| `isla/isla-axiomatic/src/page_table/setup.rs:1002–1037,1071–1101,1312–1315` | ARMv8 页表地址只取一个求解模型 | 启用页表设置且声明待求解地址时，固定为 **1 组地址**。页表模式**缺省关闭** | 在范围、对齐、互异约束下取得一个布局并具体化，后续每条 litmus 路径或 footprint 都使用这一布局。其它合法布局不进入探索 | 保留测试输入规定的地址约束。完整布局模式逐组求解并阻塞已见布局，或保留地址符号化。把 `Unknown` 与 `Unsat` 分开报告 |
| `isla/src/footprint.rs:424–471` | `--from-file` 的解码 clause 选择 | 模式缺省关闭。启用后同名多 clause 需要 `:<n>`，一次选 **1 条** | 输入有多条解码规则时，不带下标直接报错，带下标只探索指定规则 | 在该模式下省略下标时遍历每条匹配规则，保留 `:<n>` 供定向运行 |
| `isla/isla-axiomatic/src/footprint_analysis.rs:512–535`、`isla/isla-axiomatic/src/run_litmus.rs:417–418` | footprint 拒绝符号指令编码 | 只处理 `Event::Instr(Val::Bits(_))`。**缺省条件生效** | 看到符号 opcode 就返回 `SymbolicInstruction`，依赖分析以及后续 axiomatic 候选求解无法进行 | 在原路径守卫下枚举可满足的编码，或让 footprint 产物携带符号编码和守卫。一个求解模型不足以覆盖该路径 |
| `isla/src/execute-function.rs:76–80,109–136,201–217` | 显式 `Force` 合并策略 | 默认无 `Force` 规则。**显式配置后生效** | 将合并成功作为强制检查，运行期遇到指定规则的合并失败可终止进程。未探索的后续路径随之丢失 | 把中止式 `Force` 留给显式验证。完整探索中保留失败点的原路径并继续，输出失败位置 |
| `isla/src/opts.rs:105,381–399` | `--abstract` | 名单空，**缺省不触发，共享入口** | 显式替换函数体，内部控制流及其事件不再按原函数执行 | 保留显式抽象，缺省空。完整结果注明输入是否包含抽象 |
| `isla/src/opts.rs:109,543–545`、`isla/isla-lib/src/init.rs:243`、`isla/isla-lib/src/executor.rs:2810–2852` | `--fun-assumption` | 该 CLI 缺省没有额外假设。**缺省不触发，共享入口** | 参数匹配时用假设返回值替代函数调用，跳过函数体中本可见的分支和事件 | 保留显式假设，缺省空。继续记录命中的 `UseFunAssumption` 事件 |
| `isla/src/footprint.rs:154–168,472–485` | `opcode_bytes` 固定宽度 | **8 字节**，超出即退出。汇编或十六进制输入**缺省条件生效** | 在执行前拒绝超过 8 字节的输入。当前 B129 后端的 `from_bytes` 可以表示 9–16 字节 | 上界从实际表示与 ISA 编码能力派生，统一字节序处理。超过宿主短位向量容量时，用现有宽位向量表示或返回对应的明确类型错误 |
| `isla/isla-axiomatic/src/litmus/exp.rs:627–642` | litmus 二进制、十六进制表达式 | 二进制 **64 位**，十六进制 **16 位数字**。**缺省条件生效** | `partial_eval` 对更宽的字面量返回 `Unimplemented`。终态断言在 `run_litmus_setup` 期间求值，可在启动线程路径前拒绝测试 | 两种字面量共用现有宽字面量解析，保留宽度和高位 |
| `isla/isla-axiomatic/src/litmus.rs:770–798` | `self_modify.values` 高位丢失 | `B::from_str` 接受后只存 `lower_u64()`。**缺省条件生效** | 例如 B129 接受的宽值若高 64 位有置位，实际约束会把高位补零。原输入候选可能被去掉，也可能引入用户未指定的候选 | 解析后直接保留完整 SMT 位向量表达式，检查宽度与 `bytes * 8` 相符 |
| `isla/isla-axiomatic/src/sexp.rs:699–701`、`isla/isla-axiomatic/src/smt_model.rs:137–150` | 求解模型位向量解释 | 用 `B::from_str`。超过宿主位宽会报 `Overflow`。默认 axiomatic 请求求解模型，**缺省条件生效** | 宽 SMT 值可能因解释失败而缺少可用的候选结果或 `rf` 见证 | 让模型解释器保留长位向量，并核对终态解析和 `rf` 枚举的调用点 |

默认配置下 `isla-property` 的三项 setter 来自 `8fd59148`，在 `f983744c` 仍存在。`TaskState::with_execution_limits` 会因任一 `Some` 启用限制，触限经执行器返回错误，`all_unsat_collector` 将属性结果置为失败。`isla-property129` 在 `src/property129.rs:73–80` 直接使用 `TaskState::new()`。 [property.rs](/data1/baiyifan/workplace/isla-runner/isla/src/property.rs:73) · [execution_limits.rs](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/execution_limits.rs:457) · [executor.rs](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor.rs:3638)

## 已去除的共享缺省与公共选项核对

| 文件:行号 | 名称或键 | 当前状态 | 影响与处置 |
|---|---|---|---|
| `isla/isla-lib/src/executor/region_merge.rs:15`、`isla/isla-lib/src/executor/task.rs:112–118` | 原 `DEFAULT_REGION_STEP_BUDGET=8192` | **已去除硬编码缺省**。现为 `None` | 任务无显式覆盖时没有步数预算。配置项可保留，缺省不限 |
| `isla/isla-lib/src/config/region_options.rs:59–72`、`isla/isla-lib/src/init.rs:225–230` | 原 `MAX_REGION_MERGE_DEPTH=16` | **已去除硬编码缺省**。`None` 和 `-1` 均不限 | 公共初始化由已加载配置生成并冻结运行时选项。缺省不拒绝深区域 |
| `isla/src/opts.rs:85–113`、`isla/isla-lib/src/lib.rs:38–71` | `--max-depth`、`--unroll`、公共 `rlimit` | 当前公共 CLI 无这些参数，`lib.rs` 只有模块声明等入口 | 配置、执行器和 isarch 专属参数应按各自入口核对。共享初始化传入的 `bool_proof_rlimit` 缺省为 `0`，所审公共 CLI 未另给非零值 |
| `isla/isla-lib/src/executor/execution_limits.rs:139–164` | 通用 `ExecutionLimits::default()` | fork、回跳、路径深度、比例和片段上限缺省 `None`，区域规则空。`Truncate` 仍是触限处理策略 | 单独的 `Truncate` 无触发阈值。`isla-property` 用三个 setter 重新装入了阈值 |

原 `8,192` 和 `16` 的删除由 `0c985a9f` 的 diff 确认，该提交是当前 HEAD 的祖先。 [region_merge.rs](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/region_merge.rs:15) · [region_options.rs](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config/region_options.rs:59)

## 硬限制、诊断及其它边界

| 文件:行号 | 名称或键 | 当前值与默认状态 | 影响与处置 |
|---|---|---|---|
| `isla/src/footprint.rs:364–369,612`、`isla/src/execute-function.rs:138–143,234`、`isla/src/axiomatic.rs:412–418`、`isla/isla-axiomatic/src/run_litmus.rs:341–347,748–755` | `--timeout` | 缺省 `None`。指定后，执行器用逐路径时间，axiomatic 还给每次外部 Z3 调用传 `-T` | **时间硬限制，保留**。它不是整个 axiomatic 批次的统一墙钟外限，单独的 footprint 依赖分析也没有收到该参数 |
| `isla/src/axiomatic.rs:420–426`、`isla/isla-axiomatic/src/run_litmus.rs:752–754`、`isla/src/litmus-dump.rs:217–238` | `--memory` | 缺省 `None`。axiomatic 显式值传给外部 Z3 的 `-memory`。litmus-dump 解析后只调用 `run_litmus_setup`，该字段在这条调用链未应用 | **内存硬限制，保留**。将 litmus-dump 的帮助文案与实际作用对齐 |
| `isla/src/axiomatic.rs:973,1097` | `z3 head` | 最多 **15 字节**，错误摘要中生效 | **诊断，不动**。裁短的是打印前缀 |
| `isla/src/axiomatic.rs:196–234,369–385`、`isla/src/execute-function.rs:228–232,241–304`、`isla/src/footprint.rs:304–309,619–672` | 图、轨迹及简化开关 | 默认不画图。execute-function 默认不输出完整成功或错误轨迹。简化与隐藏按需开启 | **诊断，不动**。`--no-z3-model` 有额外交互，`rf` 枚举读取求解模型，完整模式仍需请求枚举所需的模型值 |
| `isla/src/footprint.rs:612,675–683`、`isla/src/client.rs:129–151`、`isla/isla-axiomatic/src/footprint_analysis.rs:567–595` | 首个错误后停止收集 | footprint 默认未设 `--continue-on-error`，其它两处直接报错。**缺省条件生效** | **结果收集行为**。符号执行在读队列之前已经返回，已产生的后续结果可能不再输出。轨迹诊断可保留当前模式。若完整模式突遇错误，应同时交付已完成结果与错误状态 |
| `isla/src/opts.rs:95–100,318–357` | `--probe*`、`--trace*` | 默认没有 CLI 追加的探针和跟踪目标。选项入口无条数上限 | **诊断，不动**。这些选项决定记录哪些事件 |
| `isla/src/litmus-dump.rs:240–246,281–292` | ArchSem 初始化导出 | 显式 `--archsem-initial` 后固定用 `setup.threads[0][0]` 的一份状态，并从一个求解模型具体化 | 仅导出限额。若导出契约需要覆盖所有初态，应记录每个不同初态或验证唯一性。当前格式可注明输出一份代表 |
| `isla/src/litmus-dump.rs:494–501,830–843` | Rocq 输出名称和位宽 | 构造子名删去泛型后缀。位数组输出最多 **128 位**，更宽触发断言 | 仅导出限额。需要宽值导出时按原位数组生成 Rocq 表达式。`BufWriter` 容量只影响缓冲 |
| `isla/isla-axiomatic/src/litmus.rs:246–270,319–339` | `sandbox` 汇编输入校验 | feature 启用时每块最多 **1,000 字节**，并校验字符。主包缺省未启用 | 外部汇编工具的输入防护，保留。它在执行前校验文本，和符号探索上限分开 |
| `isla/src/client.rs:61–75,178–203`、`isla/isla-elf/src/arch/aarch64.rs:107–118`、`isla/isla-elf/src/relocation_types.rs:273–289` | 消息、AArch64 指令与重定位宽度 | 消息长度前缀为 `i32`，client 指令为 `u32` 或四字节。ELF 按四字节指令与 ISA 重定位范围解析 | 协议和 ISA 语义，保留。扩展输入格式时应显式增加支持 |
| `isla/isla-mml/src/accessor.rs:149–168,425–436`、`isla/isla-mml/src/smt.rs:408–423`、`isla/isla-cat/src/smt.rs:141–162`、`isla/isla-sexp/src/lib.rs:38–49` | 位宽、事件索引和语法处理 | 位宽超过宿主 `B::MAX_WIDTH` 时切换到 S 表达式。事件索引按实际事件数定宽。MML 固定宽度用 `u32`。CAT 化简移除恒真或恒假的单位元。S 表达式宏跳过函数头后处理全部参数 | 保留现有类型和语法约束。这些位置没有候选数或探索深度上限 |
| `isla/isla-litmus/main.ml:12–31,40–50,65–84` | OCaml litmus 转换入口 | 文件列表逐一转换，`--stdin` 读到 EOF。`Buffer.create 1024` 是初始容量 | 输入转换和诊断，未发现探索限额 |
| `isla/src/opts.rs:87,251–268,359–374,532–542`、`isla/src/execute-function.rs:121–136` | 并发、定向输入、严格 IR 校验 | `-T` 缺省为可用并行度，探测失败退到 1。`-I`、`-R`、`--reset-constraint` 显式指定初态、重置或约束。严格 IR 校验由所选配置触发 | 并发、输入语义和配置一致性各有独立用途。它们不构成此区域的缺省探索预算 |

## 检索方法

- 用 `git -C isla ls-files` 和 `isla/Cargo.toml` 确定入口。扫描 `isla/src/*.rs`、`isla-lib/src/{init,lib}.rs`，以及 `isla-axiomatic`、`isla-cat`、`isla-mml`、`isla-elf`、`isla-sexp` 的 Rust 和语法源文件、`isla-litmus` 的 OCaml 和语法源文件。`isarch_main.rs` 与执行器、配置、SMT 实现仅跟读与本区域直接相连的调用点。
- 用 `rg -n` 搜索 `max-depth|unroll|rlimit|bool_proof_rlimit|finite_domain_max`、`max_|limit|budget|quota|timeout|depth|sample|discard|exhaustive`，再扫 `\.take\(|\.truncate\(|\.first\(|\.next\(|\.skip_while\(|\.retain\(|\.min\(`、`MAX_WIDTH|usize::MAX|as u8|as u32|try_from|overflow` 和长度比较。检查 `optflag`、`optopt`、`opt_get_default`、`TaskState::new`、`with_execution_limits`、`start_single`、`start_multi` 及收集器，确认每个值在哪一层实际生效。
- 用 `git blame` 查 `property.rs:73–77` 和 axiomatic 缺省，用 `git log -G` 查历史注册和常量，用 `git show 0c985a9f` 核对已去除的两个默认值。对 `usize` 的笛卡尔积、`u8` 中断编号等边界，结论来自类型和控制流，未做触界复现。

## 建议的改动清单

1. **先去除会直接截断符号执行的硬编码。** 将 `isla/src/property.rs:73–78` 改为 `TaskState::new()`，移除因此不用的 `ExecutionLimits` 导入。对照 `property129.rs:73–80`，复核触限错误已不再由这三个入口常量产生。`axiomatic.rs:321–334` 的 PC 上限继续缺省 `None`。
2. **让完整探索入口保留两条断言分支和完整汇合信息。** 修改 `isla/src/opts.rs:402–404` 及调用方的断言模式选择。`isla/src/execute-function.rs:118–120,204–217` 缺省开启合并，显式关闭和强制验证各走对应入口。`isla-lib/src/init.rs:92–125,172–184` 将成功结果的守卫和值交给后续任务，覆盖顶层 `let` 和寄存器两种初始化。对 `executor/task.rs:125–137` 的零编码退出规则，先把需要结束标记的测试入口改成显式选择。
3. **修正 axiomatic 的枚举和候选组织。** 将 `isla/src/axiomatic.rs:307,410,651–661` 的完整模式设为保留取指并枚举 `rf`。在 `isla-axiomatic/src/run_litmus.rs:713–735,778–830` 保证枚举所需模型值可用，阻塞精确的已见关系，且只有 UNSAT 才标为枚举完成。将 `run_litmus.rs:420–451` 改为流式消费线程路径组合，避免把完整性押在总数乘积上。`run_litmus.rs:283–290` 改用宽中断编号，并同步共享执行器的编号字段。
4. **去掉单选和缩窄造成的缺口。** `isla/src/footprint.rs:439–471` 省略 clause 下标时遍历全部匹配项，`:154–168` 用实际表示能力处理编码。`footprint_analysis.rs:512–535` 为符号 opcode 保留守卫与候选。`page_table/setup.rs:1071–1098` 为完整布局模式保留所有可行布局并准确报告 `Unknown`。`litmus/exp.rs:627–642`、`litmus.rs:781–798`、`sexp.rs:699–701` 分别改用保留完整位宽的解析或表示。
5. **把部分结果显式交付。** 在 `run_litmus.rs:364–370` 的显式 `discard` 和非完整候选模式中报告丢弃数或未完成状态。`footprint.rs:675–683`、`client.rs:138–151` 的完整输出继续交付已算出的路径，并保留错误状态。`litmus-dump.rs:107,217–238` 的 `--memory` 文案应反映它在当前调用链中的实际作用。
