# Path merge 场景逐项审核

## 2026-11-19 用户裁定后收紧

**63 个场景，B64 与 B129 的结果逐格相同，共 262 PASS、68 XFAIL、48 TODO，入口退出 0，FAIL 和 XPASS 均为 0。** D4 和 D9 只交换源码嵌套次序，现在两者都达到一个出口，且该出口都覆盖 `x ∈ {0,1,2,3}`。D3 的目标同样是一条，当前仍为三条。下文的“原期望”取自本次起点 `isarch@963cf729` 的测试元数据。更早的 57 项审核保存在本文后半部分。[全量运行表](../../.worktree/isla-merge-tighten-20261119/output/acceptance.md) · [D4 守卫](../../.worktree/isla-merge-tighten-20261119/output/acceptance/D4-union-bridge/B64/recursive.shape.log) · [D9 守卫](../../.worktree/isla-merge-tighten-20261119/output/acceptance/D9-union-other-tree/B64/recursive.shape.log)

### 语义取舍表（现行）

| 场景 | 裁定后的验收条件 |
| --- | --- |
| A3、A4、A12、A18、D1、D5–D8 | 不同字符串、整数或列表元素都可以按原分支守卫选值。同一正常后继合为一条，各输入读回原标签、元素及规定的事件。D8 还须对同一棵树置换到达次序。 |
| D3 | 3、符号整数和 7 共同形成一个整数选择。每个整数消费者都要保留原输入下的值，本例只执行三位切片。 |
| D4、D9 | union 的标签按输入选择。在 P 活跃的输入里选择字符串，Q 携带单位值。两棵树必须得到相同的路径数与相同的输入划分，两份 `.shape` 都要求唯一的全域守卫。 |
| A9、A17、A20 | 位宽和值一起选择，读取 length 得到原生宽度。寄存器的初始化位也按守卫保存，未写臂保持未初始化，首次真正读取才使用该臂初值。 |
| C1、C4、C6、C7 | 合为一条。逐输入恰好保留原分支中的一笔写，包括目标、宽度和值。C4 的两笔公共初始化先执行。寄存器写的逐次观测范围见下表。 |
| C10、C11、C14 | 合为一条。C10 的裁定要求 x=1 一笔读、x=0 零笔读。C11 是内存写，按每个输入还原两笔写的先后。C14 的两次独立寄存器写可忽略相对次序，最终 R、S 及其数据依赖仍要正确。 |
| B8、B10、B11、B12 | 函数写完寄存器、不同轮数的循环退出、异常在调用方被捕获后，都可在共同正常后继合为一条。B11 的 x=0 是可达错误，单列错误终态，正常域合为一条。 |

### 能力矩阵（现行）

计数按场景，每项取两种位宽的共同结果。XFAIL 只用于观测与 off 一致、路径数或守卫形状仍不达标的项。TODO 缺少完整验收所需的观测或控制。E 组已计入本次全量汇总。[SATP 六个场景及消费者定位](review-satp.md)

| 能力 | 全通过 / XFAIL / TODO（场景数） | 当前边界 |
| --- | --- | --- |
| A 值表示 | 17 / 4 / 1 | 字符串与同标签字符串负载可合为一条。A4 的整数消费、A9/A17 的变宽值、A12 的列表仍分开。A20 缺初始化位观测。 |
| B 控制流 | 8 / 3 / 1 | 菱形、普通返回及纯调用等通过。B8、B10、B12 未在共同后继合为一条。B11 缺独立错误终态验收。 |
| C 状态与事件 | 8 / 3 / 3 | C14 忽略寄存器次序后可合并。C6、C7、C11 逐输入的写事件正确，路径数仍为两条。C8–C10 缺读事件的生效守卫。 |
| D 汇合点分组 | 5 / 1 / 3 | D1、D4、D5、D7、D9 均已验证唯一全域守卫。D3 留三条。D2 为占位，D6 缺寄存器读事件投影，D8 缺受控次序置换。 |
| E SATP 模式映射 | 0 / 6 / 0 | 六个场景的返回值与 off 一致。E5 在两种合并模式下各有五条，其余五个场景各有四条，目标均为一条。 |
| 合计 | **38 / 17 / 8** | 17 个 XFAIL 场景的 off 均通过；两种位宽、两种合并模式各记一次 XFAIL。 |

### 收紧后的清单

每行列出一项修改过的场景。“原→新”只计合并模式的正常出口。“实测”按 off / recursive / flat 排列，两个位宽相同。标有“补测”的 TODO 在独立副本中保留原 Sail 正文，仅启用执行；这些计数不计为该项通过。表中“审计”和“设计”的节号分别指向两份归因报告。[原则审计](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/merge-principle-audit.md) · [全函数值合并设计](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/total-merge-design.md) · [双位宽定向补测](../../.worktree/isla-merge-tighten-20261119/output/probe.md)

| 场景 | 原→新 | 当前结果与实测 | 归因或通过依据 |
| --- | --- | --- | --- |
| A4 不同整数 | 1→1 | XFAIL · 2/2/2 | 设计 §3。3、7 已在内层合并，切片前转换整数时发生区域外重试，重新分成两条。 |
| A9 不同位宽 | 2→1 | XFAIL · 2/2/2 | 设计 §2。当前合并要求同宽，分别执行时 length 能区分 4 和 8。 |
| A12 等长列表 | 1→1 | XFAIL · 2/2/2 | 设计 §2。当前按整表相等合并，两个单元素列表的首项不同。 |
| A17 union 内不同位宽 | 2→1 | XFAIL · 2/2/2 | 设计 §2。同为 P，负载仍有 4 位和 8 位两种宽度，缺少保留原宽度的选择。 |
| A18 union 内不同字符串 | 2→1 | PASS · 2/1/1 | 设计 §2–3。解开 P 后比较字符串，只有 x=1 时等于 c。 |
| A20 初始化状态 | 2→1 | TODO · 补测 2/1/1 | 设计 §2。off 的未写臂没有 R，合并 JSON 中 R 已有一个条件值，接口缺少可随 x 检查的初始化位。 |
| B8 被调函数写寄存器 | 1→1 | XFAIL · 2/2/2 | 审计 §2 的被调函数状态写。直接写与间接写得到原后态，两个分支仍分别完成。 |
| B10 不同循环次数 | 1→1 | XFAIL · 2/2/2 | 审计 §5 的循环出口。递归模式在 pc=12 报 HasBackEdge，一次与两次翻转结束后仍分别完成。 |
| B11 失败断言 | 1 正常＋1 错误→保持 | TODO · 补测 1/1/1 个正常出口 | 审计 §7。off 报 AssertionFailure；两个合并模式只报告 x=1 正常完成并返回成功。x=0 的独立错误终态未获验收。 |
| B12 捕获异常 | 1→1 | XFAIL · 2/2/2 | 审计 §5 的控制延续。在调用方捕获后，两臂返回位正确，仍有两个正常出口。 |
| C1 写同一寄存器 | 1→1 | PASS · 2/1/1 | 设计 §4。X 分别读回 01、11。运行器核对后态，逐笔寄存器写的次数仅列入元数据要求。 |
| C4 写不同寄存器 | 1→1 | PASS · 2/1/1 | 设计 §4。两个输入分别得到 (R,S)=(1,0)、(0,1)。运行器核对后态，无法从最终寄存器表区分公共初始化和分支写的次数。 |
| C6 写不同字节 | 1→1 | XFAIL · 2/2/2 | 审计 §2 的直接内存写。每个输入均保留 0x1000 上的一笔写和正确字节，写请求仍分开。 |
| C7 写不同地址 | 1→1 | XFAIL · 2/2/2 | 审计 §2 的直接内存写。每个输入恰有一笔写，地址为 0x1000 或 0x1001，仍分开完成。 |
| C10 条件读 | 2→1 | TODO · 补测 2/1/1，合并观测失败 | 设计 §4。正文在 x=0 读、x=1 跳过，与简报要求相反。合并导出缺逐笔守卫，未读臂的读值无法证明唯一。 |
| C11 交换内存写序 | 2→1 | XFAIL · 2/2/2 | 设计 §4。每个输入投影的两笔写都保持原序，当前用两条路径表示。 |
| C14 交换寄存器写序 | 2→1 | PASS · 2/1/1 | 设计 §4。采用忽略寄存器次序的配置，两臂共用一条路径，R=x、S=1−x。 |
| D1 四个片段 | 2→1 | PASS · 4/1/1 | 设计 §2–3。移除严格模式覆盖，y 选字符串，x 选高位，四个输入共用全域守卫。 |
| D3 混合整数 | 3→1 | XFAIL · 3/3/3 | 设计 §2–3。外层汇合报 IncompatibleState，切片前的整数转换又发生区域外重试。实际分组按 x 为 {0}、{1}、{2,3}，各组均覆盖两种 y。 |
| D4 union 第一棵树 | 3→1 | PASS · 3/1/1 | 设计 §2。Q 在 x=1 生效，P 的字符串在 P 域内可选；唯一守卫覆盖 {0,1,2,3}。已移除 XFAIL。 |
| D5 两臂字符串集合重叠 | 3→1 | PASS · 4/1/1 | 设计 §2–3。带守卫选择保留 b、c、d 的含义，四个输入均在同一组。 |
| D6 四臂读取 R | 4→1 | TODO · 补测 4/1/1 | 设计 §4。输入和读出值共八种组合，均在一组；当前导出缺少逐笔 ReadReg(R) 的守卫和次数。 |
| D7 五叶三个标签 | 3→1 | PASS · 5/1/1 | 设计 §2–3。五个叶子的字符串比较结果正确，八个输入共用一个出口。 |
| D8 置换到达次序 | 3→1 | TODO · 补测 5/1/1 | 审计 §2。现有次序覆盖全域，但 CLI 无法固定同一棵树并指定不同的片段到达排列。 |
| D9 union 第二棵树 | 3→1 | PASS · 3/1/1 | 设计 §2。交换嵌套次序后仍只有 {0,1,2,3} 一组，四个输入的标签与负载映射与 D4 相同。已移除 XFAIL。 |

