# STORE 长根复测与 LOAD 的 CLINT 宽度转换

**LOAD 七个原始长根均在 732 秒内汇合。五个后继全部越过 CLINT 宽度检查，随后在 RAM 读取字节数的联合有限域推导上停住。** 到 1800 秒仍为 11 条已认证正常终态，未发布完整 LOAD DAG。基线 STORE 的四个原始长根全部在 550 秒内汇合。[LOAD 终态和末窗采样](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/evidence.json) · [STORE 逐根结果](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/final.json)

## STORE 基线

四个原始 `translateAddrWithPBMT@13` 根各通过 163 项出口义务，出口可行性检查均返回 Sat，提交期间每根完成 427 次查询。下表各时刻均为从进程启动计的墙钟秒数。日志每约 0.5 秒记录一次字节位置，表中区间是包含事件的两次记录，并向外取整到百分之一秒。[逐根事件和原始行号](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/final.json)

| task／attempt | 第五次 PMP 首折叠 | 出口义务验证完成 | 提交耗时 | 根成功汇合 |
| --- | ---: | ---: | ---: | ---: |
| 273／7430 | 47.11–47.62 | 406.37–406.88 | 142.59 | 548.88–549.39 |
| 274／1724 | 40.61–41.12 | 397.87–398.38 | 108.18 | 506.33–506.84 |
| 275／1692 | 40.11–40.62 | 405.37–405.88 | 126.11 | 531.88–532.39 |
| 276／17 | 33.81–34.32 | 362.31–362.82 | 91.00 | 453.31–453.82 |

600 秒内共有 30,606 个区域结束，四根之后尚未记录新的 PMP 首折叠或已认证终态。全场 77 条活跃栈中，45 条在有限域推导，17 条在原生可满足性检查，8 条在错误叶增量回放，4 条在其他检查点回放。有限域中有 15 条落在联合推导。450–570 秒的 21 条栈里，原生检查已有 17 条，其余 4 条在错误叶增量回放。最后一轮 5 条全在原生检查。未发布 STORE DAG，峰值 RSS 为 5.66 GiB。[采样聚合](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/evidence.json) · [内联调用栈](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/decoded-stacks.jsonl)

## LOAD 旧实现与修复

上一轮长窗 1650–1770 秒的 25 条栈，都从 `i128_to_i64` 的范围检查进入 `combined_values → Rewrites::narrow`，其中 13 条停在 `Z3_substitute`，12 条停在 `Z3_simplify`。五个在途任务的父链均为 `vmem_read_addr@149 → checked_mem_read@6 → within_clint@17`。冻结 IR 的第 17 条是区域入口分支。分支内的第 23 条把访问宽度从 i64 符号扩展为 128 位，第 25 条取恒等值，第 26 条又把它转回 i64。真正发起值域推导的是第 26 条，源码范围为文件 65 的第 31 行第 16–26 列。[旧末窗调用栈](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/decoded-stacks.jsonl) · [旧在途区域](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/late-stacks.json) · [冻结 IR](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L51152)

