# path merge「全部能合并」能力定义与回归草稿（2026-12-01 审订）

依据用户 12-01 的意见和 [plan-merge-everything.md](../plan-merge-everything.md)。本文先定义能力（边界、要求、指标），再给出对应的 Sail 草稿。一个要求可由原场景、新增场景和边界对照共同覆盖。

## 1. 能力边界

**范围**：Sail 操作有定义、输入域有限或控制次数可证有界，并且比较读写时采用缺省配置 `ordered_events=false`。从同一入口分叉出去的各条路径，只要都能走到某个共同的后续位置，就应合并成一条，续接只推演一次。共同后续位置可以是：

- 区域的后支配点；
- 函数出口；
- 调用方的续接点。

**不算失败的情况**：

- 真正的叶子（Sail `exit`、不返回的调用、断言失败）作为终态单独交付，其他路径照常合并；
- 次数为不透明符号、证不出有限的循环或递归，立刻报告函数、位置和依赖的符号（已有 `unbounded-symbolic-count`）。

**不允许拒绝的理由**：

- "合并后公式更大"不能作为拒绝的理由；
- "需要具体值"不能作为拒绝的理由，应改为按值局部拆开再合并；
- "读写次序不同"不能作为拒绝的理由（缺省不比较次序）；
- "作用域里的引用不同"不能作为拒绝的理由。

**可以动类型系统**：为了表达合并后的值，可以对 `Val` 和相关类型做适度重构，例如：

- 符号字符串（惰性格式化项，或带守卫的字符串选择）；
- 带守卫的寄存器引用；
- 携带不同载荷的 union 选择。

重构要保持现有具体值路径的行为不变。

## 2. 能力要求与指标

前四项分别记录执行分组、逐输入语义、公共续接次数和诊断。关闭合并的路径数还取决于编译后的控制流，拒绝标签属于 Isla 诊断。后者适用于与当前实现的回归比较。

- **(a) 路径划分**：off 的分组数，以及合并后的分组数。正常完成在相同续接合成 1 组。相容叶子可合成一个带守卫的终态；检查每个输入的终止类型、载荷、已发生的访问和后态。正常路径数和叶子数分开。
- **(b) 逐输入结果**：对所有有限输入枚举返回值、指定寄存器的后态和访存。无序场景以多重集合比较实际生效的访问，保留次数、地址、宽度、数据；寄存器和 RAM 各按相应事件类型核对。同一地址上先写后读得到的值仍由 Sail 执行顺序决定。严格顺序对照另检验输入自己的序列。
- **(c) 续接执行次数**：汇合后的 `finish` 只执行一次。合并模式记 `merged = 1`，off 模式按能到达该调用站点的路径计数。断言或退出叶在该站点之前终止时贡献 0 次。
- **(d) 拒绝计数**：所针对的拒绝原因计数为 0；公共续接执行数、分区和逐输入语义另验。"按值局部拆开"本身不算拒绝。如果实现对外报告"局部拆分"事件，可以记它的次数，但不作为判据。
- **(e) 语义一致**：合并模式的逐输入结果与 off 一致，并与从 Sail 推出的期望一致。

