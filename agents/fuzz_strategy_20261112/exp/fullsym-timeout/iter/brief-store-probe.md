# 简报：全符号 STORE 的短探针——找出 STORE 特有的 Unknown／拒绝来源，并验证嵌套局部化开关

## 背景
LOAD 已清掉 solver_unknown 来源（有限域精确跳过 `%i→%i64`、保守端点越界检查延到出口、`get_X` 范围检查延到出口，均已合入 Isla `isarch`）。嵌套 `solver_unknown` 局部化已合入但缺省关：配置 `execution_limits.path_merge.partial_commit_solver_unknown`（见 `result-partial-commit-impl.md`）。STORE 还没有跑过这套新代码。目标：找出 STORE 上的新 Unknown／拒绝来源，并在有嵌套 Unknown 的场景里验证开关的实际收益。

## 工作区
不改源码。用 Isla `isarch` 当前 HEAD 在新 worktree 构建：`git -C isla worktree add ../.worktree/isla-store-probe-20261122 -b exp/store-probe-20261122 isarch`（isla 子仓库），release 构建命令参考 `.worktree/isla-long11-20261121/artifacts/build-command.txt`。

## 步骤（探索性，预算从小到大，规矩见仓库根 AGENTS.md "实验规矩"，探针一律 `-T 64`，对照两侧同一 `-T`）
1. 把 `.worktree/isla-slice-enum-20261122/artifacts-engine-profile-600s-t64-20261122/` 里的 `run-diag.py`、`scenario-B-retry.toml`、`observe-z3.so`、`observe-z3.c`、`scope-ranges.h`、`effective-config.md`、`rv64d.ir`（符号链接）复制到新目录，`isarch.bin` 换成新构建的二进制（自包含：`ISLA_DIAG_SELF_CONTAINED=1 ISLA_DIAG_BINARY=isarch.bin`）。`run-diag.py` 里把 clause 从 `LOAD` 改成 `STORE`（grep `--clause=`、`self.clause`、缓存目录名），其余同 LOAD 探针（`PATH_LIMIT=3600`）。
2. 先跑 **STORE 300 秒（程序限时 300／外限 420）`-T 64`**：看 `root_outcomes`／`all_outcomes`（solver_unknown、timeout 等）、`region_first_unknown_summary`（位置与 purpose）、`rejection_site_rows`、`PATH_ACCOUNT`、峰值 RSS、`progress.tsv` 的 `active`。
3. 若出现 `solver_unknown`（尤其落在嵌套区域内）：同场景再跑一次，场景 TOML 打开 `partial_commit_solver_unknown = true`，对比 root outcomes、normal 终态数、根 success 数。若没有 Unknown，如实写明，不要为了凑对比而改配置。
4. 看不到足够信息再放宽到 600 秒，不更长。
5. task 的可执行文件写绝对路径（`/usr/bin/env`）；`scheduler/runtime/daemon/run/resource-limits.json` 的 `jobs` 里给每个新 id 加 `rss_limit_bytes` 68719476736；task 的 cores 64；节点固定 `public-Super-Server`；队列 id 唯一；`python3 scheduler/scripts/append_queue.py --batch` 提交，本回合内轮询 `scheduler/runtime/daemon/run/results.jsonl`。本机已有其他 Codex 探针时先等候，不并行抢核。
6. 汇总：STORE 与 LOAD 的 Unknown／拒绝来源差异；按位置给出前几个站点、对应 Sail 操作，最小改法意见（只写意见）；开关对比数据（若有）。写入 `result-store-probe.md`，先结论后例子。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；git 写操作由 Claude 做（worktree 创建除外）。
