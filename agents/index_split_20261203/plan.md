# 下标拆片推广与循环拆片回归（2026-12-03）

## 目标

1. 用最简 Sail 场景把“按入口取值拆片、让下标变具体”这项循环能力固定成回归测试，放在 `isla/test/path-merge/scenarios/loops/`。
2. 根据摸底（Codex `index-survey111`）结果，把这项能力推广到标量访存的热点。

## 摸底结论（index-survey111，[报告](../../.worktree/isla-index-survey111-20261203/codex-out/result-index-survey111.md)，工作树证据未提交）

- **首选方向：递归层数（`pt_walk` 的 `level`）首次入口按分页模式拆片。** 冻结配置只允许 Bare／Sv39／Sv48，LOAD、C_LH 首次进入 `pt_walk` 时 `level` 是 `(ite vN 2 3)`，VPN 切片（`sys/vmem.sail:88`，另有 `:140`、`:157`）的上下界都是符号值。调用图覆盖全部 13 项仍到限的标量／压缩访存。现有递归控制只处理直接自调用的递减参数，首次外部调用（`:294` 选初始层数）没有拆。
- 计数器进切片（`vmem_read_addr`／`vmem_write_addr`）：现有按段数 `n` 拆片已能让端点变具体，作为回归固定即可，不另做优化。
- `pmpCheck`：槽号本来就具体，只是内容符号；已由 `ec03586d` 处理，不属于本能力。
- `base+i*step`（`pmpWriteCfgReg` 的 `4*n+i`）：涉及的 CSRImm／CSRReg 不在到限名单，只写观察用回归，不优化。
- 同路径重复符号下标写：**0 对**（94 对候选都在互斥分支上），放弃。
- 耗时收益未测，只有静态覆盖和短探针的表示证据。

## 已定（用户 2026-12-03 确认）

- 回归只测这一项循环能力，每种负载一个场景，剥掉无关部分。
- 每个场景写清：期望的分叉／汇合形状、期望的行为、各寄存器最终的 SMT 表达式。
- **ITE 层数直接写死**：`.shape.kdl` 的 `reg` 事实可带 `ite-depth=N`，实际层数必须**等于** N。
  - 不等（更深或更浅）一律 FAIL。不预设含义：只说明模型、引擎或测试某处变了，需要有人查原因，再决定修实现还是更新期望。
  - 与原有 Z3 等价判定并列：值和层数都对才 PASS。
- 判定只在测试运行器里，不进 Isla 引擎；只对写了 `ite-depth` 的事实生效。

## ITE 层数的定义

- 对象：交付路径上该寄存器的原始符号项（与现有 Z3 等价判定所用的同一个项），把 `define-const`／`let` 绑定展开后计算。**不经 Z3 化简**，避免受 Z3 版本和化简策略影响，保证确定、可复现。
- 递推：`depth(ite c a b) = 1 + max(depth(c), depth(a), depth(b))`；其他运算取子项最大值；变量、常量为 0。共享子项按 DAG 记忆化，只算一次。
- 失败信息同时打印期望层数、实际层数和实际项（过长时截断并给出落盘路径）。

## 回归场景

公共约定：入口取值由一个 1–2 位的输入寄存器决定，所有场景只有 `mode off` 与 `mode merged` 两种形状；`merged` 下函数出口只汇合成 1 条交付路径。下面写的表达式是期望的**值**（Z3 等价判定），`ite-depth` 是期望的**结构**。`ite-depth` 的具体数字在实现时先按下面的“期望结构”核对实际项，确认是期望的形状后写入；之后照常写死。

### S1 `slot-select-start-split`：计数器选寄存器槽（向量式，已有能力 `228a74b2`）

```sail
register V0 : bits(8)  // V0..V3 组成寄存器引用组，按下标取槽
register vstart : bits(2)
function bump() -> unit =
  foreach (i from unsigned(vstart) to 3) { V[i] = V[i] + 0x01 }
```

- 期望行为：按 `vstart` 的 4 个具体起点拆片，片内槽号全部具体；循环出口汇合。
- 期望值：`Vk = (ite (bvule vstart k) (bvadd Vk_init #x01) Vk_init)`，k = 0..2；`V3 = (bvadd V3_init #x01)`。
- 期望结构：每个槽只有出口合并的一层，`V0..V2` 为 `ite-depth=1`，`V3` 为 `ite-depth=0`。逐轮叠加的槽号比较链（每轮一层 `(ite (= i k) …)`）层数不同，判 FAIL。