| 编号 | 能力 | 指标 | 场景 |
| --- | --- | --- | --- |
| M1 | **汇合点后移（形状不同）**：一臂在分支内 `return`，另一臂在 if-else 之后 `return`，在函数出口合并；嵌套和多重提前返回同理；不同函数出口的返回值带守卫合并 | (a) 合并 1 组；(c) 调用方续接执行 1 次；`NoJoin`／`RegionEscaped`／`Exit` 计数为 0 | E1、E2、E3、E4 |
| M2 | **叶子不拖累合并**：一臂 `exit`、不返回的调用、断言失败，作为终态单独交付，其余臂合并 | (a) 正常 1 组，加上叶子各 1 组；(c) 正常路径的续接执行 1 次；整区域回滚的次数为 0 | E5、E6、不返回调用和显式失败守卫对照 |
| M3 | **作用域（引用、union 载荷）**：两臂持有不同的寄存器引用，或 union 携带不同引用、不同位宽，仍然合并；解引用时按带守卫的选择读写 | (a) 合并 1 组；(b) 每个输入只读写自己那臂的寄存器；`IncompatibleState`／`UnionPayload` 计数为 0 | S1、S2、S3、S4、异宽载荷观测 |
| M4 | **状态更新不是副作用**：计数器自增、经引用的间接写、零字节写、循环内的内存写、两臂寄存器写序不同，都作为带守卫的状态更新合并 | (a) 合并 1 组；(b) 逐输入的后态正确；`StateEffect` 各子原因计数为 0 | U1、U2、U3、U4、U5 |
| M5 | **需要具体值时局部拆分**：原语需要具体值（按符号下标选引用、按符号位宽读写、只能按具体值处理的映射）时，按候选值拆开，每片带守卫执行原语，执行完立刻合回；延后模式下也是这样 | (a) 合并 1 组；(c) 原语之后的续接执行 1 次；`UnknownDeferredMode`／`UnknownFiniteDomain`／`RetryOperand` 计数为 0 | V1、V2、V3、V4 |
| M6 | **符号字符串**：符号位向量格式化得到符号字符串，随值一起合并；字符串比较转成位向量谓词；拼接、打印不分叉；只有真正需要具体字符串的消费者才局部拆分 | (a) 合并 1 组；(b) 由字符串决定的结果逐输入正确；不报 `SymbolicLength`；不因格式化而分叉 | T1、T2、T3、T4 |
| M7 | **代价不是拒绝理由**：多层分支的数据写入组合起来，产生大的条件表达式，仍然合并 | (a) 合并 1 组；(c) 续接执行 1 次 | C1 |
| M8 | **组合**：同一函数里同时出现上面几类，仍然合并 | 同上 | X1 |

## 3. Sail 草稿

说明：

- 草稿沿用 `test/path-merge/scenarios/` 的格式，即 TOML 头部注释加 Sail 代码，配 `.shape`／`.off.shape`。
- 可执行文件采用 Sail 0.20.1 的标准库与 Isla 插件。下文草图省略公共声明；实际符号位宽、引用、RAM 原语和打印声明以链接的夹具为准。
- 期望值都由 Sail 语义推出。如果修正语法时发现期望值写错，按语义改，并写明理由。
- 下文的 `finish` 是公共续接探针。它将值写入 `out_value`，返回布尔性质 `true`。草图中“返回 0x…”指数据结果；场景必须区分该值与性质返回值。涉及“不变”的寄存器先写入已知初值。以下代码保留为设计示意，可运行的 Sail、精确输入域、期望及与草图的差异见[逐场景报告](../result-merge-tests53.md)。

### M1 汇合点后移

**E1 一臂提前返回、另一臂在 if-else 之后返回**

```sail
register out_value : bits(8)
register A : bits(8)
function pick(x : bits(1), y : bits(8)) -> bits(8) = {
  if x == 0b0 then {
    A = 0x11;
    return 0xA1
  } else {
    A = y
  };
  y + 0x01
}
function prop(x : bits(1), y : bits(8)) -> bool = finish(pick(x, y))
```

- **期望**：
  - x=0：返回 0xA1，A=0x11；
  - x=1：返回 y+1，A=y。
- **指标**：合并 1 组；`finish` 执行 1 次；`NoJoin`／`RegionEscaped` 计数为 0。

**E2 嵌套两层提前返回**

```sail
function pick(x : bits(2), y : bits(8)) -> bits(8) = {
  if x[1] == bitone then {
    if x[0] == bitone then return 0x33;
    A = 0x22
  } else {
    A = 0x11
  };
  y
}
```

- **期望**：
  - x=3：返回 0x33，A 保持初值；
  - x=2：返回 y，A=0x22；
  - x=0 或 1：返回 y，A=0x11。
