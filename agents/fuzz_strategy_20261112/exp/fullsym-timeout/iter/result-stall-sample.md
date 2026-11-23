# 全符号 LOAD 长根栈采样

**主要耗时在 VPN 切片的有限域投影 `Solver::project_finite_values`。** 250–395 秒的 210 条活跃线程栈中，189 条（90.0%）指向该函数。其中 102 条正在把有限候选代入路径断言，84 条正在化简代入后的断言，3 条在同一投影链释放 AST。与历史停顿重叠的 290–395 秒仍有 135/154 条（87.7%）指向同一函数。此间原生 Z3 check 完成数始终为 180，在途数始终为 0。 [符号化分账][symbols] · [原生观察器][observer]

**本轮复现了第三次 PMP 之后的 `pt_walk:73` 停顿，并采到了其中一段。** 例如 task 276 在完成 192 轮 PMP 后，两条分账均位于 `pt_walk:73`。其间增加 45.021 个线程 CPU 秒，仅推进 2 个 IR 步，控制步和 check 数均未增长。历史约 244 秒的窗口也只推进少量 IR 步，包含同一 PC 的多次进入或重试。400 秒探针没有覆盖历史窗口的后半段，无法给出单次调用的完整耗时。 [本轮首条][account-first] · [末条][account-last] · [历史窗口](result-stall-window.md)

## 探针与回收

只执行了一场 LOAD。队列项为 `ptwalk-stall-sample-load-400-t64-20261123`，会话 `t1`，节点 `public-Super-Server`。`-T 64`、程序限时 400 秒、调度外限 480 秒，原命令的逐路径预算为 3600 秒。二进制为 Isla `ebd92a44` 工作树内自带调试符号的 `target/release/isarch`，沿用上一场 B-retry 的冻结 IR、TOML、Z3 和观察器。保留 `ISLA_PATH_ACCOUNT=1`、详细合并诊断、内存统计和逐轮／查询计时，`call_census` 关闭。任务级 RSS 限额 64 GiB 以临时文件加 rename 合并至 daemon 配置，worker 已应用。 [实际命令][argv] · [队列项][queue] · [任务资源策略][policy] · [冻结配置][config]

GDB 从 250.001 秒起每 5 秒采样，到 395.001 秒。按前一个间隔的 `schedstat` 首列增量选取 CPU 占比至少 20% 的线程，30 个采样点都选中同一组 7 个 LWP（4373–4379），均取到栈。首末采样间各线程推进约 139.55–139.59 个 CPU 秒，占 145 秒墙钟的约 96.3%。单次采集墙钟中位数 0.315 秒，最慢 0.365 秒，累计 9.462 秒，其中包含附加、回溯和退出开销。该值给出了采样扰动的上界，栈占比按线程样本计。采样点 RSS 最高 17.82 GiB。 [包装器][wrapper] · [逐点 CPU、时间与 RSS][sampling] · [汇总][aggregate]

`ptrace_scope=1`，沿用父进程授权，30 次附加均成功。机器无 `eu-stack`，包装器的备用工具为 LLDB，这次未触发备用。包装器在 400.000 秒给 isarch 发 TERM，402.668 秒收回退出状态 `-15`。scheduler 在 402.943 秒记录 `finished`、返回码 0、`execution_confirmed=true`。采样器与被采样进程均已退出。调度成功表示采样完整收尾，完整 LOAD DAG 仍待验。 [退出记录][exit] · [scheduler 证据][job]

## 栈占比与源码调用链

| Isla 调用归属 | 250–395 秒（210 条） | 290–395 秒（154 条） |
| --- | ---: | ---: |
| `project_finite_values → substitute → Z3_substitute` | 102（48.6%） | 74（48.1%） |
| `project_finite_values → structural_bool → simplify → Z3_simplify` | 84（40.0%） | 58（37.7%） |
| `project_finite_values` 内的 AST 释放 | 3（1.4%） | 3（1.9%） |
| `finite_domain_predicate → combined_values`，含 AST 释放 | 8（3.8%） | 8（5.2%） |
| `bound`、`resolve` 等有限上界推导 | 10（4.8%） | 8（5.2%） |
| 内存诊断／调用归属未确认 | 3（1.4%） | 3（1.9%） |

以更靠后 355–395 秒的 63 条栈再核对，单锚点投影占 52 条（82.5%），联合有限域占 3 条（4.8%）。原生函数在 290–395 秒的全栈出现频率为 `Z3_substitute` 76/154（49.4%）、`Z3_simplify` 64/154（41.6%），包含两条有限域入口和 1 条未确定 Rust 调用者的化简。 [逐线程符号化][symbolized] · [各窗口汇总][symbols]

**按栈顶开始的前 8 帧归并**，290–395 秒共有 56 组。下表列频次最高的 5 组，箭头从栈顶指向调用者，`?` 表示 GDB 未解析的帧。完整表包含 250 秒起和 290 秒起两套窗口。 [前 8 帧完整聚合][aggregate]

