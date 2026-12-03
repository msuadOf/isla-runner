# `.shape` 格式草案（第二稿，2026-12-03）

第一稿把节点平铺成一行一个，再靠 `via`、`<-` 互相引用，规则说不清。第二稿改成**块结构、命令式**的写法：`.shape` 读起来像一段执行记录，嵌套就是先后和分支关系，不用编号互相引用。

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
