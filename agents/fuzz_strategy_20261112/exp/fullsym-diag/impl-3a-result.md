# 第 3a 块：诊断落盘完成，全符号 LOAD 的直接不兼容失败 99.01% 是缺臂槽

**本块已完成，未提交、未合并。** 新程序沿用 15 秒节奏输出槽摘要；355 秒的全符号 LOAD 留下 **23 组周期摘要和 1 组 TERM 摘要**。6 项相关测试通过，一次 release 增量构建通过。运行 355.881 秒、退出 124，探索仍未完成，不能称全符号 LOAD 通过或已提速。

**(a) 主要形态仍是只在一臂出现的临时变量：直接记录的 `incompatible_state` 中，5405／5459＝99.01% 为 `missing_arm`。** 热点是 `pmaCheck` 的 `$3` 和 `clint_load` 的 `$59`。这两种槽在各自汇合点后均不再读取。包含向外传播的旧拒绝表也有至少 13603／13684＝99.41% 可以对应到这些缺臂位置；未列出的 27 次保留未知，不把传播当成新的槽根因。

**(b) 下一块应先统一“已证明为常量的分支”和活跃性分析使用的控制流图，再讨论扩大死亡局部槽的删除范围。** 本批缺臂槽全部 `base_present=false`，但 `drop_eligible=false`；只取消“入口已有槽不删除”的限制，不能解决这些主要拒绝。现有分析在区域图里剪掉不可达打印边，却在活跃性及额外出口中保留它们，重新把已经不可达的槽使用带了回来。下文只给方案，本轮没有实施。

## 实施与验证

指定工作树为 `.worktree/isla-genmerge-20261114/`，HEAD 为 `31a36d2f10ca6a52d2e380640075f35ecadc91d5`，叠加既有 dirty 与第 1、2 块增量。本轮先保存三份原文件，再只修改：

- `isla-lib/src/executor/stats/merge_diagnostics.rs`：周期／信号输出、累计快照编号及触发原因；汇总键补充原拒绝 `reason`。
- `isla-lib/src/executor/stats/merge_diagnostics_tests.rs`：子进程隔离测试周期输出、关闭无输出、TERM 后仍按信号退出。
- `src/isarch/exec.rs`：原有统计快照线程接入统一报告器，正常退出回收线程。诊断开启而 `ISLA_STATS` 关闭时仍输出诊断。

诊断开启时复用快照线程，每 100 毫秒最多检查一次终止标志；信号处理器只写原子标志，不加锁、不做 JSON 或 IO。普通线程输出并 flush 后恢复原动作、重新投递信号。正常收尾仍输出 `trigger=final`。每组键和总表带同一个 `snapshot`；总表是完整组标记，计数不清空，解析不得跨组累加。

关闭时不初始化诊断计数、不注册信号、不做诊断轮询或诊断锁操作；两种统计均关闭时不创建报告线程。既有执行热路径未新增工作；若单独开启 `ISLA_STATS`，仍按 15 秒输出旧统计。生产新增代码无模型、架构、函数或寄存器名称硬编码。既有 4096 键／1024 字节键及细节限额保留。

TERM 落盘是尽力行为：线程调度、锁或输出阻塞仍可能影响收尾，SIGKILL 无法处理。本次实际在 TERM 后成功补写，并保持外层 timeout 的 124 状态；没有用信号处理器强行获取诊断锁。

| 验证 | 命令与结果 |
| --- | --- |
| TDD 红灯 | 先加入测试，`cargo test -p isla-lib --lib merge_diagnostics --no-run -j 8` 因缺少 `SnapshotReporter` 失败，见 [红灯日志][red] |
| 定向测试 | 同命令编译后，直接运行生成的测试程序，过滤 `merge_diagnostics --test-threads=1`；**6 passed**，0 failed，0 ignored，0.85 秒，包含原第 1 块 3 项测试；[命令][tests-cmd]／[日志][tests] |
| 格式 | 执行 `cargo fmt --all`；两份继承文件的纯格式变化逐字还原，[清单][fmt]；`git diff --check` 通过 |
| release | `cargo build --release --bin isarch --features smt-thread-interrupt -j 8`，本轮只执行一次，通过，1 分 06 秒；[命令及环境][build-cmd]／[日志][build] |
| 本次增量审阅 | 只审三件文件的独立补丁：检查信号路径、开关、锁、累计计数与线程回收，未发现致命问题；未审继承代码，未跑全库测试 |

构建使用既有官方 Z3 路径。测试首次通过显式 loader 启动，导致子测试的 `current_exe()` 指向 loader，两项子进程测试启动失败；改为用同一运行库环境直接执行测试程序后全部通过。该次失败属于测试启动方式，没有据此修改生产逻辑或追加 release 构建。