A3 原已要求一条，本轮保持原元数据，两种位宽实测 2/1/1。A12、B8、B10、B12、C6、C7 在本次起点也已要求一条，表中的修改补全了语义要求或归因。C2 等未列入裁定的既有场景沿用原验收口径。

**验证范围。** C10 同时受夹具极性和事件导出限制。保留现有 Sail 正文，在元数据登记简报的输入极性并保留 TODO。后续若授权修改正文，需同时对调读分支与返回值规格，并在导出中按事件守卫对照。B11 保留独立错误终态的要求。A20、D6、D8 的单路径补测各自缺少初始化位、逐输入寄存器读事件或指定排列。C1、C4 的 PASS 只涵盖现有入口可比较的写后状态和路径数。C6、C7、C11 的内存事件序列则逐输入比较了次数、地址、宽度、数据与顺序。[C10 原读分支](../../.worktree/isla-merge-tighten-20261119/output/probe/C10-load-conditional/B64/off.paths.json) · [B11 关闭合并](../../.worktree/isla-merge-tighten-20261119/output/probe/B11-assert-leaf/B64/off.log) · [B11 递归合并](../../.worktree/isla-merge-tighten-20261119/output/probe/B11-assert-leaf/B64/recursive.log)

**复现。** 测试分支 `test/merge-tighten-20261119@16d8c047`，执行器 `963cf729`。本机 debug，Sail 0.20.1（446fb477），官方 Z3 5.4.0（d6c9b4fbb），两个 property 程序均链接该版本。按工作树 README 设置两个库路径和 PATH、构建 Sail 插件、用 `CARGO_TARGET_DIR="$PWD/output/target" cargo build --locked -j 4 --bin isla-property --bin isla-property129` 构建。property 使用 `-T 2`，配置继承 `configs/plain.toml`，具体值合并使用默认开启，单项外限 30 秒。全量命令如下。[README](../../.worktree/isla-merge-tighten-20261119/test/path-merge/README.md) · [运行日志](../../.worktree/isla-merge-tighten-20261119/output/acceptance.log) · [A4 与 D3 的重试位置](../../.worktree/isla-merge-tighten-20261119/output/diagnosis)

```sh
python3 test/path-merge/run_scenarios.py --bitvector both \
  --property-bin-dir output/target/debug \
  --output-dir output/acceptance --markdown output/acceptance.md
```

## 历史记录 · 57 项场景首次审核（d6ab4ee9）

新增 49 项，连同原有 8 项共 57 项。B64 和 B129 的三模式结果逐项一致，合计 **250 PASS、44 XFAIL、48 TODO**，最终入口退出 0。按场景计，38 项全部通过，11 项的合并计数或守卫形状偏离目标，8 项保留 TODO。最终入口在每种位宽执行 49 项、跳过 8 项；部分 TODO 的另行探查记录在各自条目。XFAIL 的返回值及已登记的寄存器、访存观测均通过逐输入对照。TODO 不计入已验证能力。[运行器原始 Markdown](../../.worktree/isla-merge-fill-20261119/output/acceptance.md) · [最终运行日志](../../.worktree/isla-merge-fill-20261119/output/acceptance.log)

**外层能按相同标签对齐，但桥接成员的归属还需要约定。** D5 的 {b,c}、{c,d} 得到 3 条，只有 c 跨外臂合并。D3 中 x 选分支，符号整数取自 unsigned(y)，汇合后仍从 IR 的 %i64 槽读回；三个片段实际合成 1 条。D4 与 D9 对输入给出完全相同的 union 值，只交换源码分支的嵌套次序，Q 就分别进入两个不同的 P 组。组数在两例中都是 2，区别由守卫形状检出。D7 在外层分别提供 {a,b} 和 {a,b,c} 两行，五个叶子对应的输入最终分成 {0,2}、{1,3} 与 {4,5,6,7} 三组。[D4 实际守卫](../../.worktree/isla-merge-fill-20261119/output/acceptance/D4-union-bridge/B64/recursive.shape.log) · [D9 实际守卫](../../.worktree/isla-merge-fill-20261119/output/acceptance/D9-union-other-tree/B64/recursive.shape.log)

**三项真实访存读受导出格式限制。** C8–C10 在两种位宽都实际运行过。关闭合并时每个输入的地址、有效读值和返回值都确定。合并后，执行器保存每笔读的生效守卫，property 的 JSON 只给出整条路径的守卫和全部访存记录。运行器因此要求未执行的读也有唯一数据，Z3 给出 sat。三项均保留原期望并标 TODO。把未生效事件按守卫投影后，才能评估逐输入的访存等价性。[路径导出](../../.worktree/isla-merge-fill-20261119/src/property/paths.rs) · [读守卫定义](../../.worktree/isla-merge-fill-20261119/isla-lib/src/executor/merge_record.rs) · [B64 探查](../../.worktree/isla-merge-fill-20261119/output/probe.log) · [B129 探查](../../.worktree/isla-merge-fill-20261119/output/probe-read129.log)

## 版本与复现

Isla 基线 `adfd96bc`，测试提交 `d6ab4ee9`，分支 `test/merge-fill-20261119`。在该工作树本机构建 debug B64 与 B129、Sail 插件；Sail 0.20.1（446fb477），Z3 官方 5.4.0（d6c9b4fbb）。两份 property 的动态链接均指向官方 libz3.so.5.4。每次 property 用 `-T 2`，每条外部命令外限 30 秒；基准配置为 `configs/plain.toml`，按场景设置 ordered_events。完整证据保存在本次独立工作树。[构建日志](../../.worktree/isla-merge-fill-20261119/output/build.log) · [各模式配置、IR 与路径 JSON](../../.worktree/isla-merge-fill-20261119/output/acceptance) · [实跑 IR 校验记录](../../.worktree/isla-merge-fill-20261119/output/ir.sha256)

在该 Isla 工作树根目录执行以下命令。

```sh
scenario_z3="$HOME/.local/opt/z3-official-d6c9b4fbb"
export PATH="$scenario_z3/bin:$PATH"
export LIBRARY_PATH="$scenario_z3/lib" LD_LIBRARY_PATH="$scenario_z3/lib"
make -C isla-sail
CARGO_TARGET_DIR="$PWD/output/target" cargo build --locked -j 6 --bin isla-property --bin isla-property129
python3 test/path-merge/run_scenarios.py --bitvector both \
  --property-bin-dir output/target/debug --output-dir output/acceptance --markdown output/acceptance.md
```

每条新场景的输入域只有 1–3 位。A12 把列表是否恰有一个元素和首项分别投影；A13–A16 同时检查标签与负载，避免把空标签误当作零负载。

