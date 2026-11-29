# native-share15 诊断结果

**原生子图共享达不到简报的 10 倍门槛。** `n=4` 第四段的 SD／LOAD 实际重算 **11,170,733／11,015,497** 次。同一证明内按依赖掩码合并有序替换键后，仍有 **5,859,253／5,812,392** 个唯一键。即使全部保留，重算的降幅上限也只有 **1.91／1.89 倍**，最多省 **47.5%／47.2%**。按简报停在诊断。两项生产改动及修后计时均待定。 [SD 实测][sd] · [LOAD 实测][load] · [简报](brief-native-share15.md)

**PMP 的影子索引在第四段可略过普通断言扫描的 40.9%／42.5%。** 实际扫描 **23,749,881／23,640,863** 次，影子命中 **14,024,807／13,588,735** 次。该形态的影子索引只把访问量压到原来的 **59.1%／57.5%**。已缓存符号因回滚失效后对留存前缀的重扫计数均为 0。索引节省的墙钟仍待实测。 [PMP 明细][pmp]

**两档都未发现跨段重复断言。** SD、LOAD 的 `n=4` 第 2–4 段，每次译址新增 **275** 条断言根。`4/2 → 4/3` 和 `4/3 → 4/4` 两个入口间隔分别新增 **317／323** 条可见根。按原结构比较和展开当前可见的缩写后比较，重复计数均为 **0**。LOAD 的两笔 PTE 读可同用 `s0`，读结果符号、地址符号和臂守卫随段发生变化。 [断言样例][examples]

## 译址墙钟与原生投影

