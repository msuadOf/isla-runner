# 第五次 PMP 扫描后的长根停顿

**主要耗时在动态切片的有限域处理，符合简报的 (b)。** Isla `ec45fa52` 的 LOAD 在 200–500 秒取得 217 条活跃线程栈，最大单项是单锚点投影对候选断言的化简，占 93 条（42.9%）。联合切片边界另有 55 条（25.3%），主要是代入和化简。400–500 秒仍以候选断言化简最多，470–500 秒则以 Rust 有限上界推导最多。两份历史日志的后段均无新增原生 Z3 check。 [栈分账][stack-summary] · [历史路径分账][paths]

**例如历史 LOAD 的 task 274 在两条 `pt_walk:516` 记录之间消耗了 70.111 个线程 CPU 秒，占活动墙钟的 99.85%，只推进 7 个 IR 步，控制步净增 0。** 历史 STORE 四根也呈同样特征。冻结 IR 的 `@502` 和 `@516` 都在成功的叶 PTE 路径，分别取 PPN 高段和 VPN 低段，用于拼出超级页的物理页号。 [LOAD 274 首条][load-274-a] [末条][load-274-b] · [冻结 IR 的 PPN][ir-502] [VPN][ir-516]

## 历史 LOAD／STORE 逐根分账

按 [上一轮方法](result-stall-window.md)，用 `task`、`attempt`、`parent_attempt` 连回首次进入 `translateAddrWithPBMT@13` 的根。以日志字节数与同机单调时钟对齐快照和 `PATH_ACCOUNT`。LOAD 取快照 25→38，墙钟约 399→599 秒，完成区域从 52,919 到 52,926。STORE 取快照 18→38，墙钟约 292→597 秒，完成区域从 30,244 到 30,248。两窗均无新根开始或结束，无新 PMP 折叠记录。 [LOAD 两端][load-25] [38][load-38] · [STORE 两端][store-18] [38][store-38] · [取数脚本][path-tool]

历史 LOAD 的 5 个 `@502`、2 个 `@516` 对应快照 21（约 338 秒）。快照 25 已全部推进到 `@516`，快照 30 起有根完成切片并返回上层区域，快照 38 的最深仍在途区域最后均报 `@412`。STORE 快照 18 中一根已到 `@502`，约 352 秒的快照 22 均已到 `@516`，快照 38 也回到 `@412`。这是最近一次采样的执行前沿，快照 38 的 LOAD／STORE 最深记录分别已有约 75–126／96–133 秒。 [LOAD 快照 21][load-21] [25][load-25] [38][load-38] · [STORE 快照 22][store-22] [38][store-38] · [区域位置打点][live-step]

下表取各窗**内部**同一 `segment` 的首末安全点。LOAD 每根有 2 条，STORE 每根 4 条。这些安全点只覆盖整窗的一段。IR 步含重试，控制步取记录端点差。CPU 占比为线程 CPU 增量除以活动墙钟增量；SMT 时间是执行器分账中的 SMT 类目。 [IR 步与安全点][path-step] · [计时字段][path-fields]