- **指标**：合并 1 组；`finish` 执行 1 次。

**E3 一臂提前返回，另一臂先调用再返回**

```sail
function helper(y : bits(8)) -> bits(8) = { A = y; y ^ 0xFF }
function pick(x : bits(1), y : bits(8)) -> bits(8) = {
  if x == 0b0 then return 0x00;
  helper(y)
}
```

- **期望**：
  - x=0：返回 0x00，A 不变；
  - x=1：返回 ~y，A=y。
- **指标**：合并 1 组；`finish` 执行 1 次。

**E4 循环内提前返回（固定上界）**

```sail
function find(v : bits(4)) -> bits(3) = {
  foreach (i from 0 to 3) {
    if v[i] == bitone then return sail_zero_extend(i_bits(i), 3)  // i 转 bits，需按 Sail 修正
  };
  0b111
}
```

- **期望**：返回 v 最低置位的下标；v=0 时返回 0b111。
- **指标**：16 个输入合并 1 组；`finish` 执行 1 次；自然退出与提前返回共用一次调用方续接。

### M2 叶子

**E5 一臂 `exit`**

```sail
function prop(x : bits(2)) -> bool = {
  if x == 0b11 then exit();
  let v : bits(8) = if x == 0b00 then 0xA1 else if x == 0b01 then 0xB2 else 0xC3;
  finish(v)
}
```

- **期望**：x=3 是退出叶；x=0、1、2 返回对应值。
- **指标**：正常 1 组加退出 1 组；`finish` 执行 1 次；整区域回滚 0 次。

**E6 一臂断言失败，其他臂合并**

```sail
function prop(x : bits(2), y : bits(8)) -> bool = {
  let v : bits(8) = if x == 0b00 then { assert(y != 0x00); y } else 0x10 + sail_zero_extend(x, 8);
  finish(v)
}
```

- **期望**：x=0 且 y=0 是断言失败叶；其余输入按值正常完成。
- **指标**：正常 1 组加断言失败 1 组；`finish` 执行 1 次。

### M3 作用域

**S1 不同的寄存器引用，汇合后解引用（取代 `distinct-register-references` 的拒绝期望）**

```sail
register R : bits(8)
register S : bits(8)
function prop(x : bits(1)) -> bool = {
  R = 0xA1; S = 0xB2;
  let chosen = if x == 0b0 then ref R else ref S;
  finish(*chosen)
}
```

- **期望**：x=0 读 R 得 0xA1；x=1 读 S 得 0xB2。初始化分别写 R、S，随后只读取所选寄存器。
- **指标**：合并 1 组；`finish` 执行 1 次；`IncompatibleState` 计数为 0。

**S2 不同的引用，汇合后写入**

```sail
function prop(x : bits(1), v : bits(8)) -> bool = {
  R = 0x00; S = 0x00;
  let chosen = if x == 0b0 then ref R else ref S;
  (*chosen) = v;
  finish(R ^ S)
}
```

- **期望**：x=0 时 R=v、S=0；x=1 时 R=0、S=v；返回值都是 v。
- **指标**：合并 1 组；初始化后，间接写仅命中所选寄存器，再核对 R、S 各自的值。

**S3 union 携带不同引用（取代 `union-register-reference`）**

```sail
union P = { PR : register(bits(8)), PN : unit }
function prop(x : bits(1)) -> bool = {
  R = 0xA1; S = 0xB2;
  let p : P = if x == 0b0 then PR(ref R) else PR(ref S);
  match p { PR(r) => finish(*r), PN() => false }
}
```

- **期望**：同 S1。
- **指标**：合并 1 组；`UnionPayload` 计数为 0。

**S4 引用只在内层作用域使用，用完才汇合**

```sail
function prop(x : bits(1), v : bits(8)) -> bool = {
  if x == 0b0 then { let r = ref R; (*r) = v } else { let r = ref S; (*r) = v };
  finish(v)
}
```

