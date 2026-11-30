# path merge 失败情况梳理（2026-12-01，isarch `cde7f92a`）

path merge 的失败统一表示为拒绝原因 `SpeculativeRejectReason`（`isla-lib/src/executor/speculation.rs`），共 55 种，分成 7 类。另有两组细分：`StateEffect` 下 10 个子原因，`RetryOperand` 下 8 个子类型。本文先说失败后会怎样，再讲实际运行里出现了哪几种，最后逐类讲代码含义，并为缺省配置下能触发的原因各配一个最简 Sail 负载。

> **实测更正（2026-12-01，isla `c37fa0d7`）**：下文例子已做成可运行的回归场景，位于 `test/path-merge/scenarios/merge-failures/`，共 20 对。实际行为以场景为准，详见 [result-failure-scenarios44.md](result-failure-scenarios44.md)。与下文不同的地方：
> - **一臂未初始化**：两臂都能汇合。`undefined` 产生的是符号值。
> - **异宽 union 载荷**：两臂都能汇合。
> - **`IncompatibleState`／`UnionPayload` 的真正触发形状**：两臂持有不同的寄存器引用，在公共续点按引用分成两组。
> - **符号下标／地址／读写宽**：正常情况下合为一组，`RetryOperand` 计数为 0。只有用符号下标选寄存器引用时，通用配置才报 `Index`，局部拆片后重新汇合；长跑配置在同一位置报 `UnknownDeferredMode`，整个区域回放。
> - **会抛异常的调用**：异常检查（`ExceptionCheck`）在普通执行里处理，计数为 0，先触发的是 `Arbitrary` 或 `RegionEscaped`。
> - **零字节写**：会报 `ZeroByteWrite`，但普通执行回放时会 panic，关闭合并也能复现，属于执行器缺陷。
>
> 以下为原文：例子是示意性的最小负载，只为说明触发形状，未逐个编译运行。若要转成回归场景，需按 [逐场景分析](metrics-per-scenario.md) 的口径补上精确期望。
>
> "缺省配置"指主路径（`isarch` 符号 DAG 入口）的实际取值：
> - `ordered_events=false`
> - `region_global_state=true`（随 path merging 打开）
> - `region_loop_analysis=true`
> - `merge_concrete_values=true`
> - `merge_poison_slots=true`
> - 各 `partial_commit_*` 全部为 true
> - 探索类限额全部不设
> - 不设 SMT 时限

## 一、失败了会怎样

拒绝都在区域边界 `try_region`（`executor/region_merge.rs`）统一处理，按下面的顺序尝试，走通一条就停：

1. **只退一条指令（已验证前缀）**：每条指令前都有保存点。被拒的指令若属于可前缀恢复的原因，只回滚这一条，已合并的前缀保留并交付，该指令留到父区域或普通执行里重试。
2. **在父臂里拆成两片（局部拒绝）**：嵌套区域被拒时，若原因允许（准入阶段的结构类、`StateEffect`；执行阶段的不确定类、`RetryOperand`），就把分支拆成两个互补守卫的片段交给父区域，父区域照样合并其余部分。
3. **按组分开交付（汇合拒绝）**：汇合点上状态合不起来时，把到达帧按可合并性分组，每组各交一条；随后还会尝试顶层续行或末次使用后再汇合。
4. **整区域回滚，改走普通分叉**：根区域兜底，`region_fallbacks` 加 1。
5. **Force 规则**：显式要求必须合并的位置一旦被拒，进程以退出码 86 结束，用于调试。

准入阶段（尚未执行）的拒绝按（函数，pc）写入负缓存，同一位置再到时直接跳过。

## 二、实际运行中出现了哪几种

统计来源是每次运行日志末尾的 `[SPECULATION_REJECT_STATS]`。

- **冻结 SD／LOAD 长跑**：从 `f41ed31b` 起共 4 场，拒绝 **0 次**。主线瓶颈不是合不起来，而是合并后的证明慢。
- **其余 clause 筛查**：181 次运行有统计，版本为 `d995a40c`，早于近两天的修复。只出现 6 种原因：

