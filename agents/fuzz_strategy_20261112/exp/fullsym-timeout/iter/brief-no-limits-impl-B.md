# 实施 B：父仓库里残留的探索限制（difftest 配置、scheduler 缺省、文档示例）

## 背景（用户 2026-11-18，三令五申"不要限制"）
探索类限制一律缺省不设；只保留时间/内存等外层硬限制。审计报告 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-07-repo-scripts-make.md`、`area-10-docs-tests.md`（与父仓库有关的文档项）。**注意分工**：`sail-riscv/configs/isla/workarounds/` 目录的删除与 `isla/scripts/run.mk` 的 `--execution-limits-config` 绑定清理由另一个任务（`brief-no-limits-workaround-impl.md`）做，**你不要碰**；Isla 库代码里的限制由 A1/A2 做，**你不要碰 `isla/` 子模块**。

## 工作树
`.worktree/parent-nolim-20261118`，分支 `fix/no-limits-parent-20261118`（基于父仓库 master）。只改父仓库自己的文件；git 提交在本分支内完成，不 push，不合入。

## 要做（详细）
1. **difftest 烟雾测试配置**（area-07 第 1、2 项）：`difftest-xiangshan/smoke/isarch-fuzz/campaign.toml`（:3、:8、:17 附近）、`export.toml`（:3、:16、:25 附近；:11 的 `class_cap=1`、:12 的 `path_cap=1000000`）：删除截断动作（`on_limit_reached="truncate"`）与限制区域表（`[[execution_limits.path_merge.regions]]` 里 `kind="branch_limit"`，要求填 `max_forks_per_branch`——整条规则删除）；保留合并开关。`class_cap=1` 是初始 corpus 配方（每个守卫类一个 corpus entry），**明确保留并加一行注释说明**；`path_cap=1000000` 删除（A1 正在让通用枚举缺省不限；仅删该行在当前基线上会退到 65536，所以**本条在 A1 合入前只写进报告，不要提交删除**——先做其余各项，把这一行留作待办写进报告）。用 `python3 -c "import tomllib;tomllib.load(open(f,'rb'))"` 验证两份配置仍可解析。
2. **scheduler 停写终止缺省**（area-07 第 5 项）：`scheduler/native/worker.py:158` 的"停写终止"缺省改为**关闭**（显式配置才启用；完整 DAG 批次用现有继续选项隔离单项失败，只调整批次停止范围）；`scheduler/native/worker.py:156`、`scheduler/native/controller.py:37` 的预防性**磁盘阈值**属外层资源保护：缺省保留阈值检查但在不限探索运行中**降为告警**，实际 I/O 故障仍按基础设施故障处理——先读这几处，说明现有行为与你的改法，保持改动最小、通用；新增/修改的开关用配置或命令行参数，不用环境变量；TDD：`scheduler/tests/` 先写失败测试（缺省不因停写终止；显式开启仍终止；磁盘阈值告警 vs 故障），`python3 -m pytest scheduler/tests -q` 全部通过（先记录改前通过数）。
3. **scheduler 文档示例**（area-07 第 4 项末句）：`scheduler/README.md:25`、`scheduler/MAKE_INTEGRATION_PLAN.md:42` 里求解时限示例，按"时间限制属外层硬限制，保留；示例里的探索限制类参数删除"调整，不改时间类。
4. **文档中属于父仓库、与限制有关的项**（area-10 文档 5 之外的）：`README.md`、`specs/` 里写着具体探索限制缺省值（如 8192、16、64、1024/65536、25 GB 等）的段落：加版本限定或改为"缺省不限"，历史记录（`agents/**`、`specs/TODOs.md` 的冻结段落）**不改原文**，必要时在原处加"原结论适用版本、现行入口见…"一行。`specs/ir-workflow.md` 与 `README.md:60` 里关于 workaround 的内容**不碰**（属于 workaround 目录删除任务）。
5. 其余父仓库脚本（`scripts/`、`Makefile`、`tools/`、`difftest-xiangshan/*.sh|*.py`）里的限制类缺省：area-07 已列的处理；审计没列但你扫到的，写进报告，不擅自扩大改动；`tools/fuzz/*.py` 等历史备份不改。

## 验证与规则
改动小而准；`git diff --stat` 附在报告；中文；防御性编程不写 fallback；不用环境变量做开关；不过度测试。**报告用绝对路径**追加到 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节「去除限制 B：父仓库」（写前重读、局部编辑），数据放 `.../iter/raw/no-limits-impl-B-20261118/`。单步 30 分钟无进展停下汇报。