- **期望**：x=0 写 R；x=1 写 S。
- **指标**：合并 1 组。引用出了作用域就失活，不应阻止合并。

### M4 状态更新

**U1 一臂推进周期计数（取代 `branch-cycle-effect`）**

```sail
function prop(x : bits(1)) -> bool = {
  if x == 0b1 then tick(());
  finish(get_slice_int(8, ticks(()), 0))
}
```

- **期望**：周期后态 x=0 为 0，x=1 为 1。
- **指标**：合并 1 组；`StateEffect/static_primitive` 计数为 0。

**U2 一臂经引用间接写（取代 `indirect-register-write`）**

```sail
function prop(x : bits(1), v : bits(8)) -> bool = {
  R = 0x00;
  if x == 0b1 then { let r = ref R; (*r) = v };
  finish(R)
}
```

- **期望**：x=0 时 R=0；x=1 时 R=v。
- **指标**：合并 1 组；`IndirectWriteDepth` 计数为 0。缺省和长跑 property 配置都运行。全局状态模式另用直接设置 `with_region_global_state(true)` 的库测试检查寄存器后态及分组。

**U3 字节数可能为 0 的写（取代 `zero-byte-store` 的拒绝期望）**

- 沿用 `zero-byte-store` 的写法：x=0 写 1 字节，x=1 写 0 字节。
- **期望**：x=0 写 0xA1；x=1 不改任何字节。
- **指标**：合并 1 组；`ZeroByteWrite` 计数为 0。

**U4 两臂寄存器写序不同**

```sail
function prop(x : bits(1), a : bits(8), b : bits(8)) -> bool = {
  if x == 0b0 then { R = a; S = b } else { S = b; R = a };
  finish(R ^ S)
}
```

- **期望**：两输入后态相同，R=a、S=b。
- **指标**：缺省配置下合并 1 组，访存按多重集合比较；严格顺序对照还须区分各输入的两种事件顺序。是否必须分组取决于该入口对有序事件的表示约束。

**U5 有固定上界的循环里写内存**

```sail
function prop(n : bits(2), v : bits(8)) -> bool = {
  foreach (i from 0 to 3) {
    if i < unsigned(n) then write_ram_byte(0x1000 + i, v)   // 用仓库顺序 RAM 的写法
  };
  finish(v)
}
```

- **期望**：前 n 个字节写成 v，其余不变。
- **指标**：合并 1 组（或按轮数拆片后在出口合回 1 组）；`LoopMemoryWrite` 计数为 0。

### M5 需要具体值

**V1 按符号下标选寄存器引用（取代 `symbolic-register-reference-index` 的拆片期望）**

```sail
function prop(x : bits(1), y : bits(1)) -> bool = {
  R = 0xA1; S = 0xB2;
  let regs : vector(2, register(bits(8))) = [ref S, ref R];
  let v = if x == 0b0 then 0xC3 else *(regs[unsigned(y)]);
  finish(v)
}
```

- **期望**：
  - x=0：0xC3；
  - x=1、y=0：0xA1；
  - x=1、y=1：0xB2。
- **指标**：通用配置和长跑配置都合并 1 组；`finish` 执行 1 次；`Index`／`UnknownDeferredMode` 计数为 0。

**V2 按符号位宽读（延后模式下）**

- 沿用 `symbolic-read-width` 的写法，y 选 1 或 2 字节。
- **指标**：长跑配置（延后认证）下也合并 1 组，`RetryOperand/ReadWidth` 计数为 0。

**V3 候选列不全的映射（取代 `incomplete-format-domain`）**

```sail
function prop(x : bits(1), y : bits(1)) -> bool = {
  let w = if x == 0b0 then 12 else 13;   // 动态位宽
  let s = bits_str(sail_zeros(w));
  finish(if s == bits_str(0x000) then 0xB2 else 0xC3)
}
```

- **指标**：两套配置都合并 1 组；`UnknownFiniteDomain`／`RetryOperand/Scalar` 计数为 0。

