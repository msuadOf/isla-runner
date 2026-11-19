# 实施：把 workaround 配置里的执行限制条目全部注释掉，并让 `make solve-*` 不再用这些文件整体覆盖 `-C` 配置

## 背景与用户指令（2026-11-18，三令五申"不要限制"）
用户要求：Workaround 目录里关于执行限制的相关东西，**全部关闭、失效、注释掉**；探索限制一律不设，只保留时间/内存等外层硬限制。审计结果（只读）：`/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-06-workaround-configs.md`——`sail-riscv/configs/isla/workarounds/*.toml` 共 78 份，**284 个限制条目**：`max_forks_per_branch = 1`（75 项）、`[[execution_limits.path_merge.regions]] kind = "fork_limit"`（129 项，122 项预算 1、7 项预算 0 全在 `vvtype.toml`）、`sample_bias`/`sample_bias_direction`（24 个区域内）、`on_limit_reached = "concretize"`（78 项）、`[execution_limits.case_quota] Illegal_Instruction = 2`（`vvtype.toml:32–33`、`vxsg.toml:22–23`）。该文件末尾有**逐文件关闭清单**（每个文件的分支/到限/区域/配额的原始行号区间，区间包含首尾；区域列格式 `起行-止行=预算`，可选后缀 `/分母f`、`/分母j`；带偏置的区域，起行+3 和 +4 是两个采样键；最后一列是 `isla/scripts/run.mk` 里的默认绑定行号）。
另外：`isla/scripts/run.mk`（约 :109–:142）给 76 个 `make solve-*` 目标追加 `--execution-limits-config <这些 TOML>`，而 isarch 读取后**整体替换**主 ISA 配置（`-C`）里的 `execution_limits`（`isla/src/isarch_main.rs:662`）。注释掉限制后这些文件只剩 `[execution_limits]`、`strict = false`、`ir_sha256`，仍会把 `-C` 里的 `execution_limits.path_merge`、`solver` 等设置整体清空，**路径合并会被悄悄关掉**——必须处理。

## 工作树
1. Sail 子模块：`.worktree/sail-no-limits-20261118`，分支 `fix/sail-workaround-no-limits-20261118`（基于子模块 `isarch`）。
2. Isla：`.worktree/isla-run-mk-no-limits-20261118`，分支 `fix/isla-run-mk-no-limits-20261118`（基于 isla `isarch`）。
只改这两个工作树；git 提交在各自分支内完成，不 push，不合入（我来合）。