独立增量为 [implementation.patch][patch]，以进入本轮时保存的 dirty 原文件为基线，不包含第 1、2 块或其他继承增量。原文件保存在 `impl-3a-evidence/baseline-source/`。代码与证据留在指定树，本文是根仓唯一新增交付文档；按本轮窄范围未改其他话题或全仓状态表。

## 唯一一次全符号 LOAD

沿用第 2c 块的 `fullsym_load` task／bench、`exp/cache/inputs/rv64d.ir` 和 `inputs/fullsym.toml`。T32、path merging、default、DAG-only、双格式缓存、`--merge-diagnostics summary`，没有固定指令或前态，也没有内部执行限制。环境为 `ISLA_STATS=1`、`RUST_MIN_STACK=67108864`，官方运行库与 loader 沿用第 2c 块。

外层为 `timeout --signal=TERM --kill-after=5s 355s`。本机前台，不走 scheduler；只有一个 payload，没有追加对照、消融或重跑。时间为 2026-11-14 本机 14:32:48–14:38:44。load average 从 60.42／62.27／76.97 变为 98.46／86.38／83.11；这是整机观测，不能据此计算性能收益。

以下分布全部选用**最后完整周期摘要 snapshot=22**，按简报不改用更晚的信号摘要。

| 指标 | 结果 |
| --- | ---: |
| 周期摘要／TERM 摘要 | 23／1 |
| 周期摘要直接根因数／传播数 | 5750／8225 |
| 末周期键数／other／oversized | 6／0／0 |
| 旧统计：区域尝试／成功／拒绝／在途 | 100809／83056／17699／54 |
| 旧统计：普通 fork | 8001 |
| TERM 摘要直接根因／传播（仅证实补写） | 5851／8364 |
| 整份日志最终收集的 normal／sail_exception | 5154／237 |
| 完整 DAG | 未取得；没有 manifest，不能填未完成／遗漏为 0 |

周期槽摘要、随后的旧统计分别加锁读取，并非原子截面。在途只按同一份旧 merge 统计相减。最终终态来自更晚的整份日志；模型异常终态不是执行器崩溃。日志未发现 panic 或执行／SMT 超时报错；外层 124 表示预算用尽。

旧统计中的拒绝分布：

| 拒绝类别 | 次数 | 占全部 17699 次拒绝 | 是否有两臂失败槽 |
| --- | ---: | ---: | --- |
| `incompatible_state` | 13684 | 77.32% | 直接槽根因 5459 次，其余含传播 |
| `region_escaped` | 2233 | 12.62% | 在执行臂边界拒绝，没有两臂槽，不能填成 missing_arm |
| `state_effect` | 1491 | 8.42% | 在效应检查处拒绝，没有两臂槽 |
| `union_payload` | 291 | 1.64% | `$13`，均为原始初始化形态差异 |

### 失败槽／两臂形态前 10

本次只有 **6 个汇总键，全部列出，不补造第 7–10 项**。占比的分母为 5750 次直接根因，传播另计。`Missing` 表示槽不存在；`Uninit` 表示槽存在但尚未初始化。

| 排名 | 位置／槽 | 原始左臂 → 右臂 | 差异类别／拒绝 | 次数 | 占直接根因 |
| --- | --- | --- | --- | ---: | ---: |
| 1 | `pmaCheck@3`，vars `$3`，PMA | Init Struct → Missing | missing_arm／incompatible_state | 2511 | 43.67% |
| 2 | `clint_load@128`，vars `$59`，Unit | Missing → Init Unit | missing_arm／incompatible_state | 1897 | 32.99% |
| 3 | `clint_load@146`，vars `$59`，Unit | Missing → Init Unit | missing_arm／incompatible_state | 811 | 14.10% |
| 4 | `pt_walk@345`，vars `$13`，result | Uninit → Init SymbolicCtor | init_mismatch／union_payload | 291 | 5.06% |
| 5 | `clint_load@74`，vars `$59`，Unit | Missing → Init Unit | missing_arm／incompatible_state | 186 | 3.23% |
| 6 | `satp_mode_width_forwards@11`，vars `return`，I64 | Init I64/BV64 → Init I64/BV64 | concrete_required／incompatible_state | 54 | 0.94% |

按差异类别汇总，missing_arm 为 5405／5750＝94.00%，init_mismatch 为 291／5750＝5.06%，concrete_required 为 54／5750＝0.94%。**仅以直接 incompatible_state 为分母**，分别为 missing_arm 99.01%、concrete_required 0.99%、init_mismatch 0；初始化差异在本批属于另一种拒绝 `union_payload`。