下表和源码摘自最终 Markdown 导出，按编号重新排列。off、recursive、flat 的数字是可满足的正常完成路径数；有 .shape 的可执行项还核对精确的输入集合。运行器观测函数的最终出口；同一时刻有多少片段已到达某个内部汇合点需额外插桩。TODO 行若有补测，单独列出能观测到的部分。S1–S6、S6 边界、S1 控制及错误规格继续沿用既有 property 入口，本轮未重跑，不计入 57 项。[S1–S6 的规格与入口](../../.worktree/isla-merge-fill-20261119/test/property/README-nested-merge.md)

## A 值种类

| 场景 | 意图 | 期望 off → 合并 | 实测 off / recursive / flat（两种位宽） | 状态 |
| --- | --- | --- | --- | --- |
| [A1](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A1-concrete-diff-bits.sail) 合并两个不同的等宽位向量 | 让一次汇合保留两个具体位向量各自对应的输入。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A2](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A2-equal-int.sail) 读回相同具体整数 | 在汇合后读回相同具体整数，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A3](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A3-concrete-diff-string.sail) 合并后继续消费不同的具体字符串 | 同一汇合点应保留两种字符串，并在后续比较时选中对应值。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [A4](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A4-distinct-int.sail) 读回不同具体整数 | 在汇合后读回不同具体整数，用输入核对结果。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [A5](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A5-equal-string.sail) 比较相同具体字符串 | 在汇合后比较相同具体字符串，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A6](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A6-two-symbols.sail) 区分两个符号表达式 | 在汇合后区分两个符号表达式，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A7](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A7-mixed-bits.sail) 区分常量位和符号位 | 在汇合后区分常量位和符号位，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A8](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A8-boolean.sail) 读回不同布尔值 | 在汇合后读回不同布尔值，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A9](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A9-distinct-width.sail) 辨别不同位宽 | 在汇合后辨别不同位宽，用输入核对结果。 | 2 → 2 | 2 / 2 / 2 | ready |
| [A10](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A10-struct.sail) 读取结构体的两个字段 | 在汇合后读取结构体的两个字段，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A11](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A11-vector.sail) 读取定长向量的元素 | 在汇合后读取定长向量的元素，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A12](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A12-list.sail) 读取等长列表的首项 | 在汇合后读取等长列表的首项，用输入核对结果。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [A13](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A13-option-tag.sail) 辨别 Some 和 None | 在汇合后辨别 Some 和 None，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A14](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A14-union-equal.sail) 区分 union 的相同标签与相同负载 | 在汇合后区分 union 的相同标签与相同负载，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A15](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A15-union-payload.sail) 区分 union 的相同标签与不同负载 | 在汇合后区分 union 的相同标签与不同负载，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A16](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A16-union-tag.sail) 区分 union 的不同标签与单位负载 | 在汇合后区分 union 的不同标签与单位负载，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A17](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A17-union-width.sail) 读取同一构造子的负载宽度 | 在汇合后读取同一构造子的负载宽度，用输入核对结果。 | 2 → 2 | 2 / 2 / 2 | ready |
| [A18](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A18-union-string.sail) 比较同一标签的不同字符串 | 在汇合后比较同一标签的不同字符串，用输入核对结果。 | 2 → 2 | 2 / 2 / 2 | ready |
| [A19](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A19-enum.sail) 比较不同枚举成员 | 在汇合后比较不同枚举成员，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A20](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A20-init-slot.sail) 单臂初始化寄存器 | 检查一个出口拥有已写值、另一个仍保留入口未初始化槽时的分组。 | 2 → 2 | TODO / TODO / TODO | todo |
| [A21](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A21-mixed-int.sail) 读回具体与符号整数 | 在汇合后读回具体与符号整数，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [A22](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/A22-equal-symbol.sail) 复用同一个符号值 | 在汇合后复用同一个符号值，用输入核对结果。 | 2 → 1 | 2 / 1 / 1 | ready |

### A1-concrete-diff-bits · 合并两个不同的等宽位向量

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
让一次汇合保留两个具体位向量各自对应的输入。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两个值的位宽相同，一条路径可按守卫选择值。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  out_value = if x == 0b0 then 0b10 else 0b11;
  out_value == (0b1 @ x)
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 1))
true
```


### A2-equal-int · 读回相同具体整数

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后读回相同具体整数，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂的整数均为 3。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(3)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : range(0, 7) = if x == 0b0 then 3 else 3;
  out_value = get_slice_int(3, v, 0);
  out_value == 0b011
}
```


### A3-concrete-diff-string · 合并后继续消费不同的具体字符串

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
同一汇合点应保留两种字符串，并在后续比较时选中对应值。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　字符串的选择由输入决定，并能在后续比较时恢复。

**原因**　默认配置未启用具体值守卫合并，字符串差异保留两条路径。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let label = if x == 0b0 then "zero" else "one";
  out_value = if label == "zero" then 0b0 else 0b1;
  out_value == x
}
```


### A4-distinct-int · 读回不同具体整数

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
在汇合后读回不同具体整数，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两个三位非负整数都能无损表示为有守卫的整数。

**原因**　默认严格整数表示保留具体 3、7；两条路径的读回值均正确。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(3)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : range(0, 7) = if x == 0b0 then 3 else 7;
  out_value = get_slice_int(3, v, 0);
  out_value == (x @ 0b11)
}
```


### A5-equal-string · 比较相同具体字符串

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后比较相同具体字符串，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂都提供同一个字符串。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bool

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : string = if x == 0b0 then "cat" else "cat";
  out_value = v == "cat";
  out_value == true
}
```


### A6-two-symbols · 区分两个符号表达式

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后区分两个符号表达式，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两个等宽表达式可用分支守卫选取。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v : bits(1) = if x == 0b0 then y else not_vec(y);
  out_value = v;
  out_value == xor_vec(x, y)
}
```


### A7-mixed-bits · 区分常量位和符号位

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后区分常量位和符号位，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　常量零和符号位可以放入同宽 ITE。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v : bits(1) = if x == 0b0 then 0b0 else y;
  out_value = v;
  out_value == and_vec(x, y)
}
```


### A8-boolean · 读回不同布尔值

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后读回不同布尔值，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　单个布尔表达式可以表示两臂的真值。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bool

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : bool = if x == 0b0 then false else true;
  out_value = v;
  out_value == (x == 0b1)
}
```


### A9-distinct-width · 辨别不同位宽

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（2 条） / PASS（2 条）。
在汇合后辨别不同位宽，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 2。

**须保留独立路径**　宽度是后续 length 的输入；固定宽度的 ITE 不能同时保留两种宽度。

```sail
default Order dec
$include <prelude.sail>

type packet = { 'n, 'n in {4, 8}. bits('n) }

register path_x : bits(1)
register out_value : bool

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : packet = if x == 0b0 then 0xA else 0xAA;
  out_value = length(v) == 8;
  out_value == (x == 0b1)
}
```


### A10-struct · 读取结构体的两个字段

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后读取结构体的两个字段，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　字段同型且 lo 的差异可以用一位表示。

```sail
default Order dec
$include <prelude.sail>

struct Pair = { hi : bits(1), lo : bits(1) }

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : Pair = if x == 0b0 then struct { hi = 0b1, lo = 0b0 } else struct { hi = 0b1, lo = 0b1 };
  out_value = v.hi @ v.lo;
  out_value == (0b1 @ x)
}
```


### A11-vector · 读取定长向量的元素

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后读取定长向量的元素，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　同长向量各位置可独立选择。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : vector(2, bits(1)) = if x == 0b0 then [0b1, 0b0] else [0b1, 0b1];
  out_value = v[1] @ v[0];
  out_value == (0b1 @ x)
}
```


### A12-list · 读取等长列表的首项

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
在汇合后读取等长列表的首项，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两个列表都只有一个元素，其值可由守卫选择。

**原因**　严格列表合并要求整个列表相等，两个不同首项保留两条。

```sail
default Order dec
$include <prelude.sail>

val push_bit = {c: "cons"} : (bits(1), list(bits(1))) -> list(bits(1))

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : list(bits(1)) = if x == 0b0 then push_bit(0b0, [||]) else push_bit(0b1, [||]);
  out_value = match v { hd :: [||] => 0b1 @ hd, _ => 0b00 };
  out_value == (0b1 @ x)
}
```


### A13-option-tag · 辨别 Some 和 None

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后辨别 Some 和 None，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　可选值的标签由 x 唯一决定，Some 的负载为一位。

```sail
default Order dec
$include <prelude.sail>