**V4 延后模式中途需要具体值（取代 `deferred-symbolic-format`）**

- 沿用原场景：内层汇合之后格式化 x。
- **指标**：长跑配置合并 1 组，`UnknownDeferredMode` 计数为 0。已合并的前缀不被拆回。

### M6 符号字符串

**T1 合并后的符号值格式化（用户指出的例子）**

```sail
function prop(b : bool, x : bits(2)) -> bool = {
  var y : bits(2) = 0b00;
  if b then y = 0b00 else y = x;
  let s = bits_str(y);
  format_matches = (s == bits_str(0b01));
  finish(sail_zero_extend(y, 8))
}
```

- **期望**：`out_value` 按 y 逐输入正确；不报 `SymbolicLength`；让 s 参与输出核对，使格式化调用在 IR 中保持活跃。
- **指标**：合并 1 组；`finish` 执行 1 次。off 模式也不应因格式化而报错或分叉。

**T2 字符串比较转成谓词**

```sail
function prop(x : bits(2)) -> bool = {
  let s = bits_str(x);
  let v : bits(8) = if s == "0b01" then 0xA1 else 0xB2;
  finish(v)
}
```

- **期望**：x=1 得 0xA1，其余得 0xB2。
- **指标**：相等性由格式决定；关闭合并时按比较站点的实际 IR 检查分组，合并后 1 组。

**T3 拼接与打印**

```sail
function prop(x : bits(8)) -> bool = {
  let s = "val=" ^ bits_str(x);
  print_endline(s);
  finish(x)
}
```

- **期望**：256 个输入共 1 条路径，`out_value = x`。
- **指标**：合并 1 组；打印不因输入值分叉。property 的 print_endline 当前丢弃文本，能验证调用可执行、拼接结果与续接；日志渲染需要可观测的输出端。

**T4 真正需要具体字符串的消费者（按名字查表）**

```sail
mapping name_of : bits(2) <-> string = { 0b00 <-> "a", 0b01 <-> "b", 0b10 <-> "c", 0b11 <-> "d" }
function prop(x : bits(2)) -> bool = {
  let s = name_of(x);
  let v : bits(8) = match name_of(s) { 0b00 => 0x10, 0b01 => 0x20, 0b10 => 0x30, 0b11 => 0x40 };
  finish(v)
}
```

- **期望**：v 按 x 逐输入正确。
- **指标**：名字反查可用字符串谓词或有限候选实现，在 `finish` 之前合回 1 组；`finish` 执行 1 次。

### M7 代价

**C1 六层分支、各写不同数据**

```sail
function prop(x : bits(6), v : bits(8)) -> bool = {
  var acc : bits(8) = v;
  if x[0] == bitone then acc = acc + 0x01;
  if x[1] == bitone then acc = acc ^ 0x02;
  if x[2] == bitone then acc = acc + 0x04;
  if x[3] == bitone then R = acc;
  if x[4] == bitone then acc = acc ^ 0x10;
  if x[5] == bitone then S = acc;
  finish(acc)
}
```

- **期望**：64 种 x（v 取若干代表值），每个输入的 acc、R、S 按顺序计算。
- **指标**：合并 1 组；`finish` 执行 1 次。不能因为公式变大而拆开。

### M8 组合

**X1 提前返回、不同引用、符号字符串、局部拆分同时出现**

```sail
function step(x : bits(2), y : bits(1), v : bits(8)) -> bits(8) = {
  if x == 0b11 then return v;
  let chosen = if x[0] == bitone then ref R else ref S;
  (*chosen) = v;
  let s = bits_str(*chosen);
  let regs : vector(2, register(bits(8))) = [ref S, ref R];
  let indexed = *(regs[unsigned(y)]);
  if s == bits_str(0x01) then xor_vec(indexed, 0x80) else indexed
}
function prop(x : bits(2), y : bits(1), v : bits(8)) -> bool = { R = 0x00; S = 0x00; finish(step(x, y, v)) }
```

