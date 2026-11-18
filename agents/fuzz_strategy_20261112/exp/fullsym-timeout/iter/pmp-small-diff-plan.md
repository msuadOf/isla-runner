# 小规模符号 PMP 差分计划

仅验证机制，不是产品配置，不减少产品 PMP 条目。Isla 工作树为 `.worktree/isla-pmp-judge`，基线 `fef41037`；本轮所有文档、脚本、配置及结果均在 runner 主检出的本目录下，Isla 分支仅允许 Rust 代码／测试，本轮暂不改 Rust。旧一轮误入 Isla 分支的文档提交已由用户撤销并迁出，旧报告保留其历史适用范围。

测试配置通过 includes 加载当前基础配置的逐字冻结副本，只覆盖 `const_primops.sys_pmp_count=4`。usable_count=32、grain=10、64 项数组及其他字段均不改；所有 PMP 寄存器在探索时保持符号，不固定 x1/x2。先静态核对合并后配置只有这一项变化。

复用旧四份候选前态，将有效条目从 31 移到 3、TOR 下界从 30 移到 2，再补 L=0 的 M 模式对照及 U 模式全不匹配。先对四份 LOAD 输入运行 A 普通分叉、B 区域合并：同二进制／IR／配置／固定 LB 指令、T32、程序 30 秒，包装外限 45 秒（另有 5 秒 TERM 清理），scheduler 外限 1 分钟；本机优先、其次 4090，不用 preston。若探索不完整，立即记录小规模仍超时的发现，不直接升级长跑。若完整，则继续 SB、SD，并把一边 judge 实际导出的完整样本交给另一边严格 J1 检查，两个方向都做，核对前后寄存器、内存、结果。

预算核查：`isla-lib/src/executor/region_merge.rs` 默认 8192，`TaskState::with_region_step_budget` 只有内部／Rust 测试调用，没有 CLI／TOML 入口；不新增调参接口。因此本次不做小预算组，分段切点未覆盖，不能将已有 Rust 测试代替本轮真实 PMP 验证。

静态检查、探索、judge、双向差分分别记录；零接纳不当作语义不一致。短测均由共享 scheduler 接管，回合内确认退出，保留稳定输入，不碰其他会话及 daemon。最终写 `pmp-small-diff-result.md`，同步议题和仓库摘要。
