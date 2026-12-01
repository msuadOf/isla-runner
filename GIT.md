# Git 版本与工作树边界

本文记录 isla-runner 的版本管理规则。目录职责见 [specs/project-structure.md](specs/project-structure.md)，初始化命令见 [README.md](README.md)。

## 根仓的双议题版本

`float` 与 `memory` 是根仓分支，各自提交两个子模块gitlink和 `specs/topic-version.json`。本机分别检出于 `.worktree/runner-float`、`.worktree/runner-memory`，原master及dirty工作区保留。版本、发布前提及更新步骤见 [双分支说明](specs/topic-versions.md)。获取远端引用不等于已更新根仓版本；子模块提交应先可从正式远端获取，再推根仓议题分支。

## 父仓库固定的源码

`isla/` 与 `sail-riscv/` 是父仓库记录精确 commit 的 Git submodule。`.gitmodules` 记录获取地址，`160000` gitlink 记录实际版本；分支名不代替 gitlink。更新其中任一源码版本时，先确认目标 commit、remote 与工作树状态，再由父仓库显式移动对应 gitlink。不要用 `git submodule update --remote` 隐式推进版本，也不要为了匹配 gitlink 对已有修改运行 reset 或 clean。

`./init.sh --submodules-only` 只初始化缺失的子模块或核对已有 checkout。已有 HEAD 与 gitlink 一致时，即使有未提交修改也保留；HEAD 不一致时停止。`./init.sh` 的其他初始化动作处理独立仓库，执行前也须检查其本地修改。

## 独立仓库与运行证据

`sail/`、Ara、assembly-gen、difftest 及 XiangShan 上游 checkout 不由上述两个 gitlink 固定；它们的实际 commit、branch、dirty diff 与构建配置要分别记录。父仓库提交只固定它跟踪的源码与文档，不能声称同时固定这些独立仓库里未提交的实验状态。

每次 IR 生成或测试应记录受测的源码 commit、IR 哈希、配置、关键工具版本和输出位置。历史结果以生成当时的 provenance 为准；当前状态及是否需要复验见 [specs/TODOs.md](specs/TODOs.md)，逐次记录见 [docs/RESULTS.md](docs/RESULTS.md)。

提交或迁移前检查根仓库及相关子仓库的 staged、unstaged 和 untracked 内容。移动文件时先保留用户已有修改，再核对目标文件和引用。发布父仓库 gitlink 前，确认引用的子模块 commit 可从记录的 remote 获取。

同一改动涉及两个子模块时，先在各自仓库提交，再由父仓库同时更新两个 gitlink。


## 增量审查参照

Isla 统一以 `0008fae76f4cff86dae1a036d889f0414c228e9d` 为共同基准核对实际生产代码增量。当前任务的短期基线仍需明确，以区分继承改动与本次改动；大IR、归档数据行数不能代替生产复杂度统计。必要性与最小化原则见 [项目验收口径](specs/GOAL.md)，本次审查见 [共同基准审查](agents/float_review_closure_20261102/baseline-0008fae/isla-review.md)。

## 提交说明格式（2026-11-29 用户要求）

isla、sail-riscv 等子仓库与父仓库的提交一律用 `类型(范围): 中文描述`，例如 `feat(ir): 支持用配置常量替换 Sail 函数调用`、`fix(merge): 循环拆片在共同出口跳过已失活的局部槽位`。

- 类型：`feat` 新能力，`fix` 缺陷修复，`perf` 性能，`refactor` 不改行为的重构，`test` 测试与回归场景，`docs` 文档，`chore` 维护（指针、清理、配置杂项）。
- 范围取改动所在模块：isla 内如 `merge`、`smt`、`ir`、`primop`、`config`、`isarch`、`path-merge`（回归场景与运行器）；父仓库如 `status`、`docs`、`agents`、`isla`（子模块指针）、`codex`。
- 描述用中文，说清改了什么；需要时空一行写正文（前后对比、原因、影响）。不用"测试：""修复："等中文前缀。
- 粒度：一个功能（一个 feat、一个修复、一组同质的测试）一个提交，不要拆碎；同一功能的实现与它的回归测试放在同一提交；只有不同功能或互不依赖的改动才分开提交（2026-11-29 用户要求）。
- **不 rebase**（2026-12-01 用户要求）：用户依据合入 isarch 的合并提交做 review，rebase 只会改写分支历史、制造无谓的变动。
  - 私有分支落后于主线时，不让 Codex rebase 到主线，由 Claude 在合入时用 `--no-ff` 合并；有冲突就在合并提交里解决，并在说明中写清。
  - 需要用最新主线做验证时，把 isarch **merge** 进私有分支，不要 rebase。
- **交付前整理提交**（2026-12-01 用户要求）：Codex 在私有分支上的中间提交（修补、调试、阶段快照）在交付前合并成按功能划分的提交，一个功能一个提交，实现和测试放在同一个提交里。交付的分支应当一眼能看出改了哪几个功能。
- 合入：把私有分支合入 isarch 时用 `git merge --no-ff`，合并提交的说明必须概括本次合入的 git diff，方便后续 review（2026-11-29 用户要求）。格式：标题 `merge(范围): <一句话概括功能>`（不写分支名，分支名里含任务名）；正文分几行写清——改了哪些模块或文件（附 `git diff --stat` 的要点）、行为变化（前后对比）、新增或修改的测试、验证结果（矩阵格数、库测试、实测数据）、已知限制。父仓库移动子模块指针的提交同样写这份概括。

## 不把计划里的编号带进代码与提交（2026-11-29 用户要求）

计划、分析、简报里为了叙述方便用的编号——场景编号（A1、B13、L7、L15……）、能力要求编号（R1–R15）、判据代号（M1–M6）、方案步骤编号（1.1、4.3……）、任务名（`seg-scope20`、`pin-a16`……）——只属于 `agents/` 下的文档，与真实功能无关。

- **代码、测试名、文件名、目录名**中不出现这些编号，按对应的功能命名，例如 `loop-exit-merges-split-slices.sail`，不写 `L16-…`；Rust 测试函数名、注释同理。
- **提交说明**（含合并提交和父仓库指针提交）中不出现这些编号与任务名，直接写改了什么功能、修了什么问题、验证了什么。可以写 Sail 文件与行号、函数名、指令名（如 `vmem_write_addr@298`、SD、LOAD），这些是真实对象。
- 文档里引用代码时可以把编号和功能名对照着写，但以功能名为准。
