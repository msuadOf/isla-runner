# 全符号 LOAD 的调用效应与符号位宽

基线为 Isla `4b893284`。候选依次为 `740a4793` 和 `17895cf8`，保存在 `perf/state-effect-20261119`。使用原版 [rv64d.ir](../../../../cache/inputs/rv64d.ir)、原全符号配置及原 PMP=2 输入。本机 T32，通过同一把锁串行运行，实际链接 Z3 5.4.0 `d6c9b4fb`。每次运行的版本、命令、程序限时、峰值 RSS 和退出状态保存在[候选工作树](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/)。

## 调用效应

静态复核对原 IR 的 `translateAddr@13` 找到 PC 231 汇合点、220 个区域节点。准入在 PC 154 读到 `translate` 的传递摘要。首条证据是 `htif_store@400` 的 `print`，对应 `sys/platform.sail:321:18`。原 IR 存在经过 `translate_TLB_hit → write_pte → mem_write_value_priv → mem_write_value_priv_meta → checked_mem_write → mmio_write → htif_store` 的调用链。摘要把整个调用图里可能出现的效应带回根区域。动态执行还要满足各级条件。 [静态预检输出](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/static-effect-output.json)

`state_effect` 覆盖推演不能执行的直接原语效应，也用于可能调用外部代码的特殊内存读取。普通全局写的摘要和写入保护另有 `callee_state_write`。这次静态拒绝记录指向打印。递归和平铺共用预检，`[execution_limits.path_merge].defer_call_effect_checks = true` 只推迟普通被调函数摘要中的 `state_effect`，其余拒绝原因继续走原有检查。实际执行到打印前，推演退出并回滚。默认关闭以保留原准入策略和成本边界。

最小夹具语义如下。

```text
leaf(x) = if x then print("output"); return true
wrapper(x) = leaf(x)
root(g) = if g then wrapper(false) else false
```

原准入拒绝根。开启后，`wrapper(false)` 可合并，`wrapper(true)` 到达打印时回滚。在根区域直接放打印也拒绝。夹具逐项覆盖递归／平铺及有／无 Z3。红测核对原拒绝后在新增配置字段处失败，绿测通过全部组合。 [定向夹具](../../../../../../../.worktree/isla-state-effect-20261119/isla-lib/src/executor/tests/region_merge_tests.rs) · [绿测](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/state-effect-green.log)

## 扩展的符号目标位宽

原 IR 的 `prelude/prelude.sail:90:29` 是零扩展包装器里的 `zero_extend(bits, width)`。CLINT 的 MSIP 读取在 `sys/platform.sail:80:7` 调用该包装器，目标位宽按访问字节数乘 8 算出。到达此臂的守卫要求匹配设备地址且访问宽度为 4 或 8 字节。

```text
assume(ite(address_matches, ite(bytes == 8, true, bytes == 4), false))
assume(bytes + other == 8192)
return zero_extend(0b1, bytes * 8)
```

结构分析能推出目标长度只能为 32 或 64 位。额外约束会让每个候选的可满足性仍待确认。旧枚举器要求逐候选可满足性已知，无 SMT 时返回 `symbolic_value_enumeration`。用例按原 IR 形态复现了该错误。 [红测](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width-red.log)

修复使用原有限域配置与操作数重试逻辑。目标位宽候选至少与源位向量等宽且能用原语的 `u32` 表示，满足后才分支。两侧分别带上位宽等式和互补条件，并保留原路径的全部约束。有 Z3 时，共用分支可行性检查能排除死侧。无 SMT 时仍带完整守卫，等待认证。区域内两个守卫都可能成立时，推演交回既有普通路径重试。若有限域无从推出，或候选不满足扩展原语的输入前提，继续原求解和报错流程。

定向测试覆盖两个可行位宽、候选被残余约束排除、无 SMT 的候选守卫保留、输出小于源宽时的拒绝，以及原有限域回归。10 项测试通过。第一轮并行筛测暴露了一个已有局部用例依赖其他测试初始化 Z3，已补齐该用例自己的初始化。 [定向用例](../../../../../../../.worktree/isla-state-effect-20261119/isla-lib/src/executor/tests/symbolic_finite_domain_tests.rs) · [最终测试](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width-final-test.log)

## 全符号 LOAD 阶段一

三档均在完整 LOAD DAG 生成前到限。列中的全部／根按同一次区域尝试只计一次，使用信号收尾的快照。`translateAddr@13` 在三个开启探针的结束快照中均无该站点的结果。期间执行已到翻译路径中的 `satp_mode_width_forwards`，该函数的唯一 IR 调用者为 `translateAddr`。

