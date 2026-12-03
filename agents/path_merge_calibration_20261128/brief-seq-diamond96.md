# 简报：修复集成测试 seq_constrained_diamond_must_preserve_values（sol high，2026-12-03）

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-seq-diamond96-20261203`，分支 `fix/seq-diamond96-20261203`，基于 isarch `d49710d6`（已建好）。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md`。
  - 构建产物、临时文件、日志放工作树内（`CARGO_TARGET_DIR=<工作树>/target`，`TMPDIR=<工作树>/.tmp`）。
  - 不用 `/tmp`、`/var/tmp`。
- **总时长上限**：3 小时。

## 现象

`cargo test -p isla --release --test wide_operands_and_memory seq_constrained_diamond` 失败。断言在 `isla/tests/wide_operands_and_memory.rs:230`：打开合流后的合流数 `observations[1].1.1 > 0` 不成立。输出是：

```
合流开关、完成数、合流数、可读出非法值：[(false, (2, 0, false)), (true, (2, 0, false))]
```

也就是打开合流开关后合流数仍为 0。在 isarch 前主线 `dff5b8c7` 的三个独立分支上都同样失败，所以不是这次合入引入的。

## 要做的

1. **找出起点**：用 `git bisect` 找出从哪个提交开始失败。每一步只跑这一个测试，很快。先确认一个较早的通过点，例如往前数周的 isarch 提交。
2. **判断是哪种问题**：
   - 合流本身被意外关掉了，例如控制量拆片、有限域拆分让这个菱形不再合流；
   - 或者合流仍正确，只是测试的期望已经过时。
   参照 `AGENTS.md` 和记忆规则：能合并就合并，控制量可以按值拆开，数据要合并。
3. **修复**：
   - 是代码回退，就先保留这个红测，修实现，并通过 `make -C <工作树> test-path-merge` 全矩阵和 isla-lib、isla 全部测试。
   - 是测试过时，就说明依据（文件:行号、起点提交的意图），更新断言，并保证测试仍检查“合流后读不出非法值”。
4. 提交说明用 `类型(英文模块): 中文描述`。

## 报告

写到 `codex-out/result-seq-diamond96.md`，中文，先写结论：起点提交，属于哪种问题，怎么修的。单步 30 分钟没有进展就停下汇报。
