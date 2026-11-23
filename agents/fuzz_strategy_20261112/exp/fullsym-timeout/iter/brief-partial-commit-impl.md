# 简报：区域合并"回滚粒度细化"——在出问题的那一点切开提交，而不是整个根区域回滚

## 背景（证据已有，别重复调查）
- 整场 LOAD（`result-full1h-attr.md`）：28 条到限路径 99.75% 的 IR 步被回滚、SMT 仅 0.25%、每路径只前进 ~143 控制步；全层 353 个 timeout 臂拒绝，`pt_walk` 四个站点各 82 次。关 SMT 时合并正常，说明重试由 SMT 相关判定（Unknown／timeout 等拒绝）引起。
- 目前区域拒绝时（`SpeculativeRejectReason`，`isla-lib/src/executor/region_merge.rs` 约 189/685/690/716/721、`region_engine.rs` 约 150/193、`symbolic_length.rs` 约 742）整个根区域回滚、回退普通分叉，已合并的前半段全部丢弃。
- 参考 angr veritesting：遇到不支持的点，已合并的前半段提交，只从该点起退回普通分叉。
- 另有一份只读调查在并行运行（`brief-partial-commit.md` → 报告 `result-partial-commit.md`），完成后会给出现有机制和回滚范围的详细答案；你可先自己读代码，报告出现后（轮询该文件存在）对照修订。

## 工作区
`.worktree/isla-partial-commit-20261122`（分支 `perf/partial-commit-20261122`，起点 isla `isarch` 当前 HEAD）。只在这里改；git 写操作由 Claude 做。

## 步骤
1. **先写设计**（不超过 1 页，写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-partial-commit-impl.md`）：读上述代码后回答：区域被拒时现在丢弃什么；"部分提交"在该点要固化什么状态（路径条件、延后义务、读写足迹、已合并的 ite 值、已走过的 IR 位置）；哪些拒绝原因可以安全部分提交（建议只先做 `solver_unknown` 与区域内 timeout 两类，其余保持原行为）；必须保持的不变量（延后义务在提交点必须已验证或随状态带走；DAG 与 judge 语义不变；读足迹完整）。若发现某条不变量无法保持，写明并只在能保持的情形下启用。
2. **TDD**：先在现有区域合并测试（grep `region_merge` 的测试文件）里写：
   - 一个区域在中途遇到会触发 `solver_unknown` 的强制查询：旧行为整根回滚；新行为前半段已合并提交、后半段普通分叉，最终终态集合（路径条件与值）与"全部普通分叉"的结果语义等价（可用 Isla 现有的样本/judge 测试夹具或终态比较）。
   - 延后义务在切点之前登记过的：提交时必须已验证或随状态带走，义务不满足时该分支被拒绝。
   - 读足迹在部分提交后与普通分叉一致。
3. **实现**：新增 `execution.path_merge` 下的配置项（TOML，不用环境变量，不留旧字段兼容；先缺省关，通过探针验证后再由 Claude 决定是否改缺省开），默认关闭时行为与现在逐字一致。只对 `solver_unknown` 先做；timeout 作为第二步，视设计结论决定放同一次还是留后续。
4. **探针验证**（探索性，预算从小到大，见 AGENTS.md "实验规矩"）：release 构建后，复制 `.worktree/isla-slice-enum-20261122/artifacts-full1h/` 里的 `run-diag.py`、`scenario-B-retry.toml`、`observe-z3.so`、`observe-z3.c`、`scope-ranges.h`、`effective-config.md`、`rv64d.ir`（符号链接）、`isarch.bin`（自包含，用你新构建的二进制替换 `isarch.bin`，环境 `ISLA_DIAG_SELF_CONTAINED=1 ISLA_DIAG_BINARY=isarch.bin`）到新目录，场景 TOML 打开新开关，`PROGRAM_LIMIT/OUTER_LIMIT/PATH_LIMIT` 取 **300／420／3600** 起步，只跑一次对比：同预算同场景关开两次；看 `rolled_steps/steps`、根 outcomes、正常终态数、`solver_unknown` 数。task 的可执行文件写绝对路径（如 `/usr/bin/env`），`scheduler/runtime/daemon/run/resource-limits.json` 的 `jobs` 里给每个新 id 加 `rss_limit_bytes` 68719476736，节点固定 `public-Super-Server`，每个新队列 id 唯一；`python3 scheduler/scripts/append_queue.py --batch` 提交，本回合内轮询 `scheduler/runtime/daemon/run/results.jsonl`。若本机正被其他任务占用，等候而不是并行抢核。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不过度测试（只跑相关测试：`cargo test -p isla-lib region`、`merge_diagnostics`，`cargo fmt`）；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；汇报先结论后例子。结果与设计同写入 `result-partial-commit-impl.md`。