## 要做（详细）
### A. Sail workaround 配置（78 份，写一个确定性的脚本批量处理，脚本放审计目录旁的 `raw/no-limits-impl-20261118/` 并保留）
1. 以审计清单为起点，但**不要盲信行号**：脚本先按内容解析每份 TOML 的行（用 `tomllib` 解析加行号定位，或逐行状态机），识别并注释以下条目，核对数量与审计一致（284 项，分类与数量对上；不一致的列出差异并以实际文件内容为准）：顶层 `max_forks_per_branch`、`max_forks_per_path`、`max_backjumps_per_loop`、`max_path_depth`、`max_fork_pct_per_branch`、`max_fork_pct_check_delay`、`call_context_depth`（若是限制）、`on_limit_reached`；`[[execution_limits.path_merge.regions]]` 里 `kind` 为 `fork_limit`/`limit_filter`/`branch_limit` 的整张表（含表头与全部键，含 `sample_bias`/`sample_bias_direction`）；`merge_policy` 里 `mode = "off"`/`Off` 的区域（若有，列出，按"限制 merge 的开关"一并注释并在报告中标出）；`[execution_limits.case_quota]` 整张表。
2. **注释而不删除**：每行前加 `# `（保持缩进与原行内容，便于审阅 diff 和回退）；表头也注释；在文件顶部（`[execution_limits]` 之前或其下一行）加一行中文注释说明："执行限制条目已按用户 2026-11-18 决定整体注释；探索限制一律默认不设"。注释掉的表头下面原本属于它的注释说明行保留。
3. **保留** `[execution_limits]`（独立配置加载器要求顶层表存在，见 `isla/isla-lib/src/config.rs` 约 :1795、:1908 的校验：`enabled=false` 与其他字段共存会被拒绝，所以不要写 `enabled = false`）、`strict = false`、`ir_sha256`。
4. `vvtype.toml` 里已过时的说明（约 16–18 行关于不同 IR 分支位置共享区域预算、6–7 行"每条指令不超过 100 条"的目标）更新为反映现状的一句话（限制已关闭，不再有预算/配额）。
5. **逐份验证**：脚本对每份文件用 `tomllib` 解析，断言（a）解析成功；（b）活动键只剩 `execution_limits` 表下的 `strict`、`ir_sha256`（及若干你判断必须保留的非限制键，列出）；（c）不存在任何 `max_forks*`、`on_limit_reached`、`case_quota`、`fork_limit` 区域的活动条目；再用 Isla 自带的配置加载器验证"独立配置加载"不报错：构造最小命令行 `isarch ... --execution-limits-config <文件>`（不需要真的执行，用一个很小的 `--help`/空 clause 或 isla 的配置单元测试入口；先检索现有的加载测试，复用；也可对每份文件调用 `isla_lib::config` 的解析函数写一个一次性的 Rust 测试/示例，放在工作树里并提交为测试）确认 78 份都能被解析、且解析出的 `execution_limits` 无任何限制。
### B. `isla/scripts/run.mk`
6. 去掉 76 个 `make solve-*` 目标对这些 workaround TOML 的 `--execution-limits-config` 绑定（约 :109–:142 及各目标行；审计说有一个失效绑定 `solve-MVVCOMPRESS` 在 :142 指向不存在/失效的文件，一并处理），使 `-C` 里的 `execution_limits`（路径合并、求解设置）不再被整体覆盖；**保留来源校验（ir_sha256）的需求**时，说明如何保留（若 `ir_sha256` 校验只靠这些文件，则改为在不覆盖 `execution_limits` 的前提下保留；若做不到，在报告里写明取舍并选"不覆盖 `-C`"）。先检索 `run.mk` 的结构与 `isarch_main.rs:662`、`:380` 的行为再改，不要新创平行机制。`make solve-MRET` 之类的目标要仍能构造出正确的命令行（用 `make -n solve-MRET`、`make -n solve-MVVCOMPRESS` 打印验证，不实际运行）。
### C. 记录
7. 报告：数量对账表（审计数 vs 实际注释数，逐类）、脚本位置、验证结果（78 份解析、无活动限制键）、run.mk 改动前后对比（`make -n` 输出节选）、未验证项。**报告用绝对路径**追加到 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节「workaround 执行限制注释」（写前重读、局部编辑）；原始/脚本数据放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-impl-20261118/`；不要写进工作树里的 `agents/` 下的 result.md。

## 规则
- 不改 Isla 源码逻辑、不改 Sail 模型（`.sail` 文件）；只改配置与 run.mk；中文注释；不用环境变量；防御性：解析失败就停下报告。
- 其它 Codex 任务在跑；不要碰其它工作树；单步 30 分钟无进展停下汇报；不需要跑 isarch 实验。
- 另有 10 个只读审计（区域引擎、执行器核心、配置解析、SMT 层、isarch、父仓库脚本、其它二进制、写死常量、文档测试）在并行进行，它们的汇总清单会交给后续的"去除实现"任务；本任务只做 Sail workaround 配置与 `run.mk`。

## 更正（用户 2026-11-18，覆盖上文 A 节"注释"的做法）：直接把 `workarounds/` 目录去掉
用户明确："**你直接把 workaround/ 目录给去掉就好了。**" 因此：
1. **`git rm -r sail-riscv/configs/isla/workarounds/`**（整个目录删除，不再逐行注释）；提交说明写清：用户决定，执行限制/workaround 配置全部去掉，旧内容可从 git 历史（基线 `d877550e`）找回。审计清单里的 284 项限制和每份 TOML 里的 `strict`、`ir_sha256` 来源校验字段随目录一起消失。**同一提交前先做对账**：把目录里每份文件的非限制内容（如果有除上述限制、`strict`、`ir_sha256` 之外的**其它**有效配置键，例如 merge_policy 的非 Off 设置、region 的 `limit_filter` 之外的用途）列出来，逐项说明是否仍被需要；若有仍需要的，迁到合适的位置（例如 `sail-riscv/configs/isla/` 下一份不含限制的基础配置），不能因为删目录丢掉与限制无关的设置。
2. **清理所有引用**：`rg -n "workarounds?" ` 全仓（父仓库 `/data1/baiyifan/workplace/isla-runner`，含 `isla/`、`sail-riscv/`、`scheduler/`、`specs/`（特别是 `specs/ir-workflow.md` 的"严格 workaround"与 IR 来源哈希绑定）、`README.md`、`Makefile`、`scripts/`、`difftest-xiangshan/`、`isla/scripts/run.mk`、`isla/src/isarch_main.rs`（约 :380 的 IR 哈希检查、:662 的 `--execution-limits-config` 加载）、`isla/isla-lib/src/config.rs`（独立配置加载器约 :1795、:1908）、测试）。对每处引用判断：删除/改写/保留，并实施。尤其：
   - `isla/scripts/run.mk`：去掉 76 个 `make solve-*` 对这些 TOML 的 `--execution-limits-config` 绑定（约 :109–:142，含失效的 `solve-MVVCOMPRESS` :142），使 `-C` 里的 `execution_limits`（路径合并、求解设置）不再被整体覆盖；`make -n solve-MRET`、`make -n solve-MVVCOMPRESS` 验证命令行。
   - IR 来源校验（`ir_sha256` 的 advisory 告警）原本靠这些文件：既然用户说"只作来源记录、不当有效性门槛"，删除对应检查/告警，或改成不依赖这些文件的来源记录；文档同步改（`specs/ir-workflow.md` 等），不要留悬空的路径。
   - `--execution-limits-config` 这个 CLI 选项本身：如果删除目录后没有使用者，保留选项但文档里说明缺省无；**不要**删除 Isla 的独立配置加载能力（通用功能）。
3. 验证：`rg -n "configs/isla/workarounds"` 全仓无悬空引用（历史归档 `agents/**` 的冻结记录不改，在报告里列出失效的归档类别）；`make -n` 打印的命令行不含已删文件；Isla 相关单元测试里若依赖这些文件，改成内嵌夹具并通过（`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib config::tests -- --test-threads=1` 与 isarch 配置/CLI 测试）。
4. 报告章节名改为「workaround 目录删除」，其余要求（绝对路径、原始数据位置、对账表、未验证项）不变。