- **期望**：逐输入按 Sail 语义计算。
- **指标**：合并 1 组；`finish` 执行 1 次；本文列出的各拒绝原因计数均为 0。

## 4. 与现有场景的关系

- `merge-failures/` 里的失败场景，期望由"拒绝"改为"合并"：
  - 能合并的改为本文的指标；
  - 保留原文件名；
  - 头部注释写明"原来为什么拒绝，现在怎么合并"。
- 本文新增的场景放到新的子目录 `scenarios/merge-everything/`，按功能命名，不带 E1、S2 这类编号；编号只出现在本草稿里。
- 已有的 `-merges` 对照场景保持不变，作为回归基线。

## 审查修订

草稿枚举 E1–E6、S1–S4、U1–U5、V1–V4、T1–T4、C1、X1，共 25 项。部分草图已经有相同触发条件的回归场景。保留旧成功对照，已被取代的失败规格改写为目标规格；扩大输入、改变观测点或加入控制对照时单列场景。文件对应关系和实测结果见[逐场景报告](../result-merge-tests53.md)。

### 能力边界与草图的修改理由

- 把正常返回、退出、未捕获异常、失败断言以及在调用方被捕获的异常分别处理。可捕获的异常有正常续接，捕获后应检查异常载荷决定的结果。给退出叶和不返回调用各配至少两条正常分支，使“其余分支仍能合并”可检验。E6 同时保留直接符号断言与显式分支后执行 `assert(false)` 的等价对照。
- 语义真值来自每个有限输入的 Sail 结果。关闭合并用于复核；编译生成的分支数、PC、拒绝计数、循环拆片方式只能检验实现。相同返回值可能掩盖选错引用、零宽写误写字节；同时检查两只寄存器、实际访问或 RAM 读回。C1 的 R、S 未写时也要有确定初值；用两个独立可选的累加初值覆盖全部 64 种分支组合，其中包含溢出。
- S1–S4 的寄存器操作与内存事件分开。S3 的构造子和载荷可独立变化；异宽载荷需要保留可观察的宽度。V1 的降序向量字面量从右端取下标 0。V2 检查实际读出的宽度和字节，V3 的 12 位零与 13 位零通过字符串或宽度可区分。
- U1 要读取周期后态。U2 的两套 property 配置都关闭全局状态记录；独立库测试显式开启它，核对同一类间接写在两种组织方式下的寄存器后态与路径数。U3 在基点已能执行零宽操作，具体字节和空写事件仍要检查。U4 保留顺序敏感的对照。U5 检验每个地址的值、写入次数以及未写的地址。
- T1、V3、X1 的初稿把格式化结果丢弃，编译后可能没有该操作。让字符串影响数据观测。名字反查表达对字符串选择的消费，允许转成字符串比较谓词。T3 的日志可读性需要输出端支持；当前 property 原语直接返回 unit。检查实际生成的 IR 以确认打印到达。接受由有限输入证明的字符串结果，不以某次取到的模型值代替其他输入。
- 拒绝或多走路径只有在每个输入的终态、数据和事件都已正确时才能登记为待实现。无法执行、求解超时、基线不可比较或漏掉一种可达输入都保留 FAIL。

### 与拒绝枚举的核对

基点 `d77c384c` 的 `speculative_reject_reasons!` 实列 **53** 个标签，catalog 标题的 55 是旧记数。下表覆盖枚举中的每一项。同一中断或限额随配置而异，具体负载的结果需单独核实。 [枚举、10 个状态子原因及 8 个操作数种类](../../../isla/isla-lib/src/executor/speculation.rs) · [原 catalog](../merge-failure-catalog.md)

