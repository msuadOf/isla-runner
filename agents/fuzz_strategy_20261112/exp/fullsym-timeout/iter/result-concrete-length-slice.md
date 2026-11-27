# LOAD 具体化锚点依赖切片

## 方案审查

**有条件同意。** `project_finite_definition` 先逐个查看输入在 `projected` 中的投影。只有读到 `Some` 才设置 `changed`，并进入直接求值、`prefix.index.definitions` 缓存或 Z3 路径。直接求值也只从本候选的 `projected` 取赋值，两个入口均未提供原始定义查询。即便定义本身是常量，或缓存里已经有该符号的投影，`changed == false` 仍返回 `None`。以源符号为唯一初始赋值归纳，定义拿到 `Some` 的必要条件是原始定义链到达该锚点。

断言可按原始定义链的依赖关系预筛，并保留原顺序。预筛是候选无关的上界，保留下来的断言仍须逐候选检查是否读到 `Some`。候选可能未访问该符号，或访问后仍未得到具体值。活动比较沿别名和位宽转换找到已投影操作数后，可能扩展 `projected`，断言子集也须覆盖这些符号。两条路径可以共用本次调用的依赖表。

`retain_guarded`、`combined_values` 及组合枚举参照实现也调用定义投影，投影表可能包含多个初始赋值。保留这些调用方的遍历，单锚点切片只用于 `project_finite_values` 和它的活动比较。依赖表建立时会读取可达定义以判断相关性，计数所要求的零次访问用于逐候选定义展开。

`PathConditions::new` 只在前缀没有重绑时提供索引。迭代遍历沿用定义图的遇环断言，赋值锚点在依赖表中预置为真。

## 实现与回归

功能提交 `e21f99af` 位于 `perf/concrete-length-slice-20261128`。沿用组合枚举的原始符号依赖遍历，改为逐符号记忆并共享于定义投影和断言预筛。首次进入原始定义投影时创建依赖表，首次扫描原始断言时生成候选无关的子集。无关输入在进入定义展开前记作 `None`。补丁在无测量探针的 `isarch` 基点 `e80727c4` 三方应用无冲突。 [独立补丁](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/feature.patch) · [应用日志](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/probe-free-apply.log)

