# 简报：`vector_update_subrange` 直接处理符号长度与符号位置（sol high）

工作树：`.worktree/isla-sym-update-subrange-20261128`，分支 `perf/sym-update-subrange-20261128`，基点 isarch `a2cecf68`。

## 背景与方案（Claude 已定，依据 [Astra 可行性报告](result-anchor-algo-astra.md) 第三节、第四节第 1 行）

LOAD 最慢 5 次有限域入口（各 52–66 秒）都来自 `sail-riscv/model/sys/vmem_utils.sail:193`：`data[(8 * (offset + 1) * bytes) - 1 .. 8 * offset * bytes] = v`。冻结 IR 编译为 `vector_update_subrange`。执行器在 `executor.rs` 约 3209–3216 行按 `primop/sym_bits.rs` 约 643 行 `supports_variadic` 的准入表决定是否先具体化位宽；目前准入表只有两个读切片原语，所以这次写入前先对符号长度做 `concrete_length`，触发昂贵的有限域扫描和长度分叉。

改法：让 `vector_update_subrange` 在“目标为定长位向量、写入值为变长位向量（`sym_bits` 的动态表示）、低端点为符号整数”这一形状下走符号写入，不预先具体化。

- 在 `primop/sym_bits.rs` 实现，复用 `Word::from_value`（约 168 行）、`low_mask`（约 150 行）、`resize`（约 140 行）、`smt_shift`、`finish`（约 206 行），不要另写一套位运算构造。
- 设目标逻辑长度 `L`、写入长度 `W`、位置 `i`：按原实现的索引精度证明 `W ≤ L` 且 `0 ≤ i ≤ L−W`（证明方式沿用 `primop.rs` 约 2695 行原有的边界与移位检查、以及延后模式下的范围义务机制），在目标容量位宽上取 `m = low_mask(W) << i`，结果为 `(data & ~m) | ((update << i) & m)`，结果长度沿用目标的 `L`。
- 边界语义必须与原实现（`primop.rs` 约 3057 行 `vector_update_subrange` → 约 2826 行 `set_slice_internal`）逐项一致：零宽写仍检查位置；负索引或过宽索引在移位截断前检查；守卫一侧合法一侧非法时沿用原来的 `RetryCondition`／`OutOfBounds` 行为；不能把容量 `cap` 当成 `L`；不新增原实现没有的高端点等式检查。
- 只把**确实已实现并验证**的参数形状加入 `supports_variadic` 准入表；其他形状（混合位段、嵌套守卫等）仍走旧路径，不能单改名单把未支持的值送进旧实现。
- 不加开关、不用环境变量。

## 测试（TDD，先红后绿）

- 单测（B64 与 B129 都跑）：对符号 `W ∈ {1,2,4,8}` 字节、符号 `i`，逐个具体赋值把新符号写入结果与旧实现（先具体化再写）的结果比较，逐位相等（用 Z3 证明等价，或枚举赋值求值）；覆盖零宽、全宽、越界（负、过宽）、守卫两侧合法／非法混合、写入值本身含符号位。
- 断言该形状下不再调用 `concrete_length`（用现有测试计数手段）。
- `make -C isla test-path-merge` 全矩阵与基点逐格一致（H5 长跑既有 FAIL、B15/C15/I8 XFAIL、D2 TODO 不变）；`cargo fmt --check`；`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`；`cargo test -p isla -- --test-threads=8`（工作树根链接 `rv64d.ir`：`ln -s /data1/baiyifan/workplace/isla-runner/.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir rv64d.ir`，不提交）；`make -o build-isarch solve-MRET -j 8 THREADS=8`。

## 测量

- LOAD 600 秒同窗对照：基线 isarch `a2cecf68` vs 候选，`merge2h-load` 冻结输入与配置，release，`-T 64`，程序限时 600 秒，外限 690 秒，同一 scheduler 预约同时起跑。报：`vmem_utils.sail:193` 处的有限域入口数与累计墙钟（目标：降为 0 或接近 0）、新的最慢有限域入口及其位置（热点是否转移）、成功根、未完成路径、原生 Z3 检查次数与累计秒、CPU、RSS、发布叶数、共同收尾根逐根结果。路径形状可能变化（分叉减少），所以签名不同不算失败，但要对候选发布的每个叶导出一个样本跑 `--check-samples`，接纳且一致才算通过。
- STORE 300 秒同窗短测确认无回退（同一批次同时起跑）。
- 若 LOAD 600 秒里 193 行的入口已消失且无回退，接着只跑候选的 LOAD 7200 秒（程序限时 7200 秒，外限 7290 秒），看能否 2 小时内产出完整 DAG（无错误、无 panic、无未完成路径），完成后对每个发布叶导出一个样本跑 `--check-samples`。

## 硬性规则

- 中文提交、中文注释；TDD；`cargo fmt`；防御性编程，内部不变量违反直接 panic，不加 fallback。
- 只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针；可在本私有分支按功能提交。
- `TMPDIR=/data1/baiyifan/tmp-codex`；产物全放 `/data1`；`CARGO_TARGET_DIR` 用本工作树 `target`，`CARGO_INCREMENTAL=0`、`CARGO_PROFILE_TEST_DEBUG=1`。遇 `Disk quota exceeded` 先清本工作树可重建产物再重试，不删别处文件。
- 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交 scheduler，在本回合内轮询到出结果、写入报告后才结束回合。总时长上限 4.5 小时（含 7200 秒长跑）；单步 30 分钟无进展就停下写明卡点。不要过度测试。报告 300 行以内。
- 实现中若发现某条边界语义无法保持与原实现一致，停下写明，不要改变语义。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-symbolic-update-subrange.md`：先结论（改了什么、提交号、LOAD／STORE 对照表、7200 秒结果、逐叶样本复核），再给遗留问题。
