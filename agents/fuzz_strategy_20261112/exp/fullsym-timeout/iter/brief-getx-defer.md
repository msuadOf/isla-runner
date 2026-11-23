# 简报：get_X 符号寄存器号的范围检查登记为出口义务（消除 7 个 solver_unknown 根）

读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-full1h-attr.md` 中 `get_X pc16` 一节（根因和最小修法以它为准）。同类先例：Isla 提交 `584bc535`（`isla-lib/src/primop.rs` 里把保守 Bounded 端点的越界检查登记为合并出口义务，用 `Solver::defer_safety_check`／`DeferredAssertions`），照它的做法。

## 工作区
`.worktree/isla-getx-defer-20261122`（分支 `perf/getx-defer-20261122`，起点 isla `isarch` 当前 HEAD）。只在这里改；git 写操作由 Claude 做。

## 实现
1. 找到 `read_register_from_vector`（grep；是 `get_X` 符号下标走的原语）在延后区域内对"索引是否在 31 项向量范围内"发起的 `general` 查询的位置。
2. 延后区域内：不再立即查询，把 `in_bounds = (v < 31)`（在原始位宽上）连同 SourceLoc 登记为出口义务（`defer_safety_check`），随后用该条件构造原有 31 路 ite，保留所有 `record_read` 足迹。非延后路径行为不变。
3. 出口认证（`region_merge.rs` 的 `check_deferred_assertions`）若不能证明 in_bounds，整个区域仍拒绝，不得伪造 SAT，不得从模型里任选寄存器号。

## 测试（TDD，先写）
- 符号 index 可取合法和越界两类值时：出口必须拒绝（义务不可证）。
- index 已被前态约束限定在 0..31 内（如来自 5 位编码的 rs，上界 31 的位宽已使其不可能越界，或带显式约束）：延后区域内不发起 `general` 查询（参照 584bc535 用的 `test_mandatory_query_count` 计数），返回值与当前 31 路 ite 相同、读取足迹相同。
- `cargo fmt`；只跑相关测试（`cargo test -p isla-lib read_register`、`finite_domain`、`merge_diagnostics`），不跑全量。

## 验证
release 构建后（命令参考 `.worktree/isla-long11-20261121/artifacts/build-command.txt`），跑与 `.worktree/isla-slice-enum-20261122/artifacts-intchain/` 相同的 600 秒探针：把 `artifacts-intchain/` 里的 `run-diag.py`、`scenario-B-retry.toml`、`observe-z3.so`、`observe-z3.c`、`scope-ranges.h`、`effective-config.md` 复制到新目录，`rv64d.ir` 符号链接，写 task／batch（节点固定 `public-Super-Server`；task argv 的可执行文件必须是绝对路径如 `/usr/bin/env`；每个新 id 要在 `scheduler/runtime/daemon/run/resource-limits.json` 的 `jobs` 里加 `rss_limit_bytes` 68719476736，否则默认 32 GiB 会被杀）。用 `python3 scheduler/scripts/append_queue.py --batch` 提交，本回合内轮询 `results.jsonl`。对比：`get_X@16` 的 `general` 未判定根数应为 0（基线 7）、根 solver_unknown 数、normal 终态数。结果写入 `result-getx-defer.md`。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不过度测试；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；汇报先结论后例子。
