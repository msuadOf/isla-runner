# 续跑 filtered-sites83：只记录可满足的过滤异常（sol high，2026-12-02）

调查结论已读：SD/LOAD 的 177 条过滤臂全来自 `vmem_pte.sail:151–153`，在冻结初态下都是 `Unsat`。它们出现在 `defer_exit_check` 下尚未判定可行性的推演臂上，抛出时就被计数了。

问题在于：filtered-arms 合入后，SD/LOAD 跑完会被标成 `filtered`，但实际上没有丢失任何可达前态。这是误报，会让两小时验收失败。

## 要做的

在本工作树（`check/filtered-sites-20261202`，可以提交）里改执行器：

1. **登记，不立即计数**。被过滤的模型异常臂改为登记成待认证的义务，记录当时的路径守卫和位置，抛出时不再直接计入过滤数。
   - 复用现有的延迟出口义务认证机制：`deferred_assertions.rs` 的分批 verifier、依赖切片和入口约束。
   - 认证结果为 `Unsat` 的，按正常死臂处理，不计数。
   - 结果为 `Sat` 的，计入 `filtered-model-exception-arms` 和 sites，manifest 照旧标 `filtered`。
   - 结果为 `Unknown` 或超时的，按 `Sat` 保守处理，并单独记一个数，在 summary 里可见。
2. **回滚的推演不计数**。区域推演被回滚时，它登记的过滤义务随之丢弃，因为回滚后那条臂会重新执行，重新登记。
3. **不加开关，不硬编码 Sail 位置**。
4. **先红后绿**：
   - 用一个两臂夹具：一臂在不可满足的守卫下抛出过滤异常，另一臂在可满足的守卫下抛出。期望只计 1 条。
   - 原 filtered-arms 的回归也要通过。
5. **验收**：
   - isla-lib、isarch 单测通过；全矩阵 0 FAIL；
   - 冻结 SD/LOAD 用 frozen-v3 输入各跑 600 秒，过滤臂应为 0，与 isarch 同机同时对照耗时；
   - 再交 scheduler 跑一次完整的 SD、LOAD：程序限时 7,200 秒，SD 优先派 4090，LOAD 用本机，确认 manifest 为 `complete`、过滤为 0，并记录完成时刻。
6. **提交**：一个功能一个提交，说明写 `fix(merge): 中文描述`。结果追加到 `codex-out/result-filtered-sites83.md` 的新一节，先写结论。

另外，香山支持 H 扩展（VU/VS），Sail 模型没有虚拟化，这个覆盖缺口由 Claude 向用户汇报，本任务不处理。
