# 循环能力回归接入最新 isarch：L14 修复与 L 组复测

## 结论

**可以合入 isarch。** L14 在长跑配置的递归／flat 执行不再异常退出；L 组 168 格均为 PASS 或 XFAIL。修复只收紧了“延后查询区域内递归重入”的处理，没有实现循环入口拆分、没有新增开关、环境变量或探索上限。

本次代码在私有 Isla 分支 `perf/loop-tests-isarch-20261128` 上完成，基点为已合入 `isarch@6926a0e0` 的 `7da8c92a`。未修改 isarch、`STATUS.md`、子模块指针，也没有 push 或 merge。

## L14：根因、修复与定向证据

长跑配置相对缺省配置的触发项是 `defer_exit_check`。L14 的递归参数是有限的 2 bit 且逐层递减，但在延后区域内，递归调用的分支可行性查询也被延后；合并后的递减参数一直保持符号值，基例 `n == 0` 无法剪枝，调用深度持续增长，最后以信号 11 退出。这不是合法的深递归，不能以增大栈规避。

修复位于 `isla-lib/src/executor/region_merge.rs`：

- `feasible`（303–321 行）：仅当延后区域发生当前函数的递归重入时，用 `with_region_resume_queries` 恢复该分支必要的可行性查询；外层出口义务仍由原认证机制处理。
- `try_region`（751–764 行）：同一条件下通过已有的嵌套片段拆分机制交回普通分叉，逐层收敛；不能直接拒绝，否则活动保存点上的普通分叉会触发保存点完整性 panic。

红测为 B64、long、recursive 的 L14，修复前退出 139（信号 11）。修复后同一命令成功，`Paths: 1`；随后完整 L14（B64/B129 × default/long × off/recursive/flat）12 格全 PASS。

## L 组复测与 XFAIL 更新

最终命令：

```sh
PATH_MERGE_OUTPUT_DIR=/tmp/isla-loop-l-final-20261128.lFZImI \
  timeout 900 make test-path-merge PATH_MERGE_FILTER='^L'
```

结果为 **112 PASS、56 XFAIL、0 FAIL、0 XPASS**（共 168 格）。相对 `result-loop-capability.md` 的 100 PASS、64 XFAIL、4 FAIL：

| 场景 | 旧结果 | 新结果 | 处理 |
| --- | --- | --- | --- |
| L6 | 4 PASS、8 XFAIL | 12 PASS | 已由 isarch 的合并条件选边修复 `decided_read_ite_refs`，移除两项过时期望 XFAIL。 |
| L7 | 4 PASS、8 XFAIL（R6、R7） | 4 PASS、8 XFAIL（仅 R7） | 已无 `decided_read_ite_refs`；保留守卫 DAG 增长 XFAIL。default 四轮最大比值为 45，long 为 91，仍超过 1.5。 |
| L14 | 8 PASS、4 FAIL | 12 PASS | 修复延后查询中的递归重入后，long 的 recursive／flat 均收敛。 |

L6 更新 `test/path-merge/scenarios/L6-decided-merge-condition.sail`；L7 更新 `test/path-merge/scenarios/L7-round-guard-no-growth.sail`。这是反映已实现能力，并未放宽 R7 阈值或场景判据。

## 全矩阵

命令：

```sh
PATH_MERGE_OUTPUT_DIR=/tmp/isla-loop-full-final-20261128.BPysrd \
  timeout 1200 make test-path-merge
```

命令成功退出。两种位宽、default/long 配置共 1224 格：**1140 PASS、72 XFAIL、12 TODO、0 FAIL、0 XPASS**。

与循环能力档案的旧全矩阵（1056 格，1020 PASS、24 XFAIL、12 TODO）对照时，先排除新增 L 组；原有 88 场景的 1056 格现为 1028 PASS、16 XFAIL、12 TODO。仅有 C15 的 B64/B129 × default/long × recursive/flat 共 8 格从 XFAIL 变为 PASS，这是接入最新 isarch（合并条件选边相关变更）带来的既有能力提升；除此以外逐格状态一致。本次 L14 修复没有使非 L 场景退化。

## 其他验证

- `cargo test -p isla-lib`：1529 通过、27 忽略；唯一失败是简报已列明的历史项 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。
- `cargo test -p isla`：301 通过、7 失败；失败测试均在读取工作树中不存在的 `rv64d.ir` 时退出，测试自身报“需要从仓库根目录运行”。私有 Isla 工作树和主 `isla/` 子模块均无此 IR；仓库中可找到的同名文件是历史／导出产物，未拿它们伪造测试前提。该环境问题与本次修改无关。
- `python3 -m unittest discover -s test/path-merge`：21 项通过。
- `cargo fmt`、`git diff --check`：通过。

## 提交

私有 Isla 分支提交：`1d37f0a5 修复：延后区域中的有限递归收敛`。
