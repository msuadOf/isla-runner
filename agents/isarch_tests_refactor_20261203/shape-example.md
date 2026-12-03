# `.shape` 最简例子（草案，2026-12-03）

用一个单菱形说明新 `.shape` 写什么、什么意思、比对器怎么比。

## 1. Sail 源码 `branches/diamond-two-values.sail`

```sail
 1  default Order dec
 2  $include <prelude.sail>
 3
 4  register out_value : bits(2)
 5
 6  function prop(x : bits(1)) -> bool = {
 7    let v : bits(2) =
 8      if x == 0b0              // @fork x-branch
 9      then 0b01
10      else 0b10;
11    out_value = v + 0b01;      // @join x-join
12    true                       // @leaf done
13  }
```

（TOML 元数据头省略，下面行号以去掉头之后的源码为准；实际文件按含头的真实行号写。）

**行为**：`x` 是符号输入，只有 0、1 两个值。
- `x = 0`：走第 9 行，`v = 01`，`out_value = 10`，返回 true。
- `x = 1`：走第 10 行，`v = 10`，`out_value = 11`，返回 true。

关闭 path merge 时，第 8 行分成两条路径，各自执行第 11、12 行，最后交付 **2 条路径**。
打开 path merge 时，两臂在 `if` 结束后汇合，`v` 合成 `ite(x == 0, 01, 10)`，第 11、12 行只执行一次，最后交付 **1 条路径**。

**标签**：`// @fork 名字`、`// @join 名字`、`// @leaf 名字` 是普通 Sail 注释，标在对应语句所在行，给人读、也让比对器核对行号。
- `@fork` 标在分支条件那一行。
- `@join` 标在汇合后执行的第一条语句（续接的开头）。汇合本身没有语句，只能用“汇合后从哪一行继续”来定位。
- `@leaf` 标在路径结束的语句：这里是函数返回；如果是 `exit`、抛异常、断言失败，就标在那条语句上。

## 2. `.shape` 文件

一个场景一个 `.shape`，里面分模式写，每种模式一段。

```text
# diamond-two-values.shape
input  x : (_ BitVec 1)              # prop 的参数 x
observe out_value                     # 叶子要核对的寄存器

== mode off
entry  E1  prop                        @6
fork   F1  prop#x-branch               @8   on x
  arm  F1.0  (= x #b0)
  arm  F1.1  (= x #b1)
leaf   L1  normal  prop#done           @12  via E1 F1.0
  guard      (= x #b0)
  return     true
  out_value  #b10
leaf   L2  normal  prop#done           @12  via E1 F1.1
  guard      (= x #b1)
  return     true
  out_value  #b11

== mode merged
entry  E1  prop                        @6
fork   F1  prop#x-branch               @8   on x
  arm  F1.0  (= x #b0)
  arm  F1.1  (= x #b1)
join   J1  prop#x-join                 @11  <- F1.0 F1.1
leaf   L1  normal  prop#done           @12  via E1 F1 J1
  guard      true
  return     true
  out_value  (ite (= x #b0) #b10 #b11)
```

## 3. 每一项的语义

| 项 | 含义 |
| --- | --- |
| `input x : 类型` | 符号输入的名字和 SMT 类型。名字就是 `prop` 的参数名，比对器把 Isla 里对应参数的符号（如 `v17`）换成 `x`，后面所有 SMT 表达式都用这个名字。 |
| `observe 寄存器…` | 每片叶子要核对的寄存器后态。 |
| `== mode off／merged` | 结果随模式不同，分段写。`merged` 段对 recursive、flat 两种合并模式都适用；两者结果不同时再分写 `== mode recursive`、`== mode flat`。 |
| `entry E1 函数 @行` | 执行入口。 |
| `fork F1 函数#标签 @行 on 输入` | 一个分叉点：在这一行按条件分成几臂。`on x` 是阅读提示，说明按哪个输入分。 |
| `arm F1.0 条件` | 分叉的一臂及其条件（SMT-LIB，只用 `input` 声明的名字）。 |
| `join J1 函数#标签 @行 <- 臂…` | 一个汇合点：列出的几臂在这里合成一条，从这一行继续执行。off 模式没有 `join`。 |
| `leaf L1 终态 函数#标签 @行 via 节点…` | 一条交付路径。终态是 normal、exit、exception、assert 之一；`@行` 是路径结束的语句；`via` 是从入口到这里经过的节点。 |
| `guard 表达式` | 这条路径的路径约束：哪些输入走到这片叶子。 |
| `return 表达式` | `prop` 的返回值（终态是 normal 时）。 |
| `寄存器名 表达式` | 该寄存器在这片叶子上的值，可以是合并后的 `ite`。 |

`E1`、`F1`、`L1` 这些编号只是文件内引用用的名字，不参与比对。

## 4. 比对器怎么比

1. **跑出实际结果**：对每种模式运行 property，导出每条交付路径的：经过的分叉点和汇合点（函数和源码行）、终态和结束位置、路径守卫、返回值、`observe` 列出的寄存器值。分叉、汇合的位置需要 property 新增导出，这是唯一要改 Rust 的地方。
2. **换名**：把实际结果里的输入符号换成 `input` 声明的名字。
3. **核对标签**：读 Sail 源码，检查 `.shape` 里每个 `函数#标签 @行` 与源码一致，即该行确实有这个标签注释。不一致说明源码改过行号或 `.shape` 写错，直接 FAIL 并提示正确行号。
4. **比结构**：
   - 分叉点、汇合点按（种类，函数，行号）一一对应：期望有而实际没有，或实际多出来的，都 FAIL。
   - 每个分叉的臂数必须相等，臂条件按第 5 步判等价；每个汇合点汇合的臂必须相同。
   - 叶子数量必须相等。
5. **比约束和值**：用 Z3 判等价，不比文本。
   - 两个表达式 A、B 等价，指 `(distinct A B)` 在全部输入上不可满足。所以写 `(= x #b1)` 和 `(not (= x #b0))` 都算对。
   - 叶子配对：先按（终态，函数，行号，`via`）配；同一位置有多片叶子时，再按 guard 等价配对。配不上就 FAIL。
   - 配上的叶子逐项比 `guard`、`return` 和各 `observe` 寄存器。
6. **整体检查**：同一模式下，所有叶子的 guard 两两不相交，且合起来覆盖全部可达输入。否则说明路径丢了或重复了。
7. **输出**：PASS 只打一行。FAIL 时打印期望和实际两棵树并排对照，标出第一处不同：哪个节点、哪一项、Z3 给出的反例输入，例如 `x = 1 时期望 out_value = #b11，实际 #b10`。

用这个例子演示几种 FAIL：
- 合并没发生（实际交付 2 条）：merged 段期望 `join J1 @11`，实际没有汇合点，第 4 步 FAIL，报“缺少汇合点 prop#x-join @11”。
- 合并后值算错：`out_value` 实际是 `(ite (= x #b0) #b11 #b10)`，第 5 步 FAIL，反例 `x = 0`。
- 源码第 8 行上面插了一行：标签 `x-branch` 移到第 9 行，第 3 步 FAIL，提示把 `.shape` 里的 `@8` 改成 `@9`。

## 5. 生成与维护

- 新场景的 `.shape` 可以用 `run_scenarios.py --bless 场景名` 从实际结果生成初稿，由人逐项核对后提交。比对时不会自动改写 `.shape`。
- 旧的 `.shape`、`.off.shape`、`.long.shape` 只有守卫，重构时由新格式取代。`expected_outcomes` 里逐输入的值仍保留，作为另一种写法的交叉核对。
