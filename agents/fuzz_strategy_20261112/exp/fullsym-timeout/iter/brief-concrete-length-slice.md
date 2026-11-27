# 简报：具体化投影只走依赖锚点的定义（先审查方案，再实现与测量）

## 第一步：审查方案（不超过 30 分钟）

先完整读 Claude 的方案 [analysis-load-concrete-length-1128.md](analysis-load-concrete-length-1128.md) 和测量报告 [result-concrete-length-inner.md](result-concrete-length-inner.md)，再对照 `isla-lib/src/smt/finite_domain.rs` 的 `project_finite_definition`（约 `:658`）、`project_order_guard`、`project_finite_values`（约 `:822`）核对：

- 等价论证是否成立：不依赖 `source` 的定义，投影是否一定为 `None`。重点查 `ground::eval_projected`／`eval_assertion` 的直接求值，以及 `prefix.index.definitions` 缓存，看有没有可能对未改变的定义返回 `Some`。
- 断言子集是否精确：`changed` 的判定是否只看 `projected` 里为 `Some` 的符号。
- `projected` 是否还有别的调用方共享（`project_order_guard` 对其他符号调 `project_finite_definition`），`depends` 表能否安全共用。

审查结论写进报告开头的“方案审查”一节：同意、有条件同意（写明需要修改的地方），或者不同意（写明反例）。不同意就停在这里，交报告，不实现。

## 第二步：实现（审查通过后）

工作树 `.worktree/isla-load-long-20261126`，在当前分支 `probe/concrete-length-20261127`（头 `030f3136`）上**新开**分支 `perf/concrete-length-slice-20261128`。在测量探针之上实现，这样可以用同一套逐次入口计数对比；最终合入时由 Claude 把功能提交摘到 isarch 上，所以**功能提交与诊断提交分开**，功能提交不依赖探针代码。

1. 红测（`isla-lib` 里 `finite_domain` 现有测试旁）：
   - 构造一条定义链：大块不依赖 `source` 的守卫子图，加一段依赖 `source` 的写宽算式。新旧实现对每个候选返回的投影值逐个相同。
   - 计数断言：不依赖 `source` 的定义一次都不被访问。
   - `project_order_guard` 路径的同类对比。
   - 断言子集：只提到无关符号的断言不会被代入。
2. 实现，按方案第 1–3 条：惰性 `depends` 记忆表（迭代实现，不递归），`Visit` 跳过无关输入，断言扫描只扫子集。复用现有遍历写法，不新造抽象；内部优化，不加开关。
3. 回归：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64`）、`isla` 套件、Sail I1–I8、MRET。

## 第三步：测量

交 scheduler，本机 `public-Super-Server`，`-T 64`。输入和参数与 `result-concrete-length-inner.md` 的 600 秒场完全相同（`artifacts/concrete-length-inner/load600/command.json`），逐路径与整场限时 600 秒，外限 690 秒，不用 `--on-path-timeout dead`。只跑候选一场，基线直接用已有的 `load600` 数据。如果本机节点锁被别的批次占住超过 15 分钟，改投 `public-4090server`，同时在 4090 补跑一场基线（`f62a2c12` 构建），两场同节点对比。

要交的数据：最慢 10 次入口的墙钟、展开次数、去重符号、定义展开／断言投影／Z3 化简／其他的独占秒数，新旧并列；三个目标根的入口累计墙钟；逐根结果、拒绝原因、发布路径签名与基线是否一致；成功根、整场 CPU、峰值 RSS。

报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-concrete-length-slice.md`，以数据为主，结论简短。

## 规则

中文；TDD；遵循 `isla/AGENTS.md`；私有分支按功能提交，中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程（不用 nohup、setsid、&），长任务交 scheduler 并在本回合内轮询到结果、写进报告后才结束回合；磁盘卡住的命令直接重试；单步 30 分钟无进展就停下写进报告；总时长上限 4 小时，到点先交报告。