| 归类 | 源码中的原因 | 适用判据 |
| --- | --- | --- |
| 汇合点、回边和作用域 | NoJoin、HasBackEdge、RegionEscaped、StackEscaped、ExceptionCheck、RecursiveEffect、IncompatibleState、UnionPayload | M1–M3；有界循环及递归另有 loops 回归，无界或不能证明有界时应用静态诊断。 |
| 终态与可行性 | SymbolicAssertion、Arbitrary、Exit、ExitUnsat | M2 核对真正可达的退出、断言和异常。不可满足的守卫无输入，不得凭标签臆造一个叶子。 |
| 状态与访存 | StateEffect、CalleeStateWrite、ImpureMemoryRead | M4 检查周期、跨调用的寄存器写以及顺序 RAM。外部设备回调需有可验证的读写语义；当前 property 的有限 Sail 夹具只可观测其安装的客户端。 |
| 严格顺序及状态历史 | RegisterReadAfterWrite、RepeatedRegisterWrite、RegisterReadWrite、RegisterSequence、RelaxedRegister、DepthMismatch、LoopHistoryMismatch、SamplingState | 严格事件顺序和配置限额另立对照；两臂各自的状态与事件序列必须正确。 |
| 候选值、延后认证与操作数 | UnknownFiniteDomain、UnknownDeferredMode、RetryOperand、Monomorphize、ExpressionRetry、UnaryRetry、BinaryRetry、VariadicRetry、SpecialCallRetry、IntegerConversion、RetryCondition、SymbolicValueEnumeration、AnnouncePc | M5–M6；有限域必须覆盖全部可行值。下标、宽度、地址已有具体场景。具体化层级名称及配置专用公告不各自代表一项 Sail 行为。 |
| 配置、外部实现与底层入口 | PolicyOff、Interrupt、ZeroInstruction、UnknownExtern、SymbolicJump、Assume、Assert | 依赖显式策略、中断模型、缺失的外部语义或底层 API；在真正触发的入口验证。缺失外部实现应报告执行错误。 |
| 求解与资源限制 | UnknownZ3、Z3Timeout、Z3ResourceExhausted、PathTimeout、StepBudget、NestingLimit、FragmentLimit、LimitSampling、LimitTruncation、ProgramStopped | 需要实测结果才能验收。限额或中止不会证明输入不可达，也不会证明已成功汇合。 |

`StateEffect` 的 `ZeroByteWrite`、`IndirectWriteDepth` 属于可用 Sail 直接回归的操作。`LoopMemoryWrite` 取决于循环出口折叠和 RAM 版本；`LoopExitShape`、`LoopExitPrefix` 属于循环出口或继续前沿，`LoopRegisterOrder` 需要严格顺序。`MissingRamVersion` 是内存客户端的版本能力，`OpaqueRangeOverlap`、`CustomRegion` 需要不透明内存区，`RemoteArmNotTransferable` 需要允许远端臂执行。这些前提不能靠一个普通寄存器分支触发。周期与分支公告走独立的静态原语明细。`RetryOperand` 细分写宽、读宽、地址、整数转换、条件、带守卫的值、下标和标量；验收目标是穷尽可行输入且公共续接只执行一次。

### 类型表示建议

- **字符串**。保留具体字符串。对符号位向量保留格式种类、位宽和原值，支持拼接及带守卫的选择。与常量比较时按相同格式的位宽、前缀、前导零和符号规则生成谓词。需要具体字符串的边界再枚举可行的不同文本并带回原守卫。这样 `0b01`、不同位宽的零、补码十进制和同值异格式都可区分。
- **寄存器引用**。对活跃引用保存互斥、完备的“守卫 → 寄存器”选择，合并相同目标。解引用时按输入只记录一笔有效访问；写入按候选目标守卫更新，保留未选寄存器原值。引用已失活时直接在使用结束后的共同位置汇合。
- **union**。保留构造子与载荷的关联，异标签先按标签投影，同标签载荷兼容时递归合并。存在量化位宽与引用载荷随相应守卫保留；匹配、取宽度和解引用都沿相同守卫。这样能复用标量合并，同时避免把异宽载荷静默截断或对未选引用读写。