| 前 8 帧（省略模板参数） | 条数／占比 |
| --- | ---: |
| `_Map_base::operator[] ← expr_safe_replace::operator() ← Z3_substitute ← ? × 5` | 23／14.9% |
| `tcache_put_n ← tcache_put ← _int_malloc ← __libc_malloc2 ← operator new ← _Map_base::operator[] ← expr_safe_replace::operator() ← Z3_substitute` | 14／9.1% |
| `rewriter_tpl::operator() ← th_rewriter::operator() ← simplify ← Z3_simplify ← ? × 4` | 9／5.8% |
| `Z3_substitute ← ? × 7` | 9／5.8% |
| `_Hashtable::_M_insert_unique_node ← _Map_base::operator[] ← expr_safe_replace::operator() ← Z3_substitute ← ? × 4` | 8／5.2% |

冻结命令显式通过 `ld-linux` 启动，GDB 加载了 Z3 符号，进入 Isla 后的原生回溯有缺口。用同一进程的映射减去 ELF 加载基址，从带符号的二进制用 `addr2line -aCfi` 读回调用地址及内联帧。非顶帧以返回地址减 1 定位，并用反汇编抽查实际调用指令。例如代入路径的返回地址 `0x83bf88` 紧跟 `Z3_substitute` 的调用，`0x663c38` 紧跟投影内对代入方法的调用。化简路径的 `0x83e800`、`0x83fdb0` 和 `0x663c5d` 对应连续的源码调用关系。表中 Rust 归属使用这些重复出现的调用地址，缺失帧保留为未知。GDB 当场没有完整恢复到外层解释器帧，所以最外层 PC 由本轮路径分账、冻结 IR 与源码对齐，历史验证栈提供独立佐证。 [示例采样][stack] · [内存映射][maps] · [符号化脚本][symbolizer] · [历史完整栈](raw/satp-20261121/recheck-profile-baseline-300s/stack-285s.txt#L54)

### 从调用者到热点

1. **单锚点投影。** `pt_walk:73` 的 `zsubrange_bits` → `primop::subrange` → `subrange_internal` → `Solver::finite_domain` → `project_finite_values`。投影对每个候选扫路径前缀。代入支路由 `finite_domain.rs:469` 进入 `Ast::substitute`（191）、`Ast::substitute_many`（201）和 Z3 的 `expr_safe_replace`。化简支路由 `finite_domain.rs:471` 进入 `Ast::structural_bool`（`no_smt.rs:142`，146 调化简）和 `Ast::simplify`（`smt.rs:1318` 调 `Z3_simplify`）。两支分别可见 AST 哈希表访问、分配，以及位向量重写和重写缓存访问。 [IR][ir] · [切片入口][primop] · [有限域入口][finite] · [投影循环][project] · [代入][substitute] · [判定][structural] · [化简][simplify]
2. **联合边界证明。** `subrange_internal` 在独立上界不足以证明端点合法时，由 `primop.rs:1851` 调 `finite_domain_predicate`（`finite_domain.rs:329`），进入 `combined_values`（`arithmetic.rs:157`）。它在同一输入赋值下检查两端点，在 215 行代入路径断言，220、241 行化简。此入口占比明显较小。 [边界调用][range] · [联合谓词][predicate] · [联合枚举与代入][combined]
3. **长度重试。** `executor/symbolic_length.rs:201` 在原语返回 `SymbolicLength` 后处理联合切片长度，并经 `fork_symbolic_value` 处理具体候选。观测窗口的枚举计数始终为 63 次进入／63 次完成，35 个结构候选、0 个模型候选。长时间段主要是原语内部的有限域处理。 [重试][retry] · [候选入口][fork] · [本轮枚举计数][enum-last]

## 为什么一条切片耗时这么长

`level` 是符号值，两端点分别是 `(level+1)×vpn_i_size−1` 和 `level×vpn_i_size`，值相关。延后查询的区域先推导 `high`、`low` 的有限域来决定是否保留相关端点，再推导 `high-low+1`。当宽度为单值时，现行代码又进入 `concretize_proven_i128`，其中 `proven_symbolic_i128` 会再次取同一个宽度的有限域。随后独立上界判定还可能再次取两端点的有限域。每轮 `project_finite_values` 会重新翻译前缀断言，并逐个候选代入。即使代入没有改变某条断言，`structural_bool` 仍可能化简它，以判断残余约束和能否复用已有见证。这样，同一条 IR 在推进之前就会做多轮前缀处理。 [Sail 切片][sail] · [原语多次取域][primop] · [唯一值推导][proven] · [逐断言投影][project]

- **规模与共享。** 本轮没有测量单根的断言数、触达的唯一 AST 节点数或展开后的树节点数。线程栈显示原生代入和化简反复经过 AST 哈希表、分配器和重写缓存。Rust 的 `translate_exp` 递归遍历当前 `Exp`，遇 `Var` 取现成 `ConstBinding::ast`。同一绑定首次化简后保留 AST，符号引用可以共享原生节点。`combined_values` 建图时按 `Sym` 复用节点，`evaluate` 也在每次求值内按节点缓存，只走选定的 ITE 值臂。另一方面，Rust 的 `bound` 和 `value_bound` 递归下探，缺少针对当前目标及极性的子结果缓存，可能反复遍历共享定义。这次捕捉到 10 条上界推导栈，主要样本仍在原生投影。现有数据没有显示主热点在把整个 DAG 展开成树。 [翻译][translate] · [绑定缓存][binding] · [建图／求值][graph] · [递归上界][bounds]
- **增长原因。** 单锚点投影的主要工作量近似为各调用的「尝试的锚点 × 候选 × 前缀断言 × 该断言代入和化简的成本」，另有提前拒绝和共享带来的折减。长根已执行 3 次 PMP 检查，每次扫描 64 轮，本轮观测与反复扫描累积路径前缀吻合。联合有限域在多个互相独立的活跃输入同时需要赋值时，组合数理论上可按各输入候选数的乘积增长。此处没有测到实际组合数，也没有输入规模对照，无法判断 LOAD 的实际增长是否指数。 [三次 PMP 分账][account-last] · [投影实现][project] · [联合组合回溯][combo-loop]
- **`level` 的 ITE。** 源码确认同一切片会重复请求端点和宽度域，且取域会沿符号定义和 ITE 查找候选。没有记录这个 `level` 的实际 ITE 深度、同一子式的访问次数、各次候选数或耗时。因而可以定位重复的有限域工作，尚不能把历史约 250 秒进一步归到反复展开某一条 `level` ITE 链。 [定义和候选搜索][finite] · [相关端点][primop] · [历史时间窗](result-stall-window.md)

## 最小修改意见

先在一次 `subrange_internal` 内复用同一有效路径前缀下的 `high`、`low`、`width` 域。优先让已得到单值宽度的流程消费已有域，保留原先的有符号转换、前缀可行性与 `Known`／`Bounded` 区分。遇到新增约束、臂切换、回滚或符号重绑时作废复用的结果。这个范围能消除源码已确认的同一原语内重复求域。 [重复调用][primop] · [前缀失效规则][prefix] · [单值转换与可行性][proven]

若单轮投影仍占主导，再对同一前缀内的断言翻译和按 AST 节点的访问做局部记忆化。优先考虑复用原生断言 AST，以及缓存断言与锚点间的依赖。已知代入不改变的断言可以复用结构化简结果，它对矛盾、精确性和见证复用的贡献仍要保留。给 `bound` 增加按节点、目标、极性的记忆化，以及优化联合组合枚举，都可以等对应计数和采样占比支持后再评估。当前报告只给修改意见。若后续需要完整外层动态栈，可让包装器在附加时为 GDB 显式登记 Isla 的加载基址，或直接启动 ELF 并显式传入同一 Z3 库路径。 [投影语义][project] · [上界递归][bounds] · [联合处理][combined]

[argv]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/argv.txt
[queue]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/queue-entry.json
[policy]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/scheduler-resource-policy.json
[wrapper]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/sample-load.py
[sampling]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/sampling.jsonl
[aggregate]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/aggregate.json
[symbolizer]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/symbolize.py
[symbolized]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/symbolized.jsonl
[symbols]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/symbolized-summary.json
[stack]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/stack-250s.txt#L16
[maps]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/proc-maps.txt
[observer]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/z3-observer.tsv#L51
[exit]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/exit.json
[job]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/scheduler-result.json
[account-first]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/raw.log#L75435
[account-last]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/raw.log#L75998
[enum-last]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/raw.log#L76184
[config]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/scenario-B-retry.toml#L284
[ir]: ../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/rv64d.ir#L56682
[sail]: ../../../../../sail-riscv/model/sys/vmem.sail#L88
[primop]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/primop.rs#L1785
[range]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/primop.rs#L1850
[proven]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/primop.rs#L1368
[finite]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L351
[project]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L437
[substitute]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L190
[bounds]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L113
[predicate]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain.rs#L329
[structural]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/no_smt.rs#L142
[simplify]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt.rs#L1310
[translate]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt.rs#L2879
[binding]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/const_binding.rs#L19
[combined]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L157
[graph]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L30
[combo-loop]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L266
[prefix]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/smt/finite_domain/prefix_index.rs#L59
[retry]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/symbolic_length.rs#L199
[fork]: ../../../../../.worktree/isla-ptwalk-bound-20261123/isla-lib/src/executor/symbolic_length.rs#L621
