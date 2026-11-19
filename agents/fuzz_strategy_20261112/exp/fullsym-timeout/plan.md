# 全符号超时修复计划

## 目标与范围
在当前主线基础配置下诊断 LOAD／STORE，修复终态查询超时导致整项 panic，并针对最大通用瓶颈优化。只改独立工作树 `.worktree/isla-timeout-20261115`，分支 `fix/fullsym-timeout-20261115`，起点 `56bae3f2`；主工作区、其他工作树、T1 与原子访问实验保持原状。仅提交任务分支，不合并、不推送。

## 步骤与热点
1. 冻结当前配置、沿用 agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir；独立目标目录构建，scheduler append_queue 运行基础配置双 clause 并采集 merge diagnostics。
2. 在 isla/src/isarch/exec.rs 复用 ErrorRecorder 处理终态查询失败，TDD 验证丢弃、计数、partial 与诊断；不放宽内部不变量。
3. 按本轮数据检查 isla/isla-lib/src/executor/region_merge.rs 与 isla/isla-lib/src/smt/query.rs，优化最大通用瓶颈；不放宽保护性拒绝，不写模型专例。
4. 同配置重跑并比较计时与工作量；至少六份完整样本使用 judge 检查。
5. 仅审本轮修改、当轮修复，cargo fmt，提交分支，写 result.md 并同步摘要。

## 验证与未决问题
有限单测、LOAD／STORE 完整执行、至少六份 judge。成功退出与全路径完整分开判定；丢弃路径须报告 partial。模型函数热点只记模型侧建议。长任务全部交共享 scheduler，不创建脱离进程、不自选节点；连续三十分钟无进展停止该步骤并如实记录。旧平台报告的78版本不作本轮新版配置的验收。

## 本轮执行收尾

2026-11-16完成本轮诊断、实施、定向验证、审查修补与独立分支提交11bc6c2b。两项长跑未完整，最终整Clause性能仍待复验；没有把局部PASS当作性能目标完成。增大预算均撤回，保留默认8192；详见 [结果](result.md) 和 [最新状态](status.md)。


## 2026-11-16：内存分账与最终提交64GiB复验（执行中）

目标按 [brief-mem-run.md](brief-mem-run.md)：在原独立分支补显式开启的通用内存快照，先单测后实现，只审本次增量，提交后以同一版本各跑一次全符号 LOAD／STORE。基础配置与原cache IR不变，T32、path merging、DAG-only、merge diagnostics；不降线程、不落盘换内存，不追主线、不合并、不推送。

实现热点为 Isla 的 executor 调度／frame、SMT checkpoint／事务保存点与统计、isarch 终态收集及 CLI。活动任务采用周期协作采样并报告样本年龄；估算覆盖、共享口径与 Z3 内部未知占用分别说明。输出集中 raw/mem-run/，最终结果追加 result.md 顶部。

长任务只经共享 scheduler append_queue，使用全局唯一 id；只派本机，单项64GiB，外限120m。两项串行提交，持续在本回合观察，已有消融任务保持运行。共享调度器没有逐项节点筛选字段；使用通用命令任务保守预约64核（实际仍T32），既有节点总容量检查排除48／32核远端，准入仍由scheduler决定。单项资源覆盖不改远端／其他任务上限。单步30分钟无进展则取消该步骤并汇报，不换方案。

验证仅覆盖本次统计边界及最终release，随后提交、执行两项长跑；原55项与六例judge属于11bc6c2b历史证据，不移署为新版本完整性能通过。


### 本轮实施与验证收尾

2026-11-16已提交9b182bdd：新增通用内存统计；限定审查两项P1同轮修复，9/9内存及6/6报告器定向通过，release／格式通过。LOAD本机准入等待至少1818.587秒，无节点与执行进程，达到30分钟无进展条件后取消并确认结束；STORE未再提交。未取得RSS或内存分项实测，完整性能复验仍待资源。无pending／遗留进程，未合并／push；详见 [本轮结果](mem-run-result.md)。

## 2026-11-19 有限域前缀复用

依照有限域简报，在 Isla 的独立工作树 `isla-fd-prefix-20261119` 复现全符号 LOAD 的热点，目标是让 `translateAddr@13` 完成。主要改动位于 `smt/finite_domain.rs` 及求解器事件和保存点入口。用事件位置索引避免重建定义表，在同一分叉两侧复用候选与排除判断。验证覆盖嵌套提交、回滚、改绑、守卫、检查点重放、区域串行测试、同配置 120／300／600 秒探针和 PMP=2 两输入 judge。性能是否达到翻译完成由这三档实测判定。 [简报](iter/brief-finite-domain-prefix.md) · [结果](iter/result.md#全符号-load-的有限域前缀复用)
