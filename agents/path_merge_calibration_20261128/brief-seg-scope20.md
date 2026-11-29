# 简报：实施方案一——回边后本段先反证、PMP 上界按被比项查历史（astra high，2026-11-29）

**总时长上限 4 小时，到点停下汇报。不得产生二级子代理。**

## 依据

[Astra 设计 result-seg-scope-astra19.md](result-seg-scope-astra19.md) 的**方案一**，四步全部实施。方案二暂不做。设计文档已写清文件:行号、不变量、事务／义务／出口的约束表和红绿测试规格，这里不再重复，以设计文档为准。要点：

1. **在继续帧上标记边界**：在 `loop_control::abbreviate_back_edge`、`advance_region_arm` 保存点处挂一份不可变标记；子调用继承，返回／出片时恢复父视图。
2. **本段先反证**：`finite_domain_predicate_impossible` 和 `visit_combined_values` 的反证入口先用局部视图证；局部证完就交付反证，否则按原查询回到全前缀。
   - 不改变 `combined_values` 精确枚举、`exact` 标记、见证与回调顺序。
   - 只有旧判定可重现的情形才走局部路径。
   - 局部视图只在读取侧使用，不写回主 solver。
3. **PMP 上界索引**：在 `PrefixIndex::push` 增量登记每根的默认答案与例外键。
4. **按区间取例外与必查的并集**：只对命中根按新到旧调用原 `bound`。必须保留 `None`、`Some([])` 和首个候选的顺序。

## 分工与冲突

- `native-share15` 正在 `smt/finite_domain/arithmetic.rs` 实施"同一证明内共享原生子图投影"，PMP 索引已从它的范围里移出，归本任务。两边都会改 `arithmetic.rs`，函数不同；交付前 rebase 到最新 isarch，冲突在本任务解决。
- `h5-split20` 改 `ir/regions/loop_control.rs` 和 `executor/region_merge/loop_control.rs` 的拆片来源追踪；本任务改 `loop_control.rs` 的回边标记。两者都会动 `executor/region_merge/loop_control.rs`，交付前一样 rebase 并解决冲突。

## 步骤

1. 工作树 `.worktree/isla-seg-scope20-20261129`，分支 `perf/seg-scope20-20261129`，基于集成分支 `perf/pin-integrate-20261129`（HEAD `a6217a3d`，含写死的回归判据）。
2. **先红后绿**，按设计文档"实施时的红绿测试"一节：
   - Rust 用例：四轮私有量与反证、PMP 上界、事务与义务。"精确关系与 RAM 别名"一项属于方案二，可只写别名的保留检查。
   - 新回归场景 L18，规格见设计文档。判据写死语义量和"每轮触及的早先轮次私有根集合为空"；运行器缺观测设施时，在本分支补，并补单测。
3. **复验**（本机或 4090，`-T 32`）：冻结 SD／LOAD 1200 秒，取 `n=4` 第 2–4 段，与 [seg-account14](result-seg-account14.md) 对照。
   - 对照项：整窗墙钟、PMP 普通断言访问数、联合投影访问断言数、原生重算数、局部证明结清数与回读原因。
   - 门槛：后续段 ≤ 首段 × 1.5。
   - 数据够就取消。
4. **回归**：
   - `make -C isla test-path-merge`，从上层运行，输出放 `output/seg-scope20-20261129/`。与集成分支逐格一致，含原生查询计数；L18 新增。
   - `cargo test -p isla-lib`（跳过 `i128_to_i64`）、`python3 -m unittest discover -s test/path-merge`、`cargo fmt`。

## 规则

- 源码与构建一律用 git worktree，不复制源码；cargo target 放在 worktree 内。
- 有里程碑才提交，提交说明用 `类型(范围): 中文描述`，例如 `perf(smt): 回边后本段先用局部视图反证`。四步按功能拆成清晰的提交。
- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制、环境变量；不改 Sail 模型。防御性编程，不做 fallback：局部证不完回全前缀是设计规定的正常路径，不算 fallback。
- 判据看墙钟、访问量、完成性，不看根、路径、叶的数量。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展就停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-seg-scope20.md`，中文：先结论（四步各自做到了什么、第四段各计数降了几倍、后续段／首段比值、L18 结果），再写实现（文件:行号）、测试、提交号。
