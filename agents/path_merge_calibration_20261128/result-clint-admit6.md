# STORE 的 CLINT 停顿发生在 MSIP 真臂取最低位

**优先修分段数据的位宽处理。** 两小时 STORE 到限时，SD 和 SW 都已进入 `clint_store@38` 所开启的区域，最后从真臂的 `data[0]`（`@454`）退出。该指令只需取最低位，Isla 现有入口却先尝试证明整个变长位向量的唯一位宽。这个证明走有限域投影，其遍历、候选代入和 Z3 原生化简都可计入 `solver_setup`。目标站点的计时记录为零次 SAT 检查。 [到限快照][old-live] · [退出位置][old-stop] · [站点计时][old-timing]

**`734a5699` 上仍有独立触发点。** `seg-defs5` 把同片后续段的 PMP 单次化简降到首段的 1.05–1.23 倍，作用点是循环回边携带的寄存器读条件和写入值。用同一份长跑输入短测 `734a5699`，三个任务在 `n=1`、`offset=0` 时已复现 `@454` 的标量重试，此时没有同片上一段。有限域投影也会化简大的前缀，但即使回边缩写已经生效，`data[0]` 仍要求唯一位宽。推荐先让取位只证明下标有效，也可以在拆片时把已经唯一的段宽具体化。 [seg-defs5][seg] · [SD 的首段输入][new-sd] · [候选重试][new-retry]

## 日志中的准入标签