`$13` 的递归失败路径为 `<Ok<(RPTW_Output,u),(UPTW_Error,u)>>.tuple#%struct zPTW_Output_%unit0.ppn`。本轮 summary 保存原始两臂形态和路径，不含初始化后／叶子值，不能用第 1 块的 Poison/BV44 细节冒充本轮逐次采样。I64 项的 IR 两臂生成 48／57，说明是必须保留的不同返回值，不是看到形态相同就能删除；日志没有输出具体数值。

### 含传播的拒绝位置前 10

分母为全部 17699 次拒绝。这张表与上表口径不同，同一内层失败可使多层尝试拒绝。

| 原因 | 区域入口 → 实际拒绝位置 | 次数 | 占全部拒绝 |
| --- | --- | ---: | ---: |
| incompatible_state | `pmaCheck@3 → pmaCheck@3` | 2511 | 14.19% |
| incompatible_state | `clint_load@128 → clint_load@128` | 1897 | 10.72% |
| incompatible_state | `clint_load@74 → clint_load@128` | 1592 | 8.99% |
| incompatible_state | `pt_walk@226 → pmaCheck@3` | 1448 | 8.18% |
| incompatible_state | `clint_load@38 → clint_load@128` | 1183 | 6.68% |
| incompatible_state | `pt_walk@210 → pmaCheck@3` | 862 | 4.87% |
| incompatible_state | `clint_load@146 → clint_load@146` | 811 | 4.58% |
| incompatible_state | `clint_load@110 → clint_load@146` | 749 | 4.23% |
| incompatible_state | `clint_load@92 → clint_load@146` | 660 | 3.73% |
| region_escaped | `check_PTE_permission@48 → check_PTE_permission@58` | 597 | 3.37% |

其他拒绝各类别的可见位置及占比见 [其他拒绝表][other]；region_escaped 有 126 次、state_effect 有 7 次在全局 top30 之外，未逐位置恢复。

旧位置表全局仅保留前 30 项。其已列出的 incompatible_state 合计 13657，距全量 13684 差 27；其中 13603 指向上述 PMA／CLINT 缺臂位置，54 指向 I64 返回值。由此只能给缺臂的 **99.41% 下界**，不把尾部 27 次擅自分配。

## (a) 槽在汇合点后是否还会读取

**PMA `$3` 与 CLINT `$59` 可以作为通用死亡局部槽候选。** 核对的是本次指定 IR，并结合当前执行器对 `End`、异常出口和槽活跃性的处理；没有仅凭 `$` 名字或历史报告判断。

| 槽 | IR 核对 | 判断 |
| --- | --- | --- |
| PMA `$3`／`zz43` | IR 54788 声明，54789 赋 attributes；字段使用及打印参数读取均发生在区域内部。分支 pc3 在 pc168／IR54948 的 `end` 汇合 | End 只读取 `return`，之后销毁当前函数局部状态；`$3` 没有取地址，汇合后无读取 |
| CLINT `$59`／`zz459` | IR52230 声明，52232 赋 unit，52242 接打印返回；全函数没有把它作为表达式参数读取。pc128／146／74 的结构汇合点分别为 pc233／204／350 | 后续没有该槽的读取、赋值或取地址；打印返回的临时 Unit 可以丢弃，但不能因此删除真实打印调用 |
| pagewalk `$13`／`zz413` | IR57256 在入口前声明，57782 赋值，57783 复制进 return；误对齐臂直接给 return 后跳 pc557，正常臂在 pc557／IR57784 的 End 汇合 | 正常完成后的 `$13` 是另一死亡局部槽候选，但须保留已设置的 return，并核对全部异常边及记录依赖；本轮不改载荷合并 |
| `satp_mode_width_forwards` 的 `return` | IR58208 赋 return；End 隐式读取它 | 活跃，绝不可按局部临时槽删除 |

[IR 槽位置与 CFG 处理后数据][ir-data]、[只读提取入口][ir-script]保留逐次出现位置。提取脚本区分完整结构出口与排除 `have_exception` 真边的正常汇合点；它不是加载后 CFG 的重新实现，也不能单独证明异常边可删除。上述结论另外核对了 `region_merge.rs::step` 在 End 前停下合并、`executor.rs` 的 End 隐式读 return，以及原始 IR 的 goto/return 路径。

**现有 `drop_eligible=false` 的原因有明确源码依据。** `ir/regions.rs::analysis` 先建区域用 cfg 与保留异常边的 full_cfg；常量传播只对前者调用 `retain_constant_branches`。之后 `future_reads` 在 full_cfg 上传播，`compute_region` 又把 full_cfg 离开 nodes 的边加入活跃性边界。这样，已证明 false 的打印分支也成为额外边界：PMA 的打印块在 pc155 读取 `$3`；开启 recreated-slot 活跃性时，CLINT pc161 的打印目标 `$59` 也计为槽使用。它们令 `local_variables` 不包含对应槽。两个打印开关在同份 IR 中都直接返回 false（IR7664、7644），不依赖模型名称猜测。

