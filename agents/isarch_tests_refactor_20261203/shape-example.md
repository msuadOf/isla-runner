# `.shape` 格式（第七稿，2026-12-03）

**格式已定：KDL 2.0**（用户 12-03 选定，理由是可读性好）。文件名 `场景名.shape.kdl`，用 `ckdl`（PyPI，C 实现，支持 KDL 2.0）解析，运行器不自写语法解析器。下面两个例子已用 `ckdl` 实际解析通过。

选型时比较过的其他格式（S 表达式、JSON、JSONL、YAML、TOML、DOT）见本文件的 git 历史（`7ca24c3`）。JSONL 仍用作 property 导出“实际结果”的格式（见第 5 节）。

## 1. 结果长什么样

符号执行的结果是一个 DAG，只有三种事件：
- **分叉**：在某一行按条件分成几臂；
- **汇合**：几臂在某一行合成一条，继续往下执行；
- **结束**：一条路径在某一行结束并交付出去，即叶子。

path merge 只在结构化位置汇合（`if`／`match` 结束处、函数返回处），所以这个 DAG 总能写成“分叉块里套臂、臂后面接汇合”的嵌套结构，和写 `if-else` 程序一样。`.shape` 就按这个结构写：
- 同一个块里，节点从上往下是一条路径上的先后次序；
- `fork` 的子节点是若干 `arm`，每个 `arm` 的子节点是这一臂里发生的事；
- 一臂里有输入没有走到 `leaf`，这部分输入就“落出”：离开 `fork`，接着执行 `fork` 后面的节点。一臂可以只落出一部分，例如臂内嵌套的分叉里一个子臂 `exit`、其他子臂继续往下（见例子 3）。

## 2. 例子 1：单菱形 `branches/diamond-two-values`

### Sail 源码

```sail
 1  // --- TOML
 2  // title = "单菱形两臂给出不同的值"
 3  // inputs = { path_x = 1 }
 4  // ---
 5  default Order dec
 6  $include <prelude.sail>
 7
 8  register path_x : bits(1)
 9  register out_value : bits(2)
10
11  function prop(x : bits(1)) -> bool = {
12    path_x = x;
13    let v : bits(2) =
14      if x == 0b0              // @fork x-branch
15      then 0b01
16      else 0b10;
17    out_value = v + 0b01;      // @join x-join
18    true
19  }
```

**输入的名字**：沿用现有场景的写法，符号输入在 TOML 的 `inputs` 里登记（这里是 `path_x`，1 位），`prop` 第一步把参数写进同名寄存器。`.shape.kdl` 里的 SMT 表达式直接用这些名字，比对器把 Isla 的对应符号换成它们；`.shape.kdl` 不再重复声明输入。

**行为**：`path_x=0` 时 `out_value=10`，`path_x=1` 时 `out_value=11`，都返回 true。
- 关闭合并：第 14 行分两条路径，各自执行第 17、18 行，交付 2 条路径。
- 打开合并：两臂在 `if` 结束后汇合，`v` 合成 `ite`，第 17、18 行只执行一次，交付 1 条路径。

**标签**：`// @fork 名字`、`// @join 名字`、`// @leaf 名字` 是普通 Sail 注释，标在对应语句所在行。
- `@fork` 标在分支条件那一行。
- `@join` 标在汇合后执行的第一条语句上。汇合本身没有语句，只能用“汇合后从哪一行继续”来定位。
- `@leaf` 标在 `exit`、未捕获异常、断言失败所在行；`@ret`／`@throw` 标在提前返回、抛出被捕获异常的那一行（见例子 5）。
- **函数返回处不用标签**：正常返回和“在函数返回处汇合”都发生在 IR 的函数出口 `end`，它没有 Sail 行号，位置写成 `函数:end`，例如正常结束的叶子写 `at="prop:end"`，汇合在被调函数 `count_for` 返回处写 `at="count_for:end"`。一行有多个分叉时，在同一条注释里写多个标签，如 `// @fork is-00 @fork is-01`。

### `diamond-two-values.shape.kdl`

```kdl
shape diamond-two-values
observe out_value

mode off {
    fork x-branch at="prop:14" {
        arm "(= path_x #b0)" {
            leaf done kind=normal at="prop:end" {
                guard "(= path_x #b0)"
                return "true"
                reg out_value "#b10"
            }
        }
        arm "(= path_x #b1)" {
            leaf done kind=normal at="prop:end" {
                guard "(= path_x #b1)"
                return "true"
                reg out_value "#b11"
            }
        }
    }
}

mode merged {
    fork x-branch at="prop:14" {
        arm "(= path_x #b0)"
        arm "(= path_x #b1)"
    }
    join x-join at="prop:17"
    leaf done kind=normal at="prop:end" {
        guard "true"
        return "true"
        reg out_value "(ite (= path_x #b0) #b10 #b11)"
    }
}
```

