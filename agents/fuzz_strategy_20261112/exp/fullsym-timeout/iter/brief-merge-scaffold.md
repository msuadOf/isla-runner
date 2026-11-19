# 简报：path merge 场景测试"架子"（Codex gpt-6.2-sol 实现）

## 背景与分工
用户要逐个过目 path merge 的场景与能力。分工：**本任务由你搭架子**（测试框架 + 示例 + 填充指南），之后由 gpt-6.2-astra 往架子里填场景用例（约 40–60 个最简场景），再给用户审核。所以架子必须让"新增一个场景 = 加一个小文件"，且场景文件本身可读（用户要看）。

## 技术路径（先读再定，复用现有设施，不另起炉灶）
1. 先读现有设施：`isla/test/property/README-nested-merge.md`（`--expect-paths`、`--dump-paths`、`.shape`、`.opts`、`.xfail`、`nested_merge_s1..s6`、`include/check_paths.rb`）、`isla/test/run_tests.rb`、`isla/test/path-merge/`（看它是什么）、`isla/isla-lib/src/executor/tests/region_merge_tests.rs` 的现有 Rust 级测试写法。
2. 在 `isla/test/path-merge/`（或你认为更合适且复用 property 框架的位置，说明理由）建立"场景目录"：
   - 一个场景 = 一个目录或一组同名文件：最小 Sail 源码（5–20 行，不依赖 RISC-V 模型）、一份声明式元数据（建议 TOML：`id`、`group`（A值种类/B控制结构/C状态事件/D汇合分组）、`title`、`intent`（一句话：这个场景要求什么能力）、`expect_paths_merged`（合并后期望的完成路径数）、`expect_paths_unmerged`、`must_merge`/`must_not_merge` 的语义原因、`modes`（flat/recursive/off 都要跑）、`status`（`ready`/`todo`/`xfail`+原因））、可选 `.shape`（守卫形状）。
   - 元数据里每个字段缺省有合理值，astra 只需写 Sail + 几行 TOML。
3. 运行器：一个入口（如 `ruby test/run_tests.rb --path-merge-filter <正则>`，或独立脚本），对每个场景按 modes 分别运行（关闭合并为语义基线），自动做三件事：(a) 语义等价——合并后与不合并的完成路径集合在返回值/寄存器/内存上逐输入一致（复用 `--dump-paths` 与 `check_paths.rb` 的 Z3 核对）；(b) 路径计数——与 `expect_paths_*` 对比；(c) 形状（有 `.shape` 时）。flat 与 recursive 两个策略的结果必须一致（顺序无关性）；可选：对 D 组场景支持"打乱到达顺序"的变体（如有现成开关，没有就在报告里写明不做）。
4. 状态语义：`todo`（尚未实现的期望，运行时只打印不计失败）、`xfail`（已知失败，失败算 XFAIL，意外通过算 XPASS 并整体非零，沿用 property 的约定）。输出一张汇总表（场景 × 模式 × 通过/失败/XFAIL/TODO），并能输出 Markdown 版本（供用户审核，含每个场景的 Sail 源码与 intent）。
5. 写 `README`（中文）：如何新增场景、字段说明、如何运行、如何读汇总表。再提供一份"填充指南" `agents/path_merge_scenarios_20261119/FILL_GUIDE.md`：给 astra 用的，列出分组（A 值种类：相同/不同具体值、符号、具体与符号混合、bool、不同位宽、struct、vector、option、union 构造子相同/不同/负载不同、枚举；B 控制结构：单菱形、无 else、三路 match、嵌套、提前返回、臂内调用、循环、臂内异常/断言；C 状态与事件：写不同寄存器、同寄存器不同值、读写内存、事件次序、局部变量；D 汇合分组：3/4/5 片段、到达顺序无关）、场景编号规则（A3-concrete-diff-int）、模板、一个写好的完整范例、不能做什么（不假设特定分组算法，只写"应该合并出什么"的语义要求）。
6. 交付一个**样例集**：用架子写 6–8 个代表场景（每组至少一个，含一个必须合并、一个必须不合并、一个 xfail 例如现已知的 S1 那类、一个 todo），跑通并给出汇总表，证明架子可用。

## 范围与规矩
- 工作树：`.worktree/isla-merge-scaffold-20261119`，分支 `perf`之外用 `test/merge-scenarios-20261119`，基于 isla 子模块当前 `isarch` 头。只改测试与文档，不改 `isla-lib/src` 的实现（若发现必须改实现才能运行，停下写进报告）。
- TDD、`cargo fmt`（若动 Rust）、中文注释；输出放数据盘；本机运行，不用 scheduler，不加 flock；运行最小化（用 debug 程序、`-T 2` 即可，不要长跑），回合内等到结束，不留后台进程；git 只在工作树分支提交。
- Z3：官方 5.4（`LD_LIBRARY_PATH`/`LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`）；property 测试需要 Sail 与 Isla Sail 插件，按 README 的方式。
- 单步 30 分钟无进展就停下写报告。汇报：先结论（架子是否可用、如何运行、样例汇总表），再例子，并列出需要用户拍板的设计取舍。