| 原因 | 类别 | 次数 / 运行数 | 主要站点 | 主要 clause |
| --- | --- | --- | --- | --- |
| `UnknownFiniteDomain` | 不确定 | 1,057,516 / 49 | `hex_bits_forwards`；其次 `to_bits`、`read_vreg_extra` | CSRImm、CSRReg 占 99.9%（`cbceeaab` 已修）；其余为 VCLZ_V、向量分段访存 |
| `UnknownDeferredMode` | 不确定 | 66,947 / 75 | `read_CSR`（`csr_end.sail:17`）、`set_X`、`set_V_bits` | 主要是 CSR 两项；其余为 VAES*、VSHA2MS、浮点舍入类 |
| `ProgramStopped` | 停止 | 17,942 / 36 | `pt_walk` 一带 | 到限时在途区域一并中止，不算真失败 |
| `RetryOperand` | 需具体化 | 11,682 / 14 | `vext_arith_insts.sail:778、358`，`vext_utils_insts.sail:444`，`vext_vm_insts.sail:257` | 向量算术、掩码、比较 |
| `StateEffect` | 状态不兼容 | 1,940 / 8 | `set_next_pc`（`pc_access.sail:23`），子原因为分支公告 | CSR 两项、BTYPE、C_BEQZ、C_BNEZ、JAL、MRET |
| `IncompatibleState` | 状态不兼容 | 73 / 5 | 汇合点状态不可合 | VLSEGTYPE、VSSSEGTYPE、VLRETYPE 等向量分段访存 |

## 三、各类原因的代码含义与最简负载

下面"缺省可触发"一栏取值为：是／否／仅测试（生产路径没有发射点，只在单测里构造）。

### 1. 状态不兼容（StateIncompatible）

**`IncompatibleState`**　缺省可触发：是

- 含义：两臂到了汇合点，但某个槽的值无法用守卫合并。常见情形有三种：
  - 类型或位宽不同；
  - 一臂未初始化、另一臂有值，且不能当作死槽；
  - 不在同一汇合点（位置、栈、待处理的循环拆分不一致）。
- `merge_concrete_values` 关闭时，不同的具体字符串或机器整数也会落到这里。
- 远程臂取消、保存点失效也会报这个原因。
- 处理方式：按组分开交付（一·3），之后再尝试续行汇合。

```sail
// 一臂给结构体字段赋值，另一臂留空，且汇合后还会读到它
register out : bits(8)
function prop(x : bits(1)) -> bool = {
  var v : bits(8) = undefined;
  if x == 0b1 then v = 0x12;     // x=0 时 v 未初始化，且下面仍会读
  out = v;
  true
}
```

**`UnionPayload`**　缺省可触发：是

- 含义：两臂是同一个 union 构造子，但载荷无法合并，例如类型或位宽不同、Sail 整数无法统一表示。
- `merge_poison_slots` 会先消掉死的未初始化 union。
- 处理方式：同 `IncompatibleState`。

```sail
union U = { P : {'n, 'n in {4, 8}. bits('n)} }
function prop(x : bits(1)) -> bool = {
  let v : U = if x == 0b0 then P(0xA) else P(0xAB);   // 同标签、载荷位宽不同
  match v { P(b) => length(b) > 0 }
}
```

**`StateEffect`**　缺省可触发：是，实际出现过

- 含义：臂内要执行有外部副作用、不能回滚的指令。这包括：
  - 静态效应原语，例如分支公告、reset、print；
  - 写不可回滚的内存；
  - 下面的 10 个子原因。
- 处理方式：
  - 准入阶段可在父臂拆片；
  - 执行中可只退一条指令；
  - 循环出口折叠时保留两个出口；
  - 都不行则整区域回滚。

```sail
// 实测站点：分支内调用会公告分支的 set_next_pc
val branch_announce = "branch_announce" : (int, bits(64)) -> unit   // 静态效应原语
function prop(x : bits(1)) -> bool = {
  if x == 0b1 then branch_announce(64, 0x0000000000001000);
  true
}
```

`StateEffect` 的子原因：

