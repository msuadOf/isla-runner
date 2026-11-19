# 消融实验提速：认证（judge）每个输入要对全部路径做 SMT，成本过高

先读 `.claude/skills/use-codex/SKILL.md`、`isla/AGENTS.md`；只读下面列出的文件，不通读仓库。中文，先结论后细节，白话。术语遵循 corpus / corpus entry / mutant。

## 现象（已实测）
- 消融正式任务（全符号 LOAD 缓存 3535 条路径，STORE 2211 条）的 30 分钟短测全部超时：LOAD 初始 corpus 648 个 entry 的认证 30 分钟只完成 448 个（4090，约 4 秒/个）；缩成 64 个 entry 后，初始阶段能完成，但进入变异阶段后每批 32 个 mutant 的认证每 4 个约几十秒，30 分钟只推进到第一批的 24/32。每臂 2000 个 mutant × 4 臂 ≈ 数小时。
- 缓存读取本身很快：`cache_read_bin` 1.4s、`cache_validate` 2.5s、`dto_rebuild` 5.4s（见 `raw/v3/data/smoke-load-42/run/path-cache-stages.jsonl`）；但 8 个 entry 的 `corpus_certification` 用了 67.6s，其中包含每个判定线程恢复全部 3535 条路径的求解器（32 线程 × 3535）。
- 代码位置：`isla/src/isarch/fuzz/classifier.rs`：`classify()`（约 :39）按批提交；线程里（约 :200–:230）对**每个输入遍历全部路径**，认证（`certified=true`）走 `path.path.judge(...)`，非认证走 `path.path.classify(..., fact, ...)`（用了 FastFacts）；`certified` 的输入若被多条路径接纳会 assert 失败。`campaign.rs` 约 :319（`classify(..., false)`）与 :361（`classify(..., true)`）是变异阶段的两处调用。

## 要查清的问题（先测量，不改代码）
1. 每个输入的认证时间花在哪：对 3535 条路径逐条 SMT 检查？还是线程恢复求解器？还是读出后态（`isa_state`）？每条路径平均几毫秒？大多数路径是否在很早就能判不接纳？
2. 认证的语义职责是什么（`judge` 与 `classify` 各自保证什么）；哪些输入必须认证、哪些用 FastFacts 就足够（看 `options.certify_all`）。
3. 同一份 corpus 在不同任务/不同臂里是否被重复认证（比如 4 臂、2 个随机初值各自重新认证同一批初始 entry）。

## 候选优化（按数据决定，保证语义不变；通用，不出现 RISC-V 特例）
A. **路径预筛**：对输入先用便宜的、**可证明不丢路径**的条件（例如路径约束里与输入具体值直接冲突的前缀、指令编码匹配）排除明显不接纳的路径，只对剩余候选做 SMT；预筛必须是保守的（只会多留不会漏掉），并用回归证明与全量遍历结果逐条一致。
B. **认证结果复用**：初始 corpus 的认证结果（`corpus-judged.jsonl`）在同一缓存、同一 corpus 下可被后续任务复用，避免每个任务重做；复用必须记录来源（缓存/corpus 身份），身份不一致就重做；有效性仍以语义重新确认为准，不靠哈希门槛（只作来源记录）。
C. **线程恢复求解器按需**：只为候选路径恢复求解器（惰性），而不是每线程恢复全部路径。
先做数据支持收益最大的一项，TDD，必要时再做下一项。

## 验收与短测
- 同一份输入（LOAD 缓存、64 个 entry、每批 32 个 mutant）对比：优化前后每个输入的认证秒数、每批耗时、30 分钟内能推进的 mutant 数；认证结果（接纳路径、后态）与优化前逐条一致（用既有 64 个 entry + 一批 mutant 对拍）。
- 实验规矩：探针 `-T 32`，10、20 分钟起步，最长 2 小时，数据够就提前取消；节点只能 `public-4090server` 或 `preston`，**不得使用本机 public-Super-Server**，队列项必须显式写 `nodes`；走 scheduler（append_queue、全局唯一 id、带外限），回合内等结果，不留脱离进程。提交前确认输入/目录齐全（共享 daemon 已带 --continue-on-error，但仍避免启动即失败）。
- 工作树：新建 `.worktree/isla-ablation-judge`（从当前 isla 主线起，含已合入的查询去重），独立 `CARGO_TARGET_DIR`；不改其他工作树、不动 T1 目录、不动 fullsym 相关配置与任务；不提交。

## 交付
`raw/judge-cost/result.md`：顶部白话结论（认证时间花在哪、做了什么优化、前后每输入秒数与每 30 分钟可推进的 mutant 数、语义对拍结果、遗留）。遇到选择自行按最保守方案决定并写进报告，不要提问，不要用问句收尾。
