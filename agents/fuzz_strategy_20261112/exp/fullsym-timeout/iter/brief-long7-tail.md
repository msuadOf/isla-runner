# 简报：long7 长尾查询的成本归因与首项优化

## 背景与数据
带 SMT 的全符号 LOAD 长跑 long7（Isla `isarch@bc325753`，T32，7,200 秒程序限时）没有位宽 panic，但跑满限时仍无完整 DAG。数据在 `.worktree/isla-long7-20261121/artifacts/A/`（`summary.json` 的 `z3_check_positions`、`timeout_final_sites`，`raw.log`，`progress.tsv`）和 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 的“long7”章节。Z3 总耗时约 20,323 秒，最大几项（站点按 `file`/`line`/`column` 记，`file` 是 IR 的源文件编号，对照冻结 IR 的文件表还原）：
- `file 46 line 77:6`（PMP 的 NA4 断言）3,712 次、5,176 秒；
- 无位置（`file -1 line 0`）125 次、2,307 秒；
- `file 67 line 222:9/222:4` 合计 114 次、约 2,813 秒；
- `file 72 line 123:31`、`148:30`、`136:33`（疑为 TLB／页表相关）合计约 2,290 秒；
- `file 14 line 93:21` 80 次、985 秒；`file 64 line 12:38` 46 次、710 秒。
66 条最终逐路径到限集中在 `pt_walk`（`:529 :237 :221 :180 :168` 等）、`translateDataAddr:67`（8 条）、`zeros:0`（6 条）。

## 目标
(1) 把上面各站点还原成具体 Sail 源码行并按“根因类别”归类（谁在查询什么、路径条件为什么大、有没有重复查询）；(2) 选出收益最大且语义安全的一项，在独立工作树里实现并验证。

## 步骤
### A：只读归因（不跑新的长实验）
1. 用冻结 IR（`.worktree/isla-long7-20261121/` 下 IR 与 scenario）把 file 编号还原成源文件，把 `z3_check_positions` 前 15 项和 `timeout_final_sites` 前 10 项逐条对应到 Sail 源码行。
2. 对每一类回答：这个查询是在做什么（可行性检查、断言认证、范围义务、守卫合并…）；是否同一守卫在不同路径被重复求解；是否能用已有的结构性判定（有限域枚举、`structural_bool`、惰性 AST）免去 Z3；是否能把“已证守卫”沿路径携带复用。
3. 在 `result.md` 末尾追加一节“long7 长尾归因”，给出归类表和各类的预期收益排序。

### B：实现收益最大且语义安全的一项
- 新建工作树 `.worktree/isla-long7-tail-20261121`（分支 `perf/long7-tail-20261121`，基于 Isla 当前 `isarch`），release、`--features smt-thread-interrupt`、官方 Z3 5.4。
- 若头号项是 PMP／PMA 分派重复查询：沿路径携带已证守卫，命中即跳过 Z3；若是 `pt_walk` 的切片端点或有限域前缀：按已有 `slice-endpoints` 实现（分支 `perf/slice-endpoints-20261119@a0f5d447`，已并入 `isarch` 则直接在其基础上扩展）的写法继续做。选哪一项以步骤 A 的证据为准，先在报告里写明理由。
- TDD：先写红灯测试（`isla-lib/src/executor/tests/` 或 `test/path-merge/scenarios/` 新增场景），再实现。通用于 Sail 模型，不写 RISC-V、函数名或 PC 特判。

## 约束（硬性）
- 禁止 workaround：不具体化前态、不改 Sail 标准行为、不关 PMP、不关 `arm_error_leaf`；探索限制缺省不限；SMT／无 SMT 共用同一份逻辑；递归与平铺同一份代码；配置走 TOML／CLI，不用环境变量；无法证明时不得当作“可达”。
- 验证：`cargo fmt --all`；库测试全量 0 失败（`cargo test -p isla --lib`，先 `configure_tastic` 已加）；`python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug` 退出 0 且无新增 FAIL／XPASS；再做 LOAD 的 `-T 32` 探针，起步 2 分钟，必要时放大到 10 分钟，基线与候选同一 `-T`，对比被优化站点的 check 数与累计秒、正常终态数、RSS。
- 资源：本机，需要长于 10 分钟的运行交给 scheduler（不要自写调度逻辑、不留脱离进程、不用 `nohup`／`setsid`／`&`），在本回合内轮询结果并写入报告后才结束回合。单步 30 分钟无进展停下写报告。输出放数据盘。git 写操作只在你的分支上做（`git add` 指定文件，不 `commit -a`，不 push），合并由 Claude 做。
- 不要删除 `.worktree/isla-long*-20261121`、`.worktree/isla-smt-long3-20261121` 等证据目录。

## 汇报
先结论后例子，中文。`result.md` 追加“long7 长尾归因”和“首项优化”两节；最终消息写明分支、提交、测试结果、遗留问题。