| 子原因 | 含义 | 缺省可触发 |
| --- | --- | --- |
| `ZeroByteWrite` | 推演写 RAM 的字节数为 0 | 是 |
| `OpaqueRangeOverlap` | 写 RAM 的范围可能与 Custom／Constrained 不透明区重叠，符号地址证明不了不相交 | 是 |
| `MissingRamVersion` | 要写内存，但内存回调没有可回滚的 RAM 版本（未装顺序 RAM） | 取决于内存客户端；isarch 主路径装了顺序 RAM，一般不触发 |
| `CustomRegion` | 读内存时内存里存在 Custom 设备区 | 是（有设备区时） |
| `RemoteArmNotTransferable` | 远程线程上的臂遇到不能远程执行的指令 | 否（`arms_as_tasks` 缺省关） |
| `LoopMemoryWrite` | 循环出口折叠时本轮写过内存，又没有 RAM 版本 | 一般不触发（`loop_fold_shapes` 缺省开） |
| `LoopExitShape` | 待折叠的循环出口没停在函数出口 | 是 |
| `LoopRegisterOrder` | 严格事件序下循环出口写过寄存器 | 否（`ordered_events` 缺省关） |
| `LoopExitPrefix` | 已累积出口前沿后，继续臂停在不能按轮折叠的分支 | 是 |
| `IndirectWriteDepth` | 经 `Loc::Addr`（引用）间接写寄存器 | 是，主路径上一律拒绝 |

```sail
// ZeroByteWrite：宽度可能为 0 的写
val store = {c: "platform_write_mem"} : forall 'n, 'n >= 0. (unit, int, bits(64), int('n), bits(8 * 'n)) -> bool
function prop(x : bits(1)) -> bool = {
  let 'n = if x == 0b0 then 0 else 1;
  store((), 64, 0x0000000000001000, n, sail_zeros(8 * n))
}
```

**`ImpureMemoryRead`**　缺省可触发：取决于内存回调

- 含义：读内存时，内存回调没有声明自己是纯读，例如带计数的有状态回调。读一次就改变外部状态，不能推演。
- 处理方式：可只退一条指令；否则整区域回滚。

**`CalleeStateWrite`**　缺省可触发：是，主路径上只剩地址写

- 含义：被调函数写全局状态。主路径 `global_state=true` 时只剩一种情况：被调函数写 `Loc::Addr`。已过滤的终止调用写异常槽会被放行。
- 处理方式：准入阶段可在父臂拆片；执行中可只退一条指令。

**严格事件序类**　缺省可触发：否（`ordered_events` 缺省关，`global_state` 开）

| 原因 | 含义（仅 `ordered_events=true` 时） |
| --- | --- |
| `RegisterReadAfterWrite` | 一臂写过寄存器后又读寄存器 |
| `RepeatedRegisterWrite` | 同一臂两次写同一寄存器 |
| `RegisterReadWrite` | 写一个本臂之前读过的寄存器 |
| `RegisterSequence` | 两臂寄存器访问顺序不可调和或成环，例如 A 先写 X 再写 Y、B 先写 Y 再写 X |
| `RelaxedRegister` | 访问 relaxed 寄存器或有旧写历史的寄存器 |

```sail
// RegisterSequence：仅在 ordered_events = true 时合不起来（缺省时可合并）
register R : bits(1)
register S : bits(1)
function prop(x : bits(1)) -> bool = {
  if x == 0b0 then { R = 0b0; S = 0b1 } else { S = 0b0; R = 0b1 };
  true
}
```

**限额相关的汇合拒绝**　缺省可触发：否

| 原因 | 含义 |
| --- | --- |
| `DepthMismatch` | 设置了 `max_path_depth`，且两臂控制流步数不同 |
| `LoopHistoryMismatch` | 设置了 `max_backjumps_per_loop`，且两臂各循环回跳计数不同 |
| `SamplingState` | 路径已按执行额度采样过，或两臂写了 `pc_limit` 指定的寄存器（仅 litmus 入口设置） |

### 2. 需具体化（NeedsConcretization）