原实现先求窄化操作数的精确有限域。联合推导沿 ITE 展开实际选中的臂，把每组输入赋值分别代入前缀断言和活动守卫；发现矛盾时可提前结束该组合。改写缓存按整组替换和断言 AST 查找。不同线程上的求解器各自持有 AST 与缓存。[联合推导](../../../../../.worktree/isla-within-clint-20261123/isla-lib/src/smt/finite_domain/arithmetic.rs#L311) · [改写缓存](../../../../../.worktree/isla-within-clint-20261123/isla-lib/src/smt/finite_domain/rewrites.rs#L107)

候选先查这个 128 位操作数的原始定义，沿符号别名找到 `SignExtend(64, x)` 就能确定 `x` 恰有 64 位，窄回 i64 一定可表示。转换仍生成原来的低 64 位提取。已有前缀索引仅在绑定可用时提供这个证明；其他定义继续走原有的有限域、结构范围和溢出守卫。这将改动限制在有符号往返转换，无需调整所有调用者共用的联合枚举或跨线程复用缓存。[范围检查](../../../../../.worktree/isla-within-clint-20261123/isla-lib/src/primop.rs#L434) · [原始定义识别](../../../../../.worktree/isla-within-clint-20261123/isla-lib/src/smt/finite_domain.rs#L439)

## 新旧等价与测试

往返夹具经过两个布尔选择、带约束的 64 位宽度和实际原语入口。旧实现做 4 次上界搜索、19 次化简，结果与原输入相等；要求搜索为零的断言先失败。候选做 0 次上界搜索、1 次化简，转换过程的原生查询为 0。单独向 Z3 断言“结果与输入不同”返回 Unsat。[红测](../../../../../.worktree/isla-within-clint-20261123/artifacts/red.log) · [修复后计数](../../../../../.worktree/isla-within-clint-20261123/artifacts/roundtrip-green.log)

给基线和候选分别编译同一组对照输入，比较返回的完整守卫，以及实际转换结果、溢出或要求分叉的行为。11 种输入分别启用和关闭有限域，22 项逐一相同。覆盖符号扩展、别名、零扩展、65 位有符号输入、正负越界、混合可表示值、自由输入、符号重绑与回滚。成功返回的符号值均另经 Z3 验证等于原输入的低 64 位。[22 项对照](../../../../../.worktree/isla-within-clint-20261123/artifacts/comparison.txt) · [基线](../../../../../.worktree/isla-within-clint-20261123/artifacts/compare-base.log) · [候选](../../../../../.worktree/isla-within-clint-20261123/artifacts/compare-candidate.log) · [夹具](../../../../../.worktree/isla-within-clint-20261123/artifacts/compare-test.rs)

两项新增测试单独均通过。已有的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 在本轮改代码之前、修改之后和修改后的单独运行中都未通过。它在调用窄化原语之前就要求 `finite_domain(previous_level)` 为 `Known`，基线已不满足该断言。因此整个 `i128_to_i64_` 筛选并非全绿。[新范围用例](../../../../../.worktree/isla-within-clint-20261123/artifacts/ranges-green.log) · [改动前](../../../../../.worktree/isla-within-clint-20261123/artifacts/red.log) · [改动后](../../../../../.worktree/isla-within-clint-20261123/artifacts/green.log) · [单独复验](../../../../../.worktree/isla-within-clint-20261123/artifacts/known-isolated.log)

## 真实宽度与重复推导

上一轮末快照中，五个 `within_clint@17` 尝试已各自在途 167.84–362.51 秒。本轮该站点累计成功 84 次，含诊断在内单次最长 77.80 毫秒。对源码第 31 行的全部 14 次符号窄化，原始定义均为 `SignExtend(64, Var(width))`。只计查定义的证明步骤，14 次各耗时不足 1 微秒。候选另行遍历旧选择图并计数，共用 0.664 线程秒。下表按本轮 task 对齐，各时刻从进程启动计算。[旧在途时长](../../../../../.worktree/isla-errleaf-replay-20261123/artifacts/extended/late-stacks.json) · [本轮全量逐次测量](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/widths.json) · [已结束调用计时](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/evidence.json)

| task | 第五次 PMP 首折叠（秒） | 原始根成功（秒） | 后继 PMP 首折叠（秒） | 两次 CLINT 窄化观测时刻（秒） | 输入组合／不同宽度 | 普通断言中含锚点 |
| ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 274 | 76.88 | 711.84 | 852.83 | 1531.32、1531.32 | 100／65 | 180／943 |
| 275 | 58.84 | 720.87 | 882.33 | 1432.33、1432.84 | 100／65 | 179／942 |
| 276 | 45.33 | 612.32 | 774.89 | 797.38、797.38 | 4／4 | 96／860 |
| 277 | 69.38 | 714.34 | 848.33 | 1569.87、1569.87 | 100／65 | 180／943 |
| 278 | 58.34 | 703.33 | 843.82 | 1479.32、1479.32 | 100／65 | 179／942 |
| 279 | 47.83 | 611.82 | 745.89 | 770.39、770.39 | 4／4 | 96／860 |
| 280 | 68.88 | 731.88 | 867.35 | 1436.34、1436.34 | 100／65 | 179／942 |

表中时刻取包含事件的采样区间右端，两次窄化可能落在同一个半秒区间内。五个旧阻塞任务各有 97 个输入，其中一个有 4 个选择，另外 96 个各有两个选择。沿 ITE 只展开当前取值臂，完整访问 100 组赋值，得到 65 个不同的 64 位模式，包括 0 和每个单独置位的模式。这是代入路径断言之前的候选规模。每组最多面对 942–943 条普通断言，加上 3 或 4 个活动守卫。普通断言中 179–180 条的翻译后 Z3 DAG 含有至少一个输入锚点，活动守卫中分别为 2／3、3／4。以 task 275 第一次为例，旧循环最多访问 100 × 945 条前缀条件，实际访问会受矛盾提前退出和改写缓存影响。其余两个 task 的宽度仅有 1、2、4、8 四种。[候选全集和断言计数](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/evidence.json) · [临时测量补丁](../../../../../.worktree/isla-within-clint-20261123/artifacts/census.patch)

每个 task 的两次调用都引用同一宽度源符号，第二次产生新窄化操作数，普通断言总数相同，活动守卫从 3 个变为 4 个。例如 task 275 两次均引用 `v661`，窄化操作数分别为 `v51689` 和 `v51698`。14 次在当前前缀的精确域缓存都未命中。相同宽度被反复请求，调用键与活动前缀已有变化。旧版实际耗时由末窗栈确认，窗口结束时仍在处理各自的当前调用；第二次请求及其规模是在修复后到达该位置实测的。[逐次前缀、符号和缓存](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/widths.json)

## LOAD 截止状态与新阻塞

最后完整快照中，72,087 个区域已结束，15 个仍在途。运行时已提交 16 个任务、完成 11 个。峰值 RSS 11.95／64 GiB。终态类别全部为 `normal / checked`。每个原始根提交期间有 427 次检查，均无超时。根尝试共 40 次成功、7 次分开继续、2 次拒绝。两次拒绝来自 task 276、279 的后继 `set_X`，原因为 `unknown_deferred_mode`。完整 DAG 的错误和未完成路径总数仍无最终清单可核对。[运行时快照](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/evidence.json) · [根结局](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/final.json)

全窗 385 条活跃线程栈中，181 条在有限域，143 条在原生可满足性检查，24 条在错误叶增量回放。末窗 1650、1680、1710、1740、1770 秒，每次五条活跃线程栈，25／25 条均进入 `read_mem → read_mem_byte_count → concretize_proven_i128 → proven_symbolic_i128 → finite_domain → combined_values`。在途父链已经到 `vmem_read_addr@149 → checked_mem_read@6 → checked_mem_read@13` 的普通 RAM 读取臂。快照最后登记的 IR 指令是 `mem_read_request_is_exclusive@5`；原生栈把正在花时间的工作定位到读内存原语第 4 个参数的字节数。该参数决定读结果位宽，执行器要先判断它是否有唯一可行值，仍需计算联合有限域。其中 13 条在 Z3 化简，12 条在 Z3 代入。读取操作需要确定具体字节数，CLINT 处关于 i64 可表示性的证明只给出了范围。[末窗内联栈](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/decoded-stacks.jsonl) · [RAM 读取分支](../../../../../.worktree/isla-ptwalk-bound-20261123/artifacts-combined-probe-20261123/load-600/rv64d.ir#L54437) · [读字节数](../../../../../.worktree/isla-within-clint-20261123/isla-lib/src/primop.rs#L4834) · [唯一值判定](../../../../../.worktree/isla-within-clint-20261123/isla-lib/src/primop.rs#L1371)

## 实验版本与收尾

STORE 使用启动时的 isarch HEAD `42ded6f16020209d45fa35ba9b97a36b6fda1d86`，LOAD 使用同一基线上的候选加临时计数。分支 `perf/within-clint-20261123`。两场依次经 scheduler 固定到 `public-Super-Server`，各自使用冻结的 B-retry 配置、RV64 IR、`-T 64` 和 64 GiB RSS 限额。逐路径限时 3600 秒，整场程序限时分别为 600、1800 秒，scheduler 外限为 660、1860 秒。从第 30 秒起每 30 秒用 GDB 采活跃线程，按本场 ELF 与 DWARF 内联帧归类。[STORE 实参](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/argv.txt) · [LOAD 实参](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/argv.txt) · [STORE 资源策略](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/scheduler-resource-policy.json) · [LOAD 资源策略](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/scheduler-resource-policy.json)

两场均以程序限时收尾，STORE 在 600.92 秒回收、LOAD 在 1802.02 秒回收。GDB 分别成功 19／19、59／59 次。两条队列项均已完成，子进程和调度进程组均已回收。临时计数已撤下，产品源码通过 `cargo fmt --all -- --check`、`git diff --check` 和 release 构建。另以无计数的 release 运行 `make solve-MRET`，使用同一 IR、默认 MRET 配置、T32、逐路径 30 秒、外限 60 秒，2.84 秒完成探索并产出 2 条用例。工作树保留未提交修改。[MRET 输出](../../../../../.worktree/isla-within-clint-20261123/output/log/MRET.log) · [STORE 调度](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/scheduler-result.json) · [STORE 回收](../../../../../.worktree/isla-within-clint-20261123/artifacts/store/audit.json) · [LOAD 调度](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/scheduler-result.json) · [LOAD 回收](../../../../../.worktree/isla-within-clint-20261123/artifacts/load/audit.json) · [产品构建](../../../../../.worktree/isla-within-clint-20261123/artifacts/clean-build.log)
