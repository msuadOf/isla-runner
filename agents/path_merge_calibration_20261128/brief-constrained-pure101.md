# 简报：Constrained 内存区域按纯读取参与合并（sol high，2026-12-03）

## 背景与结论（Claude 已调查）

`52ab6383`（`fix(merge): 按臂交回中断复位和不透明内存读取`）在 `isla-lib/src/memory.rs` 的 `Memory::is_pure_reader`（当前第 318–324 行）把 `Region::Constrained` 一律判为非纯读取：

```rust
Region::Constrained(_, _) => false,
```

后果：只要内存里有 Constrained 区域，汇合点之后出现读内存，就整组拒绝合并、按原路径分别交付。拒绝原因记为 `SpeculativeRejectReason::ImpureMemoryRead`，入口在：
- `region_engine.rs:892`；
- `region_merge.rs:641`、`region_merge.rs:2179`；
- `region_merge/ordinary_effect.rs:31`。

调查结果：这是在防一个实际不存在的情况。
- 生产路径不会建 Constrained 区域。isarch（`src/isarch/`、`src/isarch_main.rs`）和 property（`src/property*.rs`、`src/property/`）都只用 Symbolic、Concrete、Excluded 区域和顺序内存回调。全仓只有上游 `isla-axiomatic/src/litmus.rs:540,789`（litmus 初值）和测试代码会建 Constrained。
- Constrained 的生成器类型是 `Arc<dyn Fn(&mut Solver<B>) -> Sym>`，是不可变闭包，作用只是声明或定义一个表示区域内容的符号。合并后调用一次和分路径各调用一次，在各自守卫下语义等价，不存在需要保持调用次数的副作用。
- 真正可能有副作用的设备读，已经有显式契约：`Region::Custom` 通过 `CustomRegion::is_pure_reader()` 自己声明是否纯读取（`memory.rs:321`）。这一条保留不动。

## 要做的

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-constrained-pure101-20261203`，分支 `fix/constrained-pure101-20261203`，基于 isarch `6788d433`（已建好）。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。
  - 构建产物、临时文件、日志放工作树内。
  - 长任务交共享 daemon（home `scheduler/runtime/shared-20261203`，条目 id 以 `cp101-` 开头）。

1. **先写红测**：`isla/tests/wide_operands_and_memory.rs` 的 `seq_constrained_diamond_must_preserve_values`（`6788d433` 刚改过）。在“执行原 IR `read_mem`”这种读法下，断言开启路径合并后汇合成一条完成路径（合并数大于 0），同时保留逐输入读值证明（false 只能读出 0x11，true 只能读出 0x22）。改前应失败。
2. **改实现**：`memory.rs` 里 `Region::Constrained(_, _) => false` 改为按纯读取处理；同步改掉第 317 行附近“保守地保留原帧复制行为”的注释，以及其他把 Constrained 当不透明读的判定，`memory.rs:373-374` 的 `opaque` 集合要逐处核对。不加开关。
3. **处理依赖旧行为的库测试**：`isla-lib/src/executor/tests/region_admission_tests.rs` 约第 963 行起，用一个带计数副作用的 Constrained 生成器，断言“每个原成员各调用一次读取”和 `ImpureMemoryRead` 拒绝。这个测试想覆盖的是“非纯读取必须保持调用边界”。把它改用 `Region::Custom` 加 `is_pure_reader() == false` 的读取器，继续覆盖这个契约；仓库里已有 `CountingReader`（`executor/frame.rs:1060` 一带）可以复用。另外新增一个 Constrained 读取允许合并的库测试。
4. **验收**：
   - `cargo test -p isla-lib --release`、`cargo test -p isla --release` 全过；
   - `make -C <工作树> test-path-merge` 全矩阵 0 FAIL；
   - 冻结 SD/LOAD 不受影响：生产路径不建 Constrained 区域，不必跑长对照，在报告里说明理由即可。
5. **提交**：一个提交，`fix(merge): Constrained 内存区域按纯读取参与合并`，正文写前后对比。不要把 `codex-out/` 提交进分支。

## 报告

写到 `codex-out/result-constrained-pure101.md`，中文，先写结论。总时长上限 2 小时；单步 30 分钟没有进展就停下汇报。
