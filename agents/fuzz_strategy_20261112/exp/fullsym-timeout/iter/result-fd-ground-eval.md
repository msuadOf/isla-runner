# 有限域候选直接求值

**直接求值通过语义验证，性能收益取决于负载。** 本机 T64 的 LOAD 翻译根中位耗时增加 45.3%，600 秒内结束的根从 47 个降到 40 个。STORE 翻译根中位耗时下降 5.4%，400 秒内结束的根均为 28 个。全具体断言夹具中四处检查缩短到原耗时的约 16%–23%。LOAD 的 1800 秒采样条件未满足。

有限域候选可在 Isla 内判定时，四处检查现在直接得到布尔值。遇到未赋值的符号、不支持的运算或位宽，仍由原 Z3 路径处理。配置 `[execution_limits.path_merge]` 的 `finite_domain_ground_eval` 缺省为 `true`，设为 `false` 可复现原路径。 [简报](brief-fd-ground-eval.md) · [此前调用方分析](result-z3-simplify-callers.md)

## 实现与语义

Isla 工作树分支 `perf/fd-ground-eval-20261124` 从父仓 `92dc1577` 的 gitlink `d861e248f5ffd20179312319afe3b20efb02476d` 创建。代码改动保存在独立工作树。 [工作树][src] · [配置与入口][config] · [isarch 配置传递][cli]

