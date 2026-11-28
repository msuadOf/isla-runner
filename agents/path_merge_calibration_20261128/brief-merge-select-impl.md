# 简报：已定合并选择收回到继续帧、守卫公因子（方案第 4 步，sol high，2026-11-28）

## 依据

完整实施方案：[plan-loop-split-astra.md](plan-loop-split-astra.md) 第 3 节（R6、R7）与第 4 节表格的顺序 4。**按该方案的技术路径实现，不另选方案。**

要点：
1. 先加诊断（方案第 3 节“推荐把修复落到实际继续帧＋定义时的选择关系”第一段）：在真实 SD (4,2) 冻结任务上记录 `@218` 成功臂第一条指令、`@234`、下一次 `Select` 处的守卫、RAM 前后版本、选择器是否推出、输出绑定是否有 join 属性、子绑定是否仍匹配，查清 `specialize.rs:31–37` 哪一道门没过。冻结输入：`.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/`、`artifacts/merge-cond-specialize/accept-root/`；短窗程序 120 秒、外限 150 秒起，需要时放宽到 900 秒（固定根前缀本身较长）。
2. 按诊断结果修：`smt/join_selection.rs:36,79,122` 定义时关系的有方向局部反查；`region_merge/specialize.rs:25` 继续帧替换与读前核对、两条 ITE 构造通路（`join_terms.rs:21` 与 `merge_terms.rs:71`）的 join 来源补齐；`region_engine.rs:779 prepare_state` 以当前数组为输入。严格遵守方案列出的禁止项（不把裸 `Sym` 当跨重绑身份、不复制一侧选择表到公共帧、不给任意数据 ITE 加标记）。
3. 守卫公因子（R7）作为单独提交：`ite(P∧q,a,b)` 在域 P 内化为 `ite(q,a,b)` 的精确条件与核验按方案执行。

## 工作树

从 isarch 最新（`be425348`）开 `.worktree/isla-merge-select-20261128`，分支 `perf/merge-select-20261128`；先 `git merge perf/loop-tests-isarch-20261128` 取 L 组测试与观测。另一个任务同时在 `.worktree/isla-loop-split-20261128` 改 `executor.rs` 调用入口、新增 `ir/regions/loop_control.rs`、`region_merge/loop_control.rs`；本任务不改这些位置。

## 验收

- TDD：方案顺序 4 列出的定向单测先红后绿；记录选边新增原生查询数（结构规则应为 0）。
- L6、L7：读时已定引用保持 0，L7 各轮守卫节点与 1.5 倍门槛如实列出（达不到就写实数，不改门槛）。
- 真实 SD (4,2) 固定写根：每段写侧 `pmpCheck@0` 单次耗时与守卫节点，目标每段 ≤ 同次实验首段 × 1.5；第二段首次 PTE 读用的 RAM 版本应为首段实际写版本。
- 全矩阵 `make -C isla test-path-merge` 不退；`cargo test -p isla-lib`（已知两项基点失败可跳过并注明）；`cargo fmt`。

## 规则

- 不加开关、环境变量或探索限制；不改 Sail 模型。判据不看成功根、路径、终态、叶的数量。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；私有分支按功能提交（中文）。
- 长任务交 scheduler（优先 4090，不指定 preston），不留后台进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-merge-select-impl.md`：先结论，再写诊断结论（哪道门失效）、修复位置、测试、L6／L7 与 SD (4,2) 逐段表、提交号。
