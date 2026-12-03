# 续跑：path-merge 测试重构，规格第四稿（2026-12-03）

你报告的两处规格缺口已由 Claude 决定（用户授权 Claude 自行定规格），见 `/data2/baiyifan/workplace/isla-runner/agents/isarch_tests_refactor_20261203/shape-example.md` 第四稿：

1. **函数出口位置**：新增 `at="函数:end"`，表示该函数在 IR 里的出口 `end`，不需要源码标签。
   - 在被调函数返回处汇合，写 `count_for:end`。
   - 所有正常结束的叶子写 `prop:end`，包括显式 `return` 位置未知的情况。
2. **部分落出**：落出按输入股递归计算（第 6 节规则 2–4）。
   - 一臂可以一部分输入结束、一部分落出。
   - `fork` 后面不紧跟 `join` 且有 2 股及以上落出时，`fork` 必须是序列最后一个，这些股落出到外层，由外层 `join` 合并。
   - `.shape` 按实际合并记录写 `join` 的位置和层级。`exit-with-normal-join` 就按例子 3 写。
3. **多个标签**：一行可以写多个标签。

请按原简报 `brief-pm-tests102.md` 和第四稿继续：
- 先完成 A 的正式导出，含 `函数:end`；
- 用你已有的反例（`loop-local-table-proof`、`exit-with-normal-join`、`early-return-with-state`）和菱形红测验证关卡；
- 关卡通过后做 B–G。

若还有第四稿覆盖不了的结构，同样停下汇报，附实际记录。已有的基线逐格清单可直接复用。总时长上限仍为 6 小时，从本次续跑起算。
