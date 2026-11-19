# Path merge 场景填充指南

目标是用约 40–60 个最小 Sail 场景展示各项合并能力，供逐个审核。测试分支为 Isla `test/merge-scenarios-20261119`，样例和入口在该分支的 `test/path-merge/`。[工作树 README](../../.worktree/isla-merge-scaffold-20261119/test/path-merge/README.md)

## 分组

| 组 | 每项独立成例的能力 |
| --- | --- |
| A 值种类 | 相同具体值、不同具体整数、字符串及等宽位向量、两个符号值、具体值与符号值混合、bool、不同位宽的位向量、struct、vector 或 list、option 的 Some 与 None、union 的相同构造子、不同构造子、相同构造子下的不同负载、枚举。 |
| B 控制结构 | 单菱形、无 else 的 if、三路 match、两层嵌套及只在一臂嵌套、提前返回或不同出口、臂内纯调用、读寄存器的调用、写寄存器的调用、有界循环及两臂迭代次数不同、臂内抛异常或断言失败。 |
| C 状态与事件 | 两臂写不同寄存器、同一寄存器写不同值、读寄存器、同地址和不同地址的内存读写、读写事件次序、局部变量与 let。 |
| D 汇合分组 | 三、四、五个片段在同一汇合点形成的组、到达次序变化后，组覆盖相同的输入。 |

文件名使用「组字母 + 组内正整数 + 短英文名」，例如 `A3-concrete-diff-int.sail`。实际添加前查看现有编号，`A3` 已由字符串样例占用。编号在组内保持唯一，元数据中的 `id` 和 `group` 默认从文件名取值。按能力挑出最短的一个场景，使用 5–20 行左右的 Sail，较复杂的分组可略长。填写前先核对现有 S1–S6 和 Rust 区域测试，已有的场景可注明对应验收入口。[旧 property 用例](../../.worktree/isla-merge-scaffold-20261119/test/property/README-nested-merge.md)

## 模板

将头部和 Sail 放在同一个 `.sail` 文件。以下展示最常用的字段，计数恰好为 2 → 1 时可省略这两个字段。

```sail
// --- TOML
// title = "发生在汇合点的行为"
// intent = "一句话写出这个输入应当证明的能力。"
// inputs = { path_x = 1 }
// expect_paths_unmerged = 2
// expect_paths_merged = 1
// must_merge = "同一条结果路径可以表示这些输入下的结果。"
// ---
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  out_value = if x == 0b0 then 0b10 else 0b11;
  out_value == (0b1 @ x)
}
```

需要保留分别的路径时，写 `must_not_merge` 并填写期望计数。部分片段合并时可同时写两条原因。将需要比较的后态寄存器名填入 `registers = ["X"]` 这样的列表。相关初态也要显式初始化或登记成观测输入，保证每个输入的结果唯一。不同位宽是值类型或数据结构的能力时，输入仍可用一两位选择分支。把复合值的字段和标签投影成能区别各行为的整数、布尔值或位向量。

如果暂时只有预期，填 `status = "todo"` 和 `reason`。若语义正确，只有合并路径数或形状与目标不符，记录实测后填 `status = "xfail"` 和原因。编译失败、执行错误、求解错误与语义变化会报 FAIL。退出类场景可先写能在 Sail 捕获并观测的异常。需要审核未捕获错误叶子、但导出无法提供该终态时，记录限制并标 TODO。

## 完整范例 A1

文件名为 `A1-concrete-diff-bits.sail`。输入 0 时返回 `0b10`，输入 1 时返回 `0b11`。关闭合并得到两条路径，两种合并策略各得到一条。独立性质使用拼接 `0b1 @ x` 计算期望。

```sail
// --- TOML
// title = "合并两个不同的等宽位向量"
// intent = "让一次汇合保留两个具体位向量各自对应的输入。"
// inputs = { path_x = 1 }
// must_merge = "两个值的位宽相同，一条路径可按守卫选择值。"
// ---
default Order dec
$include <prelude.sail>

register path_x : bits(1)
register out_value : bits(2)

function prop(x : bits(1)) -> bool = {
  path_x = x;
  out_value = if x == 0b0 then 0b10 else 0b11;
  out_value == (0b1 @ x)
}
```

可选 `A1-concrete-diff-bits.shape` 要求一条路径覆盖整个输入域。

```smtlib
(declare-const path_x (_ BitVec 1))
true
```

D1 的形状为 `path_y = 0` 和 `path_y = 1` 各一条，每条覆盖 `path_x` 的两个取值。C2 直接观测一次写与两次写，C3 展示怎样登记符号读值。[已写好的场景](../../.worktree/isla-merge-scaffold-20261119/test/path-merge/scenarios/)

## 编写边界

- 不按分叉来源、配对顺序或任何具体组织算法写期望。写每组应覆盖的输入与其可观测结果。
- 不为达到目标路径数添加会改变候选语义的 assume、额外分叉或线性化。有限输入域上的假设写在源码，并说明这是场景前提。
- 不引入 RISC-V 模型。访存采用最小 Sail 外部原语。事件次序只在能力要求涉及顺序时使用 `ordered_events = true`。在小场景里优先为每个事件选择易核对的地址和值。
- 不用 XFAIL 掩盖语义或工具链错误。保持 off 也能通过独立性质，并在报告里记录两种策略实测的路径数。
- 到达顺序暂无 property 开关。需要显式测试时先写出预期分组，把该变体留为 TODO，直到有可控的到达次序入口。

在 Isla 工作树先用 `--path-merge-filter '^编号$'` 试跑新增项，再输出全表和带源码的 Markdown。实际二进制目录、Z3 设置和入口见 [运行说明](../../.worktree/isla-merge-scaffold-20261119/test/path-merge/README.md#运行)。