$include <option.sail>

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : option(bits(1)) = if x == 0b0 then None() else Some(0b1);
  out_value = match v { Some(b) => 0b1 @ b, None() => 0b00 };
  out_value == (x @ x)
}
```


### A14-union-equal · 区分 union 的相同标签与相同负载

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后区分 union 的相同标签与相同负载，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　标签与一位负载都可按输入确定。

```sail
default Order dec
$include <prelude.sail>

union U = { P : bits(1), Q : unit }

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : U = if x == 0b0 then P(0b1) else P(0b1);
  out_value = match v { P(b) => 0b1 @ b, Q() => 0b00 };
  out_value == 0b11
}
```


### A15-union-payload · 区分 union 的相同标签与不同负载

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后区分 union 的相同标签与不同负载，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　标签与一位负载都可按输入确定。

```sail
default Order dec
$include <prelude.sail>

union U = { P : bits(1), Q : unit }

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : U = if x == 0b0 then P(0b0) else P(0b1);
  out_value = match v { P(b) => 0b1 @ b, Q() => 0b00 };
  out_value == (0b1 @ x)
}
```


### A16-union-tag · 区分 union 的不同标签与单位负载

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后区分 union 的不同标签与单位负载，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　标签与一位负载都可按输入确定。

```sail
default Order dec
$include <prelude.sail>

union U = { P : bits(1), Q : unit }

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : U = if x == 0b0 then Q() else P(0b1);
  out_value = match v { P(b) => 0b1 @ b, Q() => 0b00 };
  out_value == (x @ x)
}
```


### A17-union-width · 读取同一构造子的负载宽度

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（2 条） / PASS（2 条）。
在汇合后读取同一构造子的负载宽度，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 2。

**须保留独立路径**　同一 P 的负载宽度仍由后续消费者观测，严格表示下分作两条。

```sail
default Order dec
$include <prelude.sail>

type packet = { 'n, 'n in {4, 8}. bits('n) }
union U = { P : packet }

register path_x : bits(1)
register out_value : bool

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : U = if x == 0b0 then P(0xA) else P(0xAA);
  out_value = match v { P(b) => length(b) == 8 };
  out_value == (x == 0b1)
}
```


### A18-union-string · 比较同一标签的不同字符串

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（2 条） / PASS（2 条）。
在汇合后比较同一标签的不同字符串，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 2。

**须保留独立路径**　严格字符串口径下，同一 P 的互异负载各保留一条。

```sail
default Order dec
$include <prelude.sail>

union U = { P : string }

register path_x : bits(1)
register out_value : bool

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : U = if x == 0b0 then P("a") else P("c");
  out_value = match v { P(s) => s == "c" };
  out_value == (x == 0b1)
}
```


### A19-enum · 比较不同枚举成员

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后比较不同枚举成员，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　可用有限标签按输入选出枚举成员。

```sail
default Order dec
$include <prelude.sail>

enum Colour = { Red, Blue }

register path_x : bits(1)
register out_value : bool

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v : Colour = if x == 0b0 then Red else Blue;
  out_value = match v { Red => false, Blue => true };
  out_value == (x == 0b1)
}
```


### A20-init-slot · 单臂初始化寄存器

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

补测 2 / 1 / 1。off 的未写臂没有 R 字段，写臂为 1；合并后 R 是 ITE。运行器要求登记的寄存器在所有路径都已初始化，无法按输入断言初始化标志。
检查一个出口拥有已写值、另一个仍保留入口未初始化槽时的分组。

**须保留独立路径**　严格初始化形状下两臂应保留各自的槽状态。

**原因**　导出只有已初始化的标量值；需区分入口 Uninit 与 Init，并核对每组的槽状态。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then R = 0b1;
  out_value = x;
  true
}
```


### A21-mixed-int · 读回具体与符号整数

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后读回具体与符号整数，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　符号整数与单个具体值可用相同整数位宽按守卫选择。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(3)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v : range(0, 7) = if x == 0b0 then 3 else unsigned(y);
  out_value = get_slice_int(3, v, 0);
  out_value == (0b0 @ not_vec(x) @ or_vec(not_vec(x), y))
}
```


### A22-equal-symbol · 复用同一个符号值

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后复用同一个符号值，用输入核对结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两个分支指向同一个输入。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v : bits(1) = if x == 0b0 then y else y;
  out_value = v;
  out_value == y
}
```

## B 控制结构

| 场景 | 意图 | 期望 off → 合并 | 实测 off / recursive / flat（两种位宽） | 状态 |
| --- | --- | --- | --- | --- |
| [B1](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B1-nested-diamond.sail) 合并两层菱形分叉 | 完成内层和外层汇合，并保留四个输入对应的结果。 | 4 → 1 | 4 / 1 / 1 | ready |
| [B2](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B2-diamond.sail) 单菱形的共同后继 | 两条边选择一位数据，在同一个取反操作前汇合。 | 2 → 1 | 2 / 1 / 1 | ready |
| [B3](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B3-implicit-else.sail) 单臂赋值 | 省略 else 时核对未写分支的入口值。 | 2 → 1 | 2 / 1 / 1 | ready |
| [B4](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B4-three-match.sail) 三路 match 共用后继 | 穷举 00、01 和高位为 1 的默认分支。 | 3 → 1 | 3 / 1 / 1 | ready |
| [B5](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B5-one-inner.sail) 只在外层一臂再分叉 | 在内层和外层汇合后检查三个叶子的结果。 | 3 → 1 | 3 / 1 / 1 | ready |
| [B6](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B6-early-return.sail) 臂内提前返回 | 核对提前返回和走到函数末尾的两条调用路径。 | 2 → 1 | 2 / 1 / 1 | ready |
| [B7](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B7-pure-call.sail) 单臂调用纯函数 | 只有 x=1 时调用纯函数计算翻转位。 | 2 → 1 | 2 / 1 / 1 | ready |
| [B8](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B8-write-call.sail) 臂内调用写寄存器函数 | 比较直接写与通过被调函数写的最终寄存器。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [B9](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B9-read-call.sail) 臂内调用读寄存器函数 | 比较通过调用和直接读取同一寄存器的结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [B10](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B10-unequal-loops.sail) 两臂执行不同次数的有界循环 | 左臂翻转一次，右臂翻转两次，在循环结束后读回局部值。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [B11](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B11-assert-leaf.sail) 失败断言是独立错误出口 | 区分 x=0 的断言失败与 x=1 的正常完成。 | 1 → 1 | TODO / TODO / TODO | todo |
| [B12](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/B12-caught-exception.sail) 调用方捕获臂内异常 | 把被捕获的异常与普通返回投影为不同的一位。 | 2 → 1 | 2 / 2 / 2 | xfail |

### B1-nested-diamond · 合并两层菱形分叉

B64、B129（off / recursive / flat）　PASS（4 条） / PASS（1 条） / PASS（1 条）。
完成内层和外层汇合，并保留四个输入对应的结果。

期望完成路径数为 off 4，recursive 和 flat 各 1。

**必须合并**　四种结果都是两位位向量，且状态写入相同。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(2)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  out_value = if x == 0b0 then {
    if y == 0b0 then 0b00 else 0b01
  } else {
    if y == 0b0 then 0b10 else 0b11
  };
  out_value == (x @ y)
}
```


### B2-diamond · 单菱形的共同后继

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
两条边选择一位数据，在同一个取反操作前汇合。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　共同后继只需要被选择的一位。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  let v = if x == 0b0 then 0b1 else 0b0;
  out_value = not_vec(v);
  out_value == x
}
```


### B3-implicit-else · 单臂赋值

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
省略 else 时核对未写分支的入口值。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　一位 ITE 可以选择旧值或新值。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  var v = 0b0;
  if x == 0b1 then v = 0b1;
  out_value = v;
  out_value == x
}
```


### B4-three-match · 三路 match 共用后继

B64、B129（off / recursive / flat）　PASS（3 条） / PASS（1 条） / PASS（1 条）。
穷举 00、01 和高位为 1 的默认分支。

期望完成路径数为 off 3，recursive 和 flat 各 1。

**必须合并**　三臂都提供两位结果，默认臂保留 x。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(2)
register out_value : bits(2)

function prop(x : bits(2)) -> bool = {
  path_x = x;
  out_value = match x { 0b00 => 0b11, 0b01 => 0b10, _ => x };
  out_value == xor_vec(x, not_vec(x[1 .. 1]) @ not_vec(x[1 .. 1]))
}
```


### B5-one-inner · 只在外层一臂再分叉

