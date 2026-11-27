# 简报：区域外普通检查使用 SAT 见证池（诊断 + 候选，STORE 短对照）

## 背景（先读）

[analysis-store-bottleneck-1128.md](analysis-store-bottleneck-1128.md)：主线 STORE 的时间几乎全在区域外普通路径的原生 Z3 检查上，单次几百到两千秒。`witness_fast_sat`（`isla-lib/src/smt/witness_shadow.rs:494`）在 `transaction_depth() == 0` 且不是入口分支时直接返回 false，所以普通路径从不查见证池；`shadow_probe`（同文件 `:528`）依赖 `region_progress::query_metadata()`，区域外返回 None，日志里没有这些检查的结果。

## 目标

1. 量出区域外原生检查的结果分布：每次检查的源位置、操作（`CheckSat`／`CheckSatAssuming`）、用途（`QueryPurpose`）、原生结果（sat／unsat／unknown）、耗时，以及见证池在发出前能否证明 Sat（`Bank::evaluate` 或 `prove` 的结论）。
2. 验证候选：区域外普通检查也走见证池快速 Sat。

## 做法

工作树：新建 `.worktree/isla-store-witness-20261128`，私有分支 `perf/store-witness-20261128`，基点 `isarch@e80727c4`（Claude 已用 `git -C isla worktree add` 建好时就直接用；没建好就自己建）。

1. **诊断提交**（不改行为）：在 `check_sat`（`isla-lib/src/smt.rs:4195`）、`check_sat_with_strategy` 发出原生检查的地方（约 `:4092` 之后）和 `check_sat_assuming`（约 `:4343`），对 `transaction_depth() == 0` 的检查，发原生检查前调用见证池的 `evaluate`（只求值、不改状态），返回后输出一条 JSON：`{"kind":"depth0_check","source":…,"operation":…,"purpose":…,"pool_claim":…,"pool_size":…,"eval_ms":…,"native_result":…,"seconds":…}`。复用现有 `witness_shadow::Bank` 与 `Token` 的写法，不新造抽象；不需要开关，跟着现有诊断输出走（与 `probe_query_event` 同一条件）。
2. **候选提交**：把 `witness_fast_sat` 里区域外的限制去掉，让区域外的 `check_sat`、`check_sat_with_strategy`、`check_sat_assuming` 也先试见证池。不变量：只用来判 Sat，命中前必须核验完整当前断言与全部假设（`prove` 已做）；不命中就照常走 Z3；绝不据此判 Unsat。`record_check_result` 已在区域外把模型存进池子（`smt.rs:4266`），不用改。先写红测：区域外两次分支检查，第二次的 Sat 能由池中模型证明，断言不发原生检查；另一条测试保证 Unsat 一定仍走原生检查。内部优化，不加开关。
3. 回归：`cargo fmt`；isla-lib 全库（过滤已知的 `i128_to_i64`）、`isla` 套件、Sail I1–I8、MRET。
4. 对照，交 scheduler，本机 `-T 64`：输入用 `.worktree/isla-load-long-20261126/artifacts/merge2h-store/` 的冻结 `rv64d.ir` 与 `scenario.toml`，`--timeout 1200s`、`--program-timeout 1200`、外限 1290 秒，不用 `--on-path-timeout dead`。两场同时跑：
   - A：只含诊断提交。
   - B：诊断 + 候选。
   数据够判断就提前取消。若 1200 秒内区域外检查少于 50 次，再各跑一场 2400 秒（外限 2490 秒）。

## 要交的数据（分析由 Claude 做，报告重点是数据，结论简短）

- A 场：区域外检查按 `(源位置, 用途, 原生结果)` 汇总的次数、累计秒、最长秒，以及其中 `pool_claim=true` 的次数与累计秒（即候选能省掉的上界）。
- B 场：见证池命中次数、省掉的原生检查数、区域外原生检查累计秒；与 A 同口径对照。
- 两场：成功根、拒绝根、已认证正常终态、未完成路径、整场 CPU、峰值 RSS、退出码；已发布路径的叶数与签名是否一致（`--path-cache-read` 读回 `dto_equal`）。
- 原始 JSON 和汇总脚本放 `.worktree/isla-store-witness-20261128/artifacts/`。

报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-witness-depth0.md`。

## 规则

中文；TDD；遵循 `isla/AGENTS.md`；私有分支按功能提交，中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程（不用 nohup、setsid、&），长任务交 scheduler 并在本回合内轮询到结果、写进报告后才结束回合；节点调度交给 scheduler；磁盘卡住的命令直接重试；单步 30 分钟无进展就停下写进报告；总时长上限 4 小时，到点先交报告。
