# 用 Sail 最简模型写端到端能力测试：内层合并失败不连累外层，且合并后形状正确

## 背景与用户要求（2026-11-18）
"内层合并失败局部化"已合入 isarch（commit `ef42b028` feat、`9b70967e`/`ddddefc8` Rust 测试、`0bc1af75` 共享核心）。用户指出：**应该有一个 `test/` 下用 Sail 写的最简模型用例**，验证内层合并失败不连累外层，并且合并之后的**形状**正确。核心例子：外层 {a1,a2,a3} × 内层 {b1,c2,c3}：
- 外层 a1/a2/a3 只差常量，**可以合并**；内层 b1 与 c2/c3 留下的值不同，**不可合并**，但 c2、c3 同值，**可合并**；
- 完全笛卡尔积展开是 3×3 = **9** 条；正确的合并结果是 **2** 条：`{ a·b1 , a·c }`（`a`＝外层三取值已合并，`c`＝c2、c3 合并）。**外层汇合点不是只能有一种情况，而是根据内层的结果分组。**
用户的流程要求：**先由我创建骨架 → 你审核并填充完善 → 先 commit 提交测试 → 然后运行测试完成代码能力验收。** 骨架已提交为 `1fa5b060`（本工作树）：`test/path-merge/README.md`（形状与场景表）、`nested_merge_local_failure.sail`（Sail 骨架）、`test_nested_merge_local_failure.py`（Python 运行器骨架，沿用 `test/isla-sail/test_finite_domain.py` 的 `sail -plugin isla-sail/plugin.cmxs -isla` 编译形态）。

## 工作树
`.worktree/isla-sail-nested-tests-20261118`，分支 `test/sail-nested-merge-20261118`（基于 isla isarch@bebb68fd，已含共享区域核心与局部化）。只改此树的 `test/path-merge/`（及必要的测试辅助）；**不改 Isla 生产代码**（若发现被测能力确有缺陷，在报告里写清楚，不要为了让测试通过去改生产代码）。git 提交在本分支内完成，不 push，不合入。

## 步骤（详细）
### 第 1 步：审核骨架，写进审核意见（先不填充）
通读骨架三份文件，对照 `isla/src/execute-function.rs`（CLI 选项：`--path-merging`、`--traces`、`--model`、`--optimistic`、`-C` 配置、位置参数为函数名与实参，实参语法见约 :170–:200）、`isla-sail` 插件对"需要保留的函数"的要求（`--isla-preserve <fn>`，见 `test/isla-sail/test_finite_domain.py`）、IR 里字符串/整数值的表示，判断骨架设计是否可行；**重点核实**：
a. **如何造出"内层必然合并失败"的 Sail 写法**：骨架设想用"两臂留下不同的具体整数 k（`Val::I64` 具体值），之后被需要具体值的原语使用"；核对 `isla-lib/src/executor/region_merge.rs` 的值合并（`merge_val`/`concrete_required`、`IncompatibleState`/`UnionPayload`）确认**不同具体 I64、不同具体 String** 的确会拒绝合并、而**相同具体值**合并成功；若 Sail 编译会把常量折叠掉或把不同整数变成符号值，调整写法（可用 `string`、`int` 具体值、联合体不同构造子等），并在审核意见中说明选了什么、为什么。
b. **如何让 c2、c3 合并而 b1 不合并**：内层 `match z` 在 IR 里是嵌套 `if`（`z==1`? 否则 `z==2`? 否则 else），汇合顺序取决于最近后支配点：确认最内层先合 c2/c3，再与 b1 尝试合并失败；必要时调整 `match` 写法或用显式嵌套 `if`，使路径数恰为期望值。
c. **外层汇合点怎样"按内层结果分组"**：确认期望 2 条路径的**每条路径的守卫语义**：`{a∈{1,2,3} ∧ z==1}` 与 `{a∈{1,2,3} ∧ z∈{2,3}}`（用 `--model`/逐输入执行验证，不要只数路径条数）。
d. 路径数如何统计：`isla-execute-function --traces` 的输出格式（每条成功执行一个 trace，分隔符是什么），不合并时同一函数应得 9 条；若 `--traces` 输出里还有 error trace 或截断，说明如何区分。
e. 递归与平铺：`[execution_limits.path_merge] strategy`（递归 `recursive`／平铺 `flat`）如何通过 `-C` 配置或 `--merge-strategy` 选择（先 `rg` 确认当前 CLI/TOML 字段名，`isla/src/isarch/path_merge_options.rs`、`isla-lib/src/config/path_merge.rs`）；`execute-function` 是否读取该配置——若 `isla-execute-function` 不支持选择策略或路径合并配置，改用 `isarch` 的某个入口，或最小地给 `execute-function` 增加读取 `path_merge` 配置的能力（**这属于测试基础设施，先在审核意见里提出，我决定**；不要擅自改生产代码）。
把审核意见写进 `test/path-merge/REVIEW.md`（中文，列出每条疑问的结论与对骨架的修改建议）并**单独提交**（commit 1：审核意见）。

