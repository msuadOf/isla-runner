# `.shape` 格式草案（第二稿，2026-12-03）

第一稿把节点平铺成一行一个，再靠 `via`、`<-` 互相引用，规则说不清。第二稿改成**块结构、命令式**的写法：`.shape` 读起来像一段执行记录，嵌套就是先后和分支关系，不用编号互相引用。

## 0. 用现成格式承载（12-03 选型）

第 1–6 节定义的是**语义**（分叉、臂、落出、汇合、分组、叶子）。表层写法不必自创语法，换成现成格式即可直接用现成库解析。运行器 `run_scenarios.py` 目前只用 Python 标准库（含 `tomllib`）。

| 格式 | 解析库 | 嵌套树 | SMT 表达式要不要加引号 | 问题 |
| --- | --- | --- | --- | --- |
| **S 表达式（SMT-LIB 风格）** | `sexpdata`（PyPI，BSD） | 天然 | **不用**，本来就是 S 表达式 | 括号多 |
| KDL（节点＋子块） | `ckdl`（支持 KDL 2.0）、`kdlquery` | 天然，和第 5 节块结构几乎一样 | 要，SMT 写成字符串 | 小众，Rust 侧另需 `kdl` crate |
| YAML | PyYAML | 靠缩进 | **必须**：`#b0` 前有空格时 `#` 起注释，不加引号会被静默截断 | 易踩坑 |
| TOML | 标准库 `tomllib` | 深层嵌套要写 `[[a.b.c]]` 或很长的行内表 | 要 | 树一深就难读 |
| JSON | 标准库 | 天然 | 要 | 不能写注释，啰嗦 |
| Graphviz DOT | `pydot` | 只有点和边，没有嵌套 | 要 | 要比对图同构；好处是能直接画图 |

**推荐 S 表达式**：约束本来就用 SMT-LIB 写，整份文件用同一种语法，约束部分不用加引号、不用转义，解析出来的子表达式可以原样交给 Z3。例子 1 写成：

```lisp
; diamond-two-values.shape
(shape diamond-two-values
  (input x (_ BitVec 1))
  (observe out_value)

  (mode off
    (fork x-branch (at prop 8)
      (arm (= x #b0)
        (leaf normal done (at prop 12)
          (guard (= x #b0)) (return true) (out_value #b10)))
      (arm (= x #b1)
        (leaf normal done (at prop 12)
          (guard (= x #b1)) (return true) (out_value #b11)))))

  (mode merged
    (fork x-branch (at prop 8)
      (arm (= x #b0))
      (arm (= x #b1)))
    (join x-join (at prop 11))
    (leaf normal done (at prop 12)
      (guard true) (return true)
      (out_value (ite (= x #b0) #b10 #b11)))))
```

- 每个括号表是一个节点，第一个词是种类：`shape`、`input`、`observe`、`mode`、`fork`、`arm`、`join`、`group`、`leaf`，以及叶子里的 `guard`、`return`、寄存器名。
- 和第 2 节的块写法一一对应：`{…}` 换成括号，`@prop:8` 换成 `(at prop 8)`，语义和结构规则不变。
- 解析：`sexpdata.loads` 得到嵌套列表，运行器按种类分派、检查结构规则即可；约束子表达式用 `sexpdata.dumps` 还原成文本交给 Z3。

对照：同一段用 KDL 写，约束要放进字符串：

```kdl
fork "x-branch" at="prop:8" {
    arm "(= x #b0)"
    arm "(= x #b1)"
}
join "x-join" at="prop:11"
leaf normal "done" at="prop:12" {
    guard "true"
    out_value "(ite (= x #b0) #b10 #b11)"
}
```

JSON 写法（标准库 `json` 直接解析，结构和 S 表达式一一对应，约束放进字符串）：

```json
{
  "shape": "diamond-two-values",
  "inputs": {"x": "(_ BitVec 1)"},
  "observe": ["out_value"],
  "modes": {
    "off": [
      {"fork": "x-branch", "at": "prop:8", "arms": [
        {"cond": "(= x #b0)", "then": [
          {"leaf": "done", "kind": "normal", "at": "prop:12",
           "guard": "(= x #b0)", "return": "true", "regs": {"out_value": "#b10"}}
        ]},
        {"cond": "(= x #b1)", "then": [
          {"leaf": "done", "kind": "normal", "at": "prop:12",
           "guard": "(= x #b1)", "return": "true", "regs": {"out_value": "#b11"}}
        ]}
      ]}
    ],
    "merged": [
      {"fork": "x-branch", "at": "prop:8", "arms": [
        {"cond": "(= x #b0)", "then": []},
        {"cond": "(= x #b1)", "then": []}
      ]},
      {"join": "x-join", "at": "prop:11"},
      {"leaf": "done", "kind": "normal", "at": "prop:12",
       "guard": "true", "return": "true",
       "regs": {"out_value": "(ite (= x #b0) #b10 #b11)"}}
    ]
  }
}
```