| 程序／外限（秒） | 延后效应检查 | 墙钟（秒） | 峰值 RSS（GiB） | 全部根成功 | PMP 根／全部成功 | `translateAddr@13` 已结束的根 | 在途区域 |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| 120／130 | 关 | 121.31 | 4.529 | 806 | 42／44 | 0 成功，47 次 `state_effect` | 57 |
| 120／130 | 开 | 121.37 | 7.591 | 24 | 0／13 | 0 | 160 |
| 300／310 | 开 | 301.68 | 12.469 | 24 | 0／19 | 0 | 182 |
| 600／610 | 开 | 603.70 | 17.934 | 24 | 0／30 | 0 | 212 |

关闭侧其余区域拒绝为 `union_payload` 149／18、`incompatible_state` 37／25、`smt_error` 169／67，总计 476／231。开启后三档各记录 45／0 次 `incompatible_state`，均为 `satp_mode_width_forwards@1/6/11` 内层汇合，各 15 次。最先记录到的拒绝在 PC 11，其 I64 返回值一侧为 57，另一侧为 48。不同具体值继续分组执行。PMP 后的合并尚在运行，整个窗口内只完成 `execute@52009` 的 24 次根。开启开关明显减少此窗口的根吞吐，RSS 随窗口增长。

十分钟探针已完成信号收尾。运行期间修改复现脚本的配置选择后，当前 Bash 包装层在写退出文件前读到语法错误。程序的 124 退出码从同期 `/usr/bin/time` 原始记录恢复，墙钟、内存和完整信号快照均已保存。随后单独启动 PMP=2 judge。 [关闭侧](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/summary-control-120s.json) · [两分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/summary-120s.json) · [五分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/summary-300s.json) · [十分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/summary-600s.json)

## 全符号 LOAD 阶段二

`17895cf8` 沿用阶段一开启侧的配置。三档均到限退出 124，完整 DAG 未生成。`translateAddr@13` 均无结束记录，最先记录到的拒绝仍是 `satp_mode_width_forwards@11` 的内层 I64 汇合。三个位置各 15 次 `incompatible_state`，合计 45／0，未观察到其他拒绝类别或零扩展枚举。所有根成功仍为 `execute@52009` 的 24 次。PMP 合并成功都在内层。

| 程序／外限（秒） | 墙钟（秒） | 峰值 RSS（GiB） | 全部根成功 | PMP 根／全部成功 | `translateAddr@13` 已结束的根 | 在途区域 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120／130 | 121.05 | 7.431 | 24 | 0／10 | 0 | 133 |
| 300／310 | 301.56 | 12.532 | 24 | 0／20 | 0 | 170 |
| 600／610 | 602.15 | 18.106 | 24 | 0／31 | 0 | 219 |

[两分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/summary-120s.json) · [五分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/summary-300s.json) · [十分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/summary-600s.json)

### 隔离位宽修复

两个 120／130 秒探针都关闭延后效应检查。关闭两项的对照在零扩展包装器记录 76 次枚举报错。只启用位宽修复一侧仍报 57 次，且新路径的 `finite_domain_bounded_width` 诊断为 0。两分钟窗口探索顺序不同，少 19 次报错无法归因于修复。继续抓取原 IR 的第一个实际枚举操作数。

| 版本 | 墙钟（秒） | 峰值 RSS（GiB） | 根成功 | `union_payload` 全部／根 | `state_effect` 全部／根 | `incompatible_state` 全部／根 | `smt_error` 全部／根 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 开关关闭的 `740a4793` | 121.31 | 4.529 | 806 | 149／18 | 121／121 | 37／25 | 169／67 |
| 开关关闭的 `17895cf8` | 121.22 | 4.316 | 797 | 107／15 | 122／122 | 37／25 | 127／49 |

[零扩展原始日志](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/no-smt-width-only-120s/raw.log) · [统计](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/summary-width-only-120s.json)


## 原始位宽定义链

诊断版复现的首个零扩展错误经 `clint_load@442` 进入包装器，源数据为 BV1，目标符号为 `s10354`。活动守卫已约束 `s10339` 为 4 或 8。原定义依次取低 64 位、符号扩展至 128 位、乘以 8，再做一次低 64 位截取和符号扩展。对应最小例子为 `wide = sext64(bytes)`，假设 `wide ∈ {4,8}`，然后取 `sext64(low64(8 * sext64(low64(wide))))`。 [实际调用栈与定义](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width-diagnostic/observed-width.txt)

