# 符号标量统一入口与 P-F 缺省开启

**三个缺省值已改开，简报验收通过。** 本机 STORE 跑满 400 秒，四个翻译根全部汇合。LOAD 在 600 秒内汇合七个翻译根，与同机两次基线一致。两场均到限退出 124，日志无线程栈溢出或 panic。Rust 整库仅复现简报列明的 `i128_to_i64` 旧失败，Sail I1–I5 的 15 项全部通过。

## 代码和测试

独立工作树分支 `perf/defaults-on-20261124` 基于 Isla `3db6b6bf4df2166ed61c4b03a9466c32a2d1b3f7`。配置项 `symbolic_scalar_resolver`、`loop_fold_shapes` 和 `prefix_compact` 缺省为 `true`。三个 CLI 开关均可显式传 `=false`。`partial_commit_prefix` 和 P-G 的 `arms_as_tasks` 缺省为 `false`。 [配置实现][config] · [CLI 与测试][cli] · [README][readme] · [CLI 规范][cli-doc]

| 验收 | 结果 |
| --- | --- |
| 先加 TOML 缺省值、CLI 显式关闭两个用例 | 旧实现两项都在 `symbolic_scalar_resolver` 的缺省值断言处失败，退出 101。测试覆盖 TOML 省略字段、运行时配置及 CLI 的 `=false`。 [红测][red] |
| `RUST_TEST_THREADS=16 cargo test --offline --locked -j 16 --release --no-fail-fast -p isla-lib -p isla --lib` | `isla` 301 项通过。`isla-lib` 1,383 项通过、24 项按既有标记忽略。唯一失败是既有 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，在原 `finite_domain(previous_level)` 断言处失败，命令退出 101。 [整库日志][rust] · [已知失败对照](result-stage1.md#合并-isarch-后) |
| `run_scenarios.py --bitvector 64 --path-merge-filter '^I[1-5]-'` | 使用候选 release `isla-property` 和既有 Sail 插件。常规 off／recursive／flat 三种模式共 15 项通过。I1–I5 的完成路径数依次为 3／2／2、5／2／2、4／2／2、4／3／3、3／2／2。 [逐项结果][sail] |
| `ISLA_STATS=1 make -o build-isarch solve-MRET THREADS=32 SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s Z3_TIMEOUT_IMPL=direct` | 本机退出 0，生成 2 条用例。 [求解日志][mret] |
| `cargo fmt --all`、`cargo fmt --all -- --check`、`git diff --check` | 通过。 [工作树][worktree] |

首轮整库测试在已知失败之外发现六项受缺省值影响。两项循环分段测试显式关闭 `loop_fold_shapes`，保留原分段、守卫与访存断言。三项有限域测试显式关闭 `symbolic_scalar_resolver`，保留原查询次数、重试撤销和按源码位置取值的断言。历史释放夹具在缺省开启与显式关闭两个独立进程中，各用普通分叉执行核对完整输入／返回关系和入口历史。在 4／16 轮下，开启时保活容量相等，关闭时保活记录槽随轮数增长。配置布局快照同步更新了两个省略字段的预期值，显式给出的 `prefix_compact = true` 仍按原值读入。 [首轮回归][first-rust] · [分段用例][loop-exit] · [历史释放夹具][loop-history] · [有限域重试][finite] · [操作数上界][operand]

## 运行口径

- 两场在本机 `public-Super-Server`（128 逻辑 CPU）顺序执行，均用候选 release `isarch`、T64、逐路径 3600 秒和 bincode。STORE 程序／外限 400／430 秒，LOAD 600／630 秒。通过仓库的 `solve_process.py` 监督进程组，沿用原采集器的进度检查。Sail 0.20.1（`446fb477`）、Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）。 [构建日志][build] · [STORE 实参][store-argv] · [LOAD 实参][load-argv]
- 两场直接使用简报指定的 `load2h-defchain/rv64d.ir` 与 `scenario-B-retry.toml`，两份输入与 LOAD 四臂基线逐字节相同。IR 沿用 Sail-RISC-V `2edce019`、VLEN128／ELEN64，来源记录的 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。TOML 与 CLI 均省略本轮改开的三个字段。 [输入目录][input] · [原始来源记录](result-load-pfpg-600.md#设置和取证)
- STORE 逐项复用旧 `current-dead/argv.json`，并沿用 `dead` 求解器失败策略、64 MiB 进程栈软限和 Z3 观察器。简报指定的 B-retry 显式启用 `partial_commit_prefix` 等十项部分提交开关，旧 4090 栈溢出对照的 TOML 省略了这十项。本次在指定配置下越过旧中止窗口，版本、节点和部分提交配置均不同。LOAD 沿用四臂基线的 `--solver-on-unknown panic`，由新缺省启用基线显式传入的标量开关。 [旧 STORE 对照](result-store-600-same-config.md#运行口径和证据) · [旧 LOAD 对照](result-load-pfpg-600.md#设置和取证)

## STORE 400 秒

包装器在 400 秒发送 SIGTERM，Isla 的退出状态为 `-15`，包装器用时 401.021 秒、返回 124。峰值 RSS 为 **4.68 GiB**，日志无栈溢出或 panic。27 次最外层尝试均汇合，四个 `translateAddrWithPBMT@13` 根在进程的约 297–332 秒之间汇合。末次限时内快照记录 30,605 次合并尝试，全部成功。完整 DAG 未发布。 [退出状态][store-exit] · [进程组收尾][store-process] · [逐根与末窗快照][store-summary]

| task | 根自身耗时（秒） | 进程启动至完成（秒） |
| --- | ---: | ---: |
| 273 | 303.05 | 321.5–322.0 |
| 274 | 304.05 | 313.5–314.0 |
| 275 | 323.49 | 331.5–332.0 |
| 276 | 293.00 | 297.0–297.5 |

## LOAD 600 秒

七个翻译根均汇合，根自身耗时 298.67–396.97 秒。最后一个在进程启动后 410–420 秒汇合。同机两次基线均汇合七个翻译根，最后一根落在 360–370 秒和 430–440 秒窗口。后续 `vmem_read_addr@149` 完成两个，第三个在 590–600 秒启动。基线首轮有 1 条已认证正常终态，补跑和本次到限前均无终态记录。本次完整 DAG 未发布。 [逐根日志汇总][load-summary] · [历史对照](result-load-pfpg-600.md)

| 600 秒窗口 | 翻译根汇合／启动 | 访存根汇合／启动 | 全部最外层成功／部分提交／在途 | 合并尝试／成功 | 峰值 RSS（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 本机新缺省 `3db6b6bf` 加候选 | 7／7 | 2／3 | 46／0／2 | 62,844／62,837 | 8.23 |
| Super-Server 基线 `33d18fcc` | 7／7 | 2／2 | 45／1／3 | 62,847／62,837 | 8.53 |
| Super-Server 基线补跑 `33d18fcc` | 7／7 | 2／2 | 44／0／4 | 61,293／61,283 | 8.54 |
| 4090 基线两次 `33d18fcc` | 各 2／7 | 均未启动 | 各 33／0／5 | 53,535／53,530 和 53,535／53,529 | 8.58、8.59 |

本次 `pmpCheck@80` 日志中返回／继续记录峰值为 1,568／1,568，同机两次基线均为 204,416／204,432。LOAD 包装器在 600 秒发送 SIGTERM，Isla 退出状态为 `-15`，包装器用时 601.471 秒、返回 124。LOAD 对照采用同机根数判定简报的进度验收。基线源码与候选基线版本不同，且各场使用共享主机，这组结果记录各自进度和 RSS。 [末窗快照][load-summary] · [退出状态][load-exit] · [进程组收尾][load-process]

两场进程组均已结束，包装器无须强制杀进程。产物位于 `.worktree/isla-defaults-20261124/artifacts/`，工作树改动未提交，`STATUS.md` 未修改。 [产物目录][artifacts]

[store-exit]: ../../../../../.worktree/isla-defaults-20261124/artifacts/store/exit.json
[store-process]: ../../../../../.worktree/isla-defaults-20261124/artifacts/store/output/process/
[store-summary]: ../../../../../.worktree/isla-defaults-20261124/artifacts/store/log-summary.json
[load-exit]: ../../../../../.worktree/isla-defaults-20261124/artifacts/load/exit.json
[load-process]: ../../../../../.worktree/isla-defaults-20261124/artifacts/load/output/process/
[load-summary]: ../../../../../.worktree/isla-defaults-20261124/artifacts/load/log-summary.json
[artifacts]: ../../../../../.worktree/isla-defaults-20261124/artifacts/
[worktree]: ../../../../../.worktree/isla-defaults-20261124/
[config]: ../../../../../.worktree/isla-defaults-20261124/isla-lib/src/config/path_merge.rs#L166
[cli]: ../../../../../.worktree/isla-defaults-20261124/src/isarch/region_options.rs#L223
[readme]: ../../../../../.worktree/isla-defaults-20261124/README.md#L824
[cli-doc]: ../../../../../.worktree/isla-defaults-20261124/specs/isarch-cli.md#L475
[red]: ../../../../../.worktree/isla-defaults-20261124/artifacts/red.log
[first-rust]: ../../../../../.worktree/isla-defaults-20261124/artifacts/rust-debug-first.log#L1852
[rust]: ../../../../../.worktree/isla-defaults-20261124/artifacts/rust-release.log
[sail]: ../../../../../.worktree/isla-defaults-20261124/artifacts/sail.log
[mret]: ../../../../../.worktree/isla-defaults-20261124/output/log/MRET.log
[loop-exit]: ../../../../../.worktree/isla-defaults-20261124/isla-lib/src/executor/tests/region_loop_exit_tests.rs#L23
[loop-history]: ../../../../../.worktree/isla-defaults-20261124/isla-lib/src/executor/tests/region_loop_segment_tests.rs#L569
[finite]: ../../../../../.worktree/isla-defaults-20261124/isla-lib/src/executor/tests/symbolic_finite_domain_tests.rs#L120
[operand]: ../../../../../.worktree/isla-defaults-20261124/isla-lib/src/smt/finite_domain/tests.rs#L796
[build]: ../../../../../.worktree/isla-defaults-20261124/artifacts/build-release.log
[input]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/
[store-argv]: ../../../../../.worktree/isla-defaults-20261124/artifacts/store/argv.json
[load-argv]: ../../../../../.worktree/isla-defaults-20261124/artifacts/load/argv.json