JSONL 写法（每行一个节点，标准库逐行 `json.loads`）。JSONL 是平铺的，树结构要靠 `id`／`parent` 引用表达：

```jsonl
{"mode":"merged","id":"F1","node":"fork","label":"x-branch","at":"prop:8","parent":null}
{"mode":"merged","id":"F1.0","node":"arm","cond":"(= x #b0)","parent":"F1"}
{"mode":"merged","id":"F1.1","node":"arm","cond":"(= x #b1)","parent":"F1"}
{"mode":"merged","id":"J1","node":"join","label":"x-join","at":"prop:11","from":["F1.0","F1.1"]}
{"mode":"merged","id":"L1","node":"leaf","kind":"normal","label":"done","at":"prop:12","parent":"J1","guard":"true","return":"true","regs":{"out_value":"(ite (= x #b0) #b10 #b11)"}}
```

- JSON：零依赖；但不能写注释，引号和逗号多，手写容易漏逗号。
- JSONL：适合机器逐行追加或流式输出（例如 property 导出实际结果），但嵌套只能靠 `id` 引用，正是第一稿说不清的平铺写法，人读不直观。适合作“实际结果”的导出格式，不适合作人写的期望文件。

下文第 1–6 节仍用块写法说明语义；选定格式后，例子统一改写成选定的格式。

## 1. 思路

符号执行的结果是一个 DAG，由三种事件组成：
- **分叉**：在某一行按条件分成几臂；
- **汇合**：几臂在某一行合成一条，继续往下执行；
- **结束**：一条路径在某一行结束，交付出去，即叶子。

path merge 只在结构化的位置汇合（`if`／`match` 结束处、函数返回处），所以这个 DAG 总能写成“分叉块里套臂、臂后面跟汇合”的嵌套结构，和写 `if-else` 的程序一样。`.shape` 就按这个结构写：
- 语句从上往下是一条路径上的先后次序；
- `fork { arm {…} arm {…} }` 是分叉，每个 `arm` 块是一臂里发生的事；
- 臂没有在块内结束，就“落出”分叉块，接着执行块后面的语句；落出的臂有两条以上时，紧跟着必须是一个 `join`。

## 2. 例子 1：单菱形 `branches/diamond-two-values`

### Sail 源码

```sail
 6  function prop(x : bits(1)) -> bool = {
 7    let v : bits(2) =
 8      if x == 0b0              // @fork x-branch
 9      then 0b01
10      else 0b10;
11    out_value = v + 0b01;      // @join x-join
12    true                       // @leaf done
13  }
```

`x=0` 时 `out_value=10`，`x=1` 时 `out_value=11`。

标签 `// @fork`、`// @join`、`// @leaf` 是普通 Sail 注释。`@join` 标在汇合后执行的第一条语句上，因为汇合本身没有语句。

### `.shape`

```text
shape diamond-two-values
input   x : (_ BitVec 1)
observe out_value

mode off {
  fork x-branch @prop:8 {
    arm (= x #b0) {
      leaf normal done @prop:12 {
        guard     (= x #b0)
        return    true
        out_value #b10
      }
    }
    arm (= x #b1) {
      leaf normal done @prop:12 {
        guard     (= x #b1)
        return    true
        out_value #b11
      }
    }
  }
}

mode merged {
  fork x-branch @prop:8 {
    arm (= x #b0) {}
    arm (= x #b1) {}
  }
  join x-join @prop:11
  leaf normal done @prop:12 {
    guard     true
    return    true
    out_value (ite (= x #b0) #b10 #b11)
  }
}
```

**怎么读**：
- **off**：第 8 行分两臂，每臂各自一路执行到第 12 行结束，得到两片叶子，各有自己的 guard 和值。
- **merged**：第 8 行分两臂，两臂里都没有结束（空块），一起落出分叉块；在第 11 行汇合成一条，第 12 行结束，只有一片叶子，值是合并后的 `ite`。

## 3. 例子 2：一臂提前结束 `terminals/direct-arm-exit`

```sail
 6  function prop(x : bits(1)) -> bool = {
 7    if x == 0b1 then {         // @fork exit-branch
 8      exit()                   // @leaf early-exit
 9    };
10    out_value = 0b01;
11    true                       // @leaf done
12  }
```

```text
mode merged {
  fork exit-branch @prop:7 {
    arm (= x #b1) {
      leaf exit early-exit @prop:8 {
        guard (= x #b1)
      }
    }
    arm (= x #b0) {}
  }
  leaf normal done @prop:11 {
    guard     (= x #b0)
    return    true
    out_value #b01
  }
}
```

只有一臂落出分叉块，不需要 `join`，它直接接着执行后面的语句。

## 4. 例子 3：分组汇合 `strings/three-distinct-live-label-groups` 的写法片段

三臂里有两臂的字符串相同，可以合；第三臂不同，单独走。`join` 后面带 `group` 块，每组各自往下执行：

