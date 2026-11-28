# 简报：从 isla-randfill-20261112 拆出随机填值并移植到 isarch 最新（sol high，2026-11-28）

## 背景

- T3（testcase 生成与差分执行）已合入 isarch `be425348`，[报告](report-review-port.md)。随机填值没有一起合：它在独立工作树 `.worktree/isla-randfill-20261112`，里面还混有变异与反馈改动。原随机填值报告：`.worktree/isla-randfill-20261112/agents/rust_testcase_20261112/report-codex-randfill.md`。
- 主线已有 `--witness-randomization`，与该工作树的随机填值导出入口是两个实现。

## 工作树

新建 `.worktree/isla-randfill-port-20261128`，分支 `perf/randfill-port-20261128`，基于 isarch（`git -C isla worktree add -b perf/randfill-port-20261128 ../.worktree/isla-randfill-port-20261128 isarch`）。原工作树 `.worktree/isla-randfill-20261112` **只读**，不改、不清理。

## 步骤

1. **保全与盘点**：在原工作树里列出全部未提交与已提交但未合入的改动（`git status`、`git log isarch..HEAD`、`git diff`），按文件／hunk 分成三类：随机填值、变异、反馈，以及无法归类的。原工作树未提交改动先用 `git stash create` 得到对象或 `git diff > ` 存到 `.worktree/isla-randfill-port-20261128/artifacts/` 下保全，不改原工作树状态。
2. **对比主线**：说明随机填值实现与主线 `--witness-randomization` 的关系——功能重叠、谁更完整、能否合成一套。若重叠，以主线入口为准，把原实现中主线没有的能力并到主线入口；不保留两套入口。方案写进报告再实现。
3. **移植**：只把随机填值部分按功能提交到新分支（中文提交）。变异、反馈改动不移植，在报告里列清它们在哪些文件、做了什么，留给后续决定。
4. **验证**：定向单测（先红后绿，覆盖随机填出的值满足约束、可复现种子）；用原报告中的一条样本跑导出，再用 `--check-samples` / judge 重新确认导出样本有效（有效性靠语义确认，不靠哈希）；`cargo test --lib fuzz::`（跳过已知 `i128_to_i64`）；`cargo build --release`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。
- 不加环境变量配置；开关用 TOML 或 CLI flag。
- fuzz 主线只在 Rust isarch 内；Python 脚本不开发。
- 长任务交 scheduler（不钉 preston），不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/rust_testcase_20261112/result-randfill-split.md`，中文：先结论（能否合入），再写三类改动盘点、与主线 `--witness-randomization` 的关系与取舍、提交号、验证。