| Clause | task／根／segment | `raw.log` 首→末行 | 首→末位置 | Δ IR 步／控制步 | Δ 墙钟／CPU 秒（CPU 占比） | Δ 求解准备秒 | Δ check／SMT 秒 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| LOAD | 274／10336／285 | 125983→127353 | `pt_walk:516→516` | 7／0 | 70.214／70.111（99.85%） | 45.861 | 0／0 |
| LOAD | 275／3063／288 | 125985→127083 | `pt_walk:516→516` | 6／0 | 60.573／60.465（99.82%） | 38.738 | 0／0 |
| LOAD | 276／24／286 | 125981→127081 | `pt_walk:516→zero_extend:0` | 141／3 | 60.125／59.792（99.45%） | 25.712 | 0／0 |
| LOAD | 277／10300／283 | 125988→127086 | `pt_walk:516→516` | 6／0 | 60.790／60.705（99.86%） | 39.120 | 0／0 |
| LOAD | 278／3053／282 | 126234→127087 | `pt_walk:516→517` | 5／0 | 48.817／48.738（99.84%） | 32.366 | 0／0 |
| LOAD | 279／29／287 | 125990→127077 | `pt_walk:516→zero_extend:0` | 141／3 | 55.593／55.504（99.84%） | 20.635 | 0／0 |
| LOAD | 280／9048／284 | 125979→127079 | `pt_walk:516→516` | 6／0 | 60.330／60.157（99.71%） | 38.556 | 0／0 |
| STORE | 273／6661／280 | 72242→74745 | `pt_walk:502→517` | 33／0 | 183.563／183.254（99.83%） | 122.007 | 0／0 |
| STORE | 274／1552／277 | 72438→74709 | `pt_walk:512→517` | 41／0 | 174.403／174.099（99.83%） | 109.107 | 0／0 |
| STORE | 275／1536／278 | 72436→74711 | `pt_walk:512→517` | 41／0 | 175.137／174.843（99.83%） | 109.998 | 0／0 |
| STORE | 276／17／279 | 72435→74763 | `pt_walk:516→zero_extend:0` | 157／3 | 181.458／181.150（99.83%） | 91.925 | 0／0 |

表中各根的 `performed.calls`、`performed.ns`、回滚和 PMP 轮数增量也均为 0。扣去求解准备后，时间主要计入解释器类目。原生观察器覆盖 LOAD 395–600 秒和 STORE 290–600 秒，进程级累计 check 数保持 180／120、累计 check 时间保持 50.263910623／17.383708412 秒，所有采样的在途 check 均为 0。执行器的进程级 SMT 汇总在快照两端也相同。原生观察器只提供进程级计数，表中逐根的 0 来自路径分账，由这组进程计数补证。 [逐根字段][paths] · [LOAD 原生计数][load-z3] · [STORE 原生计数][store-z3]

因此 (a) 确有少量推进，少量 IR 步里承担了主要耗时；(b) 与分账和 LOAD 栈一致；(c) 没有新增或持续的原生可满足性检查；(d) 活跃线程持续消耗 CPU，栈中可见表达式处理。STORE 本轮只有日志归因，未另外采栈。 [历史路径分账][paths] · [LOAD 符号化栈][symbolized]

## LOAD 栈采样