**怎么读**：
- **off**：第 14 行分两臂，每臂各自执行到 `prop` 返回处结束，得到两片叶子，各有自己的 guard 和值。
- **merged**：第 14 行分两臂，两臂都没有子节点，也就是都落出；在第 17 行汇合成一条，在 `prop` 返回处结束，只有一片叶子，值是合并后的 `ite`。

## 3. 例子 2：分组汇合

三臂里有两臂的字符串相同可以合，第三臂单独走。`join` 带 `group` 子节点，每组各自往下执行：

```kdl
mode merged {
    fork label-branch at="prop:9" {
        arm "(= path_x #b00)"
        arm "(= path_x #b01)"
        arm "(= path_x #b10)"
    }
    join label-join at="prop:14" {
        group "(= path_x #b00)" "(= path_x #b10)" {
            leaf done kind=normal at="prop:16" {
                guard "(or (= path_x #b00) (= path_x #b10))"
            }
        }
        group "(= path_x #b01)" {
            leaf done kind=normal at="prop:16" {
                guard "(= path_x #b01)"
            }
        }
    }
}
```

`group` 的参数是合进这一组的臂条件，不用编号。所有落出臂合成一组时不写 `group`，写成例子 1 那样没有子节点的 `join`。

分组之后还能再汇合。例如两组各自执行一次 `encode_label` 调用后，在调用返回处再合成一条：

```kdl
join label-join at="prop:54" {
    group "(and (= a #b0) (= z #b0))" "(and (= a #b1) (= w #b0))"
    group "(and (= a #b0) (= z #b1))" "(and (= a #b1) (= w #b1))"
}
join after-encode at="prop:54"
leaf done kind=normal at="prop:end" {
    guard "true"
}
```

两个 `group` 块都是空的，即各组合并后都落出；它们分别执行完调用后，由后面的 `join` 合成一条。两次汇合都在第 54 行（调用前、调用返回后），该行注释写两个标签 `// @join label-join @join after-encode`，按出现先后对应。

一臂提前结束、只有一臂落出时（例如一臂 `exit`），不写 `join`，落出的那一臂直接接着执行 `fork` 后面的节点。

## 4. 例子 3：一臂部分结束

```sail
20  if path_x == 0b00 then r = 0x1        // @fork is-00
21  else if path_x == 0b01 then r = 0x2   // @fork is-01
22  else if path_x == 0b10 then r = 0x3   // @fork is-10
23  else exit();                          // @leaf early-exit
24  finish(r);                            // @join after-select
```

```kdl
mode merged {
    fork is-00 at="prop:20" {
        arm "(= path_x #b00)"
        arm "(not (= path_x #b00))" {
            fork is-01 at="prop:21" {
                arm "(= path_x #b01)"
                arm "(not (= path_x #b01))" {
                    fork is-10 at="prop:22" {
                        arm "(= path_x #b10)"
                        arm "(= path_x #b11)" {
                            leaf early-exit kind=exit at="prop:23" {
                                guard "(= path_x #b11)"
                            }
                        }
                    }
                }
            }
        }
    }
    join after-select at="prop:24"
    leaf done kind=normal at="prop:end" {
        guard "(not (= path_x #b11))"
    }
}
```

- `fork is-10` 的两臂里，`#b10` 落出、`#b11` 结束；落出的只有一股，所以后面不写 `join`，它继续落出到外层。
- 外层 `fork is-00` 收到三股落出（`#b00`、`#b01`、`#b10`），后面的 `join` 把它们合成一条。
- 如果引擎实际是先在里层把 `#b01`、`#b10` 合并，再和 `#b00` 合并，就在 `fork is-01` 后面也写一个 `join`。`.shape` 照实际的合并记录写，比对器按实际导出的汇合检查。

## 5. 例子 4：在被调函数返回处汇合

```sail
30  function count_for(i : bits(2)) -> bits(8) = {
31    if table_hit(i) then 0x01 else 0x00   // @fork hit
32  }
```

```kdl
fork hit at="count_for:31" {
    arm "(= path_x #b00)"
    arm "(not (= path_x #b00))"
}
join hit-return at="count_for:end"
```

两臂在返回前已分别写好返回值，汇合发生在 `count_for` 的出口 `end`，位置写 `count_for:end`，不需要源码标签。

## 5b. 例子 5：提前返回（跳出流）

```sail
39  function pick(x : bits(2), y : bits(1)) -> bits(8) = {
40    if x[1] == bitone then {               // @fork high
41      if x[0] == bitone then {             // @fork low
42        return 0x33                        // @ret early
43      }
44    };
45    probe_join_fallthrough();
46    helper(y)                              // @join fallthrough
47  }
```