B64、B129（off / recursive / flat）　PASS（3 条） / PASS（1 条） / PASS（1 条）。
在内层和外层汇合后检查三个叶子的结果。

期望完成路径数为 off 3，recursive 和 flat 各 1。

**必须合并**　外层跳过内层时直接给出零。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  out_value = if x == 0b0 then 0b0 else {
    if y == 0b0 then 0b0 else 0b1
  };
  out_value == and_vec(x, y)
}
```


### B6-early-return · 臂内提前返回

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
核对提前返回和走到函数末尾的两条调用路径。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　返回调用点时两出口都交付一位结果。

```sail
default Order dec
$include <prelude.sail>

function pick(x : bits(1)) -> bits(1) = {
  if x == 0b0 then return 0b0;
  0b1
}

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  out_value = pick(x);
  out_value == x
}
```


### B7-pure-call · 单臂调用纯函数

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
只有 x=1 时调用纯函数计算翻转位。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　调用没有额外效应且返回位宽相同。

```sail
default Order dec
$include <prelude.sail>

function flip(b : bits(1)) -> bits(1) = not_vec(b)

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  out_value = if x == 0b0 then y else flip(y);
  out_value == xor_vec(x, y)
}
```


### B8-write-call · 臂内调用写寄存器函数

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
比较直接写与通过被调函数写的最终寄存器。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂都写同一个一位寄存器一次。

**原因**　这组间接写与直接写分别到达出口；后态相同于 off，未达一条的目标。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)
function put(b : bits(1)) -> unit = { R = b }

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then put(0b0) else R = 0b1;
  out_value = R;
  out_value == x
}
```


### B9-read-call · 臂内调用读寄存器函数

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
比较通过调用和直接读取同一寄存器的结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂都读取 R 一次，最终值可条件选择。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)
function getR() -> bits(1) = R

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  R = y;
  out_value = if x == 0b0 then getR() else not_vec(R);
  out_value == xor_vec(x, y)
}
```


### B10-unequal-loops · 两臂执行不同次数的有界循环

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
左臂翻转一次，右臂翻转两次，在循环结束后读回局部值。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　循环结束后只保留最终一位，且没有外部效应。

**原因**　两种迭代次数结束后仍有两条完成路径，最终翻转位核对通过。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  var b = 0b0;
  if x == 0b0 then {
    foreach (i from 0 to 0) { b = not_vec(b) }
  } else {
    foreach (i from 0 to 1) { b = not_vec(b) }
  };
  out_value = b;
  out_value == not_vec(x)
}
```


### B11-assert-leaf · 失败断言是独立错误出口

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

补测各日志均有 1 条正常路径。off 另报 AssertionFailure，进程退出 3；两种合并配置均报告 ok。JSON 不能核对失败叶子的守卫与发布情况。
区分 x=0 的断言失败与 x=1 的正常完成。

**须保留独立路径**　一条正常路径外还应有一个错误叶子；错误不能吞掉正常结果。

**原因**　property 将未捕获错误作为整次执行失败；需导出错误种类与守卫，分别断言正常和错误各一条。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then assert(false);
  out_value = x;
  out_value == 0b1
}
```


### B12-caught-exception · 调用方捕获臂内异常

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
把被捕获的异常与普通返回投影为不同的一位。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　异常被捕获后有共同的正常后继。

**原因**　捕获异常后与普通返回仍各占一条，捕获结果核对通过。

```sail
default Order dec
$include <prelude.sail>

union exception = { Stop : unit }
function maybe(x : bits(1)) -> bits(1) = if x == 0b1 then throw(Stop()) else 0b0

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  out_value = try { maybe(x) } catch { Stop() => 0b1 };
  out_value == x
}
```

## C 状态与事件

| 场景 | 意图 | 期望 off → 合并 | 实测 off / recursive / flat（两种位宽） | 状态 |
| --- | --- | --- | --- | --- |
| [C1](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C1-same-register-diff-value.sail) 同一寄存器接收两种值 | 把同一寄存器上的条件写入合成一条路径，并保留最终读回值。 | 2 → 1 | 2 / 1 / 1 | ready |
| [C2](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C2-different-memory-events.sail) 保留不同数量的访存事件 | 保留一臂的一次写和另一臂的两次写，以及各自的地址和数据。 | 2 → 2 | 2 / 2 / 2 | ready |
| [C3](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C3-symbolic-memory-read.sail) 保留符号访存读值 | 在汇合后继续使用实际访存产生的符号字节，并保留读事件。 | 2 → 1 | 2 / 1 / 1 | ready |
| [C4](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C4-disjoint-writes.sail) 两臂写不同寄存器 | 比较执行结束时两个寄存器的完整后态。 | 2 → 1 | 2 / 1 / 1 | ready |
| [C5](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C5-register-read.sail) 从两臂读取不同寄存器 | 检查两份入口寄存器值都能在对应守卫下读回。 | 2 → 1 | 2 / 1 / 1 | ready |
| [C6](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C6-store-same.sail) 同地址写不同字节 | 核对每个输入恰好一次写及其地址和字节。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [C7](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C7-store-address.sail) 不同地址写相同字节 | 核对每个输入恰好一次写及其地址和字节。 | 2 → 1 | 2 / 2 / 2 | xfail |
| [C8](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C8-load-same.sail) 两臂从同地址读取 | 以 y 指定可读字节的低位，比较实际读事件及返回字节。 | 2 → 1 | TODO / TODO / TODO | todo |
| [C9](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C9-load-address.sail) 两臂从不同地址读取 | 以 y 指定可读字节的低位，比较实际读事件及返回字节。 | 2 → 1 | TODO / TODO / TODO | todo |
| [C10](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C10-load-conditional.sail) 只在一个分支读取 | 以 y 指定可读字节的低位，比较实际读事件及返回字节。 | 2 → 2 | TODO / TODO / TODO | todo |
| [C11](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C11-memory-order.sail) 两笔写的顺序相反 | 逐输入比较两个地址的写入先后。 | 2 → 2 | 2 / 2 / 2 | ready |
| [C12](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C12-local-reassign.sail) 覆盖局部变量 | 两个分支改写同一个局部变量再读回。 | 2 → 1 | 2 / 1 / 1 | ready |
| [C13](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C13-let-scope.sail) 分支内同名 let | 核对两个作用域中的同名绑定只影响各自的结果。 | 2 → 1 | 2 / 1 / 1 | ready |
| [C14](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/C14-register-order.sail) 严格寄存器写序成环 | 检查 R 后 S 和 S 后 R 的两条有序路径。 | 2 → 2 | 2 / 2 / 2 | ready |

### C1-same-register-diff-value · 同一寄存器接收两种值

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
把同一寄存器上的条件写入合成一条路径，并保留最终读回值。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂对同一寄存器写入等宽位向量。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(2)
register X : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then X = 0b01 else X = 0b11;
  out_value = X;
  out_value == (x @ 0b1)
}
```


### C2-different-memory-events · 保留不同数量的访存事件

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（2 条） / PASS（2 条）。
保留一臂的一次写和另一臂的两次写，以及各自的地址和数据。

期望完成路径数为 off 2，recursive 和 flat 各 2。

**须保留独立路径**　两臂访存事件数量不同，合成无条件访存序列会改变行为。

```sail
default Order dec
$include <prelude.sail>
val store = {c: "platform_write_mem"} : (unit, int, bits(64), int, bits(8)) -> bool

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then {
    let _ = store((), 64, 0x0000000000001000, 1, 0xA1);
    ()
  } else {
    let _ = store((), 64, 0x0000000000001000, 1, 0xB2);
    let _ = store((), 64, 0x0000000000001001, 1, 0xC3);
    ()
  };
  out_value = x;
  true
}
```


### C3-symbolic-memory-read · 保留符号访存读值

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
在汇合后继续使用实际访存产生的符号字节，并保留读事件。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂读取同一个已取得的字节，后续只选择返回位。

```sail
default Order dec
$include <prelude.sail>
val load = {c: "platform_read_mem"} : (unit, int, bits(64), int) -> bits(8)
val "assume" : bool -> unit

register path_x : bits(1)
register path_mem : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  let byte = load((), 64, 0x0000000000001000, 1);
  assume(byte[7 .. 1] == 0b0000000);
  path_x = x;
  path_mem = byte[0 .. 0];
  let high = if x == 0b0 then 0b0 else 0b1;
  out_value = high @ byte[0 .. 0];
  out_value == (x @ path_mem)
}
```


