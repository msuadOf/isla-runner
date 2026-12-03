# 简报：path-merge 测试一次性重构（sol high，2026-12-03）

## 目标

把 `test/path-merge/` 重构成：
1. 目录按能力分 9 组，场景改名、删重复；
2. 新 `.shape.kdl` 描述符号执行结果的 DAG（分叉、汇合、叶子的约束与代码位置），**参与 PASS/FAIL 判定**，取代只写守卫且不参与判定的旧 `.shape`；
3. 运行器不再按目录名决定行为；
4. 删除已失效的 bash 端到端测试。

用户要求一次性全部改完再统一跑全矩阵，不分阶段合入。

## 必读

- 方案：`/data2/baiyifan/workplace/isla-runner/agents/isarch_tests_refactor_20261203/plan.md`。
- **`.shape.kdl` 规格（权威）**：同目录 `shape-example.md`。语义、节点表、结构规则、比对步骤都以它为准；有冲突或规格没覆盖到的情况，停下写进报告，不自行发明语法。
- 重映射：同目录 `remap-v2.json`，键是旧路径 `组/名`，值是新路径；值为 `null` 表示删除。人读版是 `remap-v2.md`，删除理由也写在里面。
- 公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`。

## 工作树

- `/data2/baiyifan/workplace/isla-runner/.worktree/isla-pm-tests102-20261203`，分支 `perf/pm-tests102-20261203`，基于 isarch `d2194726`（已建好）。
- 构建产物、venv、日志一律放工作树内（`target/`、`.tmp/`、`codex-out/`），不用 `/tmp`。

## 要做的

### A. property 导出结果 DAG 所需的事件（Rust，唯一的 Rust 改动）

现状：`src/property/paths.rs` 的 `--dump-paths` 对每条交付路径写出守卫、返回值、合并记录数等，但没有分叉、汇合的位置。

要求：
- 每条交付路径增加一个有序事件列表，覆盖：
  - **分叉**：源码位置（Sail 函数名 + 行号），以及该路径所走臂的条件。合并后的路径要能看出参与汇合的各臂条件。
  - **汇合**：源码位置，取汇合后继续执行的第一条语句；参与汇合的各臂守卫。
  - **结束**：位置和终态，即 normal／exit／exception／assert。
- 先查清楚：分叉在 trace 里的记录方式（`isla-lib/src/smt.rs` 的 `Event::Branch` 等）、汇合在 `isla-lib/src/executor/region_engine.rs` 里的位置，以及 IR 指令的 `SourceLoc` 能否给出 Sail 行号（场景由 `isla-sail` 编译）。拿不到行号的情况写进报告。
- 二元合并在同一位置连续发生时，导出成一个 n 臂汇合。
- 输入名：`.shape.kdl` 的 SMT 表达式用场景 TOML `inputs` 的键（如 `path_x`），导出或运行器负责把 Isla 符号换成这些名字。
- **可行性关卡**（内部关卡，不是分阶段交付）：规格第 1 节假定结果 DAG 总能写成嵌套结构。A 做完后，先在 `control/nested-diamond`、一个循环场景（如 `loops/loop-local-table-proof`）、一个 flat 模式格上，用导出重建嵌套树。可能不成立的地方有：flat 模式、循环回边、顶层续接合并（`top_level_continuation`）、部分提交前缀（`partial_commit_prefix`）、被调函数返回处的汇合。任何一处无法嵌套，或者 `SourceLoc` 给不出 Sail 行号，**停下汇报，不要做 E**。报告里写清是哪种结构、导出长什么样。
- JSON 字段由你设计，要求运行器仅凭它就能重建 `shape-example.md` 第 5 节第 3 步的嵌套树。
- **不改执行行为**。先写失败的单测：一个菱形在 off 和合并两种模式下导出的事件，再实现。

### B. 运行器支持 `.shape.kdl` 并参与判定

- 依赖 `ckdl`（PyPI，KDL 2.0）。在工作树 `.tmp/venv` 建 venv 安装。`make test-path-merge` 增加变量 `PATH_MERGE_PYTHON`，缺省 `python3`。README 写明安装方式。
- 按 `shape-example.md` 实现：
  - 解析和结构规则检查（第 4 节）；
  - 标签核对：Sail 源码该函数该行的注释里有 `@fork／@join／@leaf 标签`，行号也参与比对；
  - 从 A 的导出重建实际树，逐层比对。臂按条件配对，SMT 等价判定复用 `run_scenarios.py` 现有的 `equivalence`／`query`（z3 命令行）；
  - 整体检查：guard 两两不相交、合起来覆盖全部输入；
  - FAIL 时报出错节点的位置路径和 Z3 反例。
- 模式对应：
  - `mode off`；
  - `mode merged` 同时用于 recursive 和 flat，结果不同时分写 `mode recursive`／`mode flat`；
  - long 配置结果不同时，在 `mode` 节点上加属性 `profile=long` 另写一段。这是对规格的唯一补充。
  - B64 与 B129 必须用同一份期望。
- **`.shape.kdl` 不一致即 FAIL**，进 `result.errors`，不再走 `record_diagnostic`。
- 删除旧的 `.shape`／`.off.shape`／`.long.shape` 及其 ruby `check_paths.rb` 调用。`check_paths.rb` 文件本身如果别处还在用就保留。
- 增加 `--bless 场景名…`：把实际结果写成 `.shape.kdl` 初稿，按规格格式输出。比对模式下从不改写文件。
- `expected_outcomes`、`join_probes`、`must_merge`／`must_not_merge` 等现有判定全部保留不动。
- `test_run_scenarios.py` 补 KDL 解析、结构规则、配对、错误报告的单测。

### C. 运行器与目录名解耦

现状，以下行为依赖目录名：
- `finite_merge_capability`（`run_scenarios.py:235`）认 `group == "merge-everything"`；
- `validate_loop_metadata`（`:195`）、`validate_capability_xfails`（`:246`）、`:1104`、`:1372`、`:1476` 认 `group == "loops"`；
- `read_scene`（`:295-296`）要求元数据里的 `id`／`group` 与路径一致。有 3 个场景显式写了 `group`／`id`：`comparison-guarded-merge`、`sequential-top-level-product`、`top-level-dead-string-split`。

改法：
- 改成场景 TOML 里的显式字段。例如 `finite_merge = true` 取代按 `merge-everything` 目录的判定；循环检查按是否登记了循环字段决定，不看目录。字段名你定，写进 README。
- 原 34 个 `merge-everything` 场景补上新字段，保证行为与改前完全一致。
- 删掉场景里显式写的 `group`／`id`。

### D. 按 remap-v2 搬目录、改名、删除

- 用 `git mv` 搬 `.sail`。名字改了的，场景内部引用（如 `id`、探针说明）同步改。
- 两个删除项按 `remap-v2.md` 处理：
  - `join-grouping/five-labels` 直接删；
  - `merge-failures/distinct-register-references` 删掉，`guarded-register-reference-read` 的内容保留并改名为 `arm-reference-distinct`（json 里已体现）。
- 删除后核对：被删场景的期望是否已被保留场景覆盖，没覆盖的写进报告。
- `long.toml`、README、`REVIEW.md` 等引用旧路径的地方全部更新。

### E. 为全部场景生成 `.shape.kdl`

- 给每个场景的 Sail 源码加 `// @fork／@join／@leaf 标签` 注释。只在行尾加注释，不改行号。标签名按语义起。
- 用 `--bless` 生成初稿后**逐个核对，不能把现有错误行为写成期望**：
  - 叶子的 guard 和值与 `expected_outcomes` 逐输入一致；
  - `must_merge` 场景在合并模式下必须有对应的 `join`；
  - `must_not_merge` 场景不得出现被禁止的汇合；
  - 与 `join_probes`、`capability_xfails` 登记的已知缺口一致。