### 第 2 步：填充并完善测试（TDD：先写好全部用例，再运行）
按 README 的场景表 S1–S6，补全：
- `nested_merge_local_failure.sail`：各场景函数（S1 核心；S2 内层全同值→1；S3 内层三值互异→3；S4 三层嵌套仅最内层部分失败；S5 被调函数内层失败、调用方合并成功；S6 失败发生在外层汇合点自己：外层汇合后仍存活的变量各臂不同，外层这一层不合并（路径数>1）但**不连累更外层**——再套一层最外区域，最外层仍合并其余部分）。函数要足够小，每个场景的期望路径数与路径形状写在 Sail 注释和 README 里；**再加一个"控制变量"版本**（把内层失败的因素去掉，期望更少路径），证明测试骨架本身正确、红灯（若有）确由内层合并失败引起。
- `test_nested_merge_local_failure.py`：实现 `compile_sail`（保留所有场景函数）、`run_function`（临时写 TOML 配置：`[execution_limits.path_merge] enabled = true / strategy = ...`；合并关闭时用基线配置）、`count_paths`、以及每个场景的断言：(1) 不合并路径数 == 期望基线；(2) 合并后路径数 == 期望值，对 **recursive 与 flat 两种策略**各跑一次；(3) **语义等价**：对全部具体输入组合（a∈{1,2,3} × z∈{1,2,3} 等）逐一执行"合并"版与"不合并"版，返回值一致（或用 `--model` 取模型验证每条合并路径的守卫覆盖恰好那些输入）；(4) 形状：2 条路径各自覆盖的输入集合恰为 `{(a,1)}` 与 `{(a,2),(a,3)}` 的相应并集。去掉所有 `skipTest`。
- 测试用 `unittest`，可由 `python3 test/path-merge/test_nested_merge_local_failure.py --output <目录> [-v]` 直接运行，且能接入 `test/run_tests.rb` 现有风格（先看它如何注册 `test/isla-sail/*.py`，若有现成约定则接入，没有就写进 README 的运行说明）。
**填充完成后先 `git add`+commit（commit 2：测试用例），再运行**——用户要求"先 commit 提交，然后去运行测试"。

### 第 3 步：运行测试，完成能力验收
- 构建被测程序：`cargo build -p isla --bin isla-execute-function`（debug 即可；Z3 环境：`LIBRARY_PATH`/`LD_LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`，独立 `CARGO_TARGET_DIR`；`RUST_MIN_STACK=67108864`）。
- 运行全部场景；记录每个场景的：不合并路径数、合并后路径数（递归、平铺各一）、语义等价结果、耗时。把完整输出保存到 `.../raw/sail-nested-tests-20261118/`。
- **验收标准**：S1 合并后恰为 2 条且覆盖形状正确（递归与平铺都是）；S2→1；S3→3；S4–S6 的期望值（你在审核中确定）成立；控制变量版本路径数更少且符合预期。若某项**不通过**：不要改生产代码，也不要放宽断言——如实报告失败项、失败信息、最小复现，并判断是测试写法问题还是被测能力缺陷（若是后者，列出缺陷位置 `文件:行号`）。
- 再运行一次**反例对照**：在**没有局部化**的旧基线（`isarch@966486b7`，该提交没有局部化能力，可用 `git worktree add --detach`，复用已有 `.worktree/isla-verify-20261118` 若适用）上同一测试，确认 **S1 在旧基线上不是 2 条**（应当更多，因为内层失败使外层回退），证明该测试能区分有无这条能力。
- commit 3：把运行结果摘要写进 `test/path-merge/README.md` 的"验收记录"节（不含原始大日志）。

