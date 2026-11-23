# 简报：整场 LOAD（修复后、单路径预算 3600 秒）的剩余缺口归因（只读）

## 背景
整场实验目录 `.worktree/isla-slice-enum-20261122/artifacts-full1h/B-retry/`（Isla 584bc535，T32，`--timeout 3600s`，程序限时 2 小时，RSS 上限 190 GiB，峰值 172 GiB）。结果：运行 3862 秒后因首个逐路径到限 panic 退出（returncode 1），`complete=False`。`summary.json`：根 outcomes `success 48 / timeout 14 / solver_unknown 7`；全层 `success 125,334 / timeout 353 / solver_unknown 7`；`timeout_final_sites` 只有 `translateAddrWithPBMT:14` 与 `:16`（各 14 条，共 28 条 `PATH_ACCOUNT timeout_final`）。对比此前 long11（修复前、预算 1200 秒）：82 条最终到限、solver_unknown 根 65。
另外 7 个 solver_unknown 根的首个未判定全是 `get_X pc16`（`general`，file 35 line 280，即 `regfile`/`get_X` 的符号下标读）。

## 目标（只读，不改源码、不跑 cargo/isarch，不提交 scheduler；只新建报告 `result-full1h-attr.md`，中文先结论后例子）
1. 用同口径（见 `result-attr-long11.md`、`limit-causes-paths-long11.md`）对 28 条 `timeout_final` 做逐路径分账：active_s、smt_s、解释器、合并、已回滚 IR 步占比、最大 check 站点、`pmp_calls/backedges`；汇总它们为什么卡在 `translateAddrWithPBMT:14/:16`（读冻结 Sail-RISC-V `2edce019` 的 `sys/vmem.sail` 对应行，解释这两行在做什么、为什么符号前态下贵，是否是 Svpbmt 的 PTE 位判定、符号地址位宽还是别的）。
2. 14 个 `timeout` 根（`timeout_region`）与 28 条路径的关系：是不是同一批？根的合并区域在哪个函数/pc 入口？
3. `get_X pc16` 7 个 `general` 未判定：读 `sail-riscv/model` 里 get_X/rX 的 Sail 与 IR 形态（符号下标的 regfile 读取：展开成 31 路 ite 还是符号索引？），给出让它在延后区域内不发 `general` 查询的最小改法（Isla 哪个函数、携带什么信息），只写意见。
4. 估计：把这两类处理后，LOAD 还差什么（例如还有多少条路径可能到限），给出依据，别猜。

## 硬性规则
中文；不删除文件；不算哈希；不留脱离会话进程；单步 30 分钟无进展停下写明卡点；git 写操作由 Claude 做。汇报先结论后例子。
