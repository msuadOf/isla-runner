# 符号位宽与低端点的切片写入

## 结论

候选提交 `bc935c71` 位于 `perf/sym-update-subrange-20261128`，基点为 `a2cecf68`。 `vector_update_subrange` 现在可直接向定长位向量写入变长位向量，准入要求低端点为 64 或 128 位符号整数。原语在原索引位宽上检查实际写入长度和位置，在目标容量上构造掩码，返回目标原位宽。范围错误、分叉重试和延后出口检查复用原范围判定。 [符号写入](../../.worktree/isla-sym-update-subrange-20261128/isla-lib/src/primop/sym_bits.rs#L465) · [共用范围判定](../../.worktree/isla-sym-update-subrange-20261128/isla-lib/src/primop.rs#L2717)

LOAD 600 秒中，目标位置的有限域入口由 **22 次、累计 247.20 秒降至 0**，共同收尾根及发布叶一致。STORE 共同收尾根及发布叶一致，候选多完成 4 个成功根，未完成路径与峰值 RSS 均有上升。候选跑满 LOAD 7,200 秒后发布 6 个叶，仍有 3 条未完成路径，未达到完整 DAG 的验收条件。

## 同窗短测

两组都由本机 `public-Super-Server` 的 scheduler 在一次预约内成对启动，每个 release 进程 `-T 64`。基点 `a2cecf68` 复用前轮核对过的同版入口探针构建，候选从提交快照加同一探针独立构建。两边均采用 direct Z3 调用的 release 配置及 Z3 5.4.0 `d6c9b4fbb`。LOAD 的 IR 和 TOML 与冻结的 `merge2h-load` 哈希相同，STORE 的对应冻结输入也有相同哈希。两个短测依次使用程序／外层限时 600／690 秒、300／390 秒。LOAD 两边起跑相差 3.32 毫秒，同窗 604.30 秒。STORE 相差 1.51 毫秒，同窗 302.41 秒。 [调度器结果](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/scheduler-short/results.jsonl) · [构建探针](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/add-entry-probe.py)

| 指标 | LOAD 基点 | LOAD 候选 | STORE 基点 | STORE 候选 |
| --- | ---: | ---: | ---: | ---: |
| 实际墙钟（秒） | 604.40 | 604.30 | 302.41 | 302.45 |
| 退出码／缓存 | 124／partial | 124／partial | 124／partial | 124／partial |
| 成功根 | 33 | 33 | 39 | 43 |
| 部分提交根／拒绝根／未收尾根 | 2／0／3 | 2／0／3 | 0／2／0 | 0／4／1 |
| 未完成路径／错误／panic | 3／0／0 | 3／0／0 | 5／0／0 | 7／0／0 |
| 已收尾有限域入口／累计墙钟（秒） | 51／314.58 | 30／81.66 | 14／3.81 | 18／9.53 |
| `sys/vmem_utils.sail:193` 入口／累计墙钟（秒） | 22／247.20 | 0／0.00 | 0／0.00 | 0／0.00 |
| 原生 Z3 检查／累计墙钟（秒） | 103／1866.83 | 99／1597.23 | 75／1061.99 | 85／1117.77 |
| CPU 用户态加系统态（秒） | 3001.04 | 2940.87 | 1353.68 | 1447.54 |
| 峰值 RSS（MiB） | 6506.27 | 6524.63 | 4649.32 | 5777.62 |
| 发布叶 | 6 | 6 | 1 | 1 |

- LOAD 基点最长入口 69.765 秒，任务 274，`sys/vmem_utils.sail:193`。候选最长入口 14.564 秒，任务 278，`prelude/prelude.sail:90`，下一处为同位置 12.237 秒、任务 274。候选的访存接口 `read_write_v1.sail:182` 也有约 12 秒的入口。两边 35 个共同收尾根的结果逐根一致，其中 33 个原始记录完全相同，其余两个仅有进程内诊断编号差异。6 个发布签名完全一致。 [基点指标](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load600/base/metrics.json) · [候选指标](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load600/candidate/metrics.json) · [逐根对照](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load600/common-roots.json)
- STORE 的 41 个共同收尾根结果逐根一致，其中 40 个原始记录完全相同。候选独有 6 个已收尾根，包括 4 个成功、2 个拒绝。发布签名一致，错误和 panic 均为零。候选走到了更多根，同时多记录了 2 条到限未完成路径及 1128.30 MiB 峰值 RSS。共同根和发布结果通过正确性核对，资源指标仍有上升。基点和候选的最长有限域入口均在 `sys/vmem_utils.sail:262`，分别为 2.566 和 2.718 秒。STORE 窗口期间，本机还用单线程求解从 LOAD 缓存导出样本。 [基点指标](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/store300/base/metrics.json) · [候选指标](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/store300/candidate/metrics.json) · [逐根对照](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/store300/common-roots.json)
- 有限域时间取实际进入扫描到返回的累计墙钟，缓存命中在统计之外。Z3 时间取最终诊断 `all_smt` 的已统计原生检查，按线程相加。根按任务号、位置、调用链和同键发生序号匹配。 [计数与配对](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/summarize-windows.py)

## LOAD 7,200 秒

**到限时未得到完整 DAG。** 候选单独运行，程序限时 7,200 秒，scheduler 外限 7,290 秒。进程以 124 收尾，实际墙钟 7,220.11 秒，停止原因为 `program-timeout`。33 个成功根、2 个部分提交根、3 个未收尾根。错误、panic、SMT 超时和执行超时均为 0，仍有 3 条未完成路径。已发布缓存状态为 `partial`，含 6 个正常叶，签名集合与短测相同。 [进程退出](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/exit.json) · [发布清单](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/cache/LOAD/manifest.json) · [调度器结果](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/scheduler-long/results.jsonl)

| 指标 | 候选 |
| --- | ---: |
| `sys/vmem_utils.sail:193` 有限域入口／累计墙钟（秒） | 0／0.00 |
| 全部已收尾有限域入口／累计墙钟（秒） | 47／1092.21 |
| 原生 Z3 检查／累计墙钟（秒） | 99／1582.32 |
| CPU 用户态加系统态（秒） | 22690.56 |
| 峰值 RSS（MiB） | 16276.81 |

最长有限域入口位于 `prelude/prelude.sail:90`，任务 278 的一条调用在到限后返回，记录 128.526 秒。同位置最长的正常返回为 114.099 秒。最后仍活动的任务 274、275、278 均源于 `vmem_read_addr` 的第 149 条 IR 指令，最后分别记录在 `matching_pma_bits_range`、`pmpCheck` 和 `clint_load`。从约第 10 分钟至收尾，新增区域尝试持续完成，原生检查累计数保持 99。 [指标](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/metrics.json) · [原始日志](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/raw.log)

## 逐叶样本复核

用各窗口候选自身的缓存导出代表样本，再单独运行原有 `--check-samples`。逐叶核对发布签名，确保每个发布叶恰好导出一个样本。三次导出和三次复核的退出码均为 0。报告的全局 `completed=false` 沿用缓存的 `partial` 探索状态。

| 候选缓存 | 发布叶 | 导出样本 | 唯一接纳且一致 | 拒绝、冲突或执行错误 |
| --- | ---: | ---: | ---: | ---: |
| LOAD 600 秒 | 6 | 6 | 6 | 0 |
| STORE 300 秒 | 1 | 1 | 1 | 0 |
| LOAD 7,200 秒 | 6 | 6 | 6 | 0 |

[LOAD 600 秒复核](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load600/candidate/readback/coverage.json) · [STORE 300 秒复核](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/store300/candidate/readback/coverage.json) · [LOAD 7,200 秒复核](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/readback/coverage.json) · [长跑复核原始逐样本结果](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/readback/check.json)

## 正确性验收

- 基点红测中 B64、B129 均在符号写入期间调用了 1 次 `concrete_length`。候选对目标形状的调用计数为 0。对 1、2、4、8 字节和零宽、全宽输入逐个固定测试选项和索引，Z3 证明结果与先具体化后写入逐位相同。写入位本身保持符号值，同时覆盖具体及定长符号目标、64／128 位负索引和过宽索引、混合合法性、零宽末端、延后出口义务，以及不支持的参数形状。 [红测](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/test-red.log) · [定向绿测](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/test-green.log)
- 从本工作树内的上层目录对基点源码快照和候选分别执行 `make -C isla test-path-merge`。B64／B129、通用缺省／长跑配置的 1,056 格逐格一致，包括路径数、形状差异和诊断计数。两边均为 PASS 1,016、XFAIL 24、TODO 12、FAIL 4。两次 Make 因 H5 长跑的四格达到 30 秒外限退出 2。B15、C15、I8 预期失败和 D2 待办均按原预期出现。 [基点矩阵](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/matrix-base/results.json) · [候选矩阵](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/matrix-candidate/results.json) · [逐格对照](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/matrix-comparison.json)
- `cargo fmt --check`、`git diff --check`、`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`、`cargo test -p isla -- --test-threads=8` 均通过。主要单测分别为 1,500 和 306 项，相关集成测试和文档测试通过。 [isla-lib](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/test-lib.log) · [isla](../../.worktree/isla-sym-update-subrange-20261128/artifacts/verification/test-isla.log)
- `make -o build-isarch solve-MRET -j 8 THREADS=8` 退出 0，生成 2 条用例，错误和未完成路径均为 0。冒烟使用未插桩的发布构建及简报指定的本地 IR 链接。 [MRET 摘要](../../.worktree/isla-sym-update-subrange-20261128/output/rv64_zMRET.json)

## 遗留问题

- LOAD 的切片写入热点已消除，剩余访存根在 7,200 秒内没有收尾。长跑中最慢的有限域入口集中到 `prelude/prelude.sail:90`，三条未完成路径的最后活动位置与根编号已记录在原始日志。 [长跑指标](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/load7200/candidate/metrics.json)
- STORE 的共同根结果与缓存叶一致。候选短测 CPU 时间上升约 6.9%，峰值 RSS 上升约 24.3%，到限时多 2 条未完成路径。该窗口同时完成了更多根，因此本轮只能确认共同结果一致，无法确认资源和进度指标均无回退。 [STORE 逐根对照](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/store300/common-roots.json)

短测、长跑及长跑读回的三批调度均已确认退出，调度器记录无待清理的任务。 [短测](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/scheduler-short/summary.json) · [长跑](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/scheduler-long/summary.json) · [读回](../../.worktree/isla-sym-update-subrange-20261128/artifacts/measurement/scheduler-readback/summary.json)