## 规则
中文；先检索复用已有测试辅助；防御性编程不写 fallback；不用环境变量做开关；Isla 保持模型通用；不过度测试。**报告用绝对路径**追加到 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节「Sail 端到端：内层合并失败不连累外层」（写前重读、局部编辑），原始数据放 `.../iter/raw/sail-nested-tests-20261118/`；不要写进 isla 工作树的 `agents/` 里的 result.md。单步 30 分钟无进展停下汇报。

## 补充（用户 2026-11-18）：理想一点的做法是放进 `isla/test/property/`，用现有 property 测试框架完成能力测试
用户的意见：骨架放在 `test/path-merge/` 也可以，但**更理想的是用 `isla/test/property`**（Sail 文件 + `.opts`，由 `test/run_tests.rb` 统一运行）。请这样处理：
1. **先看懂 property 框架的约定**：`test/run_tests.rb` 约 :140–:180 的 property 小节（`isla-property -A <名>.ir -p prop -T 2 -C ../../configs/plain.toml <.opts 内容>`；文件名后缀 `.sat`/`.unsat`/`.timeout` 的含义与期望退出码；`test/property/include/` 里的公共 Sail 头；`.sail_opts` 传给 sail 的选项；`.opts` 传给 isla-property 的选项）。`isla/src/property.rs` 是入口：**注意 `property.rs:73–78` 目前写死了三个执行限制（`max_backjumps_per_loop`、`max_path_depth`、`max_forks_per_branch`），而且它构造 `TaskState` 时没有读取配置里的 `[execution_limits.path_merge]`——即现在 `isla-property` 很可能根本不会做路径合并**（核实）。另一个任务 A2（分支 `fix/no-limits-core-20261118`）正在把这三个写死的限制改成 `TaskState::new()`；**你不要重复做这部分**，但需要的"让 `isla-property` 读取 `-C` 配置里的执行限制/`path_merge`（含 `strategy`）并支持 `--path-merging`"这一小段**测试基础设施**请在本分支里**最小地**实现（参照 `src/execute-function.rs:109–:122` 读取 `execution_limits` 与 `--path-merging` 的写法，复用，不新创），并在 `REVIEW.md` 里写明改动点，因为它会和 A2 在 `property.rs` 上有小冲突，由我合并时处理。
2. **分两层测试（都要做）**：
   - **语义层（property 框架）**：`test/property/nested_merge_*.unsat.sail` + `.opts`（开启 `--path-merging`、`strategy=recursive` 与 `flat` 各一份 `.opts` 或一份配置文件）。思路：Sail 里写 `reference(a,z)`（**不依赖合并的显式规格**，用 `match` 直接算期望返回值）和 `candidate(a,z)`（外层 3 × 内层 {b1,c2,c3} 的真实写法，内层留下不同具体值会让内层合并失败），`prop` 断言 `candidate(a,z) == reference(a,z)` 对所有输入成立。合并若错，`isla-property` 会找到反例；`.unsat` 的含义以框架约定为准（先读 `choice.unsat.sail`/`and_bits.unsat.sail` 的写法）。再给**对照**：故意写错的 `candidate`（`.sat`，应当找到反例），证明测试能抓出错误。S1–S6 的语义层各一份或合并成少数几个文件，保持"最简"。
   - **形状层（路径数）**：property 工具只判 sat/unsat，不能数路径。形状（S1 合并后恰 2 条、`{a·b1, a·c}`；S2→1；S3→3；以及不合并基线 9 条）继续放在 `test/path-merge/test_nested_merge_local_failure.py`（用 `isla-execute-function --path-merging --traces` 数路径），**两层共用同一批 Sail 模型文件**（把 Sail 模型放一处，另一处用相对路径 `$include` 或复制并注明来源，择简），避免两套写法漂移。
3. **验收口径更新**：第 3 步运行验收时，除形状层外，用 `ruby test/run_tests.rb`（先看它的构建依赖：`target/release/isla-property`；若只想跑 property 小节，查它是否支持过滤，否则直接按它的命令行手工运行并保存输出）跑新增的 property 用例：`.unsat` 全部通过，`.sat` 对照确实找到反例；在**旧基线**（无局部化，`isarch@966486b7`）上，形状层 S1 应不是 2 条（反例对照）；语义层在旧基线上也应通过（合并更少但语义一样）——如实记录。
4. 提交点调整为：commit 1 审核意见（`REVIEW.md`，含 property 框架可行性与 `property.rs` 的最小改动点）→ commit 2 测试用例（property 文件＋形状层，运行之前）→ commit 3 验收记录。

