# 原子特性独立分支交付

**A、B 的代码已实现并分块提交，严格 IR 和最小模型验证通过；C 按简报允许的范围只交付缺口与方案。** 三仓均在 `feat/atomic-20261115`，工作树 `.worktree/atomic-20261115`；没有 merge、没有 push，主检出和其他工作树保留。

**验证范围：19 项 PMA 测试、2 项状态／配置测试、两份严格 RV64 IR、六次 A 模型回归、两种 reservation 粒度回归、六次固定单指令探索和 10/10 完整 judge。旧分页 corpus 首条在 90 秒外限未完成，第二条未运行，不记旧 corpus 回归 PASS。** 未运行 C++、emu 或 RV32，也没有全符号 clause 重跑。非对齐原子的异常先后、普通访存拆分前检查、PBMT 按映射区分继续保留为已知差异。

## 分支与提交

起点为父仓 master `30f1c50e`，Isla 主线 `56bae3f2`（包含 PMA target 迁移 `1205968e`，另继承设备区 AccessFault 配置），模型为父仓固定的 `12ce9bba`。

| 块 | Sail-RISC-V | Isla | 父仓固定与证据 |
| --- | --- | --- | --- |
| A：原子权限／SC 修复 | `6cd7e818` | `7ffe669d` | `6ba9e6ec` |
| B：reservation 符号状态 | `f84f95a6` | `d0ff6033` | `224c76a1` |
| C：前置 LR | 无代码提交；交付缺口与最小改法 | 无生成器改动 | 本次文档交付 |

最终 gitlink 指向模型 `f84f95a68342bc4b8ebdbccc445c6f2843156c66` 和 Isla `d0ff6033`。这是本地候选，尚未发布子模块提交；后续不能把本地父仓分支当作已可从远端完整克隆的版本。原始 dirty 内容没有混入这些提交。

## A 的行为

PMA 恢复 `atomic_support`，现有四级经典 AMO 与 CAS W/D/Q 分级进入区域权限；CAS 等级包含经典 AMO，CAS 本身还检查宽度。读侧权限先于 RAM／设备读取，比较失败的 CAS 也不能绕过。没有扩展 MemoryAccessType，也没有把香山设备区规则写死在通用 Sail 语义中。

SC 成功写回复用显式 access／privilege／metadata API，保留 StoreConditional；reservation 不匹配仍按同类型检查权限，RsrvNone 两路都报7。原始 SC 宽度在拆分前自然对齐检查，不对齐报6；没有把 con=true 当作 SC 的判据。

旧平台省略新字段采用原来可接纳已启用 AMO 的 AMOCASQ 默认，C++ 运行时旧 JSON 也只在缺字段时补此值；编译时 Sail JSON 需使用已同步的模板／规范配置。`atomic=false` 映射 AMONone＋RsrvNone；香山 DRAM 为 AMOArithmetic＋Eventual，CAS 宽度不由 atomic=true 推断。配置与 IR 编码均在 RISC-V target，新编码明确要求含新字段的同版 IR。

[A 的命令、TDD、结果与限制](atomic-a-evidence.md)。

## B 的行为

`ISLA_RESERVATION=true` 项目变量为 Isla 顺序模型选择普通 Sail 函数；默认 false 仍保留其他后端原 extern 文件，未改外部状态契约。load 记录物理地址并置有效，match 读有效位并按集合掩码比较地址，cancel 清有效，valid 读状态。默认精确地址，香山按源码中的 get_block_addr 配置 64 字节 block。

两个状态加入 RISC-V target 的主动符号化和必输出集合，复用现有前态、保类型样本、导出和 judge；bool 不走 symbolic_registers。这里不模拟其他 hart 的失效、完整 LR/SC 循环的最终成功保证或任意 SC 失败，也不据此宣称覆盖全部并发行为。

固定 `sc.d x3,x2,(x1)` 的三份前态：有效同集合→x3=0、写8字节；无效→x3=1、不写；有效异集合→x3=1、不写。相同三类前态在 RW 且 atomic=false 区域全部报7。`lr.d`／`amoadd.d` 在 DRAM 正常完成，在拒绝区分别报5／7。十份样本新 IR 完整 judge 均恰好一条接纳／一致路径。

[B 的配置、逐条结果、旧 corpus 限制和 workaround 核对](atomic-b-evidence.md)；[结构化命令与结果](atomic-verification.json)。

## IR 的位置与复现入口

以下产物位置以最外层 isla-runner 工作区为根，未归档二进制／IR，也未覆盖主 IR：

| IR | 模型来源 | 输出 | 生成耗时 |
| --- | --- | --- | --- |
| A | `6cd7e818`，默认外部 reservation | `.tmp/atomic-20261115/ir-a/rv64d.ir` | 382.239秒 |
| B（最终） | `f84f95a6`，项目变量为 true | `.tmp/atomic-20261115/ir-b/rv64d.ir` | 422.058秒 |

最终 IR 的 SHA-256 为 `e7e0aaf80ae1f924f16e092347335815dee0326d3ba5dabb76fdedf8940f106a`，仅作来源记录。对应 generation.json 保存干净模型提交、配置／工具、完整命令和退出状态。使用仓内既有补丁后 Sail 0.20.1 与配套 Isla 插件，严格参数和11个 preserve 接口沿原生成脚本。相对原入口只增加通用的项目变量转发；新生成使用：

```sh
python3 "$ATOMIC_ISLA/scripts/regenerate_ir.py" \
  --model "$ATOMIC_MODEL" --plugin "$SAIL_ISLA_PLUGIN" --sail "$SAIL_COMPILER" \
  --config "$ATOMIC_ISLA/ir/provenance/rv64d.json" \
  --variable ISLA_RESERVATION=true --output "$NEW_IR_OUTPUT" --name rv64d
```

构建用独立 `.tmp/atomic-20261115/target`，未替换其他二进制。workaround 的修改源码没有现存 region；当前78份／129区间／22锚点的位置核对通过，旧脚本79份断言的继承偏差和处理方法在 B 证据中单列，未批量改配置或哈希。

## C 和用户 review 重点

指定基线的 Rust fuzz 仍通过 difftest.rs 调 Python worker，没有 Rust testcase 汇编生成器或前置指令序列。按简报，本轮不混入其他特性、不开发历史 Python，交付 [前置 LR 缺口与最小改法](atomic-testcase-gap.md)。有效 reservation 的 SC 目前仅完成模型状态探索／重放，不能称为已完成硬件 testcase 验证。

review 重点：CAS 等级包含关系与宽度；SC 两路的权限及拆分前对齐；旧平台默认范围；仅 Isla 项目变量切换普通函数；bool 前态与同一最终模型的导出；64字节粒度的实际配置。自查仅针对本次代码，无发现需扩大范围处理的致命问题；没有额外独立 agent 审查。

已知未处理逐项保留：非对齐原子在香山提前报4／6的异常先后；普通 load/store 拆分前的区域检查；PBMT=NC／IO 按映射覆盖属性。旧分页 corpus 抽查未完成、C++ 兼容代码未动态验证、RV32未生成新 IR，不外推为通过。所有本轮构建、生成、探索和等待进程已结束，无 scheduler 任务遗留。