```text
fork label-branch @prop:9 {
  arm (= x #b00) {}
  arm (= x #b01) {}
  arm (= x #b10) {}
}
join label-join @prop:14 {
  group (= x #b00) (= x #b10) {
    leaf normal done @prop:16 { guard (or (= x #b00) (= x #b10)) ... }
  }
  group (= x #b01) {
    leaf normal done @prop:16 { guard (= x #b01) ... }
  }
}
```

`group` 用臂条件指明合进来的是哪几臂，不用编号。所有臂合成一组时省略 `group`，写成例子 1 那样的单行 `join`。

## 5. 语法

```ebnf
file      = header mode+ ;
header    = "shape" NAME
            ( "input" NAME ":" SORT )+
            ( "observe" NAME+ )? ;
mode      = "mode" MODE "{" stmt* "}" ;          (* MODE = off | merged | recursive | flat *)

stmt      = fork | join | leaf ;
fork      = "fork" LABEL POS "{" arm+ "}" ;
arm       = "arm" SMT "{" stmt* "}" ;            (* SMT：该臂的条件 *)
join      = "join" LABEL POS ( "{" group+ "}" )? ;
group     = "group" SMT+ "{" stmt* "}" ;          (* 列出合进这一组的臂条件 *)
leaf      = "leaf" KIND LABEL POS "{" fact* "}" ;  (* KIND = normal | exit | exception | assert *)
fact      = ( "guard" | "return" | NAME ) SMT ;   (* NAME 必须在 observe 里 *)

POS       = "@" FUNCTION ":" LINE ;
SMT       = 一个 SMT-LIB 表达式，只用 input 声明的名字 ;
```

**结构规则**（比对器在读入 `.shape` 时检查，违反就报格式错）：
1. 一个块里，`leaf` 只能是最后一条语句。
2. `fork` 之后，没在臂块里结束的臂叫“落出臂”。落出臂有 2 条及以上时，下一条语句必须是 `join`；只有 1 条时不能写 `join`；0 条时 `fork` 必须是块里最后一条。
3. `join` 不带 `group` 时，表示所有落出臂合成一条，后续语句接着写在同一个块里；带 `group` 时，`join` 是块里最后一条，每组的后续写在 `group` 块里。各组列出的臂条件合起来必须正好是全部落出臂。
4. `mode merged` 同时适用于 recursive 和 flat；两者结果不同时改写成 `mode recursive`、`mode flat` 两段。

**位置**：`@函数:行号` 与标签同时写。标签必须出现在该函数该行的注释里（行号参与比对）。

## 6. 比对器怎么比

1. **读 `.shape`**：按上面语法解析，检查结构规则，再核对每个 `LABEL @函数:行` 在 Sail 源码里确实存在；不一致报“标签 x-branch 现在在 prop:9，`.shape` 写的是 prop:8”。
2. **跑出实际结果**：运行 property，导出每条交付路径依次经过的分叉、汇合（函数和行号）、结束位置与终态、guard、返回值、`observe` 寄存器值。分叉、汇合位置需要 property 新增导出，是唯一要改 Rust 的地方。输入符号换成 `input` 里的名字。
3. **把实际结果写成同样的块结构**：按经过的分叉、汇合把所有路径归并成一棵嵌套结构，得到“实际 `.shape`”。
4. **逐块比对**，从每个 `mode` 的块开始递归：
   - 语句一条一条对应：种类、标签、位置必须相同；
   - `fork` 的臂**不按书写顺序**，按条件配对：两个条件用 Z3 判等价，即 `(distinct A B)` 不可满足；配不上的臂报“多了／少了一臂”；
   - `join` 的 `group` 同样按臂条件集合配对；
   - `leaf` 的每个 `fact` 用 Z3 判等价，所以 `(= x #b1)` 与 `(not (= x #b0))` 都算对；`.shape` 没写的 `observe` 寄存器不比。
5. **整体检查**：同一模式下所有叶子的 guard 两两不相交，合起来覆盖全部输入。
6. **报错**：PASS 只打一行。FAIL 打印出错语句所在的块路径（例如 `mode merged > fork x-branch > arm (= x #b0)`）、期望与实际，以及 Z3 给的反例，例如“x=1 时期望 out_value=#b11，实际 #b10”。

**三种典型失败（以例子 1 为例）**：
- 没合并：实际 merged 结果是两臂各自结束，没有 `join x-join @prop:11`，报“期望 join，实际 fork 后两臂各自 leaf”。
- 合并后值算错：`out_value` 实际是 `(ite (= x #b0) #b11 #b10)`，报反例 `x=0`。
- 源码第 8 行上方插入一行：第 1 步就报标签行号不符。

## 7. 生成与维护

- `run_scenarios.py --bless 场景名` 按第 3 步把实际结果写成 `.shape` 初稿，人工核对后提交；比对时不改写文件。
- 旧的 `.shape`／`.off.shape`／`.long.shape` 由新格式取代；`expected_outcomes` 的逐输入值保留，作交叉核对。
