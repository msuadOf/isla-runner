# 续：LOAD 120 秒探针出现的新拒绝，定位原因并修复（本机直接运行，不使用 scheduler）

规则同 `$D/brief-translateaddr.md` 与 `$D/brief-translateaddr-b.md`（本机直接运行；重实验用 `flock /data1/baiyifan/workplace/isla-runner/.worktree/local-heavy.lock <命令>`；-T 32；中文；单步 30 分钟无进展停下；Sail 改动只放独立分支）。**为减少无关上下文，请只读以下材料，不要通读 result.md 的历史章节：** 本简报、工作树 `.worktree/isla-translateaddr-20261119` 里最新的探针日志与摘要（`artifacts/` 下最新目录）、`isla/agents/guides.md`、涉及的源码文件。

## 已知
工作树 `.worktree/isla-translateaddr-20261119`（分支 `perf/translateaddr-20261119`，基于 isarch `c652949e`）。同配置的 120 秒探针：旧的枚举错误没有再出现，日志越过 PMP 后进入状态合并阶段，并记录了新的**区域拒绝**（上一轮会话在核对该拒绝对应的汇合点时中断）。

## 任务
1. 从最新探针日志取出拒绝记录：拒绝类别（`SpeculativeRejectReason` 之一）、所在函数/汇合点、拒绝次数分布。写在 `artifacts/<新目录>/rejections.md`。
2. 对出现次数最多的一类拒绝：写最小例子，判定类别（Isla 通用缺口/模型语义差异/求解器），通用缺口在 Isla 里修复并加测试（遵守 guides.md：模型通用、无环境变量、有/无 Z3 共用逻辑、无任何数量上限），提交。
3. 复测同配置 120 秒，记录根区域合并成功数、拒绝分布变化、峰值内存、墙钟；然后 5 分钟、10 分钟。
4. 同一 -T 32、同一时长做一次 `bv_rewrite` 开/关对比，记录 PMA 查询中位耗时与根成功数。
5. 追加进展到 `$D/result.md` 的「translateAddr 调查」章节；汇报：首个失败/瓶颈、已提交修复与提交号、最新探针数据。不合入主线。