### C4-disjoint-writes · 两臂写不同寄存器

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
比较执行结束时两个寄存器的完整后态。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　每个寄存器在未写分支都有确定的入口值。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)
register S : bits(1)

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  R = 0b0;
  S = 0b0;
  if x == 0b0 then R = 0b1 else S = 0b1;
  out_value = R @ S;
  out_value == (not_vec(x) @ x)
}
```


### C5-register-read · 从两臂读取不同寄存器

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
检查两份入口寄存器值都能在对应守卫下读回。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　读操作不改变后态，输出位宽相同。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)
register S : bits(1)

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  R = y;
  S = not_vec(y);
  out_value = if x == 0b0 then R else S;
  out_value == xor_vec(x, y)
}
```


### C6-store-same · 同地址写不同字节

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
核对每个输入恰好一次写及其地址和字节。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂写请求同宽、同种类，差异字段可以带守卫。

**原因**　默认配置保留两条写路径，地址与各自写入的字节均与 off 一致。

```sail
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : (unit, int, bits(64), int, bits(8)) -> bool

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then {
    let _ = store((), 64, 0x0000000000001000, 1, 0xA1);
    ()
  } else {
    let _ = store((), 64, 0x0000000000001000, 1, 0xB2);
    ()
  };
  out_value = x;
  true
}
```


### C7-store-address · 不同地址写相同字节

B64、B129（off / recursive / flat）　PASS（2 条） / XFAIL（2 条） / XFAIL（2 条）。
核对每个输入恰好一次写及其地址和字节。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂写请求同宽、同种类，差异字段可以带守卫。

**原因**　默认配置保留两条写路径，每个输入的地址与字节均与 off 一致。

```sail
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : (unit, int, bits(64), int, bits(8)) -> bool

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then {
    let _ = store((), 64, 0x0000000000001000, 1, 0xA1);
    ()
  } else {
    let _ = store((), 64, 0x0000000000001001, 1, 0xA1);
    ()
  };
  out_value = x;
  true
}
```


### C8-load-same · 两臂从同地址读取

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

补测 2 / 1 / 1。off 通过；两种合并均因未生效读的字节仍被比较而报 FAIL。
以 y 指定可读字节的低位，比较实际读事件及返回字节。

**必须合并**　每臂恰好一次读；相同种类和宽度允许按守卫选择地址与数据。

**原因**　两种位宽实跑时 off 通过；合并路径的 JSON 缺每笔读的生效守卫，未执行那笔读的数据也被要求唯一。需按输入过滤事件后对照。

```sail
default Order dec
$include <prelude.sail>

val load = {c: "platform_read_mem"} : (unit, int, bits(64), int) -> bits(8)
val "assume" : bool -> unit

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v = if x == 0b0 then {
    let b = load((), 64, 0x0000000000001000, 1);
    assume(b == (0b0000000 @ y));
    b
  } else {
    let b = load((), 64, 0x0000000000001000, 1);
    assume(b == (0b0000000 @ y));
    b
  };
  out_value = v[0 .. 0];
  out_value == y
}
```


### C9-load-address · 两臂从不同地址读取

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

补测 2 / 1 / 1。off 通过；两种合并各得到一条覆盖两个地址选择的路径，JSON 缺每笔读的守卫，重放报 FAIL。
以 y 指定可读字节的低位，比较实际读事件及返回字节。

**必须合并**　每臂恰好一次读；相同种类和宽度允许按守卫选择地址与数据。

**原因**　两种位宽实跑时 off 通过；合并路径的 JSON 缺每笔读的生效守卫，未执行那笔读的数据也被要求唯一。需按输入过滤事件后对照。

```sail
default Order dec
$include <prelude.sail>

val load = {c: "platform_read_mem"} : (unit, int, bits(64), int) -> bits(8)
val "assume" : bool -> unit

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v = if x == 0b0 then {
    let b = load((), 64, 0x0000000000001000, 1);
    assume(b == (0b0000000 @ y));
    b
  } else {
    let b = load((), 64, 0x0000000000001001, 1);
    assume(b == (0b0000000 @ y));
    b
  };
  out_value = v[0 .. 0];
  out_value == y
}
```


### C10-load-conditional · 只在一个分支读取

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

补测 2 / 1 / 1。off 通过；合并后 JSON 含一笔读，另一臂在 off 没有这笔读。数据唯一性检查和预期计数均失败。
以 y 指定可读字节的低位，比较实际读事件及返回字节。

**须保留独立路径**　另一臂没有读事件，无条件读会改变执行迹。

**原因**　两种位宽实跑时 off 通过；合并路径的 JSON 缺每笔读的生效守卫，未执行那笔读的数据也被要求唯一。需按输入过滤事件后对照。

```sail
default Order dec
$include <prelude.sail>

val load = {c: "platform_read_mem"} : (unit, int, bits(64), int) -> bits(8)
val "assume" : bool -> unit

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v = if x == 0b0 then {
    let b = load((), 64, 0x0000000000001000, 1);
    assume(b == (0b0000000 @ y));
    b
  } else {
    0x00
  };
  out_value = v[0 .. 0];
  out_value == and_vec(not_vec(x), y)
}
```


### C11-memory-order · 两笔写的顺序相反

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（2 条） / PASS（2 条）。
逐输入比较两个地址的写入先后。

期望完成路径数为 off 2，recursive 和 flat 各 2。

**须保留独立路径**　按固定地址的访问次序审阅，两种相反次序分别保留。

```sail
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : (unit, int, bits(64), int, bits(8)) -> bool

register path_x : bits(1)
register out_value : bits(1)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then {
    let _ = store((), 64, 0x0000000000001000, 1, 0xA1);
    let _ = store((), 64, 0x0000000000001001, 1, 0xA1);
    ()
  } else {
    let _ = store((), 64, 0x0000000000001001, 1, 0xA1);
    let _ = store((), 64, 0x0000000000001000, 1, 0xA1);
    ()
  };
  out_value = x;
  true
}
```


### C12-local-reassign · 覆盖局部变量

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
两个分支改写同一个局部变量再读回。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　旧值已被覆盖且无外部写。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  var v = y;
  if x == 0b0 then v = not_vec(v) else v = 0b0;
  out_value = v;
  out_value == and_vec(not_vec(x), not_vec(y))
}
```


### C13-let-scope · 分支内同名 let

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（1 条） / PASS（1 条）。
核对两个作用域中的同名绑定只影响各自的结果。

期望完成路径数为 off 2，recursive 和 flat 各 1。

**必须合并**　两臂的局部绑定离开作用域后只留返回位。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  out_value = if x == 0b0 then { let b = not_vec(y); b } else { let b = y; b };
  out_value == xor_vec(not_vec(x), y)
}
```


### C14-register-order · 严格寄存器写序成环

B64、B129（off / recursive / flat）　PASS（2 条） / PASS（2 条） / PASS（2 条）。
检查 R 后 S 和 S 后 R 的两条有序路径。

期望完成路径数为 off 2，recursive 和 flat 各 2。

