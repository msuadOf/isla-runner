# 简报：用 Rust isarch 把 corpus entry 变成正式香山 Test Case，跑通 差分测试 循环

目标：符号执行求出的 corpus entry（页表前态 + 访存指令 + 期望结果，且已满足香山九段 PMA 输入域）→ 在 Rust isarch 内生成可编译的香山 Test Case（用模板方式把求解出的页表构建进 testcase）→ 交给香山 emu 跑 difftest → 收集差异。必须全在 Rust isarch（isla/src/isarch/fuzz/）里实现；tools/fuzz/*.py、difftest-xiangshan 下的 python 只作历史参考，不开发、不扩展（见根 CLAUDE.md）。

第一步：现状调查（只读，写入结果文档）
- 现有 campaign 的 `--executor difftest`（options.rs:74–118, difftest.rs）通过 Python worker 把 mutant 送到香山。弄清它如何把一个 corpus entry 变成程序：页表怎么摆、入口/汇编怎么拼、期望如何判。这是历史参考。
- 在 Rust 侧找：corpus entry 的数据结构（corpus.rs）、页表前态在 entry 中的表示、汇编/镜像输出现状（grep testcase/emit）。列出缺口。

第二步：实现（在 .worktree/ 下新建 worktree，基于 isla 的 fuzz/main 分支；不合入 isarch 主线）
- 新增 Rust 模块（例如 fuzz/testcase.rs）：输入 corpus entry（及共同输入域 JSON），输出：
  a) 页表布局：把求解出的页表项拆成各级页表页（每级页的物理地址、PTE 值），页表页放在输入域 allowed_ranges（DRAM）内且不与 reserved 区冲突；
  b) 模板化汇编（.S）+ 链接脚本：用固定模板，初始化阶段在 data 段/运行期写入各级页表页内容，设 satp/特权/CSR 前态，然后执行目标访存指令，最后以统一出口收尾；
  c) 元数据 JSON：入口、期望访存地址、PTE 清单，供后续 judge。
- 汇编必须可确定性生成；同一 entry 重复生成逐字节相同。
- 复用现有工具链/香山运行方式（交叉编译器、emu 路径、difftest 命令参照 difftest-xiangshan/ 里 profile/files.json 与 README，只当参考读取命令形态）。
- 在 CLI 加一个子模式（如 `isarch fuzz emit-testcase --corpus <dir> --out <dir>`），以及一个运行脚本入口，把 testcase 交给香山 emu 跑 difftest（emu 用本仓已有构建，参见 difftest-xiangshan/ 和 STATUS.md；不要重新构建香山）。香山运行如需较长时间交给 scheduler 或后台，别用 &。
- 先对 STORE 与 LOAD 的 corpus（exp/pagetable-loop/raw/ 下已导出的 initial-corpus）各取少量 entry（如 3–5 个）端到端：生成 → 编译 → emu 跑 → difftest 结果。
- 单测：golden 测试（小而全的预期汇编/页表文件），确定性测试；不要过度测试。

交付：exp/pagetable-loop/result-testcase-loop.md（结论先行：生成了几个 testcase、编译是否通过、emu 是否能跑到出口、difftest 是否报差异；若有差异给出最小复现与初步归因）；更新 status.md 摘要。可 commit 到自己的 worktree 分支，不 merge 主线，不删证据目录。遇到需要用户拍板的设计取舍，选最保守的并写进报告，不要提问。