每格秒数为 seg-account14 长档／本次补采，两套都运行 `f41ed31b` 的旧算法。新增的影子分类在旧扫描内逐条核查，第四段的影子分类加原上界查找合计用时 SD **77.12 秒**、LOAD **78.45 秒**。共享机的 I/O 等待也有波动。本次墙钟用于解释探针分账，修后 1.5 倍门槛待验。 [原长档](result-seg-account14.md#联合投影与段号) · [SD 实测][sd] · [LOAD 实测][load]

| 输入与窗口 | 整窗（秒） | 原生投影（秒） | PMP 构图（秒） | 相对共享首段 | 旧重算次数 | 证明内唯一键 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SD 共享首段 | 29.74／31.66 | 0.26／0.26 | 1.24／4.15 | 1.00／1.00 | 178,639 | 131,774 |
| SD `n=4` 第 2 段 | 60.63／90.39 | 5.62／5.18 | 4.95／38.89 | 2.04／2.86 | 4,220,861 | 2,123,589 |
| SD `n=4` 第 3 段 | 85.10／129.34 | 10.58／10.04 | 6.73／59.41 | 2.86／4.09 | 7,675,209 | 3,829,797 |
| SD `n=4` 第 4 段 | 94.60／160.36 | 16.40／14.25 | 7.95／77.16 | 3.18／5.07 | 11,170,733 | 5,859,253 |
| LOAD 共享首段 | 29.75／31.64 | 0.29／0.29 | 1.21／4.08 | 1.00／1.00 | 178,791 | 131,836 |
| LOAD `n=4` 第 2 段 | 60.10／97.79 | 5.60／5.76 | 4.83／40.80 | 2.02／3.09 | 4,221,324 | 2,119,735 |
| LOAD `n=4` 第 3 段 | 78.98／140.32 | 11.44／10.94 | 6.92／64.11 | 2.65／4.43 | 7,593,756 | 3,842,440 |
| LOAD `n=4` 第 4 段 | 93.67／166.96 | 16.15／15.27 | 7.99／78.49 | 3.15／5.28 | 11,015,497 | 5,812,392 |

探针逐窗复现 seg-account14 的重算计数。第四段有 693 次重算未纳入同证明计数，计算降幅上限时保留这部分。两组第四段单次证明的唯一键峰值为 **216,954／217,068**，高于旧表 65,536 条清理水位。探针用 AST 身份、经依赖掩码筛选的有序替换及布尔折叠模式计键，并在本次证明内保活句柄。旧缓存已经跳过的调用没有进入唯一数，因此换表后的重算降幅还可能更低。 [拟改入口](../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L783) · [探针][patch]

## PMP 有限上界查找

`pmpRangeMatch@4/@7/@14/@21` 每窗共构图 6,144 次，触发 37,802 次 `assertion_bound`。下表计普通断言根的访问次数，重复访问重复计数。共享首段另访问 113,332 个活动守卫，`n=4` 后续各窗各访问 141,337 个，守卫继续走原路径。实际普通断言调用 `bound` 返回已知上界的次数在这些窗均为 0。影子分类保留可能给出空域的表达式及分类深度到限的表达式，并逐项检查旧扫描的已知结果都能命中。回滚统计覆盖本次窗口内同一符号的已缓存前缀。 [原入口](../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L729) · [探针][patch]

| 输入与窗口 | 普通断言访问 | 影子命中 | 可略过 | 回滚重扫 |
| --- | ---: | ---: | ---: | ---: |
| SD／LOAD 共享首段 | 2,884,277 | 897,703 | 68.9% | 0 |
| SD `n=4` 第 2 段 | 13,907,113 | 7,764,059 | 44.2% | 0 |
| SD `n=4` 第 3 段 | 18,828,497 | 10,894,433 | 42.1% | 0 |
| SD `n=4` 第 4 段 | 23,749,881 | 14,024,807 | 40.9% | 0 |
| LOAD `n=4` 第 2 段 | 13,642,355 | 7,296,839 | 46.5% | 0 |
| LOAD `n=4` 第 3 段 | 18,641,609 | 10,442,787 | 44.0% | 0 |
| LOAD `n=4` 第 4 段 | 23,640,863 | 13,588,735 | 42.5% | 0 |

## 重复断言诊断

译址以 SD `vmem_write_addr@94 → @95`、LOAD `vmem_read_addr@137 → @138` 为界。入口计数来自可见普通断言位置，含缓冲断言。SD 第 2–4 段入口共有 **778／1,094／1,410** 条，两个入口间隔各新增 317、移除 1 条。LOAD 为 **761／1,082／1,403** 条，各新增 323、移除 2 条。每个译址窗内也独立比较了新添的 275 条与窗入口前缀。两档保留各绑定的符号编号，第二档递归展开可见守卫缩写和值缩写。结果覆盖这两种结构比较的口径，逻辑等价未经 SMT 证明。 [SD 快照][sd-assertions] · [LOAD 快照][load-assertions]

以下三组是同一类站点在相邻段间的断言，均未命中两档重复。

- **LOAD PTE 读，`sys/vmem.sail:103`。** 前一段绑定 `s134647` 到 `s0` 中由 `s134646` 索引的 8 字节，后一段绑定 `s194169` 到 `s0` 中由 `s194168` 索引的 8 字节。断言事件的源位置为空，Sail 站点取自 PTE 读调用。 [Sail 读站点](../../sail-riscv/model/sys/vmem.sail#L103) · [断言正文][examples]
- **LOAD 回边，`sys/vmem_utils.sail:198`。** `s186017 = ¬s178025 ∧ s178012 ∧ s185989`，下一段生成 `s247461 = ¬s239156 ∧ s239102 ∧ s247433`。缩写的右侧仍引用各段自己的守卫。 [Sail 回边](../../sail-riscv/model/sys/vmem_utils.sail#L198) · [断言正文][examples]
- **SD 回边，`sys/vmem_utils.sail:272`。** `s186940 = ¬s178949 ∧ s178936 ∧ s186922`，下一段生成 `s248529 = ¬s240229 ∧ s240171 ∧ s248511`。断言形状一致，引用的守卫不同。 [Sail 回边](../../sail-riscv/model/sys/vmem_utils.sail#L272) · [断言正文][examples]

## 执行、验证与工作树

- 受测 Isla 为 `f41ed31b35f6b8bb6ae9dc3ac90953580cffac03` 加只读计数探针。沿用 SD `STORE / 0x0020b023`、LOAD `LOAD / 0x0000b103` 的冻结 IR 与配置。两项都提交本机现有 scheduler 队列，统一 `-T 32`。首轮 600／630 秒在日志写入阻塞后取消。改用管道采集后，600／630 秒档到限只得到第三段完成记录。1200／1230 秒档收齐所需窗口后发 TERM，8 秒未退出时由包装器结束进程。SD／LOAD 包装器墙钟 **624.05／611.70 秒**，峰值 RSS **2.74／2.72 GiB**，scheduler 确认两项收尾。整条指令的完成性待验。 [IR 来源][ir] · [探针构建][build] · [SD 参数][sd-argv] · [LOAD 参数][load-argv] · [调度终态][queue]
- 候选工作树为 `.worktree/isla-native-share15-20261129`，分支 `perf/native-share15-20261129`，HEAD `f41ed31b`。独立基线工作树为 `.worktree/isla-native-share15-baseline-20261129`，detached 于同一提交。首轮构建时沿用简报的独立 `/tmp` 目标目录，规则更新后把同一探针二进制迁到基线工作树的 `target/` 用于补采，核对旧队列项和进程退出后清理了旧目录。证据归档并从队列移除已终结的本任务项后，已用 `git worktree remove` 删除两处工作树，保留私有分支。 [探针补丁][patch]
- 交付止于先测门槛。此次验证覆盖探针构建、两项冻结输入的五个完整译址窗及计数对齐。生产修复、两项红绿单测、路径合并矩阵、库测试、Python 回归及候选格式化均未执行，生产提交为 0。若另行续做，原生共享需重新接受约 2 倍的理论上限。PMP 可独立收紧影子分类，再评估索引的实际节省。 [简报的停止条件](brief-native-share15.md)

[sd]: ../../output/native-share15-20261129/sizing-full/sd-1200/summary.json
[load]: ../../output/native-share15-20261129/sizing-full/load-1200/summary.json
[pmp]: #pmp-有限上界查找
[sd-assertions]: ../../output/native-share15-20261129/sizing-full/sd-1200/assertions.jsonl.gz
[load-assertions]: ../../output/native-share15-20261129/sizing-full/load-1200/assertions.jsonl.gz
[examples]: ../../output/native-share15-20261129/sizing-full/assertion-examples.json
[ir]: ../../output/native-share15-20261129/ir-provenance.txt
[patch]: ../../output/native-share15-20261129/sizing/probe.patch
[build]: ../../output/native-share15-20261129/build-sizing.log
[sd-argv]: ../../output/native-share15-20261129/sizing-full/sd-1200/argv.json
[load-argv]: ../../output/native-share15-20261129/sizing-full/load-1200/argv.json
[queue]: ../../output/native-share15-20261129/scheduler-final.json

## 续做交付（2026-11-29）

**原生子图共享已交付为 `e5202c81`（`perf(smt): 在同一证明内共享原生子图投影`）。** 同一提交包含实现和回归测试，位于 `perf/native-share15-20261129`，直接基线为 isarch `bf1a85fa`。最终复验中，SD／LOAD 第四段整窗分别省 **16.58／20.39 秒**，重算次数降至基线的 **55%／56%**（原次数为新次数的 **1.82／1.79 倍**）。修后第四段仍是共享首段的 **2.82／2.76 倍**，未达到 1.5 倍目标。 [冻结输入对照][final-perf]

每次联合证明用同一张原生子图改写表，按节点身份、有序有效替换及布尔折叠模式复用。证明结束释放表持有的引用。复用额度用尽后，已登记结果仍可命中，当前根继续使用逐根工作表。父锚点优先、量词入口、源式代入与断言顺序沿用原路径。实现见 `isla-lib/src/smt/finite_domain/rewrites.rs:298` 和 `isla-lib/src/smt/finite_domain/arithmetic.rs:783`。

### 冻结 SD／LOAD 复验

基线 `bf1a85fa` 与候选 `e5202c81` 都用了 seg-account14 的计时探针，沿用冻结 RV64D IR、各自 TOML 与指令位。本机 `public-Super-Server`，`-T 32`，程序限时 1200 秒、调度外限 1230 秒。四场均收齐完整窗口后发 TERM，isarch 退出 124，调度包装器退出 0。以下数值按基线 → 候选列出。 [最终对照][final-perf] · [调度终态][final-queue]

| 输入与窗口 | 整窗（秒） | 原生投影（秒） | PMP 构图（秒） | 相对共享首段 | 原生子图重算次数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SD 共享首段 | 27.21 → 28.16 | 0.31 → 0.93 | 1.23 → 1.26 | 1.00 → 1.00 | 178,639 → 885,354 |
| SD `n=4` 第 2 段 | 60.15 → 51.83 | 6.63 → 3.18 | 5.55 → 5.59 | 2.21 → 1.84 | 4,220,768 → 2,763,454 |
| SD `n=4` 第 3 段 | 78.24 → 72.13 | 11.96 → 5.43 | 8.21 → 8.90 | 2.88 → 2.56 | 7,675,094 → 4,450,064 |
| SD `n=4` 第 4 段 | 96.10 → 79.52 | 18.50 → 7.49 | 9.04 → 9.31 | 3.53 → 2.82 | 11,170,596 → 6,137,271 |
| LOAD 共享首段 | 28.18 → 27.26 | 0.31 → 0.91 | 1.23 → 1.26 | 1.00 → 1.00 | 178,791 → 885,480 |
| LOAD `n=4` 第 2 段 | 59.76 → 49.34 | 6.73 → 3.01 | 5.58 → 5.37 | 2.12 → 1.81 | 4,221,229 → 2,750,428 |
| LOAD `n=4` 第 3 段 | 73.20 → 62.47 | 11.35 → 4.92 | 7.62 → 7.73 | 2.60 → 2.29 | 7,593,621 → 4,431,581 |
| LOAD `n=4` 第 4 段 | 95.71 → 75.32 | 17.98 → 7.09 | 9.16 → 9.04 | 3.40 → 2.76 | 10,961,063 → 6,113,529 |

候选第四段另花 **0.34／0.31 秒**释放证明内缓存。计入释放后，原生投影相关耗时仍省约 **10.67／10.58 秒**。首段失去旧表的跨证明复用，重算次数增至约 **5 倍**，原生投影多用约 0.6 秒。两版逐窗候选赋值数、断言访问次数和每窗 6,144 次 PMP 构图一致，PMP 计时受共享机负载波动影响。早先以 `f41ed31b` 为基线、与 seg-account14 对齐的对照另有记录。 [最终逐窗计数][final-perf] · [变基前同基线对照][early-perf]

### 回归与分支

- **红绿单测通过。** 三条断言共享超过旧清表阈值的原生后代。旧实现重算 **196,614** 次，因超过唯一键数 **65,540** 而失败。候选恰好重算 65,540 次，逐条 AST、折叠结果和残余合取均与参考结果一致。变基后的全库测试再次覆盖该用例。 [红测][native-red] · [绿测][native-green]
- **路径合并矩阵 1,308 格逐格一致。** 从上层运行 `make -C isla test-path-merge`，覆盖 B64／B129 与两套配置，结果为 **1,296 PASS、12 TODO**。和 `bf1a85fa` 同源码树的矩阵相比，状态、形状、能力判据和原生 Z3 查询计数一致。L9 的 12 格仅有诊断中的工作树路径差异。共享队列结束导致首跑取消，最终结果来自独立队列的完整重跑。 [场景结果][final-matrix] · [逐格对照][matrix-comparison]
- **库、Python 和格式检查通过。** `cargo test --offline --locked -p isla-lib -- --skip i128_to_i64` 的库单测为 1,574 通过、27 忽略、3 过滤，集成及文档测试均通过。Python 22 项通过，`cargo fmt --all -- --check` 与 `git diff --check` 通过。 [库测试][native-lib] · [Python][native-python] · [格式][native-fmt]
- **PMP 索引由 seg-scope20 接续。** 本任务的分类草稿与拟红测试例单独归档于 `perf/native-share15-pmp-draft-20261129` 的 `e88fde0d`（`chore(smt): 归档有限上界索引草稿与红测`）。草稿未接入生产入口，也未进入交付分支。 [seg-scope20 方案](result-seg-scope-astra19.md)
- 交付工作树为 `.worktree/isla-native-share15-20261129`（`perf/native-share15-20261129`）。验证使用四个 detached Git 工作树，分别为 `/tmp/isla-native-share15-test-20261129`（最终 `e5202c81`）、`/tmp/isla-native-share15-probe-20261129`（`f41ed31b` 加变基前候选及探针）、`/tmp/isla-native-share15-baseline-final-20261129`（`bf1a85fa` 加探针）和 `/tmp/isla-native-share15-probe-final-20261129`（`e5202c81` 加探针）。测试结果与探针补丁已归档。 [基线探针][final-base-patch] · [候选探针][final-candidate-patch]

[final-perf]: ../../output/native-share15-20261129/verification/final-performance/comparison.json
[final-queue]: ../../output/native-share15-20261129/verification/scheduler-isolated/queue-status.json
[early-perf]: ../../output/native-share15-20261129/verification/frozen-comparison.json
[native-red]: ../../output/native-share15-20261129/red-subgraphs-tmp.log
[native-green]: ../../output/native-share15-20261129/green-subgraphs.log
[final-matrix]: ../../output/native-share15-20261129/verification/matrix-final/results.json
[matrix-comparison]: ../../output/native-share15-20261129/verification/matrix-final-comparison.json
[native-lib]: ../../output/native-share15-20261129/lib-subgraphs-final.log
[native-python]: ../../output/native-share15-20261129/python-subgraphs-final.log
[native-fmt]: ../../output/native-share15-20261129/fmt-subgraphs-final.log
[final-base-patch]: ../../output/native-share15-20261129/verification/final-performance/probe-baseline.patch
[final-candidate-patch]: ../../output/native-share15-20261129/verification/final-performance/probe-candidate.patch