**`RetryOperand`**　缺省可触发：是，实际出现过

- 含义：区域臂里某个操作数是符号值，必须先取具体值才能继续。可能是位宽、地址、下标、条件、带守卫的具体值等。"选中值"和"其余值"两侧都可达。
- 处理方式：缺省 `partial_commit_retry_operand=true`，一般不整区域回滚，而是在臂内拆成"等于／不等于"两个互补片段交给父区域，并记一次局部拒绝。少数情况会真正拒绝：
  - 有限域候选需要在出口做检查重放；
  - 开关关闭。

| 子类型 | 含义 |
| --- | --- |
| `WriteWidth` | 写内存的宽度或字节数是符号值 |
| `ReadWidth` | 读内存的字节数是符号值，且不能证明是常量 |
| `Address` | 访存地址是符号值，需要按范围拆分 |
| `IntegerConversion` | 符号整数转机器整数，需要按范围两侧拆分 |
| `Condition` | 构造子标签、越界、中断、零编码等条件需要两侧拆分 |
| `GuardedValue` | 守卫合并的具体字符串或整数，消费者需要选出某一侧 |
| `Index` | 向量或寄存器向量的下标是符号值，且可能越界 |
| `Scalar` | 其他符号标量或长度（`zeros`、`extend`、`slice` 的宽度等） |

```sail
// Index：向量下标是符号值（实测站点在向量算术与掩码里）
register out : bits(1)
function prop(i : bits(3)) -> bool = {
  let v : vector(8, bits(1)) = [0b0, 0b1, 0b0, 0b1, 0b0, 0b1, 0b0, 0b1];
  out = v[unsigned(i)];          // 下标是符号值
  true
}

// ReadWidth：读宽是符号值
val load = {c: "platform_read_mem"} : forall 'n, 'n in {1, 2}. (unit, int, bits(64), int('n)) -> bits(8 * 'n)
function prop2(m : bits(1)) -> bool = {
  let 'n = if m == 0b0 then 1 else 2;
  let d = load((), 64, 0x0000000000001000, n);
  length(d) > 0
}
```

**`Monomorphize`**　缺省可触发：是（第二处产生点）

- 含义：区域臂里要把一个符号值单态化成具体值，取到一个模型值后，剩余值仍可行。
- 处理方式：前缀恢复已激活时，改为拆成"等于／不等于"两片；否则拒绝，之后可只退一条指令。

**`AnnouncePc`**　缺省可触发：否

- 含义：设置了 `pc_limit`（仅 litmus 入口），且宣告指令时 PC 是符号值。

**仅测试、生产路径无发射点**：`ExpressionRetry`、`UnaryRetry`、`BinaryRetry`、`VariadicRetry`、`SpecialCallRetry`、顶层 `IntegerConversion`、顶层 `RetryCondition`、`SymbolicValueEnumeration`。

- 这些拒绝只在"推演开启、但不在区域里"的帧上发出，而生产代码进入推演时总会同时进入区域。
- 区域内遇到同类情形时，统一走 `retry_symbolic_length`，最后报 `RetryOperand` 的对应子类型。

### 3. 不支持（Unsupported）

**`NoJoin`**　缺省可触发：是

- 含义：区域入口找不到直接后支配汇合点，或区域内某节点到不了汇合点（无出口的环、非断言失败的死胡同）。
- 处理方式：静态准入阶段拒绝并写负缓存；嵌套区域可在父臂拆片。

```sail
// 一臂直接 exit，汇合点不后支配它
function prop(x : bits(1)) -> bool = {
  if x == 0b1 then exit(());
  true
}
```

**`HasBackEdge`**　缺省可触发：很少

- 含义：区域节点集合里有回边。主路径开了循环分析，回边区域会按有界循环接纳。剩下只有一种情形会拒绝：嵌套的消费者重试中遇到带回边的候选区域。

**`ExceptionCheck`**　缺省可触发：是

- 含义：分支本身是异常检查跳转（`have_exception`）；或者在捕获点汇合时，某片段的异常状态与异常值不一致。

