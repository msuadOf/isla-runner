# 改正：缺省不比较寄存器读写次序（haiku 执行，2026-11-29）

## 规则（用户确认）

配置缺省 `ordered_events = false`（`isla-lib/src/executor/execution_limits.rs:172`），即符号执行默认忽略寄存器和变量的读写次序，回归判据也必须遵守这一点：

- 场景**未显式开启** `ordered_events` 时，逐输入的寄存器读、写（`ReadReg`／`WriteReg`）按**多重集合**比较，即寄存器名、值、次数一致即可，不比较它们彼此之间的先后，也不比较它们与访存、抽象原语事件之间的先后。
- 访存事件与抽象原语事件之间仍按原顺序比较：`ordered_memory_events` 缺省 `true`；它为 `false` 时，原有代码已按无序处理访存。
- 只有显式写了 `ordered_events = true` 的场景（目前只有 C17）才比较完整的交错时序，行为与现在相同。

## 要改的地方

都在 `isla/test/path-merge/` 下。

1. `run_scenarios.py` 的 `verify_expected_outcomes`：处理 `"accesses" in row` 的分支目前写的是 `require(actual == expected_accesses, ...)`，要改成：
   - 若 `scene["ordered_events"]` 为真，保持原样，整列表按序比较；
   - 否则把 `canonical_access` 结果按第一个元素是否属于 `("ReadReg", "WriteReg")` 分成两组：
     - 寄存器组用 `collections.Counter` 比较；
     - 其余事件仍按列表顺序比较；
     - 失败信息分别说明是哪一组不符。

   不要另建平行机制，复用现有的 `canonical_access` 和 `Counter`（文件已导入，没有就补导入）。
2. `test_run_scenarios.py`：补两条单测。同一输入有两次寄存器写 `R←0`、`S←1`，实测次序与期望相反：
   - `ordered_events` 缺省时 `verify_expected_outcomes` 通过；
   - `ordered_events=true` 时报错。

   照现有单测的写法构造 `scene` 和 `outcomes`。
3. `scenarios/C14-register-order.sail`：它的 `accesses` 目前只写了 R 的写，原因是旧判据按序比较时 R、S 的交换次序过不了。按新规则把 S 的写补回：
   - x=0：`R←0`、`S←1`；
   - x=1：`S←0`、`R←1`，按 Sail 源码顺序写即可，判据不比次序。

   同时在 `must_merge` 里写明"独立寄存器写序可交换，次序不入判据"。
4. `README.md`：在 `ordered_events` 字段说明及"逐输入事件"的段落里写清上面的规则和依据（配置缺省忽略寄存器／变量读写次序）。
5. 其他场景的 `accesses` 中若含寄存器事件，不需要修改；新规则只会让判据更宽松地接受次序差异，次数和值仍然写死。

## 验证

从 `/data1/baiyifan/workplace/isla-runner` 运行：

- `python3 -m unittest discover -s isla/test/path-merge`，期望全部通过；
- `make -C isla test-path-merge PATH_MERGE_FILTER='^(C14|C17|B8|C1|C4)-' PATH_MERGE_OUTPUT_DIR=$PWD/output/order-fix25`，期望全部 PASS。

## 提交

在给定的 worktree 里做一个提交，说明写 `test(path-merge): 缺省按多重集合核对寄存器读写，不比较次序`。不 push、不 merge，不改其他文件。
