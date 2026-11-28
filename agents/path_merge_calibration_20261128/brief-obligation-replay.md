# 简报：区域出口延后义务检查的重放成本（sol high，2026-11-28）

## 背景（已确认）

[增长诊断](result-segment-growth.md)：STORE 固定写根（S1 放行后）在根出口做延后义务检查时，重放成本远大于检查本身：

- SD (2,4)：230 条义务，重放 53,390 个定义与输入事实事件用 **119.61 秒**，原生 Z3 检查只用 5.91 秒。
- SD (4,2)：562 条义务、155,061 个事件，1,000 秒预算内未进入检查。

代码：`isla-lib/src/smt/deferred_assertions.rs:435` `check_deferred_assertions_from`。它把所有义务的 `bad` 取析取（:446），把 `transaction_events[state.event_start..]` 中全部非断言定义加上 `input_facts` 收集为 `definitions`（:452–459），拼成以 `state.entry.trace` 为尾的 `Trace`，再用 `Solver::from_checkpoint`（:491）新建求解器**从头重放整条迹**，最后 `check_sat_with(&bad)`。

## 目标

把这一步的重放成本降一个数量级（(2,4) 的 119.61 秒 → ≤ 12 秒），检查结果语义不变。

## 技术路径

1. **先测量（≤ 30 分钟）**：在 (2,4) 冻结任务上，统计 `bad` 的依赖锥（从 `bad` 出发沿定义闭包可达的符号）覆盖了 `definitions` 里多少事件、`tail`（`state.entry.trace`）里多少事件；以及 `from_checkpoint` 时间在 `head` 与 `tail` 两部分各占多少。冻结输入沿用 `.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/` 与 `artifacts/segment-growth/` 的 IR、配置和固定根；探针用 120–300 秒根内窗口，`-T 64`，交 scheduler。
2. **按测量结果实现，优先 A**：
   - A（依赖锥切片）：只重放 `bad` 与 `input_facts` 依赖锥内的定义（输入事实只保留与锥相交的；锥要做闭包，直到不动点）。仓库已有 `coi_query_slicing` 的锥计算实现，先检索并复用它的锥计算函数，不另写。
   - B（复用已建求解器）：若锥覆盖了大部分事件，改为在调用方当前求解器上 `push`／断言 `bad`／`check`／`pop`，避免 `from_checkpoint` 整条重放；须证明调用方当前断言集与重放出的断言集等价（注释 :450 说明不应加入正常结果断言，这一点必须保持）。
   - 两种都不加开关（内部优化原生合入）。
3. 工作树：从 `perf/merge-cond-specialize-20261128` 新开 `.worktree/isla-obligation-replay-20261128`，分支 `perf/obligation-replay-20261128`。（该基线含 S1；S1 合入 isarch 后由 Claude 负责变基。）

## 测试（TDD）

- 单测：构造一个义务只依赖少数定义、另有大量无关定义的区域，断言切片后重放的事件数等于锥大小，且 `check` 结果与全量重放一致（Sat 与 Unsat 各一例）。
- 单测：输入事实与锥相交／不相交两种情形。
- `cargo test -p isla-lib`（已知 `i128_to_i64` 一项基点即失败，可跳过并注明）；`make -C isla test-path-merge` 全矩阵与基点一致；`cargo fmt`。

## 验收

(2,4) 冻结任务，根内窗口程序限时 900 秒、外限 960 秒：记录义务条数、重放事件数（改前／改后）、重放秒、检查秒、根是否交付、交付墙钟。(4,2) 同样跑一次，看是否能进入检查并交付。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；私有分支可按功能提交（中文）。
- 不加开关、环境变量或探索限制；不改 Sail 模型。
- 判据只看完成性、耗时和语义；**不得用成功根、路径、终态、叶的数量作判据**。
- 长任务交 scheduler（`remote-run` 技能），节点由 scheduler 选，不指定 preston；不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-obligation-replay.md`：先结论，再测量表、实现位置（文件:行号）、测试、验收表、提交号。
