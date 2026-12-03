# `.shape.kdl` 总路径数字段（待重构交付后追加）

用户要求（2026-12-03）：复用 path-merge 场景，在 `.shape.kdl` 里写期望的总路径数，即各合并块之间组合出来的全部可能路径。

现状：`.shape.kdl` 与对应运行器只在 `perf/pm-tests102-20261203`（Codex `pm-tests102-r4` 实施中）。该任务交付前不改它的工作树和[格式规格](../isarch_tests_refactor_20261203/shape-example.md)。

## 拟定写法

```kdl
mode merged {
    paths 4
    // 现有的 fork／join／leaf 节点
}
```

- `paths N`：该模式下全部交付路径的守卫类数之和（枚举的 `counted_classes`）。不用 `counted_paths`，它还乘了被测位片组合。
- 同一场景有 `mode off` 时，`N` 必须等于 off 模式的叶子数。
- `N` 手写，是期望值；`--bless` 只生成初稿，须与 off 叶子数核对。
- 运行器不一致即 FAIL。

## 实施要点

- property 导出端需要调用合并枚举（现在只有 `execute-function` 和 isarch 调用），要改 Rust。
- 回归场景必须含至少 2 轮的循环，且每轮内部有分支并可提前返回（形状同 `pmpCheck`）。在修复前的 isarch 上应当 FAIL。
- 依赖[记录保留修复](brief-reccompact104.md)。
