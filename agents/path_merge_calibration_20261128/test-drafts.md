# path merge 能力校准：回归测试草稿（Claude，2026-11-28）

目的：用小而准的 Sail 场景，把真实 LOAD／STORE 里已经观察到的合并缺口固定下来。每个场景写清**测的是什么能力**、**期望的合并行为**，以及它对应的真实现象。Sail 代码是草稿：语法、类型标注、未合并路径数由 Codex 接入时按编译和 `off` 模式实测订正；**合并后路径数（`expect_paths_merged`）和 `.shape` 是能力要求，不得为了通过而放宽**。今天做不到的标 `status = "xfail"` 并写 `reason`，作为后续修复的验收项。

场景放在 `isla/test/path-merge/scenarios/`，格式沿用现有 TOML 头和 `.shape`（见 `isla/test/path-merge/README.md`）。

## 0. 先修测试基础设施（不修这两条，后面的场景校准不了能力）

1. **测试配置要等于生产配置。** 2 小时长跑场景（`.worktree/isla-load-long-20261126/artifacts/merge2h-store/scenario.toml` 第 288 行起）显式打开了 14 个开关：十项 `partial_commit_*`，加上 `arm_error_leaf`、`defer_exit_check`、`lazy_z3_scope`、`witness_eval`。代码缺省全是 `false`，而 `run_scenarios.py` 只在少数场景按需追加。所以现在的回归测的不是生产路径。做法是把这些改成代码缺省（A 组十项已在合入），`run_scenarios.py` 不再逐场景追加。仍然需要“关闭某开关”的旧场景，在 TOML 头里显式写关闭。
2. **接进常规测试入口。** `run_scenarios.py` 目前没有接进任何 make、cargo 或 CI 目标，只能照 README 手跑。加一个 `make -C isla test-path-merge` 目标（编插件、构建 `isla-property`／`isla-property129`、跑全部场景、`--bitvector both`），并在 `isla/AGENTS.md` 的验收清单里写明合入前必须跑。

## 1. 新场景

### H3 区域内写宽为有限域符号值，一臂写 RAM、一臂写寄存器

真实现象：STORE 的 SD／SW／SH 中，`split_misaligned` 给出的子访问宽 `bytes` 是符号值。`checked_mem_write` 的 MMIO／RAM 两臂在 `sail_mem_write@44` 先报 `RetryOperand`，再报 `StateEffect`，区域被拆开。SB（宽恒为 1）同一处合并成功。见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/analysis-store-bottleneck-1128.md`。

```sail
// --- TOML
// sequential_ram = true
// title = "区域内按符号写宽写 RAM，另一臂写寄存器"
// intent = "写宽取自有限域 {1,2,4}；RAM 臂发带守卫的写事件，设备臂只写寄存器，两臂之后的继续相同。"
// inputs = { path_mode = 2, path_dev = 1 }
// expect_paths_merged = 1
// must_merge = "写宽是有限域符号值，不得因 RetryOperand 或 StateEffect 拆开区域；写事件由守卫区分宽度和是否发生。"
// ---
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : forall 'n, 'n in {1, 2, 4}. (unit, int, bits(64), int('n), bits(8 * 'n)) -> bool
register path_mode : bits(2)
register path_dev : bits(1)
register dev_reg : bits(8)
register out_value : bits(1)

function width_of(m : bits(2)) -> {1, 2, 4} =
  if m == 0b00 then 1 else if m == 0b01 then 2 else 4

function prop(m : bits(2), d : bits(1)) -> bool = {
  path_mode = m;
  path_dev = d;
  let 'w = width_of(m);
  let data = 0x12345678[8 * w - 1 .. 0];
  if d == 0b1 then {
    dev_reg = data[7 .. 0];
    out_value = 0b1
  } else {
    let _ = store((), 64, 0x0000000000001000, w, data);
    out_value = 0b0
  };
  out_value == d
}
```

### H4 译址返回 Err／Ok，Ok 臂按符号写宽写 RAM

真实现象：`vmem_write_addr@106`（`vmem_utils.sail:239` 的 `match translate(...)`）13 次被拒，退回逐路径推演后产生 6 条两小时跑不完的路径。期望：错误臂提前返回、成功臂写内存，二者在函数出口合成一条路径。

```sail
// --- TOML
// sequential_ram = true
// title = "译址 Err 提前返回，Ok 臂按符号写宽写内存"
// intent = "模仿 vmem_write_addr：match 译址结果，Err 直接返回错误码，Ok 写内存后返回成功。"
// inputs = { path_x = 2, path_mode = 2 }
// expect_paths_merged = 1
// must_merge = "提前返回与写内存在函数出口汇合；写事件带守卫，错误码与成功值由守卫选择。"
// ---
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : forall 'n, 'n in {1, 2, 4}. (unit, int, bits(64), int('n), bits(8 * 'n)) -> bool
union translation = { TOk : bits(64), TErr : bits(2) }
register path_x : bits(2)
register path_mode : bits(2)
register out_value : bits(2)

