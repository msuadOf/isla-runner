# 查询去重与轮次边界分段的叠加核查

去重可保留为独立通用提交，不要求它单独把64轮PMP合并完成。它降低每次尝试成本，分段解决8192步内装不下完整循环的问题，作用点不同。既有STORE代表每626步从75次查询降到61次；这只是单段内部代价的数据，不能当作叠加后整Clause加速比。

## 当前能确认的冲突

只读冻结另一工作树 `.worktree/isla-timeout-iter-segment` 的当前文件，与共同基线9b182bdd、去重生产代码执行 `git merge-file -p`，没有写入另一工作树。四个共同文件中：

- executor.rs：1处文本冲突。去重新增 `solver.note_jump_results(v, can_be_true, can_be_false)`，另一树新增branch_result诊断及drop(branch_queries)。三句都应保留。
- executor/region_merge.rs：2处文本冲突。另一树把臂收尾的check_sat包装在诊断scope中；保留scope，把close_result的查询改为check_sat_for_arm即可。feasible调用仍保留check_sat_with_for_branch。
- executor/tests/region_merge_tests.rs、smt.rs：当前快照可自动合并。

冲突产物保存在stack-static/，仅作文本检查，不编译含冲突标记的文件。以上不是架构冲突，也不表示未来继续变化的另一树必然只有这三处冲突。

## 语义接线要求

去重不改LoopWork、循环续体、任务派发或预算。分段若沿既有Solver的assert／保存点／checkpoint接口提交前缀与继续守卫，约束版本会失效或重新初始化，不能跨新约束误用旧SAT。新增的dedup_continuation_cannot_reuse_sat_across_guarded_constraints回归直接覆盖“前段带guard提交约束，继续路径不得放过矛盾死臂”。仍需分段路完整的guard补集、提前返回顺序、读写事件和重放回归。

## 叠加效果的实际边界

最初检查时另一树仅有逐轮／调用诊断和夹具；随后已出现轮次切段原型及只读transaction_has_memory_writes接口，但当时segment-green.log仍为2通过/1失败，64轮用例保留47条路径，未满足≤16。原型仍在另一会话修复，尚无稳定分段提交。因此本轮没有真实的“分段单独 vs 分段＋去重”对照，不能把诊断包叠上后冒称分段叠加实测，也没有改写或接管另一会话的工作树。

待分段提交完成，应在新的独立整合树按上述接线合并，先跑双方回归及六份judge；新探针同-T32，30秒／1–2分钟起步，数据不够才5／10分钟。比较同窗口成功合并/终态与单位尝试查询成本，再决定是否延长。去重生产提交保留，不因此前单候选窗口未过旧PMP完整合并门槛撤回。

去重生产提交为53a83324，16项有限回归与关闭合并诊断的6/6 judge已通过。建议在分段稳定提交后，基于共同9b182bdd进行整合；当前isarch8799需先处理11bc6c2b/9b前置变更，不能直接绕开改绑失效逻辑。