```kdl
mode merged {
    fork high at="pick:40" {
        arm "(= ((_ extract 1 1) path_x) #b0)"
        arm "(= ((_ extract 1 1) path_x) #b1)" {
            fork low at="pick:41" {
                arm "(= path_x #b10)"
                arm "(= path_x #b11)" {
                    ret early at="pick:42"
                }
            }
        }
    }
    join fallthrough at="pick:46"
    join pick-return at="pick:end"
    leaf done kind=normal at="prop:end" {
        guard "true"
    }
}
```

- `ret` 表示这股输入在该行提前返回，**跳过**本函数后面的节点，直接到本函数出口 `pick:end`，不属于落出股。
- 所以 `pick:46` 的 `join` 只合 `00`、`01`、`10`；`#b11` 挂起，直到 `join pick-return at="pick:end"` 把它和继续执行的那一股合并。
- off 模式里没有汇合，`ret` 带子节点，写这股输入返回后的后续，例如 `ret early at="pick:42" { leaf done kind=normal at="prop:end" { … } }`。
- `throw` 同理：异常抛出后跳到捕获它的 `catch`。无子节点时挂起，由捕获处的 `join` 合并；有子节点时写处理器及之后的执行。

## 6. 节点一览

| 节点 | 参数 | 属性 | 子节点 | 含义 |
| --- | --- | --- | --- | --- |
| `shape` | 场景名 | | | 文件头 |
| `observe` | 寄存器名… | | | 叶子要核对的寄存器，必须等于场景登记的全部寄存器 |
| `mode` | `off`／`merged`／`recursive`／`flat` | | 节点序列 | 一种模式下的结果。`merged` 同时适用于 recursive 和 flat；两者结果不同时分写 |
| `fork` | 标签 | `at`：`函数:行` 或 `函数:#n` | `arm`… | 分叉点 |
| `arm` | 条件（SMT） | | 节点序列 | 一臂；其中没走到 `leaf` 的输入落出 |
| `join` | 标签 | `at`：`函数:行`、`函数:end` 或 `函数:#n` | 可选 `group`… | 汇合点，`at` 是汇合后继续执行的那一行；在函数出口汇合写 `函数:end` |
| `group` | 臂条件（SMT）… | | 节点序列 | 部分臂合成的一组及其后续 |
| `ret` | 标签 | `at`：`函数:行` 或 `函数:#n` | 可选节点序列 | 跳出流：在此提前返回，跳到本函数出口。无子节点时挂起，由本函数 `函数:end` 的 `join` 合并；有子节点时写返回后的后续 |
| `throw` | 标签 | `at`：`函数:行` 或 `函数:#n` | 可选节点序列 | 跳出流：抛出异常，跳到捕获处。无子节点时挂起，由捕获处的 `join` 合并；有子节点时写处理器及之后 |
| `leaf` | 标签 | `kind`：normal／exit／exception／assert；`at`：`函数:行` 或 `函数:end` | 事实 | 一条交付路径；正常返回写 `prop:end` |
| `guard` | SMT | | | 叶子的路径约束：哪些输入走到这里 |
| `return` | SMT | | | `prop` 的返回值（`kind=normal` 时） |
| `reg` | 寄存器名、SMT | | | 该寄存器在叶子上的值，寄存器必须在 `observe` 里 |

**KDL 写法要点**：SMT 表达式必须加双引号。KDL 里放在值前面的 `(…)` 是类型注解，`#` 开头是关键字（如 `#true`），不加引号会解析出错或被误读。标签、寄存器名这类不含特殊字符的词可以不加引号。

