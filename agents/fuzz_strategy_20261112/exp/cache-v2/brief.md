# 任务：按"现行整套流程"，为 LOAD、STORE 两个 clause 各输出一份二进制 DAG 缓存，作为后续实验的输入

中文，先结论再数字（见仓库根 GPT_SAY.md）；术语 corpus / corpus entry / mutant。不做 git 写操作；不动 `.worktree/` 里其他会话的运行目录、`scheduler/`、`isla/`、`sail-riscv/` 已提交内容；需要改 Rust 源码时停下写报告，不要自己改。本机负载高：求解并发 ≤ 8，新增磁盘 ≤ 10GB；同一步 30 分钟无进展停下写报告。

## 硬性要求（用户明确要求）
- **不要沿用旧命令**（campaign 的 export-command.json、旧 step7 的 done.json 命令都不要照抄；它们带了 `--prestate x1=...`、`satp`、`menvcfg` 等被钉死的前态和固定的 `--instruction-bits`）。
- 你自己读**现行流程**来决定命令：`isla/src/isarch/fuzz/`（尤其 mod.rs、options.rs、dag.rs、io.rs）、`.worktree/isla-testcase-20261112` 与 `.worktree/isla-randfill-20261112` 里的 README/specs、`isla/agents/path_merge_call_support/fuzz-architecture.md`、`fuzz-dag-export.md`、`fuzz-step*.md`、`isla/agents/path_merge_call_support/fuzz-isarch-loop-smoke.md`，以及可用 isarch 二进制的 `--help`。哪个二进制/分支是"最新的、含缓存读写选项（如 `--path-cache-write/read`）"的，自己核实并记录（上一轮调查见 `agents/fuzz_strategy_20261112/exp/cache/plan.md`、`exp/cache/inputs/`，可参考，不要照搬命令）。
- 前态全部符号：**不得出现任何 `--prestate`**（GPR 索引与值、特权级、CSR、页表、内存都由符号执行/求解决定），也不要用 `--instruction-bits` 钉死某条具体编码，除非 clause 选择必须它——此时停下报告原因。clause 用 `--clause=LOAD` / `--clause=STORE`。
- 路径合并：`--path-merging solve-state`（优先；以用户定的 2h 探索预算判断是否爆炸）。不用 workaround 目录配置、不用 x1 pin 等被禁偏好。
- 内存/MMU 场景（Sv39/Sv48）：如果现行流程里 clause 的探索必须先选一个翻译模式，才会产生页表遍历路径，说明它在哪里设置、是否只能通过 satp 前态，并**不要为此加 `--prestate`**——改走场景配置/配置文件，或停下报告。LOAD、STORE 的缓存先各做 Sv39 一份；Sv48 只在 Sv39 顺利、且成本低时顺带做。

## 要做
1. 弄清现行命令（上面各文档 + `--help`），写成 `exp/cache-v2/plan.md`（一页），含：用哪个二进制、命令全文、每个参数的理由、哪些前态符号/哪些被配置固定（如实写，不把配置固定的叫全符号）。
2. 顺序探索 LOAD、STORE，各写出二进制 DAG 缓存（以及同一次运行的可读 DAG JSON），放 `exp/cache-v2/{load,store}/`。记录类数、文件大小、探索耗时、`models/errors/timeout` 状态。
3. 验证缓存：用缓存启动一次（跳过符号执行）并导出 class_cap=1 的初始 corpus，与现场探索的**守卫类身份集合**（`(scenario_config_id, path_signature, guard_vector)`）一致，抽一部分 corpus entry 过 judge 复核；记录加载耗时 vs 探索耗时。不用哈希当门槛。
4. 拷到远程验证一台（public-4090server，走 scheduler/ 基础设施或 `.claude/skills/remote-run/SKILL.md`，不要自己写 ssh 脚本），在远端用缓存启动一次，确认能读。
5. 若现行二进制没有"二进制 DAG 写/读"，或读后不能跳过探索：停下写最小实现方案（改哪些文件、量级、怎么验证），不要自己实现。

## 交付
`exp/cache-v2/result.md`：①一句话结论 ②现行命令与二进制 ③做了什么 ④数据（类数、大小、耗时、验证结果） ⑤风险/未测（尤其：哪些前态仍被配置固定）。最终回复不超过 10 行。
