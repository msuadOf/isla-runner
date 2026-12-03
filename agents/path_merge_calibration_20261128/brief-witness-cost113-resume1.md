# witness-cost113 续跑 1（2026-12-04）

共享 scheduler daemon 已由 Claude 重新启动（home 不变：scheduler/runtime/shared-20261203），可以继续派发。

你的结论 Claude 认可：猜错只占 4.4%，**不调时限、不加退避**；扩展方向选“把字段见证用于过滤模型异常的认证”（固定原式 90 秒 Unknown → 1.5–2 秒）。这正是 vmem 第二轮之后 C_LH／C_LHU／LOADRES 等访存的新瓶颈（第 173、156 行的模型异常认证），所以值得做完。

注意：isarch 已前进到 `3ca9ae07`（合入了 vmem 第二轮的义务依赖切片重放和循环片出口见证，改了 `isla-lib/src/smt/witness_shadow.rs`、`query_tests.rs`）。先把工作树 `git merge --no-ff isarch` 同步到 `3ca9ae07`（这是本分支自己的同步，允许；提交说明 `merge(sync): 同步 isarch 3ca9ae07`），再在上面应用你保存的 `codex-out/wit113/candidate.patch`，解决冲突。

然后按原简报第 4 节完成：红测转绿、isla-lib 全库与 isla 测试、全矩阵 0 FAIL、`cargo fmt --all --check`；冻结语义对照（AMO 与 C_LH 或 LOAD_FP，沿用 divisor-validation 做法）；600 秒同机对照（基线 `3ca9ae07` 对候选，`-T 32`）C_LH、C_LHU、LOAD_FP、LOADRES 与 AMO，报告完成数、剩余路径、CPU、RSS 和过滤异常认证的累计线程秒。

总时长上限 4 小时；调度器再停摆超过 15 分钟就停下汇报，不要等满 30 分钟。提交格式 `perf(smt): 中文描述`。其余规则同原简报。报告追加到 `codex-out/result-witness-cost113.md` 的“续跑 1”一节，先写结论。