```sail
union exception = { E : unit }
function f(x : bits(1)) -> unit = if x == 0b1 then throw(E())
function prop(x : bits(1)) -> bool = {
  f(x);                          // 调用后的 have_exception 检查是异常检查跳转
  true
}
```

**`RegionEscaped`**　缺省可触发：是

- 含义：执行越出了区域边界。有三种情形：
  - 回到入口深度时 pc 不在区域里；
  - 臂在汇合前就结束或返回；
  - 调用了不返回的函数，而它的终止路径没有全部落在已过滤的出口上。
- 缺省 `filter_model_exceptions` 为空，所以任何不返回调用都会触发。

```sail
val halt : unit -> unit effect {escape}   // 不返回
function halt() = exit(())
function prop(x : bits(1)) -> bool = {
  if x == 0b1 then halt();
  true
}
```

**`StackEscaped`**　缺省可触发：是

- 含义：臂从入口函数返回，跑到了调用者，即调用栈比入口浅。
- 处理方式：不能前缀恢复，也不能拆片，只能整区域回滚。

**`UnknownExtern`**　缺省可触发：是

- 含义：推演中调用了找不到实现的外部函数（`NoFunction`）。
- 处理方式：可只退一条指令。

**`RecursiveEffect`**　缺省可触发：基本否

- 含义：在延后查询作用域内递归，且无法证明递归控制参数单调递减。只在 `no_smt`、`defer_exit_check` 或循环共享前缀检查中出现。

**`SymbolicJump`**　缺省可触发：仅测试

- 含义：条件跳转的条件是符号值。区域内的符号跳转会走嵌套区域，不报这个原因。

### 4. 不确定（Indeterminate）

**`UnknownFiniteDomain`**　缺省可触发：是，实际出现最多

- 含义：要把符号标量具体化，有限域推导却拿不到完整的候选值集合，求解器也补不全。实测热点是把符号 CSR 号转成十六进制字符串（`hex_bits_forwards`），已由 `cbceeaab` 配置替换解决。
- 处理方式：嵌套区域在父臂拆片；有前缀时只退一条指令；根区域整区域回滚。

```sail
// 符号值进入只能按具体值处理的字符串映射
register out : bool
function prop(c : bits(12)) -> bool = {
  let s : string = hex_bits_12_forwards(c);   // 12 位符号值 → 字符串，候选 4096 个
  out = s == "0x300";
  true
}
```

**`UnknownDeferredMode`**　缺省可触发：是，实际出现过

- 含义：区域处在延后查询模式（延后出口检查、`no_smt` 或跳过布尔证明），某个原语却要求立刻求模型或做通用查询，例如 `bits_str` 要格式化当前值。
- 处理方式：可固化已合并的前缀，只重试该原语。现有回归场景"中途失败保留前缀"就是这个形状。

```sail
register out : bits(1)
function prop(a : bits(1), b : bits(1)) -> bool = {
  var r : bits(1) = 0b0;
  if b == 0b0 then r = 0b0 else r = 0b1;
  let s = bits_str(a);          // 延后模式下需要立刻求模型
  out = r;
  true
}
```

**`UnknownZ3`**　缺省可触发：是（少见）

- 含义：区域内的分支可行性、出口或义务查询，Z3 返回 unknown，例如遇到 incomplete theory。

### 5. 限额（Limit）

| 原因 | 含义 | 缺省可触发 |
| --- | --- | --- |
| `Z3Timeout` | Z3 查询超时或被中断 | 仅 Z3 自身中断时（不设 SMT 时限） |
| `Z3ResourceExhausted` | Z3 内存、冲突数或 rlimit 耗尽 | 仅 Z3 内部上限 |
| `PathTimeout` | 整条路径累计用时超过 `--timeout` | 否 |
| `StepBudget` | 区域步数预算耗尽 | 否 |
| `NestingLimit` | 区域嵌套深度超过 `max_merge_depth` | 否 |
| `FragmentLimit` | 局部失败保留的片段数超过 `max_fragments` | 否 |
| `LimitSampling`／`LimitTruncation` | 探索限额要求抽样或截断分支 | 否 |