符号定义登记时，Z3 先化简每次整数转换的 AST。原有限域投影只在最终 AST 里替换锚点，定义链被化简后，锚点可能从最终 AST 消失。实际失败记录正是中间变量有明确有限上界、目标推导仍返回 `Unknown`。`56ae7c0f` 在已有投影无法得出值时，按候选和原始定义逐层求出具体位宽，再回查含候选和值的活动约束。这样互补分支继续排除已选的位宽。缺少有限域证明或定义无法推导时保留原求解行为。 [最小红测](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width-projection-red.log) · [11 项通过](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width-projection-green.log)


关闭延后效应检查后，`56ae7c0f` 的隔离探针记录了零扩展包装器使用有限域候选 82 次，原位置的 `symbolic_value_enumeration` 为 0。其他位置仍有一条 `read_write_v1.sail:182:20` 的枚举错误。此轮共 112 次枚举尝试、108 次结束，零次 SMT 查询。峰值 RSS 4.647 GiB，121.18 秒到限，772 次全局根成功。合并仍会为不同位宽拆分，`retry_operand` 为 187／73，`state_effect` 为 111／111，`union_payload` 为 117／14，`incompatible_state` 为 34／22，`smt_error` 为 0／0。完整 LOAD DAG 未生成。 [隔离探针日志](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/projection/no-smt-width-only-120s/raw.log) · [统计](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/projection/summary-width-only-120s.json)

## PMP=2 judge

`740a4793` 使用原指令 `0x00008103`、两份冻结输入、T32、启用调用效应延后及原有求解行为。第一次逐路径 120 秒，完成路径为 0，resident judge 在空输入断言处以信号 6 退出。保留原结果并将逐路径限时调到 300 秒，程序／外限给 330／340 秒。重试在 292.62 秒以 0 退出，峰值 RSS 0.709 GiB，判完 2 条保留路径。样例 0 未接纳，样例 1 唯一接纳且守卫、后态唯一。共同的 148 个前态和 147 个后态寄存器、前后内存、ISA 状态、终态、结果与返回值均相同。新增导出的 `mip`、`mtime` 在前态吻合冻结输入，后态等于前态。守卫向量由参照的 93 条增至 4,415 条。字段级签收以这两个输入为限，守卫向量未做逐条等价证明。 [首次记录](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/judge-pmp2-summary.json) · [300 秒重试](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/effects/judge-pmp2-300s-summary.json)

叠加位宽修复的 `17895cf8` 在逐路径 120 秒时同样得到 0 条完成路径，退出 134。逐路径 300 秒重试在 218.55 秒正常退出，峰值 RSS 0.552 GiB，判完 2 条保留路径。两版候选的接纳记录逐字节一致。共同寄存器逐字段相同，额外两项等于冻结前态。 [累计候选 judge](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/judge-pmp2-300s-summary.json) · [寄存器对照](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/width/judge-register-diff.json)


最终版 `56ae7c0f` 沿用逐路径 300 秒与 330／340 秒程序／外限。墙钟 222.11 秒，峰值 RSS 0.577 GiB，退出 0，判完 2 条保留路径。三个提交的唯一接纳记录逐字节一致，与冻结参考的共同字段一致。守卫与后态唯一，限定两输入语义签收通过。13 次本机探针和 5 次 judge 均已退出。提交留在独立分支，源 IR 与父仓 gitlink 沿用原值。 [最终 judge](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/projection/judge-pmp2-300s-summary.json)

## 最终候选全符号 LOAD

最终版 `56ae7c0f` 始终启用有限域枚举和延后效应检查，其他参数沿用第一阶段的开启侧。各探针均以 124 到限。最早拒绝与前两阶段一致。拒绝全部／根均为 `incompatible_state` 45／0，`satp_mode_width_forwards@1/6/11` 各 15 次。PMP 成功均在内层。三档无零扩展枚举事件及 `translateAddr@13` 的结束记录。

| 程序／外限（秒） | 墙钟（秒） | 峰值 RSS（GiB） | 全部根成功 | PMP 根／全部成功 | `translateAddr@13` 已结束的根 | 在途区域 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 120／130 | 121.03 | 7.470 | 24 | 0／12 | 0 | 153 |
| 300／310 | 301.54 | 12.740 | 24 | 0／20 | 0 | 194 |
| 600／610 | 603.24 | 17.952 | 24 | 0／30 | 0 | 218 |

[两分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/projection/summary-120s.json) · [五分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/projection/summary-300s.json) · [十分钟](../../../../../../../.worktree/isla-state-effect-20261119/artifacts/state-effect/projection/summary-600s.json)