`Jump` 在解释器内先通过 `region_merge::feasible` 判两侧，再调用 `try_region`。延迟模式下，两侧判断可以调用结构化简和有限域投影，然后把未判定的侧连同守卫留下。`try_region` 登记 `admission` 后检查区域结构和调用效应，再创建事务、执行两臂。这个标签是初始采样值。解释器每累计 256 步才刷新一次指令位置，进入汇合时也会刷新。因此少于 256 步的真臂已执行到 `@454` 时，最新快照仍可能显示 `@38 / admission / steps=0`。外层 `@18 / finish_arrivals` 同样是最近采样的位置。 [Jump](../../isla/isla-lib/src/executor.rs#L2773) · [try_region](../../isla/isla-lib/src/executor/region_merge.rs#L760) · [臂执行](../../isla/isla-lib/src/executor/region_merge.rs#L1679) · [采样登记](../../isla/isla-lib/src/executor/stats/merge_timing.rs#L105) · [刷新条件](../../isla/isla-lib/src/executor/stats/merge_timing.rs#L300)

| 长跑任务 | 外层根 | 内层 `@38` 尝试 | 仍显示初始标签的时长下界 |
| --- | ---: | ---: | ---: |
| SD，task 273 | 114700 | 172566 | 974.40 秒 |
| SW，task 274 | 114532 | 177012 | 117.97 秒 |
| SW，同一根的较早调用 | 114532 | 157135 | 915.96 秒 |

停止汇总的两次 `@38` 尝试累计 1,103.26 线程秒，最长 980.25 秒，记录的 SAT 检查和模型求值均为 0。此前已返回的该站点同样是 0 次检查，最长 1,221.96 秒，扣除子区域时间后的单次最大值为 930.76 秒。较早的 SD、SW 的 `PATH_ACCOUNT` 也直接采到 `clint_store:454`，随后推进到其他 PC 时检查次数没有增加。旧长跑没有这两个末次尝试的调用栈和逐操作计时，无法把 974.40 秒逐项分给投影、代入及原生化简。 [SW 较早尝试][old-sw] · [到限快照][old-live] · [停止汇总][old-stop] · [站点计时][old-timing] · [PATH_ACCOUNT][old-account]

旧日志有 52 条 `probe_query_event/check`、52 条 `depth0_check` 和 13 条 `SLOW_SMT`，其中没有 `sys/platform.sail` 的查询。第 1,525.11 秒达到限额的是第 2 桶的其他事件，`check` 使用独立的第 0 桶。前两种逐查询记录都要等调用返回，整场停止也可能压掉逐条日志，因此以最后的站点计数交叉核对。冻结配置开启延迟出口和懒加载 Z3 作用域，嵌套臂保存点会翻译守卫并保存它，懒模式下此处不执行 `Z3_solver_push`。总账的 `solver_setup` 同时包含定义、翻译、化简、断言重放、遍历和原生作用域，不能单凭该列归因为求解器内部化。 [记录桶](../../isla/isla-lib/src/smt/z3_timeout.rs#L184) · [SMT 计数](../../isla/isla-lib/src/executor/stats/merge_timing.rs#L329) · [作用域](../../isla/isla-lib/src/smt/transaction.rs#L230) · [分账](../../isla/isla-lib/src/executor/stats/region_cost.rs#L83) · [冻结配置][config]

## 地址、段宽与 `RetryOperand`

- `clint_store` 用本段译址返回的物理地址计算偏移，`@18` 判断偏移是否等于 `MSIP_BASE`（0），`@28` 处理字节宽度是否为 8 或 4，`@38` 跳转到合取结果对应的分支。冻结配置的地址比较等价于 `paddr == 0x38000000`。物理地址可由不同译址臂合并而来，也会随本段译址使用的 TLB 和寄存器状态变化。旧日志未导出停顿任务的地址定义，无法取得其历史定义数。新短测的三个 CLINT 入口各采到 19,017 个活动守卫原生 AST 节点和约 22,350 个路径前缀节点。前缀快照标有 `complete=false`，两个计数都无法换算成地址自身的历史定义数。 [模型译址与写入](../../sail-riscv/model/sys/vmem_utils.sail#L233) · [MMIO 分派](../../sail-riscv/model/sys/platform.sail#L350) · [原始 IR][old-ir] · [入口快照][new-enter]
- 分段控制具体化的是段数 `n`，`clint_store` 的 `'n` 接收的是每段字节数 `bytes`。短测 SD 的循环槽记录为 `zz418=1`、`zz419=s746`、`zz427=0`，SW 同样如此。Sail 已将段宽约束为 `原宽度 / n`，运行时依然可保留它的符号定义。切片 `data[(8*(offset+1)*bytes)-1 .. 8*offset*bytes]` 的语义位宽是 `8*bytes`。当位宽还以符号表示时，切片生成携带数据、长度与容量的 `SymBits`。 [分段契约](../../sail-riscv/model/sys/vmem_utils.sail#L79) · [数据切片](../../sail-riscv/model/sys/vmem_utils.sail#L261) · [切片表示](../../isla/isla-lib/src/primop/sym_bits.rs#L423) · [SD 槽观测][new-sd]
- 冻结 IR 的 `@454` 调 `vector_access(data, 0)`，下标已是具体值。现有二元原语预处理先经 `sym_bits::concretize` → `concrete_length` → `resolve_scalar_in_scope`。延迟事务中证不出唯一位宽时，`SymbolicNatural(sym_bits_length)` 交给标量重试。若候选 `len == v` 和补集 `len != v` 都须保留，`separate_nested_retry` 把两个片段留在 `@454`，并记录 `local_arm_rejected / RetryOperand / scalar`。旧日志的 15 次是这种局部拆分的计数。重试可以在同一前缀反复处理取位或在两个片段中重复继续部分；局部拆分入口保持 PC 为 454，同一次 `@38` 的准入不会因这条记录重跑。 [预处理](../../isla/isla-lib/src/executor.rs#L3184) · [位宽边界](../../isla/isla-lib/src/primop/sym_bits.rs#L12) · [重试入口](../../isla/isla-lib/src/executor.rs#L2391) · [互补守卫](../../isla/isla-lib/src/executor/symbolic_length.rs#L942) · [保留原 PC](../../isla/isla-lib/src/executor/region_merge.rs#L742) · [旧计数][old-retry]

## 候选修法

1. **先给 `SymBits` 的具体下标访问增加定长结果。** 在 `vector_access` 和二元原语接入处，活动条件能以已有范围事实证明 `0 <= index < len` 时，从承载位向量直接取对应的一位，结果固定为 1 位。其余输入沿既有边界处理，保留空串、越界与未证明边界的原有结果。在 MSIP 真臂，宽度为 4 或 8 字节，下标 0 一定合法，取到的位与把整段具体化后取位相同。该方向可局部消除一次唯一位宽证明及其重试，优先于改循环拆片。短测三次 `@38` 的独占时间平均 5.81 秒、最大 6.36 秒，是该窗口每次可省时间的上界，实际收益须把边界证明和其余臂各自计时。 [原语](../../isla/isla-lib/src/primop.rs#L2594) · [原语白名单](../../isla/isla-lib/src/primop/sym_bits.rs#L668) · [短测计时][new-timing]
2. **在拆片恢复时一并特化唯一的段宽。** 在循环控制量恢复和安装处，按静态分析或当前片的已证关系识别 `bytes`，仅当原宽度、段数及 `原宽度 == n * bytes` 足以推出唯一合法值时再换成具体值。保留原片守卫和全部义务，对未证明的情况不改槽。SD 的 `n=1` 可推出 8 字节，SW 可推出 4 字节。段宽具体时，切片结果可直接成为定长值，CLINT 的宽度比较也可当场折叠。预计同样能省该窗口每次一次位宽证明与局部重试，还可减少其他段宽消费者的工作。现有计时未单独测量这些额外收益。 [恢复入口](../../isla/isla-lib/src/executor/region_merge/loop_control.rs#L320) · [切片定长结果](../../isla/isla-lib/src/primop/sym_bits.rs#L213)

## 短测范围

本机 `-T 32`，程序限时 110 秒，外限 125 秒，沿用长跑的全符号 STORE IR、TOML 和 Z3。用 `734a5699` 的既有 seg-defs5 诊断构建，Build ID `53a76731eae29c78fc039ca1758c7f378bef51f5`。首轮在 113.94 秒退出 124。相邻时间的线程栈看到有限域断言投影和联合候选化简，也看到它们调用 `Z3_simplify`，现有栈未把这些调用逐次配对到 `@454`。加密采样的同档补测在 113.53 秒退出 124，限内未推进到 CLINT。已有 seg-defs5 固定编码 SD 结果的 `@38` 最长 0.75 秒，输入与这次全符号 STORE 不同。只据短测确认独立触发机制，旧长跑的 `-T 64` 时间和不同输入的计时均不参与提速比较。补充指令到达前启动的旧版短探针由限时收尾，结论以 `734a5699` 的复现为准。只在工作区新增本报告，候选修法待选。 [诊断补丁][probe-patch] · [短测命令][new-command] · [短测栈与退出][new-stack] · [加密采样][dense-stack] · [固定编码 SD][fixed-sd]

[seg]: result-seg-defs5.md
[old-live]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L343403
[old-stop]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L343438
[old-timing]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L343496
[old-sw]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L319077
[old-account]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L230083
[old-retry]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L343442
[old-ir]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/rv64d.ir#L51949
[config]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/scenario.toml#L285
[new-sd]: ../../../../tmp-codex/clint-admit6-734a5699.36EaYk/raw.log#L90717
[new-enter]: ../../../../tmp-codex/clint-admit6-734a5699.36EaYk/raw.log#L93282
[new-retry]: ../../../../tmp-codex/clint-admit6-734a5699.36EaYk/raw.log#L95181
[new-timing]: ../../../../tmp-codex/clint-admit6-734a5699.36EaYk/raw.log#L96786
[new-command]: ../../../../tmp-codex/clint-admit6-734a5699.36EaYk/sample.gdb.py
[new-stack]: ../../../../tmp-codex/clint-admit6-734a5699.36EaYk/stack.log
[dense-stack]: ../../../../tmp-codex/clint-admit6-stack.ERNsWO/stack.log
[fixed-sd]: ../../../../tmp-codex/seg-defs5-20261129/seg-defs5-rebased-sd/rebased/raw.log#L148343
[probe-patch]: ../../.worktree/isla-seg-defs5-20261129/artifacts/rebased-probe.patch