探索类限额缺省都不设（用户要求），所以这一类在主路径上基本不出现。

### 6. 语义策略（SemanticPolicy）

| 原因 | 含义 | 缺省可触发 |
| --- | --- | --- |
| `SymbolicAssertion` | 区域内 assert 条件是符号值，或延后义务查询找到能让断言失败的反例 | 是；根区域会按普通分叉回放到汇合点 |
| `ExitUnsat` | 延后检查时区域的合并出口不可达，又没有继续前沿或错误叶可以解释 | 是（延后模式） |
| `Exit` | 推演遇到 exit、match 失败或断言失败出口，且不能当作臂内错误叶 | 是 |
| `Arbitrary` | 推演执行到不被区域认可的 `arbitrary`（异常占位返回） | 是 |
| `PolicyOff` | 外层推演中，内层分支命中显式配置为 Off 的合并规则 | 否（缺省无规则） |
| `Interrupt` | 推演中中断挂起条件是符号值 | 否（需配置中断） |
| `ZeroInstruction` | 开了"零编码即退出"，指令编码可能为全零 | 否（缺省关） |
| `Assume`／`Assert` | 无区域的推演帧上执行 assume／assert | 仅测试 |

```sail
// SymbolicAssertion：区域内断言条件为符号值
function prop(x : bits(2)) -> bool = {
  var r : bits(2) = 0b00;
  if x[0] == bitone then r = x;
  assert(r != 0b11);            // 条件依赖 x，是符号值
  true
}
```

### 7. 程序停止

**`ProgramStopped`**：程序到达总时限，或收到 SIGINT／SIGTERM，在途区域一并放弃。它不是合并能力问题，统计时应剔除。

## 四、主路径缺省下的结论

- **永远不会触发（14 种）**：
  - 严格事件序 5 种：`RegisterReadAfterWrite`、`RepeatedRegisterWrite`、`RegisterReadWrite`、`RegisterSequence`、`RelaxedRegister`；
  - `LoopRegisterOrder`；
  - 限额 6 种：`DepthMismatch`、`LoopHistoryMismatch`、`StepBudget`、`NestingLimit`、`FragmentLimit`、`PathTimeout`；
  - `LimitSampling`、`LimitTruncation`。
- **需要特殊配置才触发**：`AnnouncePc`、`SamplingState`、`PolicyOff`、`Interrupt`、`ZeroInstruction`、`RemoteArmNotTransferable`、`RecursiveEffect`。
- **生产路径无发射点（只在测试里）**：9 个具体化细分标签、`SymbolicJump`、`Assume`、`Assert`。
- **真正需要关注的**（实际出现过，或在 Sail 模型里很常见）：
  - `UnknownFiniteDomain`、`UnknownDeferredMode`；
  - `RetryOperand`（以拆片为主，较少整体拒绝）；
  - `StateEffect`（分支公告等静态效应）；
  - `IncompatibleState`、`UnionPayload`；
  - `NoJoin`、`ExceptionCheck`、`RegionEscaped`；
  - `SymbolicAssertion`、`Exit`、`Arbitrary`。

下一步：等主线这批修复合入后，用新 IR 全量重筛一轮，重新统计 `[SPECULATION_REJECT_STATS]`，看剩下哪几类还会出现，再逐类安排修复。

## 来源

- 原因枚举与分类：`isla-lib/src/executor/speculation.rs`。
- 统一捕获与回滚：`executor/region_merge.rs` 的 `try_region`。
- 前缀切点：`executor/region_merge/prefix_commit.rs`。
- 汇合拒绝：`executor/region_engine.rs` 的 `prepare_state`、`is_join_rejection`。
- 具体化重试：`executor/symbolic_length.rs`、`executor/region_merge/concrete_values.rs`。
- 实际统计：clause 筛查原始日志 `/data1/baiyifan/tmp-codex/clause-screen*-20261129/cases/*/raw.log`；冻结长跑 `output/{join-2h13-20261129,exit-feas30-20261130,ok-branch34-20261130}/`。