## 更正（用户 2026-11-18）：不是"c2、c3 同值"，而是"c2、c3 可以合并"
用户澄清：骨架里写的"c2、c3 留下相同的具体值"**不是要求**。真正的形状是：内层 {b1, c2, c3} **可以部分合并**——**c2 与 c3 可以合并（它们的值不必相同，只要合并规则允许，例如两个不同的具体 bitvector 值可写成 ite 合并）**，而 **b1 与 c2/c3 不可合并**（例如 b1 留下的值形态是合并规则拒绝的：具体 `I64`/`String` 的不同值、`Poison` 与已初始化值、不同构造子的联合体载荷等——选哪种由你在审核里核实并说明）。用户是**对着 Sail 代码**说的这个形状；**在 IR 里一个 fork 只有两条臂**，Sail 的三路 `match z { 1 => …, 2 => …, 3 => … }` 会编译成嵌套的二叉 `if`，合并顺序是先 c2/c3，再与 b1 尝试。**测试只需要在 Sail 层写出这个形状并能测出结果，不需要对 Isla 做任何特殊支持**（不要为此改生产代码）。
对骨架的修改要求：①`README.md`、`nested_merge_local_failure.sail`、测试脚本里把"c2、c3 同值"改成"c2、c3 可合并（值可不同）"；②S1 的 Sail 写法按上面选一种让 b1 不可合并、c2/c3 可合并的方案（c2、c3 写成**不同**的可合并值更能说明问题，比如 c2 令 `r = 0x02`、c3 令 `r = 0x03`，合并成 ite；b1 令不可合并的变量 `k` 取具体 `I64`/`String`，且 `k` 在 c2/c3 里取同一个值——这样 b1 只因 `k` 与 c 不合并，而 c2/c3 因 `k` 相同、`r` 可 ite 而合并；你可以选更好的写法）；③S3（内层三值互异）改为"内层三条臂两两都不可合并"；④期望路径数不变：S1 合并后 2 条 `{a·b1, a·c}`，不合并 9 条；并断言 2 条路径各自覆盖的输入集合（`z==1` 一条、`z∈{2,3}` 一条，`a` 取遍 1..3）。

## 再更正（用户 2026-11-18）：不要另起 Python 形状测试——直接扩展 property 测试框架，让它能验证路径条数与形状
用户："那你去扩展 property 的测试骨架不就好了吗，不要懒。" 因此**把形状层也做进 `test/property` 框架**，不再用 `test/path-merge/test_nested_merge_local_failure.py` 数路径（该骨架文件删除或迁移；保留的 README 内容并入 `test/property` 下的说明）。要扩展的点：
1. **`isla-property`（`isla/src/property.rs`）新增选项**：`--expect-paths <N>`（探索结束后要求**完成的（非 dead、非错误）路径数恰为 N**，否则非 0 退出并打印实际条数与每条路径的摘要）、`--print-paths`（打印路径条数与每条路径的守卫摘要，便于调试）、`--dump-paths <文件>`（JSON：每条路径的守卫公式 SMT-LIB 文本、返回值表达式、合并记录数）。路径应在 `isla-property` 现有的任务收集回调里统计（先读 `property.rs` 如何收集结果、如何判 sat/unsat，复用）；路径条数含义要写清（合并后保留下来的最终路径条数）。选项放在公共解析里，用 `opts.optopt`/`optflag`，帮助文本中文。
2. **`test/run_tests.rb` 的 property 小节扩展约定**：现有 `<name>.sat|unsat.sail`+`<name>.opts`。增加**同名多配置**能力：`<name>.<variant>.opts`（如 `.recursive.opts`、`.flat.opts`、`.nomerge.opts`）各自运行一次，`.opts` 里可带 `--path-merging` 与 `-C <含 path_merge.strategy 的 TOML>`（TOML 放 `test/property/include/` 或同目录 `*.toml`），**并支持期望路径数**：在 `.opts` 里直接写 `--expect-paths 2`（走上面的选项），或在同名 `.paths` 文件里按 variant 写 `recursive=2 flat=2 nomerge=9`（择简，先读 run_tests.rb 现有解析方式再定）。保持现有所有用例的行为不变（回归：现有 `test/property` 全部用例在扩展后仍通过，先记录改前通过数）。
3. **形状（哪条路径覆盖哪些输入）**：用 property 自己的 sat/unsat 机制表达：对每条期望的路径子集写一个 `prop_*`：例如断言"候选函数在 `z==1` 时的结果由 `reference` 规定"（语义层）；再用 `--dump-paths` 的 JSON，加一个小的 Ruby 辅助（`test/property/check_paths.rb` 或在 run_tests.rb 里）用 **z3（命令行或 Ruby 调用 `z3 -in`；先确认环境里有 `z3`）**检验"每条路径守卫等价于期望的谓词（如 `z == 1`、`z == 2 ∨ z == 3`，`a` 取遍）"，期望谓词写在同名 `.shape` 文件里（每行一个，SMT-LIB 片段，择简）。若 z3 校验在 `run_tests.rb` 里不好接，至少做到：`--dump-paths` 产出的 JSON 能被一个独立的小脚本核对，并把核对命令写进 `.opts` 的注释和 README。路径条数（`--expect-paths`）是**必须**做到的最低要求；守卫形状核对是**尽量做到**，做不到要说明原因并给出替代（例如用 `prop` 对"各取值落在哪条路径"做 sat/unsat 刻画）。
4. **所有 S1–S6 场景、递归与平铺各一份、不合并基线、控制变量、故意写错的 `.sat` 对照**都放进 `test/property`（命名建议 `nested_merge_s1.unsat.sail` 与 `nested_merge_s1.{recursive,flat,nomerge}.opts` 等）；Sail 模型只放一份，不要复制。
5. **提交点**不变：commit 1 审核意见（`REVIEW.md` 增加"property 框架扩展方案"：新增选项语义、`run_tests.rb` 约定、对现有用例的回归保证、与 A2 在 `property.rs` 的冲突点）；commit 2 测试用例＋框架扩展（运行之前）；commit 3 验收记录。**需要改的生产代码仅限测试基础设施**：`isla-property` 的选项、读取 `path_merge` 配置；**不得改区域合并等被测能力的代码**。