**结构规则**（读入 `.shape` 后检查，违反就报格式错）：
1. 一个节点序列里，`leaf` 只能是最后一个。
2. **落出的计算**：一个节点序列的“落出股”是执行到序列末尾仍未结束的输入。`fork` 的落出股是各臂落出股的总和（一臂可能只落出一部分输入）。
3. `fork` 后面紧跟 `join` 时，`join` 合并这个 `fork` 当前全部落出股，合成后的一股接着执行后面的节点。
4. `fork` 后面不是 `join` 时：落出股只有 1 股，就接着执行后面的节点；有 2 股及以上，`fork` 必须是序列里最后一个，这些股原样落出到外层，由外层的 `join` 合并；0 股，`fork` 必须是最后一个。
5. **跳出流**：`ret`／`throw` 无子节点时，这股输入挂起，跳过所在函数（或 `try` 块）后面的节点，不计入任何 `fork` 的落出股。它必须被后面某个位置等于其目标（`函数:end` 或捕获处）的 `join` 合并，`join` 合并“当前落出股 + 目标为此处的挂起股”；没有任何 `join` 接收则报格式错。`ret`／`throw` 与 `leaf` 一样，只能是所在序列的最后一个。
5a. `join` 有 `group` 子节点时，各组列出的臂条件合起来正好是全部落出股（含目标为此处的挂起股）。每个 `group` 块的落出股（没有以 `leaf`／`ret`／`throw` 结束的输入）在 `join` 之后交回同一序列，按规则 3、4 继续：紧跟另一个 `join` 就再合并；只剩 1 股就接着执行；2 股以上且后面不是 `join`，该 `join` 必须是序列最后一个，各股落出到外层。
6. 位置有三种写法：
   - `at="函数:行"`：该指令在 IR 里有 Sail 位置。该函数该行的注释里必须有同名标签，行号参与比对。一行可以有多个标签。
   - `at="函数:end"`：该函数在 IR 里的出口 `end`，不需要标签。`end` 前只隔着没有 Sail 位置的拷贝指令（如返回槽拷贝）时，也算出口。
   - `at="函数:#n"`：IR 里没有 Sail 位置的分叉或汇合，例如 Sail 为 `mapping` 生成的 `mode_width_forwards`／`name_of_backwards`。`n` 是该函数里无位置的同类节点（分叉或汇合分开计数）按 IR 顺序的序号，从 1 开始，不需要标签。比对器核对该处在 IR 里确实没有 Sail 位置；有位置的指令不能用这种写法。

## 7. 比对器怎么比

1. **读 `.shape.kdl`**：`ckdl.parse` 得到节点树，检查第 6 节的结构规则，再核对每个“标签 + `at`”在 Sail 源码里确实存在。不一致时报错，例如“标签 x-branch 现在在 prop:15，`.shape` 写的是 prop:14”。
2. **跑出实际结果**：运行 property，按 JSONL 每行导出一条交付路径：依次经过的分叉、汇合（函数和行号）、结束位置与终态、guard、返回值、`observe` 寄存器值。分叉、汇合位置需要 property 新增导出，是唯一要改 Rust 的地方。输入符号换成 TOML `inputs` 里的名字。
3. **把实际结果拼成同样的树**：按经过的分叉、汇合把所有路径归并成同样的嵌套结构。
4. **逐层比对**，从每个 `mode` 开始递归：
   - 节点一个一个对应：种类、标签、`at` 必须相同；
   - `fork` 的臂**不按书写顺序**，按条件配对：两个条件用 Z3 判等价，即 `(distinct A B)` 不可满足；配不上的臂报“多了一臂”或“少了一臂”；
   - `join` 的 `group` 同样按臂条件集合配对；
   - `leaf` 的事实集合必须与实际完全相同：`guard`、正常终态的 `return`、`observe` 里每个在该路径上存在的寄存器都必须写，少写或实际多出都 FAIL。
   - 比较的“实际”是交付路径自己的符号项（路径守卫、返回值、寄存器项），不是逐输入抽一个 Z3 模型拼出来的值。值：`实际守卫 ∧ (distinct 期望 实际)` 必须不可满足，覆盖输入以外的全部自由符号；守卫：`实际守卫 ∧ ¬期望` 不可满足，且期望覆盖的每个输入都可达。Z3 返回 unknown 或超时一律 FAIL。等价的写法都算对，例如 `(= path_x #b1)` 与 `(not (= path_x #b0))`。
5. **整体检查**：同一模式下所有叶子的 guard 两两不相交，合起来覆盖全部输入。否则说明有路径丢了或重复了。
6. **报错**：PASS 只打一行。FAIL 时打印出错节点所在的位置（例如 `mode merged > fork x-branch > arm "(= path_x #b0)"`）、期望与实际，以及 Z3 给出的反例，例如“path_x=1 时期望 out_value=#b11，实际 #b10”。

**三种典型失败（以例子 1 为例）**：
- 没合并：实际 merged 结果是两臂各自结束，没有 `join x-join at="prop:17"`，报“期望 join，实际 fork 后两臂各自 leaf”。
- 合并后值算错：`out_value` 实际是 `(ite (= path_x #b0) #b11 #b10)`，报反例 `path_x=0`。
- 源码第 14 行上方插入一行：第 1 步就报标签行号不符。

## 8. 生成与维护

- `run_scenarios.py --bless 场景名` 按第 7 节第 3 步把实际结果写成 `.shape.kdl` 初稿，人工核对后提交；比对时不改写文件。
- 旧的 `.shape`／`.off.shape`／`.long.shape` 只有守卫，由新格式取代；`expected_outcomes` 的逐输入值保留，作交叉核对。
- 运行器新增依赖 `ckdl`，在 `test/path-merge/README.md` 写明安装方式。
