# SymBits 契约审查（2026-11-24）

11 月 25 日续测已完成。[修补与原生化](#修补与原生化)

**SymBits 继续缺省关闭。** Sail 模型和 Jib IR 可以原样使用。Isla 的抽象调用却能把变长位向量直接写进公开执行迹和路径缓存。旧读端与原型都声明支持缓存版本 7，旧读端不认识这个值。另有一例相同 IR 在开关两侧分别成功和报错。按简报在契约审查结束，原生化和第二步验收未启动。 [简报](brief-symbits-native.md)

## 在同一份 IR 上观察到什么

A23 根据 2 位的页表层级构造长度为 0、9、18、27 的掩码。在构造后插入一个接收掩码、返回 unit 的抽象原语 `audit_observe`，后续计算照常执行。关闭区域合并，只切换 `sym_bits`。两侧的最终性质都通过。

| B64 的实际输出 | 关闭 | 开启 |
| --- | --- | --- |
| 完成路径 | 4 | 1 |
| 抽象原语的执行迹实参 | 四个定长值，如 9 位的 `#b111111111` | `(sym-bits v8 v6 27)` |
| 同一事件进入缓存段后的 JSON 实参 | 如 `{"Bits":{"len":9,"bits":511}}` | `{"SymBits":{"data":8,"len":6,"cap":27}}` |

这里的 8 和 6 是两个 SMT 符号的编号，27 是容量。观察器从执行器的真实检查点取事件，用原有 `write_events` 打印抽象事件，用 `TracePlan::segment` 产出缓存段，每段经过 bincode 编解码并核对相等，再打印解码段里的 JSON 实参。观察器只读完成路径。本例验证到缓存段，未发布整套 LOAD 缓存或用旧二进制读取整套缓存。未添加抽象原语的原版 A23，仅开启 `--probe sail_ones -D p` 也可在返回日志看到同一新值。 [关闭侧执行迹与缓存段][off] · [开启侧][on] · [原版 A23 探针][probe]

## Sail、Jib 和外部出口

以下 Isla 文件行号取自指定工作树 `perf/symbits-native-20261124@41fc84c5`。缓存旧读端以原型前的 `f3f3da2e` 为参照。下文简写的 `sym_bits.rs` 均指 `isla-lib/src/primop/sym_bits.rs`。

| 审查项 | 源码所示的边界与影响 |
| --- | --- |
| Sail 模型、补丁和 IR 生成 | Sail 插件把正常量宽度映射为 `CT_fbits`，零长和非常量宽度映射为 `CT_lbits`（`isla-sail/sail_plugin_isla.ml:154`）。原有宽度转换在同文件 343、363、375 行。Jib 输出声明、初始化和复制见 `isla-sail/jib_ir.ml:179`、199。根仓 `Makefile:22` 仍用原生成目标，`sail-riscv/model/sys/vmem_tlb.sail:142` 仍可写 `ones(shift)`。模型源码、`sail-riscv.patch`、生成脚本及冻结 IR 均无需适配。 |
| IR 类型与测试夹具 | `isla-lib/src/ir_parser.lalrpop:63`、178、182 仍将 `%bv`、`%bvN` 和三种指令读成原来的类型及指令。执行时 `Decl` 保存未初始化的类型，`Init` 和局部 `Copy` 可保存运行值（`executor.rs:2470`、2478、2848、961，本文省略的库前缀为 `isla-lib/src/`）。`Val::SymBits` 定义于 `ir.rs:292`。预编译 IR 的 bincode 保存类型和表达式（`ir/serialize.rs:48`、97）。模型性质及 Sail 函数签名无需改写，按路径条数验收的夹具确有可见变化。A23 第 5–7 行及 `test/path-merge/run_scenarios.py:325` 已分别声明 4 条和 1 条。 |
| 普通存储与返回 | `executor.rs:967` 在普通寄存器赋值和写事件前递归收束位宽，3514 在顶层正常返回前同样处理。嵌套函数返回到局部槽可以继续携带 SymBits（3448）。未接入的普通原语在 2883、2974、3051 行处理操作数；写内存和 `Monomorphize` 边界分别有 `executor/tests/region_consumer_tests.rs:597`、584 的夹具。收束只确定宽度，可以留下定长符号数据（`primop/sym_bits.rs:30`）。 |
| 执行迹、调试文本 | `executor.rs:1750`、1762 直接把抽象原语或抽象函数的实参送入事件。普通函数的 `StopAction::Abstract` 也直接记实参（3333、3356，仅有函数假设时提前收束）。`simplify.rs:1690` 打印事件的每个值，`ir.rs:454` 写出新语法。普通函数 call/return 事件只打印名字（`simplify.rs:1681`）。`dprint.rs:259`、455 及探针支持打印新值；解析这些文本的工具需要认识新形态或在发事件前收束。 |
| 路径缓存、manifest 和版本 | `executor/path_cache/trace.rs:107`、124 保留事件，`event.rs:76` 保留抽象实参，`value.rs:47`、79、119 在镜像枚举末尾追加并双向还原 SymBits；133 行的测试只证明新写端与新读端能往返。路径前态、后态、结果和区域读取记录也按值递归转换（`executor/path_cache/path.rs:32`、121）。此外，区域汇合可直接把合并结果写回寄存器（`executor/region_engine.rs:1033`、1073，`primop_util.rs:974`），审查边界不能只看普通赋值。manifest 的前态也使用值镜像（`src/isarch/path_cache/publish.rs:177`）；这不表示此次 A23 的 manifest 前态含新值。 |
| 旧缓存读写方向 | 原型前后 `src/isarch/path_cache.rs:602` 均为版本 7，发布取此常量（`path_cache/publish.rs:253`），读取先查版本再反序列化段（`path_cache.rs:898`、937）。旧值的 bincode 枚举序号保留，新端可识别原有标签；旧端遇新标签会在读段时失败。新端的 `executor/path_cache/validate.rs:26`、459、541 检查容量为正、两个符号已声明，未核对数据位宽是否等于容量、长度是否为 128 位，也未证明长度范围和高位清零。 |
| SMT-LIB dump | `simplify.rs:1286`、1663 的纯 SMT 模式只写 SMT 事件，`smt.rs:4177` 和 `smt/dump.rs:377` 从 Z3 输出公式。数据字是定长 BV，长度是 128 位整数编码，所用操作包括 ITE、移位和提取。公式、符号编号和路径条件可以变化，SMT-LIB 读端无需新增 sort 或 `sym-bits` 操作。 |
| 样本、复核、fuzz 和 testcase | `executor/samples.rs:336`、420 用同一求解模型具体化前后态和结果；90 行处理 SymBits，`smt.rs:2390` 检查容量、实际长度和高位后取低位，超过宿主宽度可分段（`ir.rs:365`）。成功时样本仍为 v1 的具体位串，如空值 `{"bits":""}`。复核用长度相等及补零数据相等两个条件（`executor/samples.rs:226`）；带新值的前态不走简单前态快路（`executor/sample_fast.rs:110`、134）。`src/isarch/samples.rs:138` 加载样本，`src/isarch/fuzz/difftest.rs:137` 写具体 Sample，`src/isarch/exec.rs:2632`、2902、2922、2954 使用求解模型生成指令字段、寄存器、返回值和 testcase。正常导出无需新标签。路径数、签名、可获得的见证及错误叶仍可变，缓存读取失败也会先于样本复核发生。 |
| 其他 Rust 消费者 | `src/property.rs:77` 和 `src/isarch_main.rs:738` 已传递选项；`src/property/paths.rs:253`、273 对剩余值会调用文本打印，无法据此保证观测字段始终是单个 SMT 标量。符号重编号和依赖收集都处理了 data 和 len（`ir.rs:323`、393，`simplify.rs:121`、257）。`Val` 是公开枚举（`ir.rs:280`），早于原型、穷举匹配它的 Rust 调用方升级时需要加分支。`Val::plausible` 的默认寄存器检查只接受已有具体位向量等形态（`ir.rs:562`、598）；手工构造的动态默认值不会通过。IR 文本解析器不需要接受运行迹语法。 |

## 原语语义

原型的等价夹具在 B64 上固定输入宽度为 0、1、2、3，并让两个动态操作数使用同一长度。29 组 × 4 个宽度的差异查询在历史运行中均为 UNSAT。测试构造、参照和断言分别在 `primop/sym_bits/tests.rs:14`、44、89、143。这个范围覆盖合法的小宽度数据，未覆盖异宽错误、超宽转换及所有输入表示。 [原型验证](result-symbits.md#验证)

| 原语 | 值与错误边界（Isla 库源码） |
| --- | --- |
| `zeros`、`ones`、`not_bits`、`length` | 动态构造为零或低位全一，取反再遮掉高位，长度直接读取 len（`primop/sym_bits.rs:226`、244，`primop.rs:1105`）。确定长度为 0 时返回空位向量（`sym_bits.rs:180`）。没有可表示的上界时构造返回原有长度处理。负长的错误处理有差异。旧原语在已具体化的负自然数上 panic（`primop.rs:209`、1490、1509）；结构区间跨零时新分支走范围检查、可能要求重试或返回 Type（`sym_bits.rs:201`、236）。 |
| `and/or/xor_bits`、`add/sub_bits`、`add/sub_bits_int` | 同宽位运算逐位，加减按实际位宽取模（`sym_bits.rs:249`、420）。异宽见下方实测。整数加减的动态路径接受 `I64` 与 `I128`（`primop.rs:3977`），旧的非空定宽分支接受 `I128` 或符号整数，其他类型落 Type（1242、1297、1301）。这影响直接调用原语的输入边界。 |
| `eq_bits`、`neq_bits`、通用相等 | 专用相等要求同宽，不等取反（`primop.rs:1126`、1151）；通用相等在两个位向量宽度不同时返回 false（3353–3370）。动态实现分别检查和比较长度（`sym_bits.rs:269`）。范围一真一假时可先返回 RetryCondition，执行器按互补条件分别重试（`executor/symbolic_length.rs:128`）。 |
| `zero_extend`、`sign_extend` | 合法目标宽度至少为源长。零扩展补零，符号扩展按实际最高位补位；源长为 0 时补零，与 B64 和 B129 原有实现一致（`sym_bits.rs:142`、293，`bitvector/b64.rs:270`、`bitvector/b129.rs:329`）。过短目标触发范围错误，旧路径也拒绝（`primop.rs:1545`）；超出 u32 的目标不能作为结构容量。 |
| `slice`、`sail_truncate`、`sail_truncateLSB`、`subrange` | 普通切片允许越界补零，起点为负或完全越界时全零，部分越界时保留有效低位；结果可宽于源。低位截取调用这个切片。保留高位的 truncateLSB 要求目标长不超过源；闭区间 subrange 要求 `0 ≤ low ≤ high < len`。见 `primop.rs:1759`、1887、2001、2024 和 `sym_bits.rs:313`、333、349、383。旧 subrange 在部分端点越界时可要求 SymbolicLength，新版可能用 RetryCondition 分割（`primop.rs:1923`、`sym_bits.rs:201`）。 |
| `append` 和异宽汇合 | 动态拼接按右操作数的实际长度左移，再与右值按位或；空串拼接和定长收束保留值。容量加法用 checked_add 并检查可表示范围（`sym_bits.rs:398`）；旧实现还可能保留 MixedBits 拼接段（`primop.rs:2483`）。汇合用同一守卫选数据和长度（`sym_bits.rs:540`），是否允许异宽定长值参与，取决于原合并模式（`primop_util.rs:974`）。 |
| `shiftl`、`shiftr`、`arith_shiftr`、`shift_bits_left/right` | 规范的 Sail 整数移位量为负时反向，负的算术右移改为左移；按位向量给的移位量作无符号数。移位量过大时，算术右移按实际符号位填充，其余补零（`sym_bits.rs:472`、509，`primop.rs:2129`、2174、2247、2342、2405、2451）。直接传非规范类型时接受面有差异，例如动态整数移位接受具体 `I64`，定宽 `shiftr` 非零数据的整数分支要求 `I128`（2218）。 |
| `sail_unsigned`、`sail_signed` | 无符号转 i128 要求第 127 位及以上全零；有符号转 i128 要求截去的各位能由第 127 位符号扩展恢复。两者恒溢出时返回 Overflow，有效与溢出均可达时返回 IntegerConversion 条件（`primop.rs:468`、491、2058、2091，`sym_bits.rs:433`）。这里核对的是边界谓词和错误种类；116 项未验证 128/129 位极值。 |

**实测错误差异。** 在 A23 的原始 IR 中，仅在掩码构造后加入 `and_bits(levelMask, 0b0)`，丢弃结果。四种掩码宽度都与 1 不同。关闭时 B64 对两个具体值直接调用 `bitand`，性质通过，4 条路径、退出 0；开启时检查两个实际长度，报告 `Type("and_bits 的长度或范围无效", …)`，0 条完成路径、退出 3。对应 `primop.rs:270`、286、1176，`bitvector/b64.rs:105` 和 `primop/sym_bits.rs:259`。这是刻意构造的异宽 Jib 输入，证明执行器的错误契约有差异；未在原样的 RISC-V LOAD 观察到这个错误。 [关闭日志][err-off] · [开启日志][err-on]

## 取舍与适配建议

1. **优先保留旧缓存和执行迹格式。** 在创建抽象事件前递归收束实参及返回值的位宽；宽度有多个可行值时沿原有互补守卫拆分，保留每个可行输入和符号数据。覆盖普通抽象调用、抽象原语和停止点。另核对区域寄存器汇合后的读事件、路径记录、manifest 前态，以及 property 输出中需要单个 SMT 表达式的字段。发布前检查这些出口是否仍携带 SymBits；不能用容量冒充宽度，也不能任取一个模型代替所有宽度。调试探针若要显示内部形态，可单独约定其文本格式。
2. **若允许缓存直接保存 SymBits，** 给值格式升级版本并在 manifest 中声明。保留旧版本及既有版本 7 的读取规则，含新形态的缓存让旧端在版本检查处明确拒绝。同步约定 trace 新语法及其读端，校验 `data:BV(cap)`、`len:BV128` 和值不变量。现有含原型标签的 v7 缓存需要明确的识别或迁移规则。成功输出的样本与 testcase 可继续使用原格式。
3. **固定原语错误契约。** 建议同宽位运算在两侧一致拒绝不同宽度，明确该决定将收紧旧 B64 对错误 IR 的接受行为。对负长、过短扩展、非法端点、非规范整数输入和 127/128/129 位转换分别锁定值或错误种类；用 A23 抽象事件和缓存跨版本读取补齐已有夹具。
4. **性能与诊断开关。** 历史 LOAD 同机 T64、600 秒，开启后首次到目标约早 164 秒，成功根 45→46，但 CPU 4251.84→4406.36 秒（+3.6%），峰值 RSS 8.88→9.57 GiB（+7.8%），两侧均未完成 DAG。不足以认定 LOAD 墙钟时间变长。有界但偏松的 cap 会让掩码、拼接及符号移位按更宽的数据字求解，可能增加位爆破，现有单对照未将这项成本独立计时（`sym_bits.rs:107`、218、407、492）。待契约统一后，建议只在测试或基准驱动保留定宽参照，以同输入比较 CPU 和根数；目前没有增加长期用户配置开关的依据。本轮按简报保留现有原型配置。 [历史对照](result-symbits.md#load-探针)

## 验证范围与复核入口

源码审查取上述合并点。小夹具运行复用原型工作树的 B64 release 二进制和依赖（原型报告所记 `f3f3da2e` 加 SymBits 实现），观察器使用审查树的 property 收集器副本，只在路径完成时调用现有输出接口。复现输入由原版 A23 的 `model.ir` 派生：抽象探针声明 `abstract zaudit_observe = "audit_observe" : (%bv) -> %unit`，在 `zz47 = zsail_ones(zz48)` 后调用它并丢弃返回值；异宽探针在同一处调用 `zand_vec(zz47, 0b0)`。该运行未重新构建 `41fc84c5` 全库。探针为本机单线程，单次外限 20 秒，此处检查确定性的值和格式，不作性能计时。两份配置都是 A23 的 `off.toml`，文件名中的 off 指区域合并关闭；父目录 `sail-off`、`sail-on` 区分 SymBits。

从指定 Isla 工作树运行，`P=../isla-symbits-20261124`，`A=artifacts/contract`。下面对两个开关值分别复核错误反例，观察器则输出抽象事件及 bincode 往返后的值。

```sh
P=../isla-symbits-20261124
A=artifacts/contract
for side in off on; do
    cfg="$P/artifacts/symbits/sail-$side/A23-symbolic-level-mask/B64/off.toml"
    timeout 20 "$P/target/release/isla-property" -T 1 -p prop -C "$cfg" \
        -A "$A/unequal.ir" --probe sail_ones -D p --dump-paths "$A/unequal-$side.json"
done
python3 "$A/run-observer.py"
```

本轮的验证结论限于上述观测、错误反例和源码边界。原型历史上的原语、Sail、MRET 和 LOAD 结果沿用原报告的适用版本。契约审查已达到简报的停止条件，未删除开关、未执行第二步的全库及 600 秒 LOAD 验收，也未创建 Git 提交。

[off]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/contract/observed-off.log
[on]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/contract/observed-on.log
[probe]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/contract/probe-on.log
[err-off]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/contract/unequal-off.log
[err-on]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/contract/unequal-on.log

## 修补与原生化

**指定工作树的 SymBits 原生化和简报验收均已完成。** 本机 LOAD 成功根 46 → 47，CPU 4406.36 → 4197.79 秒，峰值 RSS 9.57 → 10.75 GiB。Isla 已移除 `sym_bits` 开关。A23 仍能用一条路径计算四种页表掩码。在掩码处加入抽象原语后，执行器按实际位宽交付四个结果，缓存版本保持 7。旧配置显式写 `sym_bits = true` 或 `false` 均报未知字段。Sail 模型、补丁、生成脚本和冻结 IR 沿用审查时的版本。 [运行值说明][native-model] · [Sail 场景][native-sail]

### 出口和错误契约

| 输入或出口 | 候选的可观察结果 |
| --- | --- |
| A23 的 `audit_observe(levelMask)` | 空值以原有的 `#x` 和 `Bits(len=0)` 写出。其余三条路径的执行迹实参是定长 SMT 符号，缓存段经过 bincode 往返后使用原有的 `Symbolic` 标签。按各路径的求解模型取值，分别是 9、18、27 个 1。四个输入层级均保留。 [原型红测][on] · [候选观察器输出][native-observed] |
| `and_bits(levelMask, 0b0)` | 动态掩码和改成定长掩码的反例均退出 3，完成 0 条路径。两个日志相同，错误为 `Type("and_bits 的长度或范围无效", …)`。普通 `and/or/xor_bits`、`add/sub_bits`、`eq/neq_bits` 对定长和动态输入均检查实际位宽。通用相等沿用异宽返回 false 的约定。 [动态输入][native-unequal] · [定长输入][native-fixed] |
| 抽象调用、寄存器和路径记录 | 抽象原语、抽象函数和普通调用的抽象停止点在发事件前递归收束。结构、向量、列表和构造子中的动态载荷也按活动守卫处理。原语直接写寄存器时保存已求出的结果，宽度重试只续做写入。区域汇合若会把动态载荷写进寄存器，沿已有分离或重放路径交付定长状态。这使后续读事件、路径前后态和 manifest 前态能继续使用原值格式。 [边界夹具][native-bound] |
| 缓存和样本 | 缓存写端递归拒绝漏出的动态值。读端保留原型标签用于诊断，按当前缓存段的声明检查数据位宽等于容量、长度位宽等于 128，发现原型值即 panic。正常 v7 值仍用原标签。样本的嵌套返回值从同一最终求解模型具体化，property 的观测值在输出处检查位宽已收束。 [缓存校验][native-validate] · [样本反例][native-sample-red] |

### 受测版本与复核

接手续跑时，工作树已经有 WIP 提交 `961c6ea8`，并在 `452be3f3` 合并了简报指定的 `isarch@32028a56`。本次在该合并点和既有未提交修改上继续，保留增量重写的六项配置。测试使用 Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）、Sail 0.20.1（`446fb477`）和 B64。128/129 位转换夹具使用 B129。实际 LOAD 参数和配置单独保存在运行目录。 [LOAD 参数][native-argv] · [LOAD 配置][native-load-config]

- Sail I1–I6 在关闭区域合并、递归、平铺三种模式共通过 18 项。A23 三种模式各一条路径，新增抽象场景 A24 各四条。运行命令使用 `test/path-merge/run_scenarios.py --path-merge-filter '^(I[1-6]-|A2[34]-)' --property-bin-dir target/release --plugin ../../isla/isla-sail/plugin.cmxs`。 [逐场景结果][native-sail]
- 冻结 RV64D 的 MRET 使用同一构建的 isarch，T32、单路径 30 秒、外限 45 秒，退出 0，产出 2 条用例。命令为 `make -o build-isarch solve-MRET THREADS=32 SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s EXECUTION_LIMITS_CONFIG=artifacts/native/mret.toml`。 [MRET 输出][native-mret]
- 抽象事件夹具从指定工作树执行 `python3 artifacts/native/observe-boundary.py`。观察器只读取完成路径的真实检查点，分别核对四个求解模型见证、执行迹和往返后的缓存段。这里直接检验到缓存段；整套跨版本 LOAD 缓存的旧二进制回读没有单独实测。 [观察器][native-observer]
- release 命令为 `cargo test --release -j 8 -p isla-lib -p isla --no-fail-fast -- --test-threads=6 --skip i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，退出 0。isla-lib 主套件通过 1421 项，25 项按原标记忽略，1 项按简报排除。isla 主套件通过 302 项，集成测试和文档测试均通过。29 组原语在 0、1、2、3 位分别与定长参照比较，116 个差异查询均为 UNSAT。另验证负长、过短扩展、越界端点及 128/129 位有符号和无符号转换。 [全库日志][native-rust] · [等价与边界断言][native-eq]
- `region_arm_` 匹配的 34 项常规测试通过，唯一默认忽略的嵌套区域墙钟夹具也单独运行通过。最后四项回归中，三项改为按实际出口宽度检查结果，并在独立求解器中排除其他数据值。推演拒绝夹具改用没有结构容量上界的输入，确认一元原语仍会在分叉前拒绝推演。 [四项回归][native-retry] · [区域臂][native-arms] · [嵌套区域][native-wall]
- `cargo fmt`、`cargo fmt --check`、`git diff 32028a56 --check` 通过。候选留在指定工作树，本轮未新增提交，未改根目录 `STATUS.md`。LOAD 包装器、求解器和测试进程均已退出。

### LOAD 本机 600 秒

两项验收指标均达到原型开启侧的水平。两场使用同一冻结 RV64D IR、同一 B-retry 配置（候选删除旧字段）、T64、600 秒程序窗口和 620 秒外限。候选直接在本机使用原型的限时与采样脚本。逐路径限时仍为 3600 秒。以下根数只统计窗口内的根结束事件。 [候选统计][native-load] · [原型统计](../../../../../.worktree/isla-symbits-20261124/artifacts/symbits/symbits-load-600-on-serial/summary.json)

| 指标 | 原型开启 | 原生候选 |
| --- | ---: | ---: |
| 开始／结束／成功根 | 52／48／46 | 53／48／47 |
| 部分提交根 | 2 | 1 |
| CPU 秒 | 4406.36 | 4197.79（−4.7%） |
| 峰值 RSS | 9.57 GiB | 10.75 GiB（+12.3%） |
| `translateDataAddr@6` 首次到达／成功根 | 194.09 秒／6 | 254.15 秒／7 |
| `vmem_read_addr@149` 首次到达／成功根 | 208.09 秒／2 | 310.19 秒／2 |
| 运行中 1 分钟负载中位数 | 29.14 | 60.33 |

候选开始时的 `uptime` 为 20 天 4:35，负载 83.70／96.56／65.13，结束时为 20 天 4:45，负载 81.75／70.66／64.19。release 套件构建与此次 LOAD 部分重叠。两场共享机负载和 Isla 基线均有差别，表中变化只描述本次对照。两场都在窗口结束后退出 124，未产出完整 DAG。候选包装器在 601.94 秒回收子进程，两份日志均未出现此次收紧的范围／位宽错误、路径执行失败或 panic。 [候选日志][native-raw] · [退出与资源记录][native-exit]

[native-model]: ../../../../../.worktree/isla-symbits-native-20261124/specs/data-model.md
[native-observer]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/observe-boundary.py
[native-observed]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/observed.log
[native-unequal]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/unequal.log
[native-fixed]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/unequal-fixed.log
[native-bound]: ../../../../../.worktree/isla-symbits-native-20261124/isla-lib/src/executor/tests/region_consumer_tests.rs
[native-validate]: ../../../../../.worktree/isla-symbits-native-20261124/isla-lib/src/executor/path_cache/validate.rs
[native-sample-red]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/sample-red.log
[native-sail]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/sail.md
[native-mret]: ../../../../../.worktree/isla-symbits-native-20261124/output/log/MRET.log
[native-argv]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/load/argv.json
[native-load-config]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/load/scenario.toml
[native-load]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/load/summary.json
[native-raw]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/load/raw.log
[native-exit]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/load/exit.json
[native-rust]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/rust-final.log
[native-eq]: ../../../../../.worktree/isla-symbits-native-20261124/isla-lib/src/primop/sym_bits/tests.rs
[native-retry]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/retry-final.log
[native-arms]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/region-arms.log
[native-wall]: ../../../../../.worktree/isla-symbits-native-20261124/artifacts/native/region-arm-wall.log
