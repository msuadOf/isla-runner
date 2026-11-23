# 简报：pt_walk 递归为什么越过模型上界（诊断 + 修复，TDD）

## 背景（已核实的事实）
读 `result-review-pmp.md` 第 3 节与 `result-review-capability.md`。冻结模型 `2edce019:model/sys/vmem.sail`：`pt_walk` 在非叶 PTE 时 `if level > 0 then pt_walk(..., level - 1, ...) else Err(PTW_Invalid_PTE)`（约 124–135 行）；初始 `initial_level = if 'v==32 then 1 else if 'v==39 then 2 else if 'v==48 then 3 else 4`（约 294 行）。所以合法的最长链是 level 4,3,2,1,0 共 5 次 PTE 读取。但长跑（Isla `75390184`，`.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD/B-retry/raw.log` 第 232262 行起的 task 276 父链）上同一父链已有 6 组 `pt_walk@167→@220→@236→@535` 祖先，即第 6 次 `level > 0` 被当作可行并继续递归，还为下一次 PTE 读取做 PMP 检查。`@535` 的源区间对应 `vmem.sail:126` 的 `level > 0`，该站点在 `defer_exit_check` 下已登记 LOAD 84、STORE 48 次延后分支检查。分支可行性判定入口见 `isla-lib/src/smt/no_smt.rs:structural_bool`（先 `translate_exp(..).structural_bool()` 再 `finite_domain_bool`）、`smt/dedup.rs:45`、`smt/finite_domain.rs:273,351`、`executor.rs` 分支处理。

## 目标
弄清为什么第 6 层的 `level > 0` 没有被判为恒假，并修复，使 pt_walk 深度不会超过模型允许的 5 层；**不得用深度/嵌套上限去凑**（团队原则：不限制探索，只增强推理）。

## 步骤
1. 在 `.worktree/isla-ptwalk-bound-20261123`（分支 `perf/ptwalk-bound-20261123`，起点 isarch `cc94d846`）里先写最小夹具（`isla-lib/src/executor/tests/` 新文件）：符号 `sv_width`（或 satp 模式）经 ite 得 `initial_level ∈ {1,2,3,4}`，递归函数每层 `level - 1`、分支 `level > 0`（用与真实 IR 相同的整数运算形态：先查 `rv64d.ir`（`.worktree/isla-long11-20261121/artifacts/rv64d.ir`）中 `pt_walk` 的相应 IR，如 `zsub_atom`/`gt_int`/`%i→%i64` 转换，并按真实形态构造）。在 `defer_exit_check` 开与关各数一次实际递归深度。期望：任何情形下深度 ≤ 5。
2. 若夹具里能正确截断：说明真实负载里的 `level` 来源不同。到 raw.log 与 IR 里找 `@535`（`level > 0`）处 level 的实际表达式/定义链，重点核对：satp.MODE/`'v` 在全符号前态下取值是否被前态约束收窄到合法值集合（场景 `.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD/scenario-B-retry.toml`）；参数跨调用传递时定义链是否丢失；level 是否成了不带有限域信息的新符号。
3. 若夹具里也不截断：沿运算链找有限域在哪一步断链（`finite_domain.rs` 对 `zsub_atom`、`gt_int`、`ite` 的推导，参考此前 `%i→%i64` 精确推导的修法），补上。过近似必须保守，不得返回假精确。
4. 修复后验收：夹具里合法第 5 次读取保留、level=0 非叶的错误叶保留、第 6 次消失；`cargo fmt`；只跑新增测试与 `region`、`loop`、`merge_diagnostics`、`finite_domain`（`--test-threads=1`）。`cargo build --release --bin isarch`。
5. 机制探针：180 秒 `-T 64` LOAD（节点 `public-Super-Server`，走 scheduler，daemon 已运行；基线做法参照 `.worktree/isla-pmp-loop-20261122/artifacts-pmp-loop-probe-20261122`；每个新 id 的 RSS 限额写进 `scheduler/runtime/daemon/run/resource-limits.json`（临时文件+rename，合并已有条目，64 GiB））。记录：沿父链 `@535` 祖先组数最大值（≤5 才算过）、`pt_walk` 已证死臂数、在途区域峰值、根完成数、RSS，对比基线 `.worktree/isla-arms-nested-20261123/` 或 `.worktree/isla-pmp-loop-20261122` 同口径数据。

## 规则
中文；不删文件；不算哈希；不留脱离进程；探针走 scheduler 本回合内等结果；不产生二级子代理；不要因工作量大结束回合，遇本分支内无法解决的具体缺口才停并写明；git 写操作由 Claude 做；30 分钟无进展停下。若第 1、2 步证明原假设不成立（例如 6 组祖先另有解释，如 split_misaligned 里两次独立 pt_walk 被同一父链计入），如实写明并停止。结果写 worktree 内 `result-ptwalk-bound.md`，先结论后例子。
