# 向量收尾：独立认证带失败分片的循环正常出口 vecfinish119（sol high，2026-12-04）

工作树 `/data2/baiyifan/workplace/isla-runner/.worktree/isla-vecfinish119-20261204`，分支 `perf/vecfinish119-20261204`，基于 isarch `394bbf5d`。

公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。构建前同一条命令里 `export CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`；产物、日志放工作树内，不用 `/tmp`、`/var/tmp`、`/dev/shm`，不用 here-document。`codex-out/` 不进提交。共享 scheduler daemon home `scheduler/runtime/shared-20261203`，条目 id 前缀 `vf119-`，提交前 `validate`，每作业 32 GiB，`-T 32`，节点优先 4090，不指定 preston；调度器停摆超过 15 分钟就停下汇报。中文。

## 背景

用户 12-04 决定：向量相关的未合入工作先做完、合入主线，之后向量指令暂时不管。

唯一还有价值的向量分支改动是本地分支 `perf/vec-writeback93-independent-exit-20261203` 上的 `d9dea53d`（`perf(smt): 独立认证带失败分片的循环正常出口`）及其定向测试。该分支其余提交已经以别的提交号进入 isarch（`git cherry -v isarch perf/vec-writeback93-independent-exit-20261203` 显示为 `-`），`5c45b764` 已被 `be81c95d` 撤回，`5290dc26` 是文档，都不要带。

原报告（只读）：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-vec-writeback93-20261203/codex-out/result-vec-writeback93.md` 第 199、342 行附近：`d9dea53d` 在拥有退出义务、带回边且有待交付失败叶的根区域，用已有独立求解器装入全部已发布条件、缓冲断言和活动守卫后首查正常出口；冻结 14 项向量 120 秒内完成 **10/14**（基线几乎全部到限），但冻结 SD、LOAD 换位复测的同量抵达时间略高于基线。

## 要做的

1. 把 `d9dea53d`（及其定向测试）`git cherry-pick` 到本工作树，解决与当前 isarch 的冲突（isarch 之后合入了循环继续条件共享、义务依赖切片重放、出口见证等，注意语义叠加）。
2. 全库测试、全矩阵 0 FAIL、`cargo fmt --all --check`。
3. 对照（基线 `394bbf5d` 对候选，同机同时启动）：
   - 冻结 14 项向量（清单与输入沿用原报告 `vwb93-r2/正式配对复核-cone.tsv`），120 秒：完成数、剩余路径；
   - 冻结 SD、LOAD 600 秒：完成与否、剩余路径、墙钟、CPU、RSS、同量回边抵达时间（沿用原报告做法）。
4. 判断：按根 `AGENTS.md`，计时误差约 100% 量级。SD／LOAD 若没有**一致的、超过 1.5 倍**的变慢，且 RSS 没有超过 1.5 倍的增长，就算可合入；否则停在分支，报告写清数字。

## 停止条件与报告

- 总时长上限 3 小时；单步 30 分钟没有进展就停下汇报。
- 提交保留原作者信息的 cherry-pick 提交；冲突修正另起 `fix(smt): …` 提交。不合并到 isarch、不 rebase isarch、不改 STATUS.md、不 push、不改子模块指针。
- 报告 `codex-out/result-vecfinish119.md`：先结论（是否建议合入、14 项完成数、SD／LOAD 对照数字），再细节。
