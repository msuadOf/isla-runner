# 增量选择图与约束依赖切片的去留

## 结论

**删除两个开关及各自独有实现。** A 让 LOAD 第一段提前 10.1%，但相同推进点到第八片第五段只提前 0.1%，SD 部分中段慢约 1–3%，四条已走完的 RIVVTYPE／MVVMATYPE 单开对照均在 ±3% 内。B 在 FVFMTYPE 120 秒内由 72 降至 69 条完成路径，两项全开时为 68 条。两项均未带来持续达到 10% 的段进度、完整 clause 墙钟或峰值 RSS 改善。CSRImm 单开任一项少用约 16–17% CPU，同窗仍是 480 条完成路径、26 条未完成。按简报将完成度、完成时刻和 RSS 作为去留依据，同时登记 CPU 差值与局部收益。

四种组合和原场景配置的 2,280 个矩阵格，逐格判定、完成路径数一致。统一为 2,104 PASS、148 XFAIL 和 28 个基点已存在的 FAIL。

## 两个开关改变什么

基点为 isarch `82823b603f4ac26ac87963228f54edd674ec3dcf`。下述源码行号以该提交为准。两个开关都由 `isla-lib/src/config/path_merge.rs:374–378` 生成 TOML 字段、`SolverOptions` 和 isarch CLI 映射，缺省为 `false`。它们可用同一个二进制独立设置。B64/B129 property 入口也复制这两个字段。 [专题方案](plan.md)

| 开关 | 开启行为 | 关闭行为 |
| --- | --- | --- |
| A · `incremental_choice_dag` | Solver 按活动臂的守卫栈、断言及绑定版本复用选择图、有限域上界和完整候选遍历结果。自由布尔守卫已有当前臂事实时，构图可直接选择已知一侧。汇合还会把到达臂的有限域上界挂到相符 ITE 值臂，使用时核对祖先守卫。 | 每次重建选择图，按当前前缀推导候选。原生有限域枚举、标量上下界以及单次证明内的表达式共享仍工作。 |
| B · `coi_query_slicing` | 指定分支、区域出口和 DAG 终态查询可按 Z3 自由符号的依赖闭包拆开约束。目标块为 SAT 时，独立省略块也须已有 SAT 证据或单独验证为 SAT。没有拆分或遇到不支持的理论时仍走原入口。 | 同一可行性入口使用完整前缀。循环控制量拆片和出口义务切片是独立机制。 |