function translate(x : bits(2)) -> translation =
  if x == 0b11 then TErr(0b01) else TOk(0x0000000000001000 + zero_extend(64, x))

function width_of(m : bits(2)) -> {1, 2, 4} =
  if m == 0b00 then 1 else if m == 0b01 then 2 else 4

function write(x : bits(2), m : bits(2)) -> bits(2) = {
  match translate(x) {
    TErr(e) => return e,
    TOk(pa) => {
      let 'w = width_of(m);
      let _ = store((), 64, pa, w, 0x89ABCDEF[8 * w - 1 .. 0]);
      0b00
    }
  }
}

function prop(x : bits(2), m : bits(2)) -> bool = {
  path_x = x;
  path_mode = m;
  out_value = write(x, m);
  out_value == (if x == 0b11 then 0b01 else 0b00)
}
```

### H5 非对齐拆分：迭代次数随符号写宽变化的写循环

真实现象：SD 的写宽 4／2／1 三支各自重做后续每次子访问的完整译址（6 条未完成路径全在这里）。期望：一条路径，每次迭代的写事件由守卫区分。

```sail
// --- TOML
// sequential_ram = true
// title = "按地址低位拆成 1、2、4 次子写的循环"
// intent = "模仿 split_misaligned 与 vmem_write_addr 的 repeat 循环：次数与每次宽度都由同一个符号输入决定。"
// inputs = { path_low = 2 }
// expect_paths_merged = 1
// must_merge = "迭代次数不同的循环出口汇合为一条路径；各次子写为带守卫的写事件，不按写宽在顶层分叉。"
// ---
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : forall 'n, 'n in {1, 2, 4}. (unit, int, bits(64), int('n), bits(8 * 'n)) -> bool
register path_low : bits(2)
register out_value : bits(3)