**须保留独立路径**　两种写序相互矛盾，单一固定寄存器次序不能满足二者。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)
register S : bits(1)

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  if x == 0b0 then { R = 0b0; S = 0b1 } else { S = 0b0; R = 0b1 };
  out_value = R @ S;
  out_value == (x @ not_vec(x))
}
```

## D 汇合点分组

| 场景 | 意图 | 期望 off → 合并 | 实测 off / recursive / flat（两种位宽） | 状态 |
| --- | --- | --- | --- | --- |
| [D1](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D1-four-fragments.sail) 四个片段按兼容性汇合 | 两条结果路径各取两个外层臂的片段，并保留内层字符串区别。 | 4 → 2 | 4 / 2 / 2 | ready |
| [D2](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D2-five-fragments.sail) 五个片段汇合 | 让一个汇合点接收五个片段，并覆盖两种到达次序。 | 占位；见 D7、D8 | TODO / TODO / TODO | todo |
| [D3](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D3-i64-bridge.sail) 三个 I64 片段 3、符号值、7 | 检查含符号桥接成员的三个守卫是否各有确定归属。 | 3 → 3 | 3 / 1 / 1 | xfail |
| [D4](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D4-union-bridge.sail) P("a")、Q(())、P("c") 的分组 | 核对两个 P 负载冲突时 Q 的归属。 | 3 → 3 | 3 / 2 / 2 | xfail |
| [D5](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D5-overlap.sail) 外层两臂的标签集合分别是 {b,c} 和 {c,d} | 核对两个 c 跨外臂汇合且只覆盖(0,1) 和 (1,0)。 | 4 → 3 | 4 / 3 / 3 | ready |
| [D6](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D6-four-register-reads.sail) 四个结果组各自读取 R | 每个叶子先读同一 R，再写互异字符串；每组都应保留自己的读事件。 | 4 → 4 | TODO / TODO / TODO | todo |
| [D7](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D7-five-labels.sail) 五个叶子按 a、b、c 分三组 | 五个互斥叶子各给出 a、b、a、b、c，核对完整的三组输入。 | 5 → 3 | 5 / 3 / 3 | ready |
| [D8](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D8-permute-five.sail) 改变五片段到达次序后守卫分组一致 | 五个互斥叶子各给出 a、b、a、b、c，核对完整的三组输入。 | 5 → 3 | TODO / TODO / TODO | todo |
| [D9](../../.worktree/isla-merge-fill-20261119/test/path-merge/scenarios/D9-union-other-tree.sail) P("a")、Q(())、P("c") 的分组 | 只交换判别条件的嵌套次序，检查同一输入映射下的三个目标组。 | 3 → 3 | 3 / 2 / 2 | xfail |

### D1-four-fragments · 四个片段按兼容性汇合

B64、B129（off / recursive / flat）　PASS（4 条） / PASS（2 条） / PASS（2 条）。
两条结果路径各取两个外层臂的片段，并保留内层字符串区别。

期望完成路径数为 off 4，recursive 和 flat 各 2。

**必须合并**　对同一个内层输入，两臂的字符串相同且结果位宽一致。

**须保留独立路径**　默认的具体值表示要求两个活跃字符串保持在各自的组内。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(2)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  var label : string = "init";
  let high : bits(1) = if x == 0b0 then {
    label = if y == 0b0 then "left" else "right";
    0b0
  } else {
    label = if y == 0b0 then "left" else "right";
    0b1
  };
  out_value = high @ (if label == "left" then 0b0 else 0b1);
  out_value == (x @ y)
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 1))
(declare-const path_y (_ BitVec 1))
(= path_y #b0)
(= path_y #b1)
```


### D2-five-fragments · 五个片段汇合

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

既有占位只返回 true；五叶分组和顺序控制分别见 D7、D8。其元数据没有给出有效的分组期望。
让一个汇合点接收五个片段，并覆盖两种到达次序。

**原因**　还需构造恰好五个片段的 Sail，并确定输入分组。

```sail
default Order dec
$include <prelude.sail>

function prop() -> bool = true
```


### D3-i64-bridge · 三个 I64 片段 3、符号值、7

B64、B129（off / recursive / flat）　PASS（3 条） / XFAIL（1 条） / XFAIL（1 条）。
检查含符号桥接成员的三个守卫是否各有确定归属。

期望完成路径数为 off 3，recursive 和 flat 各 3。

**须保留独立路径**　待用户审核：3 与 7 在严格整数口径下互斥，符号成员独立归类；三组的归属不依赖到达顺序。

**原因**　实测全部三个片段进入一组；IR 中汇合后消费的整数槽为 %i64。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(2)
register path_y : bits(1)
register out_value : bits(3)