在 `public-Super-Server` 的共享 scheduler 提交一项 `t1`，该会话使用指定节点。沿用综合探针的 B-retry、冻结 Sail-RISC-V `2edce019` IR、观察器和 Z3，直接使用主 Isla `ec45fa52` release。参数为 `-T 64`、程序限时 520 秒、调度外限 600 秒，原命令的逐路径限时仍为 `3600s`。RSS 64 GiB 按队列 id 合并至 `resource-limits.json`，用临时文件和 rename 写入，任务策略已确认生效。 [实参][argv] · [队列项][queue] · [资源策略][policy] · [构建来源](result-combined-probe.md#执行口径与证据) · [冻结 IR 来源](result-stall-window.md#按根取数)

沿用父进程授权和 GDB 附加方式，`ptrace_scope=1`。从 200 到 500 秒每 10 秒采一次，以 `schedstat` 的前一间隔 CPU 占比至少 20% 选线程。31 次均取得同一组 7 个 LWP 的栈，每次 GDB 都打印 detached，随后 `TracerPid=0`。七线程在首末采样间 CPU 占比为 97.97%–98.15%。附加到退出的墙钟中位数 0.316 秒、最大 0.366 秒，合计 9.885 秒。样点最高 RSS 3.87 GiB。 [包装器][wrapper] · [采样记录][journal] · [汇总][stack-summary]

**最大单项落在 `AnchorProjection::project_assertion` 的布尔化简。** 400–500 秒最接近历史后段。最后四个采样点的有限上界推导达到 13/28 条，其中 500 秒单点为 5/7 条；同点附近已有部分根完成切片并回到父区域。这个短尾的分布变化已有采样支持，500–600 秒的完整热点比例尚无栈证据。 [栈分账][stack-summary] · [新探针前沿和路径进度][run-metrics]

| 调用与操作 | 200–500 秒（217 条） | 400–500 秒（77 条） |
| --- | ---: | ---: |
| 单锚点候选断言 → `structural_bool → Z3_simplify` | 93（42.9%） | 31（40.3%） |
| Rust 有限上界推导（`bound`、`resolve`、`intersect`） | 50（23.0%） | 21（27.3%） |
| 联合边界 → `combined_values → Z3_substitute` | 30（13.8%） | 11（14.3%） |
| 联合边界 → `combined_values → Z3_simplify` | 23（10.6%） | 9（11.7%） |
| 单锚点候选断言 → 稀疏重建 `Z3_update_term` | 5（2.3%） | 2（2.6%） |
| 联合边界的 AST 释放 | 2（0.9%） | 1（1.3%） |
| 其余（含 11 条仅补到 `Ast::simplify` 的栈） | 14（6.5%） | 2（2.6%） |
| 原生可满足性检查 | 0 | 0 |

**前 8 帧按函数归并**，下表从栈顶写起，省略参数。显式 loader 启动后，GDB 在 Rust 帧处可能丢失展开信息。用进程映射减去 ELF 基址，非顶帧再减 1，以 `addr2line -aCfi` 补出文件、行号和内联帧。反汇编核对了 `0x85f123` 紧跟 `Z3_simplify` 调用、`0x7ff232` 紧跟 `project_assertion` 中对 `Ast::simplify` 的调用。Z3 库保有函数符号，缺少行号调试信息。未确认的帧保留为 `?`，外层 Sail PC 由同窗路径分账交叉定位。 [完整前 8 帧聚合][stack-summary] · [示例栈][stack-430] · [调用指令与符号][callsites] · [分析脚本][stack-tool]

| 样本最多的前 8 帧 | 样本数 |
| --- | ---: |
| `th_rewriter_cfg::get_subst ← rewriter_tpl::visit ← rewriter_tpl::operator() ← th_rewriter::operator() ← simplify ← Z3_simplify ← Ast::simplify ← ?` | 18／217 |
| `ast_manager::register_node_core ← ast_manager::mk_app_core ← rewriter_tpl::operator() ← th_rewriter::operator() ← simplify ← Z3_simplify ← Ast::simplify ← ?` | 16／217，全窗；6／77，400–500 秒 |
| `rewriter_tpl::operator() ← th_rewriter::operator() ← simplify ← Z3_simplify ← Ast::simplify ← ? × 3` | 9／217 |
| `act_cache::find ← rewriter_tpl::visit ← rewriter_tpl::operator() ← th_rewriter::operator() ← simplify ← Z3_simplify ← Ast::simplify ← ?` | 9／217 |
| `act_cache::insert ← rewriter_tpl::operator() ← th_rewriter::operator() ← simplify ← Z3_simplify ← Ast::simplify ← ? × 2` | 9／217 |

1. **单锚点投影的剩余开销是化简。** `zsubrange_bits → subrange_internal` 处理符号端点和宽度。经 `finite_domain.rs:389` 和 `:580`，候选进入 `projection.rs:88` 的稀疏重建。未能折成布尔常量时，由 `projection.rs:91 → no_smt.rs:148 → smt.rs:1349` 化简仍然复杂的断言。最常见的栈显示原生重写器遍历、查缓存及登记 AST 节点。只有 5 条明确落在 `projection.rs:136` 的重建调用，1 条落在 `finite_domain.rs:558` 的独立断言缓存查找。可辨栈中没有 `contains_anchor`，旧版全前缀单锚点代入的主要成本已转移。 [原语][primop] · [有限域入口][finite] · [候选调用][project-loop] · [化简入口][project-assert] [结构判定][struct-bool] [Z3 调用][simplify]
2. **联合边界的代入还在。** `primop.rs:1855 → finite_domain.rs:354 → arithmetic.rs:215` 对每个输入组合代入前缀断言，`finite_domain.rs:229` 进入 `Z3_substitute`。`arithmetic.rs:220` 和 `:241` 化简代入后的约束。这里采到的代入与单锚点稀疏重建是两条不同的代码路径。 [边界调用][range-proof] · [联合谓词][finite-predicate] · [代入与化简][combined] · [原生代入][substitute]
3. **短尾的上界查找在 Rust 内。** `finite_domain.rs:118–144` 的 `bound` 递归读定义和分支，样本进入 `resolve` 与 `prefix_index.rs:235` 的符号索引查找。缺失外层解释器帧，无法把每条上界栈唯一绑定到某个操作数，尤其是切片结束后进入父区域的线程。原生观察器从约 195 秒直到退出维持 180 次累计 check、52.032587839 秒累计原生 check 时间及 0 个在途 check。 [上界][bound] · [定义索引][definition] · [原生观察器][sample-z3] · [逐线程符号化][symbolized]

新探针中七个原始根各留有五次 PMP 折叠，无第六次记录。最后一张周期快照已结束 52,922 个区域，31 个根成功，七个原始根仍在途，未发布缓存 manifest。520.000 秒发 TERM，520.915 秒回收 isarch，scheduler 在 521.199 秒确认包装器退出码 0。进程组检查为空，日志未见 panic 或 OOM。本轮完成采样，完整 LOAD DAG 待验。 [新日志统计][run-metrics] · [程序退出][program-exit] · [scheduler 终态][sched-exit] · [进程组核对][exit-audit]

## 冻结 Sail 对应位置

- **先读当前层 PTE。** `vmem.sail:88–103` 用 `pt_base @ vpn_i @ zeros(log_pte_size_bytes)` 组成 PTE 物理地址，零扩展后由 `read_pte` 走 Supervisor 的物理 LOAD，经 `phys_access_check` 先做 PMP、再做 PMA。Sv39／48／57 的 PTE 地址尾部为 3 位零，Sv32 为 2 位。Sv57 从层号 4 开始，逐层递减，单次走表最多读 5 层；同一根汇集多个分支，第五个 PMP 调用实例不足以将某个正在处理的叶路径定到层号 0。 [读 PTE 与递归][sail-pte] · [初始层号][sail-initial] · [PMP/PMA][sail-phys]
- **读完才检查 PTE。** `vmem.sail:111–128` 取 PTE flags、扩展位和 PPN，检查 V、W/R、保留位、PBMT/NAPOT 编码。非叶在正层递归，零层遇指针报无效。叶在正层先检查 PPN 的低 `low_bits` 位都为零，`@294` 做切片，`@361 → zeros@0` 构造同宽零串。随后检查 U/S、SUM 和访存权限（LOAD 也考虑 MXR，STORE 看 W）。合入前的 `zeros` 正宽度问题在这些步骤中，现窗也见少量更早的相关路径打点。 [属性检查][sail-flags] · [权限][sail-perm] · [对齐检查][sail-align] · [旧零宽度调查](result-zeros-unknown.md)
- **`@502` 和 `@516` 在权限成功后的正层分支。** `vmem.sail:157` 的 `ppn[length(ppn)-1 .. low_bits]` 对应 `@502`，`vpn[low_bits-1 .. 0]` 对应 `@516`，`@517` 才拼接两段。以递归三次为例，Sv57 此时 `level=1`，取 PPN `[43:9]` 和 VPN `[8:0]`；Sv48 此时 `level=0`，走另一臂的固定低 4 位 NAPOT 掩码处理。旧观测曾在三次递减后的正臂得到 9 位，在较浅的正臂见到 9／18 位。本轮未逐栈记录实际模式或层号。对于这两个 PC，各自只有一个端点随 `low_bits` 改变，解释器仍要证明边界并确定切片的结果宽度，因而进入上述有限域流程。两个 PC 的 IR 直接调用 `zsubrange_bits`。 [正层和零层][sail-compose] · [冻结 IR 的 PPN][ir-502] [VPN][ir-516] · [历史层号观测](result-zeros-unknown.md#续轮用当前臂的分支条件排除不可行长度)
- **后续物理地址在返回后完成。** `translateAddrWithPBMT` 用返回的物理页号拼上原虚拟地址的页内偏移，再补零到物理地址宽度，外层数据读写随后做自己的物理访问检查。本场冻结配置关闭硬件 PTE A/D 更新，遇需要更新的路径返回相应错误。第五次已有的 PTE 读 PMP、当前叶的位段拼接、后续数据访问 PMP 属于不同阶段。 [A/D 处理][sail-ad] · [拼页内偏移][sail-offset] · [外层 LOAD][sail-load] · [冻结参数][config]

## 最小修法意见

优先试一个只改 `vmem.sail:157` 正层拼接的候选。输出 PPN 宽度是原 PPN 的宽度，用该固定宽度上的掩码选取 PPN 高位和 VPN 低位即可。掩码的低 `low_bits` 位置一，可由固定宽度的 1 左移后减 1 得出。把 VPN 调整到 PPN 宽度时保留低位，尤其注意 Sv57 的 VPN 是 45 位、PPN 是 44 位。保留已有 `level > 0` 守卫、超级页对齐检查和零层 NAPOT 臂。这个改法直接去掉两个动态宽度切片的入口，仍允许符号层号。复验时先查看生成的 IR 是否保持固定宽度，再核对各分页模式合法正层的拼接等价性及相同负载下的第六次 PMP、长根完成数和 RSS。改法属于建议，本轮只做定位。 [Sail 拼接位置][sail-compose] · [原语入口][primop]

[paths]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/path-windows.json
[path-tool]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/path-window.py
[load-274-a]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L125983
[load-274-b]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L127353
[load-21]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L124717
[load-25]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L125720
[load-38]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/raw.log#L129241
[store-18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/raw.log#L72231
[store-22]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/raw.log#L73024
[store-38]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/raw.log#L76357
[load-z3]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/B-retry/z3-observer.tsv#L80
[store-z3]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/store-600/B-retry/z3-observer.tsv#L59
[ir-502]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L57111
[ir-516]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L57125
[argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/argv.txt
[queue]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/queue-entry.json
[policy]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/scheduler-control-policy.json
[wrapper]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/sample-load.py
[journal]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/sampling.jsonl
[stack-summary]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/stack-analysis.json
[symbolized]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/symbolized-stacks.jsonl
[sample-z3]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/z3-observer.tsv#L40
[stack-430]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/stack-430s.txt#L47
[callsites]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/call-sites.txt
[stack-tool]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/analyze-stacks.py
[run-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/run-metrics.json
[program-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/exit.json
[sched-exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/scheduler-result.json
[exit-audit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall2-sample-load-520-t64-20261123/exit-audit.json
[config]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/scenario-B-retry.toml#L56
[live-step]: ../../../../../isla/isla-lib/src/executor/stats/merge_timing.rs#L306
[path-step]: ../../../../../isla/isla-lib/src/executor.rs#L2309
[path-fields]: ../../../../../isla/isla-lib/src/executor/stats/path_account.rs#L317
[primop]: ../../../../../isla/isla-lib/src/primop.rs#L1789
[range-proof]: ../../../../../isla/isla-lib/src/primop.rs#L1855
[finite]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L373
[finite-predicate]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L351
[project-loop]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L575
[project-assert]: ../../../../../isla/isla-lib/src/smt/finite_domain/projection.rs#L74
[struct-bool]: ../../../../../isla/isla-lib/src/smt/no_smt.rs#L142
[simplify]: ../../../../../isla/isla-lib/src/smt.rs#L1341
[combined]: ../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L211
[substitute]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L220
[bound]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L117
[definition]: ../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L234
[sail-pte]: ../../../../../sail-riscv/model/sys/vmem.sail#L86
[sail-initial]: ../../../../../sail-riscv/model/sys/vmem.sail#L294
[sail-phys]: ../../../../../sail-riscv/model/sys/mem.sail#L169
[sail-flags]: ../../../../../sail-riscv/model/sys/vmem_pte.sail#L81
[sail-perm]: ../../../../../sail-riscv/model/sys/vmem_pte.sail#L125
[sail-align]: ../../../../../sail-riscv/model/sys/vmem.sail#L135
[sail-compose]: ../../../../../sail-riscv/model/sys/vmem.sail#L152
[sail-ad]: ../../../../../sail-riscv/model/sys/vmem.sail#L300
[sail-offset]: ../../../../../sail-riscv/model/sys/vmem.sail#L421
[sail-load]: ../../../../../sail-riscv/model/sys/vmem_utils.sail#L181
