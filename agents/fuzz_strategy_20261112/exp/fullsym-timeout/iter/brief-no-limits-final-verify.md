# 最终核查：isarch 上所有探索限制是否都已去除；找遗漏并去除

## 背景
用户三令五申：**探索限制一律默认不限制**（步数预算、嵌套深度、片段数、max_forks_*、max_backjumps、max_path_depth、max_fork_pct_*、on_limit_reached 截断、class_cap/path_cap、finite_domain_max、队列/批量/缓存条数上限、隐式输出预算、写停滞终止等）。只保留外部硬限制（时间、内存、磁盘告警）。10 路审计报告在 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-01..10`；已合入：A1（`4f3683ab`）、A2（`b8b3a026`）、B（父仓 `92a6fda8`）、workplace 目录删除、有限域去 64（`6cdce385`）、求解器超时 dead（`2731b181`）。isarch 现为 `6cdce385`，父仓 master `cc55a55d`。

## 任务
1. 新建工作树 `.worktree/isla-no-limits-final-20261119`（分支 `fix/no-limits-final-20261119`，基于 isarch）与父仓对应工作树（基于 master）。
2. 逐条核对 10 份审计报告里列的每一项限制：已去除/缺省已不限/保留（外部硬限制，需写明理由）/**遗漏**。表格列出，附文件:行号证据。
3. 独立再搜一遍（不要只信审计）：`rg` 数值常量与配置项（`max_`、`limit`、`cap`、`budget`、`threshold`、`_max`、`truncate`、`first_n`、`take(`、`.min(` 作用于探索数量处），isla-lib、src/isarch、scheduler、difftest 配置、README/specs 文档示例、测试夹具里写死限制的配置。非 isarch 路径工具（isla-axiomatic/litmus/footprint）只列清单，不改。
4. 对遗漏项：缺省改为不限；配置位置按 `[execution_limits.path_merge]`/`.solver` 新布局，旧字段直接报错、不留兼容；无环境变量；有/无 Z3 共用逻辑；文档与测试同步。不得改变 Sail 标准行为，不得加模型专属特例。
5. 测试：配置测试、区域串行（`RUST_MIN_STACK=67108864`）、`nested_merge_` property；不要过度测试。
6. 在 isla `agents/guides.md` 规则不变；提交到分支，不合入主线。报告写入 `$D/result.md` 新章节，先结论（遗漏几项、已修几项），再表格。中文、cargo fmt、单步 30 分钟无进展停下。