- A 的位置是 `isla-lib/src/smt.rs:3191–3194`、`isla-lib/src/smt/finite_domain/arithmetic.rs:157–180,195–215,305–319,627–721,872–905`、`isla-lib/src/smt/finite_domain/prefix_index.rs:304–311,412–415,536–545,592–629` 及 `isla-lib/src/executor/region_engine.rs:164–192,595–620`。设计上复用等价推导和带臂条件的候选上界。开关也会改变可选有限域证明何时能得到结论，因而可能改变重试、路径组织与到限前的推进。已有 Rust 测试覆盖事务进入、回滚及提交时与重算的对照。 [到达上界和重算回归](../../isla/isla-lib/src/smt/finite_domain/arithmetic_tests.rs#L327)
- B 的位置是 `isla-lib/src/smt/coi.rs:16–76,109–195`、`isla-lib/src/smt/dedup.rs:72–81`、`isla-lib/src/executor/region_merge.rs:1413–1423,3499–3510`、`src/isarch/exec.rs:2222–2233` 和 `src/property/paths.rs:590–601`。支持范围内，保留块 UNSAT 足以排除整组，两个变量集独立的 SAT 块可合成满足解。主 Solver 始终保存完整断言，取完整模型走原接口。查询形态变化仍可能改变 Z3 的时耗、资源耗尽或 Unknown。 [独立块及完整模型回归](../../isla/isla-lib/src/smt/coi_tests.rs)
- 历史分支 `perf/defaults-on-20261128` 的 `4a4388b9` 只将 A、B 同时改为缺省开并补配置测试。旧 600 秒 T64 试验里，这一组合在 STORE 少完成 12 个根、CPU 多 14.7%，LOAD 多一次 `vmem_read_addr@246` 的操作数重试。报告未把这两个现象归给某一个开关。当时整库的 7 项失败已归到部分提交默认值，切片与选择图组合没有新增失败。选择图早期的整数窄化栈溢出已由主线祖先 `e80727c4` 在递归构图前限制定义链深度。 [历史对照](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on.md)

## 对照口径

- 用请求指定的独立 Isla 工作树就地构建。Rust release 使用 `cargo build --release --locked --offline --config profile.release.debug=false -j12 --bin isarch`，Z3 5.4.0 `d6c9b4fbb`。同一输入的四组通过两个既有 CLI 布尔参数区分，均为 `-T 32 --tastic default --path-merging --path-cache-only`。
- 冻结 SD（STORE `0x0020b023`）和 LOAD（`0x0000b103`）沿用既有 IR 与各自 TOML，程序／调度外限 600／645 秒。使用同一份只读 PC 探针，在 SD `vmem_write_addr@95/@290`、LOAD `vmem_read_addr@138/@269` 分别记译址返回及段内访存、计数更新后的完成时刻。探针 patch 留作实验记录。 [冻结输入来源](result-seg-growth54.md) · [探针](../../output/switch-eval57-20261201/segment-probe.patch) · [调度参数](../../output/switch-eval57-20261201/frozen-batch.json)
- 五条 clause 沿用最新筛查的全符号 RV64D IR 和 VSXSEGTYPE TOML，程序／单四组外限 120／165 秒。首批四组并行写共享数据盘并输出大量进度诊断，多项到调度外限且未取得可靠 RSS。正式重跑改用内存盘写运行产物，每次只并发同一条 clause 的四组，关闭逐查询、逐轮和进度日志。RSS 来自每个 isarch 进程的 `wait4`。4090 两次预检均显示另一个控制器持有节点，全程改用本机同机配对。 [IR 与配置来源](result-clause-screen3.md) · [正式命令](../../output/switch-eval57-20261201/run-case-v2.py) · [初跑与派发日志](../../output/switch-eval57-20261201/local-scheduler.log)
- 矩阵覆盖 B64、B129、default、long、off、recursive、flat。实验 runner 将 property 的 `-T 2` 覆盖为 `-T 32`，四个组合只覆盖两个受测字段。关闭 B 时跳过唯一一条专门要求出现 COI 诊断的检查，保留该格的路径数、守卫形状和逐输入结果检查，另跑原场景配置作为对照。原生查询数只登记对比。 [矩阵参数](../../output/switch-eval57-20261201/matrix-arm.py)

## 冻结 SD／LOAD · 600 秒

同一个输入的四组起跑相差不超过 3 毫秒。八场均程序到限（124），记录一个未完成路径、零执行错误，partial DAG 中没有完成路径。峰值 RSS 和整场 CPU 时间如下。进度表秒数自进程起跑计，片数和段号取冻结循环控制量和段内计数。四组均完成到八段片第五段。

| 输入 | 指标 | 全关 | 仅 A | 仅 B | A+B |
| --- | --- | ---: | ---: | ---: | ---: |
| SD | 峰值 RSS MiB | 3,218.16 | 3,236.96 | 3,237.58 | 3,224.66 |
| SD | CPU 秒 | 585.20 | 578.15 | 587.30 | 579.64 |
| SD | 结束墙钟秒 | 604.40 | 604.36 | 604.47 | 604.63 |
| LOAD | 峰值 RSS MiB | 3,157.07 | 3,125.18 | 3,157.65 | 3,116.95 |
| LOAD | CPU 秒 | 600.98 | 599.84 | 600.98 | 599.45 |
| LOAD | 结束墙钟秒 | 605.40 | 605.19 | 605.35 | 604.26 |

| 输入 | 片 / 段 | 全关秒 | 仅 A 秒 | 仅 B 秒 | A+B 秒 |
| --- | --- | ---: | ---: | ---: | ---: |
| SD | 1 / 1 | 47.28 | 46.44 | 45.95 | 44.82 |
| SD | 2 / 1 | 58.91 | 58.00 | 58.76 | 56.83 |
| SD | 2 / 2 | 153.12 | 155.76 | 151.19 | 153.42 |
| SD | 4 / 1 | 157.68 | 160.62 | 155.63 | 157.98 |
| SD | 4 / 2 | 242.90 | 249.52 | 234.78 | 242.51 |
| SD | 4 / 3 | 304.82 | 308.32 | 302.07 | 305.30 |
| SD | 4 / 4 | 351.50 | 354.64 | 348.55 | 351.57 |
| SD | 8 / 1 | 357.39 | 360.57 | 354.54 | 357.57 |
| SD | 8 / 2 | 398.85 | 402.23 | 396.02 | 398.54 |
| SD | 8 / 3 | 444.79 | 446.35 | 442.22 | 443.72 |
| SD | 8 / 4 | 495.15 | 496.48 | 493.04 | 494.42 |
| SD | 8 / 5 | 551.18 | 549.68 | 548.03 | 548.48 |
| LOAD | 1 / 1 | 103.24 | 92.79 | 95.99 | 102.91 |
| LOAD | 2 / 1 | 121.00 | 109.93 | 114.99 | 120.40 |
| LOAD | 2 / 2 | 168.89 | 163.08 | 165.37 | 169.47 |
| LOAD | 4 / 1 | 178.32 | 171.63 | 174.49 | 182.47 |
| LOAD | 4 / 2 | 265.73 | 263.16 | 263.28 | 265.63 |
| LOAD | 4 / 3 | 308.43 | 306.84 | 306.39 | 308.41 |
| LOAD | 4 / 4 | 354.88 | 353.47 | 353.95 | 354.67 |
| LOAD | 8 / 1 | 361.05 | 359.73 | 360.19 | 360.96 |
| LOAD | 8 / 2 | 404.12 | 403.54 | 403.44 | 404.56 |
| LOAD | 8 / 3 | 452.68 | 452.58 | 451.91 | 452.72 |
| LOAD | 8 / 4 | 507.28 | 507.34 | 506.42 | 507.15 |
| LOAD | 8 / 5 | 560.23 | 559.94 | 559.68 | 560.18 |

[逐段和逐译址原始计时](../../output/switch-eval57-20261201/frozen-stages.tsv) · [进程汇总](../../output/switch-eval57-20261201/performance.tsv)

## 五条 clause · 120 秒

单格为墙钟秒／峰值 RSS MiB。RIVVTYPE 和 MVVMATYPE 均退出 0，DAG 完整且已认证。其余均由程序到限（124），部分 DAG 已认证，错误数为 0。共享机负载会影响计时。四组同次启动用于降低影响。

| Clause | 全关 | 仅 A | 仅 B | A+B | 完成路径／未完成路径（依表顺序） |
| --- | ---: | ---: | ---: | ---: | --- |
| RIVVTYPE | 61.99／3,571 | 60.40／3,624 | 61.84／3,514 | 64.34／3,686 | 32／0（四组同） |
| MVVMATYPE | 31.86／2,717 | 32.77／2,742 | 32.10／2,760 | 36.59／2,715 | 72／0（四组同） |
| VAESKF1_VI | 121.33／2,109 | 121.56／2,155 | 121.17／2,129 | 121.86／2,102 | 4／24（四组同） |
| CSRImm | 124.35／4,415 | 123.91／4,414 | 124.03／4,502 | 123.87／4,430 | 480／26（四组同） |
| FVFMTYPE | 122.10／3,189 | 122.22／3,220 | 121.99／3,142 | 122.00／3,284 | 72／18、72／18、69／21、68／22 |

[退出、CPU、RSS、DAG 清单时刻及起跑差](../../output/switch-eval57-20261201/performance.tsv) · [逐格矩阵](../../output/switch-eval57-20261201/matrix-comparison.tsv)

## 全矩阵对照

四组实验均覆盖 190 个场景、2,280 格。逐格核对判定、完成路径数及形状差异。148 个 XFAIL 和 28 个 FAIL 在各组对应同一格，现有能力差异的文本也相同。原生 Z3 query 计数的变化集中在 `coi-independent-assertion`，单开 B 和全开各有 12 格不同，单开 A 为 0 格。 [全关](../../output/switch-eval57-20261201/matrix/off/results.json) · [仅 A](../../output/switch-eval57-20261201/matrix/choice/results.json) · [仅 B](../../output/switch-eval57-20261201/matrix/coi/results.json) · [全开](../../output/switch-eval57-20261201/matrix/both/results.json) · [原场景配置](../../output/switch-eval57-20261201/matrix/as-configured/results.json)

## 实施与验收

| 提交 | 内容 |
| --- | --- |
| `1d7f72b4` | 删除 COI 查询分区、独立块 SAT 缓存、分支及终态入口和配置字段。循环分片出口沿用自身的可行性查询，出口义务保留符号依赖闭包。Sail 场景继续验证相同路径数和守卫形状。 |
| `671a4dcb` | 删除跨调用的选择图缓存、活动臂版本管理和到达上界转交。有限域证明继续重建当前前缀的图，保留单次证明内的共享及现有上界推导。 |

- 交付分支为 `perf/switch-eval57-20261201`。格式检查与 isarch、两种 property 二进制构建通过。最终 `cargo test -p isla-lib --locked --offline` 未过滤用例，1,630 个库单测通过、28 个忽略，54 个集成测试和 3 个文档测试通过。额外跑的基点整库达到 20 分钟调度外限，保留为尝试记录。 [交付构建](../../output/switch-eval57-20261201/validation/build.log) · [交付库测试](../../output/switch-eval57-20261201/validation/library.log) · [基点尝试](../../output/switch-eval57-20261201/library-baseline.log)
- 基点读旧 TOML 字段时执行场景正常退出，交付版对两个字段都报 `unknown field`，库测试验证旧值写 `true` 或 `false` 均报错。对应的旧 CLI 参数报 `Unrecognized option`。 [TOML 验证](../../output/switch-eval57-20261201/validation/toml-choice.log) · [CLI 验证](../../output/switch-eval57-20261201/validation/cli-coi.log)
- 交付版用原 `make test-path-merge` 入口（property 缺省 T2）复跑 190 场景的 2,280 格，与同基点全关逐格一致。2,104 PASS、148 XFAIL、28 个既有 FAIL，路径数、形状、能力判据和原生 Z3 查询数均一致。isarch 的 12 个 `region_options` 定向测试通过。 [交付矩阵](../../output/switch-eval57-20261201/validation/matrix/results.json) · [逐格对照](../../output/switch-eval57-20261201/matrix-final-comparison.tsv) · [配置测试](../../output/switch-eval57-20261201/validation/cli-tests.log)
- scheduler 的四次控制器调用均已收尾，最后节点预约数为 0。 [本机调度终态](../../output/switch-eval57-20261201/validation/scheduler/local.json) · [4090 预检取消](../../output/switch-eval57-20261201/validation/scheduler/clauses-retry.json)