### S2 `slice-by-segment-count`：计数器作切片下标（`vmem_read_addr` 式，已有能力）

```sail
register addr : bits(1)
register out_value : bits(16)
function gather() -> unit = {
  let n : range(1, 2) = if addr == 0b0 then 1 else 2;
  var r : bits(16) = 0x0000;
  foreach (i from 0 to n - 1) { r[i*8+7 .. i*8] = get_slice_int(8, i + 1, 0) };
  out_value = r
}
```

- 期望行为：按段数 `n` ∈ {1, 2} 拆片，片内切片端点具体，不生成移位／掩码式的符号切片。
- 期望值：`out_value = (ite (= addr #b0) #x0001 #x0201)`。
- 期望结构：`ite-depth=1`。

### S3 `recursive-level-first-entry`：递归层数作切片下标（`pt_walk` 式，**推广目标，实现前不加入**）

```sail
register mode : bits(1)
register vpn : bits(6)
register out_value : bits(2)
function walk(level : range(0, 2), acc : bits(2)) -> bits(2) = {
  let acc2 = acc ^ vpn[2*level+1 .. 2*level];
  if level == 0 then acc2 else walk(level - 1, acc2)
}
function prop() -> unit = { out_value = walk(if mode == 0b1 then 2 else 1, 0b00) }
```

- 期望行为：首次进入 `walk` 时按初始 `level` ∈ {1, 2} 拆片，之后每层的切片端点都具体；递归返回后在 `prop` 汇合。
- 期望值：`out_value = (ite (= mode #b1) (bvxor vpn[5:4] vpn[3:2] vpn[1:0]) (bvxor vpn[3:2] vpn[1:0]))`（写入时用 `(_ extract …)`）。
- 期望结构：`ite-depth=1`。
- 该场景随方向 2 的实现一起提交，实现完成前不进主线回归。

### S4 `affine-base-index`：`base + i*step` 下标（`pmpWriteCfgReg` 式，只观察）

```sail
register n : bits(1)          // 基址 4*n，n ∈ {0, 1}
register C0 : bits(8)         // C0..C7 组成寄存器引用组
function write_cfg() -> unit =
  foreach (i from 0 to 3) { C[4*unsigned(n) + i] = get_slice_int(8, i, 0) }
```

- 期望值：`Ck = (ite (= n #b0) #x0k Ck_init)`（k = 0..3），`Ck = (ite (= n #b1) #x0(k-4) Ck_init)`（k = 4..7）。
- 期望结构：按实际跑出来的层数写死。本场景不要求现在就是一层，只要求结构一旦变化能被发现。

### 不做的场景

- 同路径重复符号下标写：摸底 0 对，不写。
- `pmpCheck` 式提前退出扫描：槽号本来具体，已由 `loops/loop-first-set-return` 等场景覆盖，不属于本能力。
- 向量 clause 本身不复测（向量相关全部跳过）；S1 只用最简 Sail 固定已合入的能力。

## 必须判 FAIL 的反向用例

放在测试运行器的单元测试里，不新增 Sail 场景（内部优化没有开关可关）：

1. 期望 `ite-depth=1`，实际项为三层槽号比较链 → FAIL。
2. 期望 `ite-depth=3`，实际项为一层 → FAIL。
3. 值等价但层数不等 → FAIL；层数相等但值不等价 → FAIL。
4. 共享子项：同一个 `ite` 子项被引用两次，层数只按嵌套计算，不因重复引用而累加。
5. 未写 `ite-depth` 的事实，不做层数判定。

## 步骤

1. 测试运行器支持 `ite-depth`，并加上述反向单元测试。
2. 写 S1、S2、S4 三个场景，先跑通 `mode off`／`mode merged`，按期望结构核对实际项后写死层数。
3. 方向 2：在首次进入递归函数时，对决定初始递减参数的有限值域守卫按取值拆片（通用机制，不写 `pt_walk` 函数名）；带 S3 一起提交。
4. 方向 2 用冻结 LOAD、C_LH 和 13 项到限访存做 600 秒对照（`-T 32`，同版本基线），看完成数和墙钟。

## 未决

- S1 中寄存器引用组的最简写法以现有向量模型里触发 `indexed=true` 的写法为准，实现时对照 `isla-lib/src/ir/regions/loop_control/register_index.rs` 的识别条件。
- 方向 2 的拆片条件与现有直接自调用递减参数规则怎么统一，实现前由 Claude 定方案再派 Codex。