## 下一步（用户 2026-11-18）：并入最新 isarch；已知缺口用 XFAIL 标记；使测试分支可合入
验收结果很有价值：它在**真实 Sail 模型**上暴露了能力缺口——S1 合并后递归/平铺都是 6 条（预期 2），S3 9（预期 3），S4 8（预期 2），S5 6（预期 2），S6 4（预期 2）；语义层全部通过；旧基线递归同样 6 条。**外层汇合点不会把不同外层臂里"兼容的片段"跨臂归并**（每个 a 各自留下 z=1、z∈{2,3} 两组，三个 a 没有合并成一组）。这个缺口由另一个任务实现（"汇合点按兼容性分组合并"）；**你这一步不改被测能力**。
本步要做：
1. 在你的工作树里 `git merge isarch`（当前 `41321334`，含 A1/A2/poison 槽；`isla/src/property.rs` 与 A2 在 B64 限制初始化处会冲突——保留配置传递和诊断回调，且不得恢复写死的 `max_backjumps_per_loop`/`max_path_depth`/`max_forks_per_branch`；A2 已把它们改成 `TaskState::new()`，**探索限制缺省不设**：你测试里用到"无执行限制配置的默认入口保留旧探测限制"的做法要改为不设限制，若有测试依赖该限制，说明并调整）。
2. **XFAIL 机制**：在 property 框架里给"已知缺口、当前预期失败"的用例加标记（例如 `<name>.<variant>.xfail` 文件，内容写一行原因与指向，如"待实现：汇合点按兼容性分组，见 STATUS.md/result.md「Sail 端到端」"）。`run_tests.rb` 对有 xfail 标记的用例：**失败 ⇒ 报 XFAIL（计为通过，不使整体失败）；意外通过 ⇒ 报 XPASS 并让整体失败**（强制在缺口修复后删除标记）。把 S1、S3、S4、S5、S6 的 recursive/flat 形状（路径数）断言标 xfail；语义层（`.unsat` 全部）保持正常通过；`s2`、`s6_boundary`、控制变量保持正常。**不要为了变绿放宽路径数期望。**
3. 回归：现有 `test/property` 全部用例通过数与改前一致；新用例在 B64/B129 各跑一次，输出里 XFAIL 与通过清晰分开。`cargo fmt`；相关 Rust 测试通过；`ruby test/run_tests.rb ... --property-filter '^nested_merge_'` 退出码为 0。
4. 完成后给出"可合入 isarch"的明确结论；不合入，由我合。报告追加到你的章节「Sail 端到端：内层合并失败不连累外层」末尾新小节「并入最新 isarch 与 XFAIL」（绝对路径、写前重读、局部编辑）。