function split(low : bits(2)) -> {'n 'b, 'n * 'b == 4 & 'b in {1, 2, 4}. (int('n), int('b))} =
  if low == 0b00 then (1, 4) else if low == 0b10 then (2, 2) else (4, 1)

function prop(low : bits(2)) -> bool = {
  path_low = low;
  let data : bits(32) = 0xDEADBEEF;
  let ('n, 'bytes) = split(low);
  var i : range(0, 'n - 1) = 0;
  var count : bits(3) = 0b000;
  repeat {
    let off = i;
    let _ = store((), 64, 0x0000000000002000 + to_bits(64, off * bytes), bytes,
                  data[8 * (off + 1) * bytes - 1 .. 8 * off * bytes]);
    count = count + 0b001;
    if i < 'n - 1 then i = i + 1
  } until off == 'n - 1;
  out_value = count;
  true
}
```

### C15 不可达的有状态原语不得阻止合并

真实现象：`vmem_utils.sail:246` 的 `if res & not(match_reservation(...))`，普通 STORE 传 `res = false`，`match_reservation` 不会执行，可它被配置成 `undefined : %bool`（`PrimopReset(Uninit)`），静态效应扫描据此把整个区域判为 `StateEffect`（13 次）。期望：合并成功、无局部拒绝。

```sail
// --- TOML
// title = "具体为假的条件短路掉有状态原语"
// intent = "res 恒为 false，& 短路使 reserved() 不执行；两臂除写入值外相同。"
// inputs = { path_x = 1 }
// const_primops = { reserved = "undefined : %bool" }
// expect_paths_merged = 1
// must_merge = "不可达或可回滚的新鲜声明不是状态写，不得报 StateEffect。"
// ---
default Order dec
$include <prelude.sail>

val reserved : bits(64) -> bool
register path_x : bits(1)
register out_value : bits(1)

function do_write(res : bool, v : bits(1)) -> bits(1) =
  if res & not(reserved(0x0000000000001000)) then 0b0 else v

function prop(x : bits(1)) -> bool = {
  path_x = x;
  out_value = if x == 0b0 then do_write(false, 0b1) else do_write(false, 0b0);
  out_value == not_vec(x)
}
```

`const_primops` 是新的 TOML 键：`run_scenarios.py` 要把它原样写进 isla 配置的 `[const_primops]`，与 RISC-V 场景相同。

### C16 两个来源的相同异常合成一片

真实现象：SD 的 L17（物理检查拒绝）与 L06（CLINT 拒绝该宽度），访问异常、`mtval` 相同、都没写内存，却分属两片叶。SW、SH 各有一对同样的情况。SB 在同一处只有一片。

```sail
// --- TOML
// sequential_ram = true
// title = "物理检查失败与设备拒绝返回同一错误"
// intent = "检查失败返回 Err(AF)；设备区只接受 8 字节，否则也返回 Err(AF)；其余写 RAM。"
// inputs = { path_a = 2, path_w = 1 }
// expect_paths_merged = 1
// must_merge = "两处 Err(AF) 的后续完全相同；RAM 写为带守卫事件。"
// ---
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : forall 'n, 'n in {4, 8}. (unit, int, bits(64), int('n), bits(8 * 'n)) -> bool
union result = { Ok : unit, Err : bits(2) }
register path_a : bits(2)
register path_w : bits(1)
register dev_time : bits(64)
register out_value : bits(2)

function check(a : bits(2)) -> option(bits(2)) = if a == 0b11 then Some(0b01) else None()

function device(w : bits(1), data : bits(64)) -> result =
  if w == 0b1 then { dev_time = data; Ok(()) } else Err(0b01)

function write(a : bits(2), w : bits(1)) -> result =
  match check(a) {
    Some(e) => Err(e),
    None() => if a == 0b10 then device(w, 0x0000000000000042)
              else { let _ = store((), 64, 0x0000000000003000, 8, 0x0000000000000042); Ok(()) }
  }

function prop(a : bits(2), w : bits(1)) -> bool = {
  path_a = a;
  path_w = w;
  out_value = match write(a, w) { Ok(()) => 0b00, Err(e) => e };
  true
}
```

`.shape`：`true`，即所有输入一组。

### B13 循环第 k 次迭代提前返回，之前的迭代已写内存

真实现象：STORE 非对齐时，第 2 次子访问译址失败，返回异常，此时第 1 次子写已经提交（L10、L14、L15 等）。期望：不同迭代处的提前返回与正常结束在函数出口汇合成一条路径。

```sail
// --- TOML
// sequential_ram = true
// title = "两次迭代的循环里任一次可提前返回"
// intent = "每次迭代先检查对应输入位，置位则返回迭代号，否则写一个字节。"
// inputs = { path_x = 2 }
// expect_paths_merged = 1
// must_merge = "第 0 次、第 1 次提前返回与正常结束三种出口汇合；已提交的写事件带守卫。"
// ---
default Order dec
$include <prelude.sail>

val store = {c: "platform_write_mem"} : forall 'n, 'n == 1. (unit, int, bits(64), int('n), bits(8 * 'n)) -> bool
register path_x : bits(2)
register out_value : bits(2)

function write2(x : bits(2)) -> bits(2) = {
  foreach (i from 0 to 1) {
    if x[i] == bitone then return to_bits(2, i + 1);
    let _ = store((), 64, 0x0000000000004000 + to_bits(64, i), 1, 0xAA)
  };
  0b00
}

function prop(x : bits(2)) -> bool = {
  path_x = x;
  out_value = write2(x);
  true
}
```

## 2. 性能回归（Rust 单测，计数断言，不计时）

真实瓶颈不靠墙钟测，改为断言“某类工作做了多少次”。这样稳定、跑得快，也能抓住数量级退化。

- **P1 具体化投影只走依赖锚点的定义**（LOAD 长根，正在 `perf/concrete-length-slice-20261128` 实现）：构造约 1 万个不依赖锚点的守卫定义，加几个依赖锚点的写宽定义；断言 `project_finite_definition` 访问的定义数不超过依赖子链大小乘候选数。
- **P2 区域外普通检查复用见证池**（STORE，正在 `perf/store-witness-20261128` 实现）：区域外连续两次分支检查，第二次的 Sat 能由池中模型证明；断言原生检查次数为 1。
- **P3 合并后的路径数下界**：对 D、I 两组场景，`run_scenarios.py` 额外输出每个场景的 Z3 检查次数和区域尝试次数，存为基准文件；新代码让任一场景的检查次数翻倍以上就报 FAIL。阈值用 2 倍，因为这是计数，不受机器负载影响。

## 3. 接入要求（给 Codex）

- 先做第 0 节两条，再接第 1 节场景。每个场景先在 `off` 模式跑出未合并路径数并写进 TOML，再看 `recursive`／`flat`：通过的标 `ready`，不通过的标 `xfail`，`reason` 写当前实际路径数和拒绝原因（取自 `--scenario-observations` 或合并诊断）。
- 场景语义与真实现象不符时（例如 Sail 写法让写宽变成了具体值），改场景让它重现上面写明的现象，不改期望。
- P1、P2 跟各自的实现分支走；P3 在本任务里实现。
