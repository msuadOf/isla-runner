# 旧审计分支处置

已审完简报列出的 13 个 Isla 分支。4 个分支各贡献一组移植，5 个可清理，4 个保留作研究或复现。移植工作树为 `.worktree/isla-old-branches-20261119`，分支为 `chore/old-branches-20261119`，起点为 `isarch@92945c96`，交付头为 `4a51c5c3`。候选构建成功，回归无新增失败，PMP=2 两输入签收通过。合入和旧分支处置交给 Claude。

## 决定表

独有提交数按 `git log 92945c96..<branch>` 计，包含合并提交和不同分支共享的旧提交。逐分支另查了 `git cherry`、三点差异和当前对应源码。准备合入的分支也应保留到移植落地。 [审计底稿](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/audit/)

| 分支 | 独有提交数 | 判定 | 依据 | 移植与验证、现有实现或保留理由 |
| --- | ---: | --- | --- | --- |
| `exp/pure-summary-20261117` | 1 | C 保留 | `3ed85282` 有真实 IR 的读集分析和合成循环的摘要关系验证。 | 当前 `executor/region_summary.rs` 计算区域效应，原型额外生成并重新绑定返回关系。生产帧尚无摘要失效接线，调用者必须主动通知写入。真实 64 轮构造、终止性与收益未验证，原型还有构造预算。将代码保留在研究分支。 [原型结果](result.md#纯函数摘要原型) |
| `fix/fullsym-defer-exit-check-20261117` | 3 | B 可清理提交引用，保留现有工作树 | `fc470df1` 的区域推演出口统一认证由现行 defer 实现接管。 | `9d7fa139` 与 `executor/region_merge.rs` 已接入 `defer_exit_check`，在最外层先认证延迟义务，再认证退出候选。旧机器整数裁剪由 `e37858ba` 的出口活跃性、`17fb3953` 的局部 Poison 判定与缺省具体值合并接管。逐轮预算已有 `1ea3b6e1`、`4a9643b1`。工作树有 12 个暂存或未暂存的修改文件，仍须保留，详见下文。 |
| `fix/pmp-judge-samples-20261117` | 1 | B 可清理 | `ae69da1c` 是区域步数预算入口和测试夹具，独有提交未增加 judge 样本或接纳逻辑。 | `448f6416`、`ae8db4b3` 和 `c652949e` 后使用 `[execution_limits.path_merge].step_budget` 与 `--region-step-budget`。缺省不限，`-1` 同义，`0` 在判断路径前报配置错误。当前 judge 的执行与重放关系见下文。 |
| `feat/linearize-tri-strategy-grafted` | 1 | A 移植 | 当前有 `-L`、`-P`，仍缺逐函数 TOML 策略和检查至少一条可满足的正常完成路径。 | `7fcbc8ad` 移植 `b5e69141` 的 `none/full/bounded`、原语安全门及严格等价核对。保留两个旧 CLI 各自的改写语义，显式 CLI 优先，复用当前 Z3 枚举缓存。线性化策略单测 3 项、预处理管线 4 项。 |
| `feat/witness-randomization` | 1 | A 移植 | 现有求解 tactic 随机种子、非法指令编码多样化及见证影子诊断均与最终代表取值的入口不同。 | `4a51c5c3` 移植 `ed97b885` 到当前 `solve-state` 的 `gen` 代表。固定种子／自动选种子／关闭均可配置，CLI 使用显式 `auto`。同一认证模型给出前态、后态和返回值。定向 SMT 测试与固定 ITYPE CLI 对照见下文。 |
| `perf/region-filtered-exception-20261118` | 13 | B 可清理 | 本分支自己的 `c92f9079`／`5e11baee` 分别处理模型异常和 Sail match 失败。 | `3c4542c7`、`94250843` 已通过 `executor/model_exception.rs`、`executor.rs`、`region_summary.rs` 在真实抛出／失败位置过滤，保留现有缓存终态过滤。共享的逐根诊断／掩码补入 `exp/merge-all-candidates-20261118` 的移植组。 |
| `perf/merge-poison-slots-probe-20261118` | 11 | B 可清理 | `fca69a8a` 把已经单独实现的 Poison 候选接到旧整合探针。 | `c4d9237e` 合入实现，`17fb3953` 缺省启用，仅消除已证明不可观察的槽位。共享的逐根诊断／掩码由整合组移植。 |
| `fix/fullsym-pma-query-20261117` | 3 | A 移植 | `e2a2fe08` 已有慢查询 SMT2／统计导出，`caa1b084` 已有延迟 Z3 作用域。独有价值是慢查询资源分账。 | `3a49be57` 将 `960d0d14` 的线程 CPU、Linux 上下文切换／缺页与进程 RSS 接入现有导出。保留现有 CLI。旧查询并发限流在 N=1 对照没有整条收益，故取资源诊断代码。 |
| `exp/merge-all-candidates-20261118` | 10 | A 移植 | 逐根拒绝原因与 IR 调用链（`8e32b849`／`65d228c0`）、从掩码等式推出切片的上界（`aac06dcc`）仍缺。 | `f98d2fb4` 复用现行根区域诊断与有限域索引。有限域覆盖 SMT／无 SMT 及事务回滚。恒值裁剪、错误叶、具体值合并、延后调用效应检查和基本有限域分别由 `48a4e12e`、`17d6e2a4`、`203da29d`、`440c6121`、`8c054e6f` 接管。 |
| `exp/on-demand-solve-20261118` | 1 | B 可清理 | `b4c7fc3d` 是按需求解的第一版实验。 | 较新的实验实现 `9971520e` 从当前共享查询入口实现相同模式，覆盖完整前提、回滚和检查点重放。旧版实验还可从结果章节追溯。缺省增量策略仍由现行 `smt/query.rs` 实施。旧分支仍有工作树，须先保存未跟踪文件。 [早期实验](result.md#按需求解) |
| `exp/on-demand-retest-20261119` | 1 | C 保留 | `9971520e` 实际包含 Rust 求解后端、配置与测试。 | 两种模式的历史有限签收一致。10 分钟 LOAD 的 RSS 和根成功数退化，保留这份可复现实验实现。 [重测](result.md#最新-isarch-的按需求解重测) |
| `exp/sail-revert-recheck-20261119` | 1 | C 保留 | `154c7491` 内含成对 IR 生成、PMP 类型冲突与合法配置复验脚本。 | 以分支提交保留具体命令和复验产物索引。脚本依赖冻结的模型和目录，现有结果页继续作入口。 [记录](result.md#sail-符号写法还原分支复验) |
| `exp/translate-stats-20261119` | 1 | C 保留 | `abfc6bdf` 实际含 Rust 诊断，按 `translateAddr@13`、`pt_walk` 等位置选择记录，并读目标页表字段。 | 保留逐实例探针复现路径。通用位置和在途统计已有 `8bb1d22d`，本次逐根诊断补调用链。 [统计](translate-stats.md) |

## 两处需要单独核对的边界

- **区域步数为零。** `ae69da1c` 接受旧顶层 `region_step_budget=0`，把零交给推演，让它立即拒绝该区域，路径仍可用普通分叉继续。现行 `isla-lib/src/config.rs::parse_region_step_budget` 由 TOML 和 CLI 共用，公开入口只接受正整数与 `-1`，对应的配置单测也固定这一契约。正常 resident judge 先按现行配置探索，再恢复已完成的路径，用具体前态重判可达性及后态唯一性。读已有缓存时则直接恢复路径。旧零值影响旧版探索形态，不构成独立 judge 输入语义。本轮沿用现行规则。
- **延后出口检查的工作树。** `fix/fullsym-defer-exit-check-20261117@33b85a89` 仍检出在 `.worktree/isla-timeout-exit-check-20261117`。该树有 12 个修改文件，其中 `smt/deferred_assertions.rs` 同时有暂存、未暂存内容。它保存了旧义务实现和 `ISLA_OBLIGATION_DUMP_DIR` 实验。现行义务输出通过 `[execution_limits.path_merge.diagnostics].obligation_dump_dir` 或 `--obligation-dump-dir` 配置。对 `scheduler/runtime/` 进行只读引用核对，命中 10 份历史 JSON／JSONL 文件，未发现非历史队列配置命中。这个数字按文件计，含同任务的不同状态记录。保留工作树及其现有改动，清理分支引用应等工作树单独处置。

`exp/on-demand-solve-20261118` 检出于 `.worktree/isla-on-demand-20261118`，有未跟踪的议题目录和 `isla-lib/src/smt/on_demand_tests.rs`。本机 scheduler 运行目录中无该工作树路径引用。分支引用处置前仍须保存这些文件。

按简报给出的 SHA 复核了旧 KEEP-PORT 清单。本机未找到旧审计结果文件 `raw/old-branch-audit-20261119/report.md` 或题名为“旧分支审计”的旧结果章节，使用旧审计简报、各实验章节和当前源码交叉核对。 [旧审计简报](brief-old-branch-audit.md)

## 验证

使用本机、官方 Z3 5.4.0（`d6c9b4fbb`）、Sail 0.20.1（`446fb477`）。基线和候选均用 `ldd` 核对为 `libz3.so.5.4`，无需 `LD_PRELOAD`。模型输入沿用原 IR 及签收记录的来源信息，未重算哈希。 `make solve-%` 自带 `flock`，按简报用直接 `isarch solve-state` 做真实 IR 验证。

| 验证 | 基线 `92945c96` | 候选 `4a51c5c3` |
| --- | --- | --- |
| 区域库测试串行 | 243 通过，19 个既有忽略 | 243 通过，19 个既有忽略 |
| 有限域库测试串行 | 23 通过 | 24 通过，新增掩码测试在基线失败 |
| `nested_merge_` property | B64／B129 共 54 项通过 | 同样 54 项通过 |
| `path-merge` 全量场景 | 364 PASS，32 XFAIL，24 TODO | 按场景、位宽、模式及路径数逐项一致。两边首轮各有一次 A1/B64 Sail 编译超时，同口径单独重跑均通过 |
| 诊断、线性化和随机化 | 逐根起止和慢查询资源测试在原实现失败。线性化管线的阈值改写与安全拒绝两项失败。旧 CLI 不识别见证随机化参数 | 合并诊断 7 项、慢查询导出 3 项、线性化策略 3 项及端到端 4 项、求解器见证随机化 1 项通过 |
| 零预算公开入口 | 基线源码和配置单测约定拒绝 | TOML 单测通过，CLI 实测退出 1 并给出合法取值 |
| 构建和格式 | debug 测试及 property、release isarch 已构建 | debug 测试、property 和 preprocess、release isarch、`cargo fmt --all -- --check` 和 `git diff --check` 通过 |

定向和回归命令包括 `cargo test --locked -p isla-lib --lib --no-run`，用对应二进制串行运行 `executor::tests::region`、其余 `region_`、`finite_domain` 和定向测试。property 用 `ruby test/run_tests.rb --property-filter '^nested_merge_' --property-bin-dir target/debug`，场景用 `python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug`。使用 `cargo build --locked --release --bin isarch` 构建候选，按构建链接参数指定官方 Z3。最终提交整理只补了单测初始化和说明文字，真实 IR 使用的 release 代码与交付头一致。 [本机命令和日志](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/)

见证随机化使用原 IR、PMP=2、T32 及固定 ITYPE `0x00000013`。CLI 两次种子 42 输出同一份 `gen`，满足 123 项偏好中的 61 项。TOML 固定种子获得相同结果，CLI `off` 覆盖 TOML，输出与基线逐项一致。自动模式输出实际种子。首轮 TOML 运行触及 35 秒整进程外限，60 秒逐路径／70 秒整进程档复跑退出 0。 [对照数据](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/comparison.json)

### PMP=2 judge

使用原 IR、PMP=2 的 `pmp2.toml` 和两份 `judge-input-complete-r4.jsonl`，固定 LOAD `0x00008103`、T32、Z3 默认 tactic。开启路径合并、延后出口检查、延迟 Z3 作用域、见证求值和有限域。逐路径均为 600 秒。基线与首轮候选整进程外限 1,450 秒，另有 15 秒强制收尾。基线退出 0，完整恢复 68 批、2,174 条路径，样例接纳数 0／1。首轮候选也收集 2,174 条，恢复到第 37 批时触及外限，已恢复的 1,184 条路径签名和次数均与基线子集一致。

第二轮沿用参数并把整进程外限改为 1,800 秒，收集 2,174 条路径，在恢复第 32 批后触及外限。已恢复的 1,024 条路径签名和次数均与基线子集一致。第三轮只把整进程外限改为 2,700 秒，在 898.28 秒退出 0。基线实际用时 1,161.03 秒。各轮运行期间本机负载有变化，这些时间只记录签收进度。

第三轮完整恢复 68 批、2,174 条路径，路径签名及其出现次数与基线完全一致。样例 0 接纳 0 次，样例 1 唯一接纳。按各自记录顺序比较，样例 1 的 101 位守卫逐位一致，守卫与后态均唯一。接受路径的前后态寄存器、内存、ISA 状态、终态和返回值均相同。不同运行独立分配守卫记录 ID。 [基线命令](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/judge-baseline/argv.txt) · [首轮候选](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/judge-candidate/) · [第二轮](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/judge-candidate-retry/) · [第三轮](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/judge-candidate-final/) · [逐字段对照](../../../../../.worktree/isla-old-branches-20261119/output/old-branches/comparison.json)