这解释了为什么本批 **5405 次缺臂槽都在入口时不存在，却未被既有“区域内声明、出口不读”规则删除**。它不是“入口已有槽必须保留”这一限制单独造成的。第 1 块证明缺臂但未确认死亡性的历史边界保持；本轮新增的是这份全符号配置上的槽位置和后续读取核对。

## (b) 下一块方案草案：按可达后续读取合并局部槽

**先做最小的通用修正，再扩范围。** 第一阶段继续沿用已有 local_variables 机制，只让常量不可达边在活跃性图及额外边界中保持不可达；第二阶段有需要时，再允许丢弃入口已经存在、但汇合后不再使用的普通局部槽。不要在代码中登记 PMA／CLINT 名字，也不要因 missing_arm 就直接忽略槽。

判定条件：

1. 仅考虑当前函数 `vars` 中可确认的普通局部槽，排除 `return`、架构寄存器、lets、调用者帧，以及任何取地址或可能逃逸的槽。
2. 用完整异常控制流图做保守活跃性分析；只剪掉现有通用常量分析已经证明不可达的边，保留其他异常边、绕行、回边与未知调用影响。区域图与活跃性图必须消费同一份可靠常量事实，不能把“忽略异常以寻找 join”直接当成活跃性依据。
3. 在正常 join 和每个可行的额外出口之后，该槽都不可被读取，且不会在重新声明前被赋值目标、字段写或间接写依赖。继续把普通赋值目标视为槽使用，避免删槽后执行器误把它当寄存器写。回边需不动点分析，未知按活跃保留。
4. 不改变两臂已经执行的读写、callback、断言、返回、异常、内存事件或 SMT 约束。合并记录和 DAG 保存的是事件／依赖值时应继续保存；若还有消费者通过槽名字读取，须纳入活跃性。不能只通过 CFG 就假定工具侧记录没有观察者。
5. 满足以上条件才在 merge_states 合并值之前删除该局部槽；不要求它一定 missing_arm，也不先把 Uninit 具体化。第一阶段保留既有“所有声明在区域内、入口不存在”的条件，第二阶段才为入口已有槽给出单独证明。

正确性论证：在保留同一套可观察状态和全部活跃值的前提下，两帧仅在无逃逸、后续不可访问的局部槽上不同，则从每个允许出口继续执行可保持相同结果。删除这些槽不会改变下一条指令的输入；沿控制流归纳，直到重新声明或函数返回都不会观察差异。不可达边的删除依赖常量证明，不依赖本次样本未命中。`return` 和已有输出中的符号值必须保留，因此不能用此方案掩盖 48／57 这类真实差异。

主要风险是异常边被误剪、循环重声明处理错误、取地址逃逸遗漏、普通赋值目标改变寄存器／局部变量归属，以及 DAG／合并记录仍引用原槽。另一个风险是删除首个死槽后暴露下一个拒绝：本轮每次只记录首个失败，99.01% 不能解释成可消除 99.01% 拒绝或同等耗时。移除 `$13` 的一次错误，也不证明活跃 return 中的所有联合载荷都能合并。

建议下一块的有限验收：先用合成 CFG 做上述正反例 TDD，保留 return／逃逸／回边／异常读负例；再对既有 E-cfg 做 off/on 结果核对及必要的 judge；最后单次相同预算的全符号 LOAD 看首个失败分布是否改变。不先跑全量、不调整模型／前态／预算凑收益。本轮没有实施这一方案。

## 证据与收尾

[处理后统计][comparison]、[完整诊断 JSONL][diagnostics]、[唯一运行命令][run-cmd]、[退出记录][execution]、[原始日志][raw]均在指定树的 `impl-3a-evidence/`。`run.py` 只负责前台调用与记录，不包含模型或 fuzz 实现；`summarize.py` 按最后完整组取累计值。

[最终进程检查][processes]确认 recorder、timeout 和 payload 均已退出。没有脱离进程，没有触及 T1／scheduler／其他工作树／模型／IR，没有 Git 提交、合并或推送，也没有单步 30 分钟无进展。

[red]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/tdd-red.log
[tests-cmd]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/tests-command.json
[tests]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/tests-final.log
[fmt]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/fmt-restored.json
[build-cmd]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/build-command.json
[build]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/build-release.log
[patch]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/implementation.patch
[ir-data]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/ir-slot-analysis.json
[ir-script]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/analyze-ir.py
[comparison]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/comparison.json
[diagnostics]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/diagnostics.jsonl
[run-cmd]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/fullsym-load/command.json
[execution]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/fullsym-load/execution.json
[raw]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/fullsym-load/raw.log
[processes]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/final-process-check.json
[other]: ../../../../.worktree/isla-genmerge-20261114/impl-3a-evidence/other-rejections.md
