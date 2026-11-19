# 简报（astra）：把"符号枚举映射成不同具体整数"加进 path merge 的 Sail 最简场景

## 背景
用户指出：全符号前态下 `satp.MODE` 是符号值，Sail 的 `satp_mode_width : SATPMode <-> {32, 39, 48, 57}`（`sail-riscv/model/sys/vmem.sail:335`）把它映射成 32/39/48/57 的整数 `sv_width`。这几个具体 I64 在汇合点合不上（日志里 `satp_mode_width_forwards@1/6/11` 的 `incompatible_state`，如 57/48、57/39）。用户认为这**不该**造成合并失败，这说明 path merge 能力不足。原则：所有能 merge 的都要 merge，有问题想办法合并。要立刻把这种情况加进 path merge 的 Sail 最简场景目录，作为验收标准。

相关真实代码：`sail-riscv/model/sys/vmem.sail` 的 `translateAddrWithPBMT`（377 行起，`translateAddr` 在 439 行包装它）、第 394 行 `let 'sv_width = satp_mode_width(mode)`、第 402 行 `bits_of(vAddr)[sv_width - 1 .. 0]` 与 `sign_extend` 比较、第 413 行 `translate(sv_width, ...)`、`pt_walk`（72 行起，`vpn_i_size = if 'v == 32 then 10 else 9`，`vpn[(level+1)*vpn_i_size-1 .. level*vpn_i_size]`）。

## 任务
1. 工作树 `.worktree/isla-merge-satp-20261119`，分支 `test/merge-satp-20261119`，基于 isla 当前 `isarch` 头（含 `isla/test/path-merge/` 的 57 个场景、`FILL_GUIDE.md`、`run_scenarios.py`）。只新增场景与索引，不改 `isla-lib/src`。
2. 新增一组场景（建议编号前缀 `E`，"符号枚举映射为不同具体值后继续使用"），逐级由最简到接近真实，每个都用 5–25 行 Sail，不依赖 RISC-V 模型，输入域取 1–3 位使 Z3 可穷举：
   - E1：2 位符号枚举（或 bits）经 `match` 映射为具体整数 {32,39,48,57}（含一个非法值分支可选），汇合后直接返回该整数。语义要求：1 条路径（带守卫的具体值）。
   - E2：用 Sail 的 `mapping`（`<->`，仿 `satp_mode_width`）的 forwards 方向做同样映射，汇合后返回。
   - E3：汇合后把该整数当**位宽参数**使用：`x[w - 1 .. 0]` 切片、`zero_extend`、`sign_extend` 与原值比较（仿 402–403 行），再返回比较结果。要求 1 条路径，且返回值逐输入与不合并一致。
   - E4：汇合后该整数作循环/层数上界或 `vpn_i_size = if w == 32 then 10 else 9` 这类再次分支的条件，再参与位串切片（仿 pt_walk）。语义要求：能合并就合并；若后续分支重新依赖具体值导致必须按值拆分，要写明拆在哪、拆分后能否重新合回 1 条。
   - E5：仿 `translateAddrWithPBMT` 的整体骨架：符号 mode → Bare 提前返回 / 其余进入 `sv_width` → `assert` → 切片 → 比较 → 调一个以 `sv_width` 为参数的辅助函数 → 对其结果 `match Ok/Err` 并构造返回。期望尽量少的路径条数，给出依据。
   - E6：同一个映射结果被两个独立消费者使用（一个切片、一个比较），确认不会因两次拆分得到乘积路径。
3. 每个场景写好元数据（意图、期望路径数及其语义理由）。**期望按原则写**（能合并就合并，如 E1–E3 期望 1 条），然后运行：与当前实现不符的标 `xfail` 并写原因，不要迁就实现。同时在 `merge_concrete_values` 开与关两种配置下各运行一次（CLI `--merge-concrete-values=true|false` 或场景配置覆盖，若运行器不支持就在报告里写明并用可行方式补测），记录两种配置的实测路径数。
4. 输出 `agents/path_merge_scenarios_20261119/review-satp.md`：每个场景的源码、期望、off/recursive/flat 实测、两种具体值配置的实测，以及你对"为什么当前合不上"的归因（对照 `groupmerge-review.md` 和 `merge-principle-audit.md` 里对应的拒绝原因），并更新 `isla/test/path-merge/README.md` 的场景索引。
5. 完成后在工作树分支提交（git 写操作只在此工作树）。

## 规矩
中文；本机运行，debug、`-T 2`、官方 Z3 5.4（`LD_LIBRARY_PATH`/`LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`），按 `isla/test/path-merge/README.md` 构建与运行；不用 scheduler，不用 flock；本机另有长跑任务，不要碰其进程与文件；不留后台进程；不派二级子代理；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