- 核对不过的：如实保留为 FAIL，或沿用现有 `capability_xfails` 机制登记，并在报告里逐个列出。
- 超过 200 行的 `.shape.kdl`（多半是循环展开）列进报告，不发明折叠语法。

### F. 删除 bash 端到端测试

- 删除 `test/isarch/test_isarch.sh` 和整个 `test/isarch/cli/`。
- `test/isarch/fixtures/` 仍被 `exec.rs` 的单测引用，保留。
- 更新引用：`configs/pma_bad_overlap.toml`、`configs/memory_sym.toml`、`configs/memory_bad_overlap.toml` 的注释，`specs/isarch-cli.md:262` 一带，以及 Makefile／README 里的入口。
- 本任务不碰 `test/isarch/misaligned_access/`，它另开任务改写成 Sail 场景，因为它跑的是 RISC-V 模型加页表，不是 path-merge 场景。

### G. 收尾：跟上 isarch 最新提交

全部完成后，把分支 rebase 到当时 isarch 的最新提交。如果 `d2194726` 之后有提交在旧目录下新增或修改了场景，要逐个处理：按能力归组、改名，加标签注释，生成并核对 `.shape.kdl`。处理过的场景在报告里列出。rebase 之后重跑验收。

## 不许做

- 不改 isla-lib 的执行、合并逻辑，A 只加导出。
- 不改场景的 Sail 逻辑和 `expected_outcomes`，只加行尾标签注释和 C 的新字段。
- 不合并或改动 isarch 分支，不改 STATUS.md，不 push，不改子模块指针。
- 不把 `codex-out/` 提交进分支。

## 验收

- `cargo test -p isla-lib --release`、`cargo test -p isla --release` 全过。
- `python3 test/path-merge/test_run_scenarios.py` 全过。
- `make -C <工作树> test-path-merge PATH_MERGE_PYTHON=<venv python>` 全矩阵 0 FAIL。
  - 格数等于改前格数减去两个删除场景的格数；
  - 每个保留场景的每一格，改前改后结果逐项对应，在报告里给对照表；
  - 新增的 `.shape.kdl` 判定若暴露出真实不一致，单列说明，不要放宽判定去掉它。
- 冻结 SD／LOAD 不受影响：A 只加导出，说明理由即可，不跑长对照。

## 提交

按功能拆成中文提交，格式为“类型(范围): 描述”，例如：
- `feat(property): 导出交付路径的分叉与汇合位置`
- `feat(path-merge): .shape.kdl 结果形状参与判定`
- `refactor(path-merge): 运行器能力判定改用场景字段`
- `refactor(path-merge): 场景按能力重新分组并改名`
- `test(path-merge): 全部场景改用 .shape.kdl`
- `chore(isarch): 删除失效的 bash 端到端测试`

## 报告

写到 `codex-out/result-pm-tests102.md`，中文，先写结论。内容包括：
- A 的导出字段说明；
- 改前改后矩阵对照；
- E 中核对不过的场景清单；
- 超过 200 行的 shape 清单；
- 规格没覆盖、需要用户定的问题。

总时长上限 6 小时。单步 30 分钟没有进展就停下汇报。长跑的矩阵交共享 daemon（home `scheduler/runtime/shared-20261203`，条目 id 以 `pt102-` 开头），或在本机 `-T 64` 直接跑。