- 复用 `B129`／`BV` 的位宽、补码加减、位运算、移位、切片、拼接和扩展。补齐定宽乘法和 128 位字的构造。求值器支持 1–129 位。分除、取余、数组、未解释函数等由原路径处理。 [位向量运算][bv] · [直接求值][ground]
- 检查了 `Exp::eval`。它消费表达式树并递归重写，比较、乘法等多种运算仍保留原运算节点。此处用显式栈读取 `Exp<Sym>`，通过候选表或已有定义取值，由同一求值循环处理原生 AST。原判断 `Ast::structural_bool` 的结构比较、化简仍是未判定时的入口。 `ConstBinding` 提供定义展开后的 AST 引用。 [常量折叠][smtlib] · [原布尔判定][no-smt] · [常量绑定][binding]
- 四个热点实际接收已展开定义并可能经过 Z3 化简的 AST。锚点可为切片、派生项或布尔子式，按原 AST 节点身份匹配候选。直接求值只读 AST，沿匹配的锚点取具体值，避免构造代入后的 AST。重叠替换服从同时代入语义。例如外层 `x + 1` 被恒等替换时，内层新增的 `x = 2` 不应穿过外层锚点。 [逐候选排除][prefix] · [联合与独立断言改写][rewrites] · [单锚点投影][projection] · [Z3 同时代入](https://github.com/Z3Prover/z3/blob/d6c9b4fbb/src/ast/rewriter/expr_safe_replace.cpp#L45)
- 候选顺序、排除所需的“确实发生代入”条件和残余约束认证沿用原判定。四处复用已有缓存键。联合条件已求得布尔值时缓存布尔字面量。未知的布尔值继续走原来的残余表达式处理。 [分支和投影测试][tests]

## 验证与运行口径

TDD 首次运行在新接口和配置字段未定义时退出 101。首轮调用点夹具把带独立残余约束的单锚点结果误写为 `Known`，按原路径的 `Bounded` 修正。源码复查确认重叠恒等代入的边界后，增加用例并停止旧二进制的 LOAD 预跑，正式对照从修正后的 release 二进制开始。 [红测][red] · [预跑退出][preliminary] · [测试][tests]

| 验收 | 结果 |
| --- | --- |
| 直接求值差分 | 4,096 个随机断言与赋值，覆盖 1、8、32、64、65、127、128、129 位和补码溢出。原始表达式和原生 AST 两种入口逐项等于 Z3 代入后化简。未赋值、分除和重叠恒等代入用例通过。20,000 层定义链在显式栈中完成。 [库测试][lib-test] |
| 三处候选循环 | 分支排除、联合改写、单锚点投影的开关对照分别通过，核对候选顺序与已有认证结果。 [库测试][lib-test] |
| Rust release 库测试 | `isla` 301 项通过。`isla-lib` 1,390 项通过、25 项忽略。25 项包含 24 项既有忽略和一项单独运行的耗时夹具。唯一失败为既有 `primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，在 `finite_domain(previous_level)` 断言处失败。 [入口库][rust-test] · [核心库][lib-test] · [已知失败](result-defaults-on-1124.md#代码和测试) |
| Sail I1–I5 | B64 的 off／recursive／flat 共 15 项通过，五组完成路径数依次为 3／2／2、5／2／2、4／2／2、4／3／3、3／2／2。 [逐项结果][sail-test] |
| `make -o build-isarch solve-MRET` | T32、程序／外限 30／45 秒，退出 0，生成两条用例。 [求解日志][mret-test] |
| `cargo fmt --all -- --check` 与 `git diff --check` | 通过。 |

构建使用 Rust 1.93.1 和官方 Z3 5.4.0（`d6c9b4fbb`）。Rust 主验收命令为 `RUST_TEST_THREADS=16 cargo test --offline --locked -j 16 --release --no-fail-fast -p isla-lib -p isla --lib`。拆开三个候选循环的夹具后，以相同 release 配置复验 `-p isla-lib --lib`。Sail 用冻结候选的 release `isla-property` 和现有 Sail 0.20.1 插件。 [构建日志][build] · [Sail 夹具][sail-test]

四场使用同一个 release `isarch`，在本机 `public-Super-Server` 顺序执行。LOAD 程序限时／外限为 600／630 秒，STORE 为 400／430 秒，均是 `-T 64`、逐路径 3600 秒和 bincode。关闭组给原 TOML 加一行 `finite_domain_ground_eval = false`，开启组读原 TOML 并使用缺省值。STORE 使用先前同机探针的 `--solver-on-unknown dead` 和 64 MiB 主线程栈软限，两组相同。LOAD 保留输入实参的 `--solver-on-unknown panic`。复用冻结的 `rv64d.ir`、`scenario-B-retry.toml` 和 LOAD `argv.json`。IR 来源为 Sail-RISC-V `2edce019`、VLEN128／ELEN64，SHA-256 沿用其已有来源记录 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。 [实验输入][inputs] · [旧运行口径](result-defaults-on-1124.md#运行口径) · [本轮执行脚本][runner]

## 四处检查的耗时

release 夹具用 Qfaufbv，四场实际运行用 `default` tactic。夹具每组 32 个候选 × 32 条全具体断言，`simplified` 单独检查 1,024 条全具体断言。每种开关执行七轮，交替先后，独立建立每轮的前缀和缓存。表内是整批墙钟耗时的中位数。两组得到的候选检查结果一致。 [逐轮数据][timings] · [夹具][tests]

| 调用点 | 关闭（ms） | 开启（ms） | 关闭耗时 ÷ 开启耗时 |
| --- | ---: | ---: | ---: |
| `PathConditions::excludes_branch_candidate` | 7.650 | 1.396 | 5.48 |
| `Rewrites::narrow` | 7.917 | 1.557 | 5.08 |
| `AnchorProjection::project_assertion` | 7.844 | 1.258 | 6.24 |
| `Rewrites::simplified` | 6.728 | 1.542 | 4.36 |

## LOAD 600 秒

开启后七个 `translateAddrWithPBMT@13` 根仍全部汇合，根内耗时中位数从 348.30 秒增到 505.98 秒（+45.3%）。第一个 `vmem_read_addr@149` 根从 430–440 秒移到 580–590 秒。600 秒内结束的根从 47 个降到 40 个，正常已认证终态从 1 条降到 0 条。两场包装器均退出 124，日志无 panic 或栈溢出，均未发布完整 DAG。 [关闭组][load-off] · [开启组][load-on]

| 开关 | 全部根启动／结束 | 成功／部分提交／在途 | 翻译根汇合／启动 | 访存根汇合／启动 | CPU 秒 | 峰值 RSS（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 关闭 | 50／47 | 46／1／3 | 7／7 | 2／4 | 3,976.82 | 8.81 |
| 开启 | 42／40 | 40／0／2 | 7／7 | 0／2 | 2,949.36 | 8.20 |

两个窗口到达的执行位置和累积 CPU 时间不同。四处具体夹具的收益在本轮 LOAD 墙钟进度上未体现。两场运行在共享节点，每种配置只跑一次。当前结果不能区分直接求值未命中的额外工作、输入路径阶段和节点调度各自的贡献。LOAD 明显收益的条件未满足，本轮不升到 1800 秒采样。 [关闭组环境][load-host-off] · [开启组环境][load-host-on]

### 翻译根逐根耗时

启动和结束窗口以进程启动为零点，每 10 秒按日志偏移采样。根内耗时来自该根的结束事件。

| task | 关闭启动／结束（秒） | 关闭根内（秒） | 开启启动／结束（秒） | 开启根内（秒） |
| --- | --- | ---: | --- | ---: |
| 274 | 20–30／370–380 | 356.93 | 20–30／530–540 | 513.57 |
| 275 | 10–20／350–360 | 348.30 | 10–20／520–530 | 513.92 |
| 276 | 0–10／320–330 | 322.21 | 0–10／500–510 | 497.03 |
| 277 | 20–30／410–420 | 394.41 | 10–20／520–530 | 503.75 |
| 278 | 10–20／350–360 | 340.91 | 10–20／520–530 | 511.09 |
| 279 | 0–10／340–350 | 338.81 | 0–10／490–500 | 496.46 |
| 280 | 10–20／360–370 | 351.22 | 10–20／520–530 | 505.98 |

### 访存根逐根进度

| task | 关闭启动（秒） | 关闭结束（秒） | 关闭根内（秒） | 开启启动（秒） | 开启结束 |
| --- | ---: | ---: | ---: | ---: | --- |
| 276 | 430–440 | 540–550 | 110.80 | 580–590 | 到限在途 |
| 278 | 570–580 | 到限在途 | — | — | 未启动 |
| 279 | 460–470 | 570–580 | 109.35 | 590–600 | 到限在途 |
| 280 | 590–600 | 到限在途 | — | — | 未启动 |

## STORE 400 秒

四个 `translateAddrWithPBMT@13` 根均汇合，根内耗时中位数从 308.12 秒降到 291.62 秒（−5.4%）。两场到限前各结束 28 个根，其中 27 个成功、1 个因 `StateEffect` 被拒绝。包装器均退出 124，日志无 panic 或栈溢出，均未发布完整 DAG。 [关闭组][store-off] · [开启组][store-on]

| 开关 | 全部根启动／结束 | 成功／拒绝／在途 | 翻译根汇合／启动 | CPU 秒 | 峰值 RSS（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 关闭 | 29／28 | 27／1／1 | 4／4 | 1,614.81 | 4.98 |
| 开启 | 28／28 | 27／1／0 | 4／4 | 1,621.19 | 4.85 |

| task | 关闭启动／结束（秒） | 关闭根内（秒） | 开启启动／结束（秒） | 开启根内（秒） |
| --- | --- | ---: | --- | ---: |
| 273 | 10–20／330–340 | 321.74 | 10–20／310–320 | 302.08 |
| 274 | 0–10／310–320 | 303.23 | 0–10／290–300 | 289.22 |
| 275 | 0–10／310–320 | 313.01 | 0–10／300–310 | 294.03 |
| 276 | 0–10／270–280 | 273.81 | 0–10／270–280 | 269.26 |

四场进程均已退出。最终改动留在独立工作树，未提交。日志、配置、逐场实参与退出凭据均在工作树的 `artifacts/`。 [四场退出记录][sequence] · [逐根汇总][comparison] · [工作树][src]

[src]: ../../../../../.worktree/isla-fd-eval-20261124/
[config]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/config/path_merge.rs
[cli]: ../../../../../.worktree/isla-fd-eval-20261124/src/isarch_main.rs
[bv]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/bitvector/b129.rs
[ground]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/ground.rs
[smtlib]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/smtlib.rs
[no-smt]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/no_smt.rs
[binding]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/const_binding.rs
[prefix]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs
[rewrites]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/rewrites.rs
[projection]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/projection.rs
[tests]: ../../../../../.worktree/isla-fd-eval-20261124/isla-lib/src/smt/finite_domain/ground_tests.rs
[red]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/tdd-red.log
[preliminary]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/preliminary-load-600-off/exit.json
[inputs]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/
[runner]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/run-probes.py
[timings]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/call-site-timings.log
[build]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/build-release-frozen.log
[rust-test]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/rust-release-final.log
[lib-test]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/isla-lib-final.log
[sail-test]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/sail-final/scenarios.md
[mret-test]: ../../../../../.worktree/isla-fd-eval-20261124/output/log/MRET.log
[load-off]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/load-600-off/log-summary.json
[load-on]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/load-600-on/log-summary.json
[load-host-off]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/load-600-off/host.json
[load-host-on]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/load-600-on/host.json
[store-off]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/store-400-off/log-summary.json
[store-on]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/store-400-on/log-summary.json
[sequence]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/probe-sequence.log
[comparison]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/probe-comparison.txt

## 合并 isarch 后

`perf/fd-ground-eval-20261124` 已从 `d861e248` 快进到 Isla `isarch` 的 `9f4a4c88a023bd42aa5379adf8d38ecdfe816b21`，再重放直接求值的未提交改动。两处冲突在 `SolverOptions` 和 isarch 配置传递，三个开关均保留。直接求值缺省开启，`incremental_choice_dag` 与 `coi_query_slicing` 缺省关闭。目标版本已含有状态内存读回调的准入拒绝，以及缺省开启的 P-F 和符号标量入口。 [合并工作树][src] · [配置与入口][config] · [isarch 配置传递][cli]

阶段 3 的普通断言和活动守卫仍由 `ScopedRewriteCache::for_assertion` 选取各自缓存。两类缓存调用相同的 `Rewrites::narrow`、`Rewrites::simplified`，并在单锚点投影和逐候选排除处先尝试 Isla 求值。返回 `None` 时走原 Z3 路径。阶段 3 关闭时继续使用原来的共享改写缓存和临时选择图。 [改写缓存][rewrites] · [投影][projection] · [排除][prefix]

4090 复测的两组 LOAD 翻译根中位数差异为 +1.45%，四场各结束 33 个根。按用户决定，以隔离复测为准，前文的本机 +45.3% 保留为历史观测。直接求值缺省开启。本轮验证未安排 LOAD 长跑或计时。 [4090 复测](result-fd-eval-remeasure.md)

合并后的 release 测试二进制跑了以下矩阵。每一行都逐项比较直接求值开启和关闭时的候选顺序、排除结果、单锚点投影和认证状态。联合候选测试还检查连续读取、加活动守卫、再次读取和回滚。两种阶段 3 配置下，开启直接求值均减少了排除夹具的原生代入次数。COI 开启时实际省略独立断言，关闭时由完整前缀查询给出相同的 Unsat。 [开关矩阵与差分日志][merged-ground] · [测试源码][tests]

| `incremental_choice_dag` | `coi_query_slicing` | 直接求值开／关 |
| --- | --- | --- |
| 关 | 关 | 候选及认证结果逐项一致 |
| 开 | 开 | 候选及认证结果逐项一致 |

| 合并后验收 | 结果 |
| --- | --- |
| `cargo fmt --all`、`cargo fmt --all -- --check`、`git diff --check` | 通过。 |
| `cargo test --offline --locked -j 16 --release --no-fail-fast -p isla-lib -p isla --lib` | `isla` 301 项通过。`isla-lib` 1,395 项通过、25 项忽略，唯一失败为既有 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。 [整库日志][merged-rust] |
| `cargo test --offline --locked -j 16 --release -p isla-lib --lib ground_` | 7 项通过。包括 4,096 个随机差分样本、20,000 层定义链、无法求值与重叠代入用例和三个候选循环对照。计时夹具按标记忽略。 [定向日志][merged-ground] |
| Sail I1–I5 常规配置 | 合并后的 release `isla-property`，B64 的 off／recursive／flat 共 15 项通过，路径数与前次一致。 [逐项结果][merged-sail] |
| `make -o build-isarch solve-MRET` | T32、程序／外限 30／45 秒，退出 0，生成两条用例。 [求解日志][merged-mret] |

分支与 `isarch` 指向同一提交。直接求值源码和测试保留为工作树改动，未暂存、未创建提交。 [合并工作树][src]

[merged-ground]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/merge-isarch-9f4a4c88/ground-first.log
[merged-rust]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/merge-isarch-9f4a4c88/rust-release.log
[merged-sail]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/merge-isarch-9f4a4c88/sail/scenarios.md
[merged-mret]: ../../../../../.worktree/isla-fd-eval-20261124/artifacts/merge-isarch-9f4a4c88/mret.log