function prop(x : bits(2), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let v : range(0, 7) = if x == 0b01 then unsigned(y) else if x == 0b00 then 3 else 7;
  out_value = get_slice_int(3, v, 0);
  let hi = x[1 .. 1];
  let lo = x[0 .. 0];
  out_value == (hi @ or_vec(hi, not_vec(lo)) @ or_vec(or_vec(hi, not_vec(lo)), y))
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 2))
(declare-const path_y (_ BitVec 1))
(= path_x #b00)
(= path_x #b01)
(= ((_ extract 1 1) path_x) #b1)
```


### D4-union-bridge · P("a")、Q(())、P("c") 的分组

B64、B129（off / recursive / flat）　PASS（3 条） / XFAIL（2 条） / XFAIL（2 条）。
核对两个 P 负载冲突时 Q 的归属。

期望完成路径数为 off 3，recursive 和 flat 各 3。

**须保留独立路径**　待用户审核：严格标签与负载下 P 的两种字符串各占一组，Q 单独一组，避免任选一个 P 接纳 Q。

**原因**　实测 Q 与 P(「a」) 同组，P(「c」) 独立；守卫划分少一组。

```sail
default Order dec
$include <prelude.sail>

union U = { P : string, Q : unit }

register path_x : bits(2)
register out_value : bits(2)

function prop(x : bits(2)) -> bool = {
  path_x = x;
  let v : U = if x == 0b01 then Q() else if x == 0b00 then P("a") else P("c");
  out_value = match v { Q() => 0b01, P(s) => if s == "a" then 0b00 else 0b10 };
  out_value == (x[1 .. 1] @ and_vec(not_vec(x[1 .. 1]), x[0 .. 0]))
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 2))
(= path_x #b00)
(= path_x #b01)
(= ((_ extract 1 1) path_x) #b1)
```


### D5-overlap · 外层两臂的标签集合分别是 {b,c} 和 {c,d}

B64、B129（off / recursive / flat）　PASS（4 条） / PASS（3 条） / PASS（3 条）。
核对两个 c 跨外臂汇合且只覆盖(0,1) 和 (1,0)。

期望完成路径数为 off 4，recursive 和 flat 各 3。

**必须合并**　两个 c 有相同活跃字符串，合成一条。

**须保留独立路径**　严格字符串口径保留 b 与 d 各一条，二者都不能进入 c 组。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register path_y : bits(1)
register out_value : bits(2)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  let label = if x == 0b0 then {
    if y == 0b0 then "b" else "c"
  } else {
    if y == 0b0 then "c" else "d"
  };
  out_value = if label == "b" then 0b00 else if label == "c" then 0b01 else 0b10;
  out_value == (and_vec(x, y) @ xor_vec(x, y))
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 1))
(declare-const path_y (_ BitVec 1))
(and (= path_x #b0) (= path_y #b0))
(distinct path_x path_y)
(and (= path_x #b1) (= path_y #b1))
```


### D6-four-register-reads · 四个结果组各自读取 R

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

补测 4 / 4 / 4，四个守卫与读值已核对。每个叶子首次从未写过的 R 取值，读后才登记 path_z。JSON 无逐组 ReadReg，完整读迹仍待测。
每个叶子先读同一 R，再写互异字符串；每组都应保留自己的读事件。

**须保留独立路径**　四个活跃标签各一组，每组的迹都必须出现 ReadReg(R)。

**原因**　运行器导出访存事件与最终寄存器值；缺逐组的 ReadReg(R)、守卫与事件次序，后态正确仍可能漏读事件。

```sail
default Order dec
$include <prelude.sail>

register R : bits(1)

register path_x : bits(1)
register path_y : bits(1)
register path_z : bits(1)
register out_value : bits(1)

function prop(x : bits(1), y : bits(1)) -> bool = {
  path_x = x;
  path_y = y;
  var label : string = "";
  let data = if x == 0b0 then {
    if y == 0b0 then { let b = R; label = "a"; b } else { let b = R; label = "b"; b }
  } else {
    if y == 0b0 then { let b = R; label = "c"; b } else { let b = R; label = "d"; b }
  };
  path_z = data;
  out_value = data;
  let tag = if label == "a" then 0b00 else if label == "b" then 0b01 else if label == "c" then 0b10 else 0b11;
  tag == (x @ y)
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 1))
(declare-const path_y (_ BitVec 1))
(declare-const path_z (_ BitVec 1))
(and (= path_x #b0) (= path_y #b0))
(and (= path_x #b0) (= path_y #b1))
(and (= path_x #b1) (= path_y #b0))
(and (= path_x #b1) (= path_y #b1))
```


### D7-five-labels · 五个叶子按 a、b、c 分三组

B64、B129（off / recursive / flat）　PASS（5 条） / PASS（3 条） / PASS（3 条）。
五个互斥叶子各给出 a、b、a、b、c，核对完整的三组输入。

期望完成路径数为 off 5，recursive 和 flat 各 3。

**必须合并**　两个 a 同组，两个 b 同组。

**须保留独立路径**　严格字符串下 a、b、c 各有一个继续执行的出口。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(3)
register out_value : bits(2)

function prop(x : bits(3)) -> bool = {
  path_x = x;
  let label = if x[2 .. 1] == 0b00 then {
    if x[0 .. 0] == 0b0 then "a" else "b"
  } else {
    if x[2 .. 2] == 0b1 then "c" else if x[0 .. 0] == 0b0 then "a" else "b"
  };
  out_value = if label == "a" then 0b00 else if label == "b" then 0b01 else 0b10;
  out_value == (x[2 .. 2] @ and_vec(not_vec(x[2 .. 2]), x[0 .. 0]))
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 3))
(and (= ((_ extract 2 2) path_x) #b0) (= ((_ extract 0 0) path_x) #b0))
(and (= ((_ extract 2 2) path_x) #b0) (= ((_ extract 0 0) path_x) #b1))
(= ((_ extract 2 2) path_x) #b1)
```


### D8-permute-five · 改变五片段到达次序后守卫分组一致

B64、B129（off / recursive / flat）　TODO / TODO / TODO。

期望与 D7 同为 5 / 3 / 3，须对同一逻辑树的不同到达排列分别验证。
五个互斥叶子各给出 a、b、a、b、c，核对完整的三组输入。

**必须合并**　两个 a 同组，两个 b 同组。

**须保留独立路径**　严格字符串下 a、b、c 各有一个继续执行的出口。

**原因**　需在同一逻辑树上置换汇合点收到的片段，并逐次核对相同守卫集合；CLI 未提供该控制。

```sail
default Order dec
$include <prelude.sail>

register path_x : bits(3)
register out_value : bits(2)

function prop(x : bits(3)) -> bool = {
  path_x = x;
  let label = if x[2 .. 1] == 0b00 then {
    if x[0 .. 0] == 0b0 then "a" else "b"
  } else {
    if x[2 .. 2] == 0b1 then "c" else if x[0 .. 0] == 0b0 then "a" else "b"
  };
  out_value = if label == "a" then 0b00 else if label == "b" then 0b01 else 0b10;
  out_value == (x[2 .. 2] @ and_vec(not_vec(x[2 .. 2]), x[0 .. 0]))
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 3))
(and (= ((_ extract 2 2) path_x) #b0) (= ((_ extract 0 0) path_x) #b0))
(and (= ((_ extract 2 2) path_x) #b0) (= ((_ extract 0 0) path_x) #b1))
(= ((_ extract 2 2) path_x) #b1)
```


### D9-union-other-tree · P("a")、Q(())、P("c") 的分组

B64、B129（off / recursive / flat）　PASS（3 条） / XFAIL（2 条） / XFAIL（2 条）。
只交换判别条件的嵌套次序，检查同一输入映射下的三个目标组。

期望完成路径数为 off 3，recursive 和 flat 各 3。

**须保留独立路径**　待用户审核：严格标签与负载下 P 的两种字符串各占一组，Q 单独一组，避免任选一个 P 接纳 Q。

**原因**　实测 Q 与 P(「c」) 同组，P(「a」) 独立；守卫划分少一组。

```sail
default Order dec
$include <prelude.sail>

union U = { P : string, Q : unit }

register path_x : bits(2)
register out_value : bits(2)

function prop(x : bits(2)) -> bool = {
  path_x = x;
  let v : U = if x == 0b00 then P("a") else if x == 0b01 then Q() else P("c");
  out_value = match v { Q() => 0b01, P(s) => if s == "a" then 0b00 else 0b10 };
  out_value == (x[1 .. 1] @ and_vec(not_vec(x[1 .. 1]), x[0 .. 0]))
}
```

**期望守卫形状**

```smtlib
(declare-const path_x (_ BitVec 2))
(= path_x #b00)
(= path_x #b01)
(= ((_ extract 1 1) path_x) #b1)
```

## 能力矩阵（历史，d6ab4ee9）

| 能力 | 已通过的边界 | 与目标有差距或待测的边界 |
| --- | --- | --- |
| A 值表示（18 ready / 3 xfail / 1 todo） | 等宽位向量、布尔值、具体与符号整数混合、struct、vector、option、枚举及 union 标签可核对；不同宽度与严格字符串负载保持区分 | 不同具体字符串、不同具体 I64、不同列表首项未达一条；原始初始化状态尚不能逐输入比较 |
| B 控制流（8 / 3 / 1） | 单菱形、缺 else、三路 match、嵌套、提前返回、纯调用和读调用符合目标 | 写调用、不同次数循环、捕获异常均留两条；缺未捕获错误叶子的结构化守卫 |
| C 状态与事件（9 / 2 / 3） | 位向量寄存器的后态、分支局部值、共同前缀的读、写的条数与次序通过 | 两个单笔写场景保留两条；臂内读缺逐事件守卫 |
| D 分组（3 / 3 / 3） | 四叶两组、{b,c}/{c,d} 三组、五叶三组的完整守卫通过 | I64 与 union 桥接归属偏离保守目标；逐组 ReadReg、固定树的受控置换待测，D2 为原占位 |

## 当前 XFAIL 归因 Top 5（历史，d6ab4ee9）

按现象归类，共 11 个场景。每项在两个合并模式、两种位宽各计一次 XFAIL。下列调用、循环和写事件现象只定位到相应夹具；对未导出的位置，无法区分是候选准入、区域退出还是值构造拒绝。

| 类别 | 场景数 | 实测与依据 |
| --- | ---: | --- |
| 桥接成员的分组取舍 | 3 | D3 的 I64 符号成员连接两端，3→1。D4、D9 都是 3→2，Q 的伙伴随树形改变。两种策略在同一树上完全一致。 |
| 严格值表示 | 3 | A3、A4 的互异具体字符串与整数，A12 的不同首项列表均是 2→2。严格值合并对这些表示比较整值；A11 的向量有逐元素构造规则。 |
| 写请求带有分支差异 | 2 | C6 仅改字节，C7 仅改地址；事件正确，各留两条。 |
| 臂内调用改变退出或状态 | 2 | B8 通过函数写 R，B12 通过异常返回调用方，均保留两条；纯调用 B7、读调用 B9 为一条。 |
| 循环次数不同 | 1 | B10 一次和两次翻转给出预期后态，离开循环后仍有两条。 |

## 待用户审核的语义取舍（历史，d6ab4ee9）

| 场景 | 本轮采用的期望与理由 | 另一种口径对验收的影响 |
| --- | --- | --- |
| A3、A4；A18、D1、D3–D9 中使用严格标签或整数的场景 | A3/A4 单独审阅消费者能否处理有守卫的字符串／整数，目标 1。分组专题采用评审建议的严格值边界，以便明确哪些输入同组。 | 若默认必须支持所有具体值的带守卫表示，需要重审依赖严格标签的形状；若整数与字符串必须始终具体，A3/A4 可保留两条。 |
| D3 的 3、符号值、7 | 采用 3 组。当 3 与 7 需保持具体时，让符号成员独立，给每个输入一个固定归属。 | 若所有后续整数消费者均支持三路选择，可以接受 1 组。本例的位投影通过，仅覆盖该消费者。 |
| D4、D9 的 Q 归属 | 采用 3 组。同标签下两种字符串冲突时，Q 单独成组，分组可由输入复现。 | 若有明确的标签归属规则，也可定义 2 组；需要同时规定 Q 与哪个 P 同组。 |
| C1、C4、C6、C7 | 相同位宽的寄存器后态可按输入选值，倾向 1 条。单笔写请求的地址或数据可带守卫时也倾向 1 条；要求每个输入恰好产生原来那一笔写。 | 若下游逐条消费具体后态或固定写请求，可以要求保留两条。寄存器的 1 条已通过，访存写的 1 条尚未达到。 |
| C10、C11、C14 | C10 原定无读和一次读各一条；C11、C14 对固定的相反事件次序保留两条。 | 若消费者按每笔事件的守卫过滤，可允许 C10 合一条，x=1 必须仍有零笔读。若支持整条序列的条件选择，C11 也可能用一条表示。 |
| A9、A17、A20 | 宽度可被 length 观测，要求不同宽度有各自的出口；A20 保守要求保留写入与未初始化两种槽状态。 | 若允许带宽度标签的和类型，或允许按守卫保留初始化位，需先证明使用者可恢复两臂各自的宽度或初始化状态。 |

本轮仅提交独立 Isla 分支上的场景、守卫与 README 索引。现有 D2 按简报的新增边界保留，D7 承担五叶验收，D8 记录在输入映射和分支树均固定时置换到达次序的目标。B11、D6、A20 的额外探查使用相同 Sail 正文临时打开执行，完整观测仍待补齐。
[补测表](../../.worktree/isla-merge-fill-20261119/output/probe-todo.log) · [原始审查建议](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/groupmerge-review.md)
