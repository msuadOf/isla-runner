# 驱动任务：让前态全符号 LOAD 在 2 小时预算内无错误生成完整 DAG（先 LOAD，通了再 STORE）

## 目标与硬约束
T1 目标：前态全符号的 LOAD（之后 STORE）经 Isla isarch 路径合并符号执行，≤2 小时，无 error/panic/未完成路径，完整 DAG。使用**原始 Sail IR**（不改 Sail 标准行为，不用 workaround、不具体化前态、不关 PMP/不对齐、不减条目）。Isla 保持对模型通用（不得出现 RISC-V/具体函数名/位置特例）；无环境变量（TOML/CLI）；配置布局 `[execution_limits.path_merge]`/`.solver`，旧字段报错；有/无 Z3 共用逻辑；探索限制一律缺省不限（只留时间/内存）；`ordered_events` 缺省 false；求解器超时 = 该路径 dead + 进程非 0 退出码（66）。详见 `isla/agents/guides.md`、`STATUS.md`。

## 当前状态（isarch=`cc55a55d` 对应 Isla `6cdce385`）
已合入：统一区域核心（递归/平铺同码）、内层局部失败、汇合点按兼容性分组、poison 槽合并、过滤抛出处模型异常与 match 失败（`filter_match_failures`，缺省关闭，需开启）、有限域枚举（缺省关闭，需开启）、bv_rewrite（缺省关闭）、no-SMT 开关。已知原 IR 根阻塞链：state_effect → privLevel_bits internal_error → XLEN 无效编码 → translationMode internal_error（过滤）→ satp_mode_width exit match（match 过滤）→ **`translateAddr` PC 13 的 `smt_error`（未解）**。开启 match 过滤后 6 个 LOAD 根到限未结束。还原宽度 IR 上后代失败为 `translateDataAddr` union_payload（poison 槽已合入，待复测）和 `clint_store` register_sequence（ordered_events 缺省已解）。旧实验资料：`$D/raw/whole-clause-20261117`、`raw/region-filtered-exception-20261118`、result.md 中"整条根"章节、`raw/smt-rewrite-20261118`。

## 做法（迭代，实验由小到大）
1. 建工作树 `.worktree/isla-load-dag-20261119`（分支 `perf/load-dag-20261119`，基于 isarch）。用 scheduler（4090 优先，不指定 preston），`-T 32`，先 30 秒、1–2 分钟探针，再 5、10、30 分钟，只有证明有效的才跑 60 分钟以上直到 2 小时。基线与候选同一 -T。
2. 在最新 isarch 用原 IR + 全符号 LOAD，开启 filter_model_exceptions、filter_match_failures、有限域枚举，看首发拒绝/错误是什么（`translateAddr` pc13 smt_error 是什么：是 Z3 Unknown、符号长度、整数转换、还是 Isla 缺陷？先查清，写出最小例子）。
3. 对每个首发阻塞：判断通用解法（先判是 Isla 通用能力缺口还是模型语义问题；模型层面的差异按用户的保留值原则：手册明确非法→按非法指令建模、手册未定义→断言、WARL→手册合法化；这类 Sail 改动只放独立分支 `fix/sail-*`，不并入主线，报告里写明）。通用缺口直接在 Isla 实现并加测试；一次一个阻塞，修后复测，继续向前推，直到整条根能合并成功或遇到需要用户决策的问题。
4. 同步评估三个旧候选（已写好分支，需先合入最新 isarch，字段迁到新配置结构，旧位置不兼容）：`perf/fold-const-cond-20261118`（拟改名 `prune_constant_branches`）、`perf/arm-error-leaf-20261118`、`perf/merge-concrete-values-20261118`。评判标准是架构：是否通用、是否增强 path merge 能力、是否更快更省内存；合并成功率/终态数只是参考。做完给出每个的架构评价与是否建议合入；若你认为拿不准，在报告里列出拿不准点（Claude 会找 advisor/astra 评判）。
5. 性能：用墙钟（队列排空）+ 内存峰值衡量；PMA `range_subset` 等慢查询的耗时拆解；有收益的优化作为独立提交。
6. 每个有效改动先过语义签收（PMP=2 judge，`--check-samples`，per-path `--timeout` ≥120 s）再提交；提交到 `perf/load-dag-20261119`，每个独立改动一个提交，不合入主线。

## 停止条件与汇报
每完成一个阻塞（修复+复测）就把进展追加到 `$D/result.md` 新章节「LOAD DAG 推进」并继续下一个，不要等全部做完；单步 30 分钟无进展则停下，写清卡点和需要的决策。回合结束前报告：当前首发阻塞、已提交的修复及提交号、最新一次 LOAD 探针的根成功数/内存/墙钟、2 小时预算的差距估计。中文，先结论后例子；cargo fmt；输出放数据盘；不留脱离会话进程，长任务交 scheduler 并在回合内等结果。