| 检查 | 结果 |
| --- | --- |
| 红测／绿测 | 8 个候选逐项与全量遍历相同。定义展开 1,040 → 16，原始断言代入 904 → 8。活动比较额外展开一个位宽转换，与全量结果一致。5,000 层定义链在 256 KiB 栈上通过。定向测试共 15 项通过。 [红测](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/red.log) · [绿测](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/green.log) |
| Rust release | `isla-lib` 1,476 项通过，27 项忽略，按简报过滤已知的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`。 `isla` 根库 306 项和 `isarch` 入口 26 项通过，两套件的集成测试和文档测试通过。使用 `-j 12` 和 8 个测试线程，解码夹具链接冻结 IR。 [测试日志](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/rust-suite.log) |
| Sail I1–I8 | Sail 0.20.1，9 个场景 × B64／B129 × off／recursive／flat，共 42 项通过。I3、I7 字符串场景和 I8 的 12 项叶数或路径分组断言失败。切片前 `030f3136` 用同一夹具和插件重跑，输出逐字节一致。I8 和 I7 字符串夹具取此前覆盖这两项的冻结套件。 [候选日志](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/sail.log) · [切片前日志](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/sail-base.log) |
| MRET | `make solve-MRET` 使用冻结构建与 IR，`-T 8`，逐路径限时 110 秒，外限 120 秒。6.19 秒退出 0，产出 2 条用例，错误 0。 [运行日志](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/smoke/output/log/MRET.log) |
| 格式与构建 | `cargo fmt --all -- --check`、`git diff --check` 和 release 构建通过。 [构建日志](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/build.log) |

## 600 秒 LOAD 对照

`public-Super-Server` 的节点锁由另一批任务持有超过 15 分钟，按简报改用 `public-4090server`。调度器为两场各预约该节点的 48 个逻辑核，进程均用 `-T 64`，同节点顺序执行。基线使用原 `f62a2c12` 二进制，其 SHA-256 与已归档的本机基线一致。两场沿用原 IR、TOML、Z3 和 `probe.so`，逐路径和整场各限 600 秒，调度器外限 690 秒。远端沿用已部署的 glibc 2.43 loader，两场同样采集进程用户态与系统态 CPU 时间。候选继承 `030f3136` 的首组候选和缓存剪枝诊断，定义展开和阶段计时沿用同一口径。 [本机锁记录](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/local-lock.txt) · [基线实参](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/baseline4090/command.json) · [候选实参](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/candidate4090/command.json) · [调度批次](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/batch4090.json)

两场均为共享节点上的单次测量，墙钟受节点负载波动影响。构建使用 Rust 1.93.1，求解使用官方 Z3 5.4.0（`d6c9b4fbb`）。 [基线输入校验](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/baseline4090/input-sha256.json) · [候选输入校验](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/candidate4090/input-sha256.json)

| 整场指标 | 基线 `f62a2c12` | 候选 `e21f99af` |
| --- | ---: | ---: |
| 进程墙钟（秒） | 701.647 | 691.343 |
| CPU（秒，用户态＋系统态） | 3,585.190（3,569.816＋15.374） | 3,566.152（3,552.652＋13.500） |
| 峰值 RSS | 6,749,676 KiB（6.437 GiB） | 6,527,752 KiB（6.225 GiB） |
| 具体化入口数／累计线程墙钟（秒） | 63／315.324 | 50／276.154 |
| 成功根／部分提交前缀／在途根 | 33／2／2 | 33／2／2 |
| 已认证正常路径／执行错误路径 | 6／0 | 6／0 |

两场均在 690 秒外限收到 SIGTERM，完成收尾后由调度器确认退出码 124。发布清单均标为 `partial`，停止原因为 `program-timeout`，调度记录均无强制杀死或残余进程组清理。37 个已开始的根逐项匹配结果、拒绝原因和阶段。task 276、277 在 `execute@807` 部分提交，拒绝原因均为 `UnknownDeferredMode`，处于 `arm_execution`。task 275、278 的 `vmem_read_addr@149` 在途，task 274 在两场均无该根的入口记录。6 条已认证路径的签名多重集一致。整场推测拒绝计数基线／候选分别为 `UnknownDeferredMode` 4／4、`ProgramStopped` 5／4、`RetryOperand` 11／8。 [逐根结果与拒绝原因](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/root-comparison.json) · [资源、拒绝与签名对照](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/comparison.json) · [调度退出证据](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/scheduler-4090/results.jsonl)

### 三个目标根

线程墙钟按入口相加。基线记录 41 次入口，1 次限时截断，候选记录 28 次，2 次限时截断。

| task | 基线入口数 | 基线累计墙钟（秒） | 候选入口数 | 候选累计墙钟（秒） |
| ---: | ---: | ---: | ---: | ---: |
| 274 | 0 | 0.000 | 0 | 0.000 |
| 275 | 24 | 258.342 | 24 | 238.097 |
| 278 | 17 | 38.528 | 4 | 20.006 |

### 各场最慢十次入口

同一行并列各场的排名。入口键显示根 task／符号／世代，† 表示限时截断，— 表示无对应根。时间单位为秒。定义展开、断言投影、Z3 化简和其他均为探针的独占时间。Z3 检查、代入和探针复核另有列项，完整记录含源位置。 [基线逐次记录](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/baseline4090/analysis.json) · [候选逐次记录](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/candidate4090/analysis.json) · [基线前五逐键对照](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-slice/baseline-top5-matched.json)

| 排名 | 基线根／符号／世代 | 墙钟 | 展开／去重 | 定义／断言／化简／其他 | 候选根／符号／世代 | 墙钟 | 展开／去重 | 定义／断言／化简／其他 |
| ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 275／94376／88597 | 154.498 | 35,272,264／28,247 | 78.039／0.170／30.767／45.521 | 275／94376／88597 | 133.095 | 1,623,315／12,516 | 58.671／0.215／32.825／41.382 |
| 2 | 275／608／88566 | 33.893 | 0／0 | 0.000／1.010／32.791／0.081 | 275／608／88566 | 36.910 | 0／0 | 0.000／0.926／35.896／0.079 |
| 3 | 278／672／44288 | 24.914 | 179,616／39,451 | 0.301／0.002／21.925／2.683 | 275／94287／88501 | 22.346 | 1,115／83 | 0.051／0.144／20.272／1.879 |
| 4 | 275／94287／88501 | 24.841 | 22,598／349 | 0.064／0.171／22.846／1.760 | 275／608／44288 | 20.636 | 158,475／39,451 | 0.316／0.001／18.168／2.147 |
| 5 | 275／608／44288 | 20.290 | 179,958／39,451 | 0.301／0.001／17.793／2.193 | 278／672／44288† | 16.847 | 158,464／39,451 | 0.324／0.000／14.377／2.141 |
| 6 | 275／94376／88613† | 13.344 | 3,377,502／28,247 | 7.634／0.163／1.913／3.631 | 275／94376／88613† | 14.158 | 972,921／12,516 | 8.365／0.148／1.832／3.813 |
| 7 | 278／47627／44326 | 4.416 | 77,661／856 | 0.202／0.079／2.886／1.249 | —／628／11 | 3.947 | 0／0 | 0.000／0.000／0.000／0.006 |
| 8 | —／628／11 | 4.098 | 0／0 | 0.000／0.000／0.001／0.005 | 275／47563／44326 | 3.692 | 23,570／553 | 0.178／0.070／2.380／1.064 |
| 9 | 275／47563／44326 | 4.014 | 78,516／856 | 0.198／0.051／2.630／1.136 | 278／47535／44223 | 3.159 | 1,098／74 | 0.048／0.028／1.956／1.126 |
| 10 | 278／47535／44223 | 3.205 | 22,250／349 | 0.054／0.021／2.241／0.888 | 275／47471／44223 | 2.979 | 1,115／83 | 0.048／0.016／1.942／0.973 |

## 结论

最慢的完整入口为 task 275、符号 `94376`、世代 88597，位于 `sys/vmem_utils.sail:193`。定义展开减少 **95.4%**，入口墙钟减少 **13.9%**。保留和判掉的候选计数一致。两场均调用 `project_finite_values` 1,267 次、定义投影 1,265 次。依赖表的寿命是一次 `project_finite_values` 调用，定义阶段计时也覆盖首次依赖分析。该阶段独占仍为 58.671 秒，Z3 化简和其他合计 74.207 秒。此次 600 秒窗口内，两场均有 33 个成功根。
