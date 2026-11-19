# 简报：PMP 检查开销第二轮——表达式化简、折叠历史与剩余热点

## 背景
第一轮（`pmpcheck-cost.md`，result.md "PMP 检查区域开销分账与优化"，已合入 isarch）：64 项 PMP 检查（约 4.1 万步、1,452 个双侧分支、64 回边、63 次折叠）的线程 CPU 中位数 13.02/14.68 秒 → 8.34/6.08 秒（−36%/−59%）。优化了读守卫复用（`e4a7ecc9`）和共享寄存器表（`508ee68e`）。**剩余分账**（优化前）：`Ast::simplify` 28.6%–35.9%（最大单项；无 SMT 下 `DefineConst` 仍从 Isla 表达式翻译到 Z3 AST 并 `Ast::simplify`，每次调用约 1.1 万次定义登记，最大 6.1 万）、`Arc::make_mut` 状态写时复制 16.5%–19.8%、汇合与访问记录处理 15.9%–18.7%、解释执行余量 16.5%–17.5%、历史维护与折叠重编号 7%–8%（累计返回侧记录随折叠序号二次增长：88 → 39,458，单次折叠 CPU 4.75 → 61.36 毫秒）。

## 目标
继续降低同一负载的线程 CPU，**重点**：(1) 无 SMT 下不做 Z3 AST 翻译与 `Ast::simplify`（结构化简已足够时），或让化简结果缓存/增量；(2) 折叠时间随轮次的增长（每次折叠扫描累计后缀）改为只处理本轮新增；(3) 剩余的写时复制与汇合开销。通用优化，不改合并语义，不特判 RISC-V/PMP/函数名，不加探索限额；SMT 与无 SMT 共用同一逻辑（无 SMT 只是关闭 Z3 求解，判定分层、后续处理一份）。

## 任务
1. 工作树 `.worktree/isla-pmpcheck-cost2-20261119`，分支 `perf/pmpcheck-cost2-20261119`，基于 isla 当前 `isarch` 头；release 构建，官方 Z3 5.4。复用上一轮的探针口径与诊断补丁（`.worktree/isla-pmpcheck-cost-20261119/artifacts/profile.patch`、`scenario.toml`）：本机 120 秒、T32、无 SMT、全符号 LOAD，同样诊断模式对照（只计时模式给优化前后线程 CPU 中位数；细分模式给占比）。
2. 弄清 (1)：无 SMT 时 `DefineConst` 的 Z3 翻译与化简在哪里调用（`isla-lib/src/smt.rs`、`smt/` 下 translate/simplify 路径、`Solver::define_const`/`add_event`），它的结果被谁用（定义绑定、后续 `structural_bool`、有限域识别、模型取值）。只在确有读取者时才惰性化简/翻译；不得改变有 SMT 时的行为与认证语义。若需要，按"首次需要时才翻译"做惰性，并有缓存。需要先写红灯测试（计数：无 SMT 运行中 Z3 化简调用数；语义等价：同输入同结果，与旧路径逐值比较）。
3. 弄清 (2)：`fold_exit_frontiers` 对累计侧逐条收集 ID、对重复 ID 重编号、`attach_child_records`、`edit_suffix` 复制新侧后缀的成本；设计增量/共享方式（如持久化链或带版本的后缀共享、避免复制整段），保持记录语义（父子关系、`dead`、`value_symbols` 等）不变。
4. (3) 在分账里再取最大的 1 项做优化。
5. 每个优化单独提交，红绿先行；区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、`isla/test/path-merge/run_scenarios.py --bitvector both` 全量不得退化。Z3 测试用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设；先记基线失败清单，只报新增失败）。
6. 语义签收：PMP=2 judge（逐路径 450 秒以上，T32，本机），与既有签收一致（样例 0 接纳 0 次，样例 1 唯一接纳，守卫与后态唯一）。
7. 结果写入 result.md 新章节（先结论：优化前后线程 CPU、各类占比变化、剩余热点），详细分账追加到 `pmpcheck-cost.md` 的新小节。

## 规矩
中文；遵循 `isla/CLAUDE.md`（防御性编程，不要 fallback；新代码放合适文件；复用已有抽象；`cargo fmt`）；本机运行，不用 scheduler，不用 flock（本机另有无 SMT 长跑 `nosmt-long3`，约占 64 个线程，不要碰其进程与文件；探针时间指标请注明并行负载）；git 写操作只在工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
