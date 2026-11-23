# 第三次与第四次 PMP 扫描之间的停顿

**11 个长根都在消耗 CPU，主要时间花在进入下一层 `read_pte` 之前。首查 `pt_walk:73` 的 VPN 切片。** 同根的路径分账在 160–227 秒的可见子区间里只增加 6–25 个 IR 步，线程 CPU 占活动墙钟的 99.7%–99.8%。两场在整个快照区间内均无新增原生 Z3 check，也没有正在执行的 check 被外部观察器采到。现有证据支持 **(c) 单条 IR 内的高成本表达式处理**。冻结实现和旧栈都指向符号端点的有限域推导、代入和化简，本场没有栈可把时间精确拆到这些操作。 [LOAD 路径分账][l-example] · [STORE 路径分账][s-example] · [旧栈与归因](result.md#L14250)

**停顿窗口的边沿有少量推进。** LOAD 的 task 277 在两端间更新了 11 个在途区采样步。STORE 的 task 276 更新了 81 步，末端已到 `pt_walk:80`，也就是切片后的 PTE 长度选择。第四次 PMP 折叠均在快照 34 之后。 [LOAD 根末端][l-277] · [STORE 根末端][s-276] · [LOAD 第四次扫描首条折叠][l-fold] · [STORE 第四次扫描首条折叠][s-fold]

## 按根取数

受测 Isla 为 `ebd92a44`，冻结 Sail-RISC-V 为 `2edce019`。两场均在 `public-Super-Server` 以 `-T 64` 跑 B-retry。快照 18→34 的估算进程时钟是 LOAD **290.194→534.328 秒**（244.134 秒）、STORE **289.849→533.635 秒**（243.786 秒）。用 `metrics-*.json` 的 `elapsed_s_est` 对时，按原始日志的 `task`、`attempt`、`parent_attempt` 关联根和子区域。两场 17 张快照分别保留同一组 84／48 个在途区域 ID，每根 12 个，区域开始、区域结束、根开始、根结束、PMP 折叠的窗口增量均为 0。 [原调用统计](result-calls-census.md) · [LOAD 时间与快照][l-metrics] · [STORE 时间与快照][s-metrics] · [LOAD 端点][l-18] [34][l-34] · [STORE 端点][s-18] [34][s-34]

`merge_inflight.steps` 是自区域入口起的线程步数，在每 256 步及显式阶段打点更新。表中的步数和 PC 均为末次采样，实跑步数另见下表。`ThreadId` 来自带 `task` 的 `execute_start`，附同一日志的行号。`execute_start` 里面的 `attempt` 是探针自己的编号，根号使用 `merge_root_start`／`merge_inflight`。 [在途采样](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/merge_timing.rs#L306) · [根探针字段](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/region_merge.rs#L723)

| Clause | task／根 | Rust 线程号／入口探针行 | 根入口行 | 快照 18→34 行 | 在途步数 18→34（Δ） | 末次 PC 18→34 | 末次打点距快照 34，秒 |
| --- | --- | --- | ---: | --- | --- | --- | ---: |
| LOAD | 274／7367 | 3／18351 | 18350 | 74732→77708 | 138083→138083（0） | 23→23 | 253.213 |
| LOAD | 275／3050 | 4／8128 | 8127 | 74720→77696 | 138083→138083（0） | 23→23 | 269.335 |
| LOAD | 276／19 | 5／871 | 865 | 74710→77686 | 138072→138072（0） | 14→14 | 293.339 |
| LOAD | 277／7911 | 6／19777 | 19776 | 74737→77713 | 138072→138083（11） | 14→23 | 244.086 |
| LOAD | 278／3063 | 7／8228 | 8227 | 74721→77697 | 138083→138083（0） | 23→23 | 269.585 |
| LOAD | 279／31 | 8／975 | 970 | 74711→77687 | 138072→138072（0） | 14→14 | 285.775 |
| LOAD | 280／5989 | 9／15073 | 15072 | 74724→77700 | 138083→138083（0） | 23→23 | 265.582 |
| STORE | 273／4550 | 3／11539 | 11538 | 43853→46226 | 138076→138076（0） | 14→14 | 268.808 |
| STORE | 274／1537 | 4／4646 | 4643 | 43843→46216 | 138076→138076（0） | 14→14 | 288.114 |
| STORE | 275／1398 | 5／4162 | 4161 | 43840→46213 | 138076→138076（0） | 14→14 | 288.704 |
| STORE | 276／17 | 6／847 | 846 | 43838→46211 | 138076→138157（81） | 14→80 | 2.782 |

`PATH_ACCOUNT` 在 IR 安全点跨过活动时间地标时输出 `progress`。每根在快照 18–34 **内部**恰有四条 `progress`，表中取同一 `segment` 的首末记录。快照边界无逐根 `PATH_ACCOUNT`，因此整窗的精确 IR／控制步差值和分项计时无法由这组记录恢复。`totals.steps` 在指令执行前累加，包含重试。`control_steps` 是当前帧的控制流步数。`cpu_ns` 来自线程 CPU 时钟。 [步数和打点](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor.rs#L2282) · [分账字段](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/path_account.rs#L317) · [线程 CPU](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/timing.rs#L33)

| Clause／task | segment | 原始首→末行 | 首→末 PC | 控制步（Δ） | IR 步首→末（Δ） | Δ 活动／线程 CPU，秒 | Δ 解释器／求解准备，秒 |
| --- | ---: | --- | --- | --- | --- | --- | --- |
| LOAD／274 | 287 | 74987→77219 | 61→73 | 15283（0） | 138862→138880（18） | 181.910／181.556 | 101.984／79.909 |
| LOAD／275 | 285 | 75541→77593 | 73→73 | 15283（0） | 138876→138882（6） | 170.663／170.339 | 94.671／75.981 |
| LOAD／276 | 282 | 75173→77222 | 73→73 | 15269（0） | 138796→138802（6） | 162.280／161.964 | 91.854／70.417 |
| LOAD／277 | 286 | 74988→77224 | 54→73 | 15283（0） | 138855→138880（25） | 192.415／192.036 | 108.069／84.329 |
| LOAD／278 | 288 | 74802→77591 | 69→73 | 15283（0） | 138870→138882（12） | 222.246／221.813 | 121.820／100.414 |
| LOAD／279 | 284 | 75357→77408 | 73→73 | 15269（0） | 138796→138802（6） | 163.883／163.549 | 92.250／71.625 |
| LOAD／280 | 283 | 74804→77595 | 69→73 | 15283（0） | 138870→138882（12） | 226.782／226.343 | 124.929／101.835 |
| STORE／273 | 279 | 43893→46112 | 69→73 | 15287（0） | 138918→138930（12） | 223.550／222.858 | 122.840／100.686 |
| STORE／274 | 278 | 44337→45820 | 73→73 | 15287（0） | 138924→138930（6） | 162.985／162.644 | 88.723／74.252 |
| STORE／275 | 280 | 44189→45818 | 73→73 | 15287（0） | 138924→138930（6） | 161.123／160.780 | 87.559／73.556 |
| STORE／276 | 277 | 44186→45671 | 73→73 | 15273（0） | 138844→138850（6） | 159.579／159.257 | 88.583／70.988 |

对每一行，`performed.checks`、`performed.calls`、`performed.ns`、`retained` 和 `rollbacks` 的增量都为 **0**。执行器分账中，求解准备包含表达式翻译、化简、遍历、定义登记、断言重放和原生作用域操作。其余五项中，SMT 为 0，每根剩下的合并、帧、事件、日志合计小于 0.024 秒，其中合并最多 0.000065 秒。这些时间属于表内子区间。例：LOAD task 276 在两次 `pt_walk:73` 记录之间用了 **161.964 CPU 秒**，只有 **6 个 IR 步**，没有控制步增量、已完成查询或回滚，`totals.pmp_rounds`保持 192。 [LOAD task 276 首末][l-example] [末行][l-example-end] · [互斥分类](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/region_cost.rs#L83) · [回滚计数定义](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/path_account.rs#L82)

### 求解、事务与细分计时

- **已返回的 Z3 调用。** 两端的全部 84 个 `merge_timing_site` 条目按站点与结果逐项相同，两场的 `merge_timing_summary.all_smt` 也不变。LOAD 全程累计截至窗口末端为 180 次 check／70.039748644 秒，模型求值 121 次／0.002305333 秒。STORE 为 120 次／16.548696364 秒，模型求值 77 次／0.000975118 秒。窗口内各根的这些已返回计数和用时均为 **0／0 秒**。已记录的耗时最大单次 check 是窗口前的 7.783911370／3.158394245 秒，末条 check 日志分别在该进程的 26.844／15.065 秒。窗口内 `probe_query_event` 只有 52／37 条 `task_restore`，该事件也会在嵌套执行恢复线程本地 SMT 统计时产生。 [LOAD 最后一次 check][l-check] · [STORE 最后一次 check][s-check] · [LOAD 摘要][l-34] · [STORE 摘要][s-34] · [逐 check 输出](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/z3_timeout.rs#L97)
- **尚未返回的 check。** 两份 `z3-observer.tsv` 第 57–109 行每约 5 秒采样，覆盖从观察器首行起约 280–540 秒。`pending` 每行都是 0，已返回原生 check 保持 180／120，原生耗时保持 70.035280758／16.546384082 秒。`progress.tsv` 第 7–11 行交叉印证，`active` 始终 7／4，`queued` 为 0。外部观察覆盖原生 check，完成数与返回事件合用可以排除跨窗口的极慢 check。 [LOAD 观察器][l-native] · [STORE 观察器][s-native] · [LOAD progress][l-progress] · [STORE progress][s-progress] · [观察器列解释](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/run-diag.py#L75)
- **`QueryScope`。** 对每根，所有实际 check scope 的已返回查询数／用时均为 **0／0 秒**，包括 `branch_feasibility`、`range_proof`、`boolean_proof`、`general`、`assertion`、`concretization`、`arm_close`、`arm_close_or_general`、`arm_error`、`exit_obligations`、`region_exit`、`terminal_model` 和 `unclassified`。逐 check 行没有 scope 字段，`region_progress.query_phases` 只在根退出且满足步数和回边条件时输出，本批两个日志均无 `region_progress` 行。能够另算的是全局 *延后* 项。LOAD 的第 88 行有 52 次 `branch_feasibility` 与 26 项 `range_obligation`。STORE 第 88 行有 29 次与 11 项，第 89 行另有 8 次 `branch_feasibility`。这些项由源码位置和用途累计，逐根分布及耗时未记录。 [LOAD 延后 18][l-defer18] [34][l-defer34] · [STORE 延后 18][s-defer18] [34][s-defer34] · [scope 更新及根输出](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/region_progress.rs#L195) · [延后计数](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/merge_diagnostics.rs#L766)
- **`translate_exp`、`simplify`、push／pop。** 逐轮成本计时已开启，只有根同名回边的 `round` 事件带 `costs.translate`、`costs.simplify`、`costs.native_scope` 和事务快照，窗口内没有这种事件。各根的两个独立计时及 Rust 保存点和原生 push／pop 次数都不可还原，表中 `SolverSetup` 是可读的合计。回滚在 `PATH_ACCOUNT` 子区间可量为 0，整窗无回滚计数端点。内存快照采到保存点深度 LOAD 各根 24→32（274、277 为 24→30，末端各自的采样年龄 44.68、33.45 秒），STORE 各根 24→32。这些是有年龄的深度样本。延后区域开了 `lazy_z3_scope`，暂存的臂条件可不调用原生 push。 [逐轮输出](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/region_progress.rs#L256) · [事务实现](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/transaction.rs#L348) · [LOAD 内存 18][l-mem18] [34][l-mem34] · [STORE 内存 18][s-mem18] [34][s-mem34]
- **长度枚举。** 执行器的 `symbolic_value_enumeration_summary` 在两端保持 LOAD 63 次进入／63 次完成／35 个结构候选，STORE 36／36／20。模型候选、枚举 check 和观察器的枚举耗时均为 0。此统计针对操作数具体化枚举，VPN 切片内部的有限域推导另走 `finite_domain`，其代入次数未打点。 [LOAD 枚举 18][l-enum18] [34][l-enum34] · [STORE 枚举 18][s-enum18] [34][s-enum34] · [有限域实现](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L351)

因此，**(a)** 只有少量 IR 进入和重试，不能解释持续时间。**(b)** 已完成和在途的原生 check 证据均排除。**(c)** 与 CPU、源码位置和分账一致，当前能定到切片的候选处理，暂无无界循环、汇合重编号或历史记录压缩占主导的证据。**(d)** 阻塞等待无法解释接近 100% 的线程 CPU，占 CPU 的分配或自旋仍需栈来区分。 [LOAD 分账例][l-example] · [STORE 分账例][s-example] · [历史栈](raw/satp-20261121/recheck-profile-baseline-300s/stack-240s.txt#L47)

## 从非叶判定到第四次 PTE 读取

下列 Sail 文件与 `git -C sail-riscv show 2edce019:model/<文件>` 的内容一致。IR 的 PC 从函数体首条指令按 0 计。 [冻结 IR 入口][ir-pt]

1. **第三层 `pt_walk@236`。** `read_pte` 返回后，`@167` 分派 `Err／Ok`，`@220` 处理无效或保留编码，合法侧更新 `global |= G`，再按 `R=W=X=0` 分非叶和叶。非叶侧经 `@535` 的 `level > 0` 检查，算出 `level-1`（含 `%i↔%i64` 转换），把第三层 PTE 的 PPN 作为下一层 `pt_base`，然后调用 `pt_walk`。零层指针返回无效，叶侧检查大页低位和权限后返回。父链的 `@236` 因递归侧未返回而留在途。 [Sail 非叶与递归](../../../../../sail-riscv/model/sys/vmem.sail#L111) · [非叶定义](../../../../../sail-riscv/model/sys/vmem_pte.sail#L68) · [IR 分岔][ir-236] · [IR 递归][ir-rec]
2. **第四层 `pt_walk:73`，形成 PTE 地址之前。** `(level+1)×vpn_i_size−1` 和 `level×vpn_i_size` 是 VPN 切片端点，宽度参数在 Sv32 为 10，在 Sv39／48／57 为 9。Sail 第 88 行的算术和整数转换通向 `zsubrange_bits`。`subrange_internal` 会推导端点取值，保留相关端点并推导 `high-low+1`，还要证明 `0 ≤ low ≤ high < VPN 位宽`。`project_finite_values` 将每个候选代入路径前缀中的断言再化简，联合检查 `combined_values` 也会对输入组合扫描前缀。Z3 在这里执行 `Z3_substitute`／`Z3_simplify`。旧探针在同一条 IR 上采到这两类栈，本场第 88 行新增的延后项与位置相符，首查这里。 [Sail VPN 和地址](../../../../../sail-riscv/model/sys/vmem.sail#L84) · [IR 切片及其前导算术][ir-slice] · [切片原语](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/primop.rs#L1785) · [单锚点投影](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L437) · [联合候选](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L157) · [旧联合检查栈](raw/satp-20261121/recheck-profile-baseline-300s/stack-285s.txt#L54)
3. **`read_pte` 可接受符号物理地址，且没有普通非对齐访问的拆分。** `pt_base @ vpn_i @ 0…0` 零扩展到 64 位。前一 PTE 的 PPN 和 VPN 可以保持符号，末尾的 2／3 个零保证对 4／8 字节自然对齐。`read_pte` 固定 `Load(Data)`、`Supervisor`，`aq/rl/res/meta` 均为 false，直接走 `mem_read_priv → mem_read_priv_meta → checked_mem_read`。`split_misaligned` 在外层访存的虚拟地址读写入口，PTE 读取链没有调用。PMA 仍有普通对齐与可读性判断。 [Sail PTE 读取](../../../../../sail-riscv/model/sys/vmem.sail#L50) · [Sail 虚拟访问拆分](../../../../../sail-riscv/model/sys/vmem_utils.sail#L158) · [Sail 物理读取封装](../../../../../sail-riscv/model/sys/mem.sail#L240) · [IR 读取入口][ir-pte] · [IR 地址及读入][ir-addr]
4. **物理读取先过 PMP，再过 PMA。** `phys_access_check` 以同一个地址和长度先调 `pmpCheck`，再调 `pmaCheck`，合成两者的错误。PMA 按完整地址区间匹配第一项，检查对齐与 LOAD 可读性。通过后才在 `checked_mem_read` 分派设备读取或普通 RAM 读取，RAM 调用 `sail_mem_read → read_mem`，Isla 可以保留符号地址和读事件。特殊具体区间重叠且可行时，Isla 才可能取一个模型地址，再查它是否唯一。这条路径及 PMA 都在第四次 PMP 入口之后。 [Sail PMA](../../../../../sail-riscv/model/sys/mem.sail#L75) · [区间匹配](../../../../../sail-riscv/model/sys/pma.sail#L107) · [物理检查及分派](../../../../../sail-riscv/model/sys/mem.sail#L169) · [IR PMP/PMA][ir-pmp] · [IR RAM/MMIO][ir-check] · [符号地址分派](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/memory.rs#L532) · [符号读事件](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/memory.rs#L1114)
5. **读长度和模型取值的条件。** 编译后的 `read_pte` 带 `n ∈ {4,8}` 的类型假设；`n = 2^log_pte_size_bytes`，确定分页模式后长度是具体值，合并不同模式时可以暂为符号整数。`read_mem_byte_count` 先尝试证明唯一值，仍为符号才返回 `SymbolicNatural` 供执行器重试和枚举。`proven_symbolic_i128` 先尝试有限域，普通可查询路径才可能走 `check_sat → Model::get_var → check_sat_with(sym != value)`。在延后区域，普通强制查询可在 FFI 以前返回内部 `Unknown`。本窗没有增长的模型求值、`model_or_general` 延后项或长度枚举，因此这条模型取值链缺少本窗耗时证据。 [IR 长度与读入][ir-addr] · [读取长度原语](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/primop.rs#L4827) · [唯一值证明](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/primop.rs#L1368) · [延后 check](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt.rs#L3767)

## 最小复测定义

先在 **`public-Super-Server`** 只采一场 LOAD，沿用 `ebd92a44` 的冻结二进制、IR、Z3 和 B-retry，保持 **`-T 64`、程序 400 秒、外限 480 秒**，逐路径仍为 `3600s`。历史 290 秒才进入共同时段，保留简报指定的同节点、同线程数和窗口可直接对上已有证据。选 LOAD 是因为七个长根都留在窗口，能在一轮里采到更多栈。到 400 秒向程序发 TERM，最多留 15 秒收尾，480 秒硬限覆盖采样器。同一节点从仓库根目录执行下方定义。 [历史实参][l-argv] · [既有同用户 ptrace 采样器](raw/satp-20261121/profile.py#L15)

第一次保持 `[execution_limits.path_merge.diagnostics]` 下 `progress = true`、`probe_round_cost = true`、`probe_query_timings = true` 和默认关闭的 `call_census`。保留 `--memory-stats`、`--merge-diagnostics detail`、`ISLA_PATH_ACCOUNT=1` 及外部观察器。GDB 每 5 秒尝试取一次栈，连续调试停顿可能拉长墙钟，样本记录实际时间并跳过错过的槽。机器的 `perf_event_paranoid=4`，使用现成父进程授权方式。若 GDB 反复在预算内取不到栈，按同一命令把 `STALL_SAMPLER` 设为 `eu-stack`。 [冻结配置](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/scenario-B-retry.toml#L284) · [精确 CLI 键](../../../../../.worktree/isla-ptwalk-bound-20261123/src/isarch/region_options.rs#L19)

```bash
REF="$PWD/.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600"
HELPER="$PWD/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/satp-20261121/profile.py"
RUN="$(mktemp -d "$PWD/.worktree/stall-window-load.XXXXXX")"
timeout --signal=KILL 480s python3 - "$REF" "$RUN" "$HELPER" <<'PY'
import os
from pathlib import Path
import resource
import runpy
import shlex
import subprocess
import sys
import time

reference, output, helper = map(Path, sys.argv[1:])
args = shlex.split((reference / "B-retry/argv.txt").read_text())
assert args.pop(0) == "env"
env = os.environ.copy()
while "=" in args[0]:
    key, value = args.pop(0).split("=", 1)
    env[key] = value
assert args[args.index("-T") + 1] == "64"
assert args[args.index("--timeout") + 1] == "3600s"
env["ISARCH_OBSERVER_PATH"] = str(output / "z3-observer.tsv")
allow_parent_to_trace = runpy.run_path(str(helper))["allow_parent_to_trace"]
_, hard_stack = resource.getrlimit(resource.RLIMIT_STACK)
resource.setrlimit(resource.RLIMIT_STACK, (64 * 1024**2, hard_stack))

with (output / "raw.log").open("x") as raw:
    child = subprocess.Popen(args, cwd=output, env=env, stdout=raw,
                             stderr=subprocess.STDOUT, preexec_fn=allow_parent_to_trace)
    start = time.monotonic()
    proc = Path(f"/proc/{child.pid}")
    reason = None

    def kib(path, key):
        return next((int(line.split()[1]) for line in path.read_text().splitlines()
                     if line.startswith(key)), 0)

    def wait_to(second):
        while child.poll() is None:
            try:
                if (kib(proc / "status", "VmRSS:") >= 64 * 1024**2
                        or kib(Path("/proc/meminfo"), "MemAvailable:") <= 18 * 1024**2):
                    return "memory_guard"
            except FileNotFoundError:
                return "child_exit"
            rest = start + second - time.monotonic()
            if rest <= 0:
                return None
            time.sleep(min(0.5, rest))
        return "child_exit"

    try:
        for second in range(270, 400, 5):
            if time.monotonic() > start + second:
                continue
            reason = wait_to(second)
            if reason:
                break
            if os.environ.get("STALL_SAMPLER") == "eu-stack":
                sample = ["eu-stack", "-p", str(child.pid), "-n", "24"]
            else:
                sample = ["gdb", "-nx", "-q", "-batch", "-iex", "set debuginfod enabled off",
                          "-p", str(child.pid), "-ex", "set pagination off", "-ex", "info threads",
                          "-ex", "thread apply all bt 24", "-ex", "detach"]
            with (output / f"stack-{second}s.txt").open("x") as stack:
                print(f"elapsed={time.monotonic() - start:.3f}s pid={child.pid}", file=stack)
                for thread in sorted((proc / "task").glob("*")):
                    try:
                        print(thread.name, (thread / "schedstat").read_text().strip(), file=stack)
                    except FileNotFoundError:
                        continue
                stack.flush()
                try:
                    result = subprocess.run(sample, stdout=stack, stderr=subprocess.STDOUT,
                                            timeout=min(8, start + 400 - time.monotonic()))
                    print(f"sampler_exit={result.returncode}", file=stack)
                except subprocess.TimeoutExpired:
                    print("sampler_timeout", file=stack)
        reason = reason or wait_to(400) or "program_limit"
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        (output / "exit.txt").write_text(f"{reason=} exit={child.returncode}\n")
PY
```

- **判读栈。** 在相邻样点跟踪同一 LWP 的 `schedstat` 首列（已在 CPU 运行的纳秒数）及栈。重复出现在 `subrange_internal → project_finite_values／combined_values → Z3_substitute／Z3_simplify`，且该 LWP 的 CPU 时间增长，即确认端点处理热点。若在 `Z3_solver_check*`、`Z3_solver_push/pop`、记录重编号、分配器或锁函数内，结合原生 check 的 pending、LWP CPU 及其调用者区分。冻结日志只给 Rust 线程号。需要把 LWP 精确对应到根时，在 `execute_start` 现有探针上同时记 `task`、`merge_diagnostics::root_attempt()` 和 Linux `gettid`。 [根探针入口](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/region_merge.rs#L723)
- **栈的粒度仍不足时才补点。** 首轮只给 `pt_walk:73` 的 `subrange_internal` 和 `pt_walk:162` 的 `read_pte` 调用加进入／退出事件，记录根、Linux TID、调用实例、PC、活动和线程 CPU、`project_finite_values` 的候选数与断言数，以及 `combined_values` 已处理的组合数。若要精确拆账，再在同一目标根发布现成 `region_cost` 的 `translate`／`simplify` 累计值，并在实际原生 push／pop 与 Rust 保存点创建／回滚各自前后累计次数、耗时。把当前操作的开始时间和已返回累计值交给诊断线程采，避免等到下一 IR 安全点。需要查询证据时给实际 check 入口和返回附 `QueryScope`、根和 TID，另标记 `ModelEval`。`call_census = true`（或 `--call-census true`）只在确认调用链时单开，它全局限 100,000 行且记录全部调用、参数和寄存器读，不能保证覆盖到停顿。 [现有逐轮分项](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/region_cost.rs#L28) · [调用 census 字段和上限](../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/stats/call_census.rs#L10)

本轮仅分析既有日志和冻结源码，并新建本报告。采样与埋点均为复测定义，未执行。

[l-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/metrics-load-600.json
[s-metrics]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/metrics-store-600.json
[l-18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L74794
[l-34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L77770
[s-18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L43886
[s-34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46259
[l-example]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L75173
[l-example-end]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L77222
[s-example]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L44186
[l-277]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L77713
[s-276]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46211
[l-fold]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L78056
[s-fold]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46352
[l-check]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L19768
[s-check]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L11537
[l-native]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/z3-observer.tsv#L57
[s-native]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/z3-observer.tsv#L57
[l-progress]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/progress.tsv#L7
[s-progress]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/progress.tsv#L7
[l-mem18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L74796
[l-mem34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L77772
[s-mem18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L43888
[s-mem34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46261
[l-defer18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L74621
[l-defer34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L77597
[s-defer18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L43749
[s-defer34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46122
[l-enum18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L74623
[l-enum34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L77599
[s-enum18]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L43751
[s-enum34]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/store-600/B-retry/raw.log#L46124
[l-argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/argv.txt
[ir-pt]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56608
[ir-236]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56845
[ir-rec]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L57144
[ir-slice]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56649
[ir-pte]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56593
[ir-addr]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56764
[ir-pmp]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L54309
[ir-check]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L54416
