# 简报：PMP NA4 断言错误叶的认证开销（smt-long2 暴露的头号问题）

## 背景与数据
带 SMT 的 2 小时长跑（`result.md` 章节"带 SMT 长跑（最新 isarch，还原版 IR）"，证据 `.worktree/isla-smt-long-20261120/artifacts/`，若已清理则以章节内数字为准）在 `isarch@f61bd2dc` 上，显式开启 `arm_error_leaf` 后：LOAD／STORE 保留 5,024／7,102 个已检查错误叶，**全部**来自 `pmpMatchAddr` 的 `pmp_control.sail:77:6` 断言（NA4 要求 `sys_pmp_grain < 1`，全符号 PMP 配置能选中 NA4 而本配置 `sys_pmp_grain=10`）。该位置发出 5,107／7,102 次已返回 Z3 check，累计 190,275.85／194,870.91 秒，占全部 check 耗时的 91.70%／98.64%，最慢单次 408.66／234.16 秒。正常终态只有 88／15（上一轮无错误叶开启时 326／394）。无原生 Z3 超时/panic/OOM。目标是让该类错误叶的认证便宜到不再主导，并让全符号 LOAD/STORE 的完整 DAG 更近。

## 要你做的两步（先诊断再改，每步有证据）
### 步骤 A：诊断（只读+小实验，先 30 秒到 2 分钟探针起步，必要时放大到 5、10 分钟）
1. 在 `.worktree/isla-errorleaf-20261120`（新建，分支 `perf/errorleaf-cost-20261120`，基于 isla 当前 `isarch`，release、`--features smt-thread-interrupt`、官方 Z3 5.4）里，用 `smt-long2` 的配置（`artifacts/scenario.toml`，全符号前态、PMP 64/可写 32、开路径合并/延后出口检查/延后 Z3 作用域/见证求值/有限域枚举、`arm_error_leaf` 开）本机 `-T 32` 做 LOAD 探针。对照 `arm_error_leaf` 关的同口径探针。基线与候选同一 `-T`。
2. 回答：(a) 一个 NA4 错误叶的认证查询到底是什么（路径条件规模、断言条件 `A==NA4 ∧ grain≥1` 在符号 PMP 配置下的形态；导出一两个慢查询的 SMT2 到 `artifacts/`）；(b) 为什么单次 check 动辄数十到数百秒——是路径条件（PMP 64 项循环累积的比较）太大，还是断言条件本身因 `grain` 已为常量 10 而恒真、认证应当是平凡可满足却被路径条件拖慢；(c) 5,000+ 个错误叶是否来自同一断言站点在不同路径/不同 PMP 项上的重复，能否按"同一断言站点＋同一后继"合并成一个带守卫析取的错误叶（遵循"能 merge 就 merge"原则）；(d) 认证错误叶是否必须调 Z3：断言触发条件若在入口前态上已被结构证明可满足，是否可用既有的结构性可满足证明（`structural_bool`、有限域/惰性 AST）免去 Z3 查询。
3. 在 `result.md` 记录结论；结论决定步骤 B 用哪条路。

### 步骤 B：实现（按步骤 A 的证据，择优，可组合，禁止降低语义）
候选路径（顺序即优先序，须说明取舍）：
1. **同站点错误叶合并**：同一断言站点、同一终态形态的错误叶，在汇合点合并为一个带守卫析取的错误叶（接入 JoinPlan 的计划/构造两段：规划无真实 SMT 查询，构造一次；用 `MergeTerms`）。错误叶的前态/事件按各臂守卫选择，保持 `--dump-paths` 导出与 property 的断言观测一致。
2. **结构性免查**：当错误叶的可达性可由已有的结构性判定（有限域/惰性 AST/`structural_bool`）证明时，不再发 Z3 check；证明不了时照旧调 Z3。**不得**把"证明不了"当作"可达"。
3. **认证查询瘦身**：对错误叶认证只带与断言条件相关的前提（对应已有的按需/增量查询机制），避免整条 PMP 循环的累积条件被送去求解。须保证等价（用 judge/语义判据验证）。
仅在证据支持时才做对应一条；不确定先停下写报告。

## 约束（硬性）
- 禁止 workaround：不具体化前态、不关 PMP/不对齐、不改 Sail 标准行为、不把 `sys_pmp_grain` 改成别的值、不关闭 `arm_error_leaf`、不在 Isla 里写 RISC-V/函数名/PC 特判；通用（对 Sail 模型无关）。
- 用户的保留值原则：手册定义的非法→非法指令；手册未定义→断言（此处 NA4+G≥1 属手册未定义，保留为断言错误叶，而不是丢弃）。
- 配置：TOML/CLI，不用环境变量；探索限制缺省不限；Z3 超时仍是路径 dead+退出 66；SMT/无 SMT 共用一份逻辑；递归与平铺同一份代码。
- TDD：先写红灯测试（`isla-lib/src/executor/tests/` 的区域/错误叶测试，或 `test/path-merge/scenarios/` 新增场景：同一断言站点在两个臂上触发，合并后恰好一个错误叶、守卫为析取，逐输入核对与关闭合并时一致）。`cargo fmt --all`。
- 验证：库测试全量 0 失败（基线 1222 通过、21 忽略）；`python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug` 退出 0 且无新增 FAIL/XPASS；`ruby test/run_tests.rb --property-filter '^nested_merge_' ...` 通过；**PMP=2 语义签收**（沿用 `result.md`「PMP=2 语义签收」同口径：原 rv64d.ir、冻结 `pmp2.toml`、LOAD 0x00008103、两份 r4 输入、逐路径 600 秒，`--path-cache-only` 探索再 `--path-cache-read --judge-resident` 判定，结果须与最近签收逐项一致）。再做一次 LOAD 与 STORE 各 10 分钟的 `-T 32` 探针，对比修改前后：错误叶数、NA4 位置的 check 数与累计秒、正常终态数、RSS。
- 资源与停止条件：本机，不用 scheduler，不加 flock；单步 30 分钟无进展停下写报告；不留脱离进程；git 写操作只在你的分支上做（`git add` 指定文件，不 `commit -a`，不 push）。
- 汇报：`result.md` 末尾追加一节「错误叶认证开销」，先结论后例子；给出修改前后表格、取舍、遗留问题。中文。
