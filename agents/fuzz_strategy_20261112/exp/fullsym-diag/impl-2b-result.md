# 第 2 块补验：E-cfg LOAD 按守卫类覆盖与双向 judge 通过

**按 [brief-impl-2b.md](brief-impl-2b.md) 的判据，等价成立，本轮限定场景验收通过。** 旧的 **582/582** 份 corpus entry 全部被新 DAG 接纳，前态、后态、内存、返回值和 ISA 状态均一致；新导出的 **71/71** 个类代表通过新 judge，也全部被第 1 块后的 baseline judge 接纳。所有输入均只命中一条路径，活动守卫和后态唯一，没有未接纳或语义字段差异。

**146→20 是解释器路径合并，不是本轮行为丢失。** 582 个旧代表在新 DAG 中命中 **78 个守卫类**：8 类各接纳 64 个旧代表，另 70 类各接纳 1 个。新导出按每路径 `path_cap=4` 只选出其中 71 类；另 7 类仍在 DAG 内，已由旧代表命中并完整认证。

这是简报规定的双向样本认证与 DAG 成员检查结论，**不是全部输入域或所有未截断守卫类的形式等价证明**；未补跑全符号 LOAD／STORE。

## 实际设置与受测版本

- 只读 `.worktree/isla-genmerge-20261114/` 的程序与缓存。HEAD 为 `31a36d2f10ca6a52d2e380640075f35ecadc91d5`；实际程序包含各自的未提交增量，不能只用 HEAD 表示版本。
- 新程序：`target/release/isarch`，即第 2 块已构建程序；旧程序：`impl-2-evidence/isarch-before`，对应第 1 块完成后的 `impl-2-evidence/baseline-source/`。本轮未构建或修改生产源码，增量范围仍为 [第 2 块结果](impl-2-result.md) 所列 6 文件。
- 沿用 [旧 LOAD 实际命令](../cache-fuzz/runs/load-ecfg-explore/command.json) 的原 ecfg4b IR、`sv39-ecfg.toml`、`ecfg-enumeration.toml`、固定指令 `0x0000b103`、path merging、`qfaufbv`、SMT 5 秒。`class_cap=1 / path_cap=4 / sample_stride=1`，枚举线程仍为原配置的 4。
- 本批统一 `-T 32`，外层 `timeout --signal=TERM --kill-after=5s 1795s`，总外限不超过 1800 秒；内部 timeout 改为 30m。只变更程序、T32、输出路径和本批时间上限，没有增加前态钉值、PPN 偏好或配置约束。
- 本机前台运行，使用前轮相同的官方 Z3／系统 loader；没有 scheduler、远端或脱离进程，没有修改 T1、其他树、模型、IR 或公共入口，没有 Git 提交。

完整来源见 [provenance.json](impl-2b-evidence/provenance.json)；每步 `command.json` 保存真实实参、工作目录及环境，`execution.json` 保存退出和耗时。[执行入口](impl-2b-evidence/run.py) 只记录并调用 Rust 程序，不实现 fuzz 或模型检查。

## 完整检查结果

| 检查 | 输入／产物 | 结果 | 整步耗时 |
| --- | --- | --- | ---: |
| 新程序探索并导出 | 20 路径、71 类代表及双格式 DAG 缓存 | 退出 0，manifest complete，错误／执行超时／SMT 超时／未完成／遗漏均 0 | 69.843 秒 |
| 新 DAG 自认证 | 全部 71 个新代表 | 71/71 接纳，均恰好 1 路径，完整 judge 通过，期望后态一致 | 72.928 秒 |
| 旧 corpus → 新 DAG | 全部 582 份旧 corpus entry | 582/582 接纳，完整 judge 通过，全部语义字段一致，归属 78 类 | 105.957 秒 |
| 新代表 → 第 1 块 baseline | 全部 71 个新代表 | 71/71 接纳，均恰好 1 路径，完整 judge 通过，期望后态一致 | 178.443 秒 |

这些耗时包含不同入口的初始化与检查，不能据此归因第 2 块的独立加速比例。原历史缓存的 148 路径／582 类／68 个错误／partial 记录原样保留，没有因为新程序完成而把旧 manifest 改成 complete。

- [新导出命令](impl-2b-evidence/new-export/command.json)、[新 DAG manifest](impl-2b-evidence/new-export/cache/manifest.json)、[新类代表](impl-2b-evidence/new-export/classes.jsonl)。枚举报告截断路径 16、类内截断 61；complete 表示探索完成，不表示已枚举所有类和数值。
- [自认证命令](impl-2b-evidence/new-self/command.json)、[原生检查报告](impl-2b-evidence/new-self/report.json)、[judge 输出](impl-2b-evidence/new-self/judged.jsonl)。
- [旧到新命令](impl-2b-evidence/old-to-new-threaded/command.json)、[原生统计](impl-2b-evidence/old-to-new-threaded/fuzz/statistics.json)、[逐输入记录](impl-2b-evidence/old-to-new-threaded/fuzz/ledger.json)、[judge 输出](impl-2b-evidence/old-to-new-threaded/fuzz/judged.jsonl)。
- [反向命令](impl-2b-evidence/new-to-old-cache/command.json)、[原生检查报告](impl-2b-evidence/new-to-old-cache/report.json)、[judge 输出](impl-2b-evidence/new-to-old-cache/judged.jsonl)。
- [处理后总表](impl-2b-evidence/summary.json)、[汇总脚本](impl-2b-evidence/summarize.py)。

## 方法与执行调整

`SamplePath::judge` 绑定具体前态及读内存，确定实际守卫，检查守卫唯一性，再检查相同前态下后态唯一。跨版本核对另逐项比较 `terminal`、`result`、`pre_registers`、`post_registers`、`pre_memory`、`post_memory`、`ret_val` 和 `isa_state`。旧 schema1 没有 `terminal` 字段，按源码已有的 `serde(default)` 解释为 `Normal`；未修改旧文件。寄存器比较沿用现有 corpus 复认证对 `x0` 的处理。

没有把 `path_signature`、类号或文件身份作为有效性门槛；路径与守卫仅用于记录同一 DAG 内的实际归属。跨 DAG 的守卫位串不直接做集合相等比较。

1. 自认证和反向检查使用现有 `--check-samples --check-samples-judge`。两者原生报告均为所有输入 `accepted_paths=consistent_paths=1`、`inconsistent_paths=0`。
2. 最初反向命令重新探索时，连带运行了无输出的守卫枚举。181.959 秒主动取消，保留 [命令](impl-2b-evidence/new-to-old/command.json)、[退出及取消说明](impl-2b-evidence/new-to-old/execution.json)，不计 PASS。随后直接复用第 1 块已保存的 complete／146 路径 DAG；IR 内容相同、场景配置解析相等，见 [适用关系核对](impl-2b-evidence/baseline-cache-reuse.json)。缓存来源探索使用 default，本次读取认证仍指定 qfaufbv；没有借用来源检查结果。
3. 最初旧到新也使用普通缓存检查，但该分支实际逐路径串行，不使用 T32 并行判定。792.511 秒主动取消，保留 [退出及取消说明](impl-2b-evidence/old-to-new/execution.json)，不计 PASS。
4. 最终旧到新改用现有 Rust `fuzz --fuzz-mode judge-only --fuzz-certify-all`，32 个线程调用同一个完整 judge。以新 DAG 自己导出的 71 份作为同版本 corpus，先再次完整认证；将旧 582 份放在 `--fuzz-inputs`，从而不触发 `Directory::reconfirm` 对旧路径身份不变的要求。每份旧输入都遍历全部 20 条路径；源码对重复接纳直接报错。原生统计为 accepted=582、unaccepted=0；外部汇总再将全部输出与旧期望逐字段比较，差异为空。

最后一步没有做变异。原生输出中的 `mutants` 文件名和计数沿用 judge-only 接口，582 项全部是给定旧输入，`input-audit.json` 为 judge-only。原生统计中的 `new=7` 指不在当前 71 类目录中的守卫类，不能解读成新增模型行为。两次主动取消的 timeout 包装器均返回 124，但没有耗尽外限；已在各自 execution.json 明确区分。

## 582、78 与 71 如何对应

**逐类解释没有遗漏项**：见 [78 类解释表](impl-2b-evidence/class-explanation.md)、[带完整守卫向量的分组](impl-2b-evidence/class-groups.json)、[582 份逐样本映射](impl-2b-evidence/old-to-new-class-map.json) 和 [71 份反向映射](impl-2b-evidence/new-to-baseline-class-map.json)。它们记录实际 judge 见证，不把一个代表扩写成整类所有数值输入的包含证明。

| 旧代表在新 DAG 中的归属 | 旧代表数 | 新命中类数 | 新导出类数 |
| --- | ---: | ---: | ---: |
| 新路径 `9881350627584156029`：64 条旧路径各 4 类 | 256 | 4 | 4 |
| 新路径 `10901730902134969236`：64 条旧路径各 4 类 | 256 | 4 | 4 |
| 新路径 `8498096351463488193`：3 条历史旧路径的代表 | 11 | 11 | 4 |
| 其余 17 条新路径：旧代表一对一命中新类 | 59 | 59 | 59 |
| 合计 | **582** | **78** | **71** |

前两行的每个新类均接纳来自 64 条不同旧路径的 64 个代表；逐一检查旧代表的具体 TLB 后态，更新槽位恰好覆盖 **0–63**。见 [8 个类的槽位覆盖](impl-2b-evidence/index-class-coverage.json)，由[处理脚本](impl-2b-evidence/explain-classes.py)从已认证旧后态整理。这是“符号下标承载多个具体位置”的实际认证证据。例如旧 sample 3 写第 56 槽、sample 7 写第 2 槽，二者进入同一个新守卫类；新 judge 分别给出与旧期望完全相同的后态。

因此，代表数满足 `582 = 8 × 64 + 70`，新命中类数为 `78 = 8 + 70`。这解释了主要减少来自何处。

另 7 类均位于路径 `8498096351463488193`，旧 sample ID 为 **0、1、2、75、76、77、78**。它们没有被该路径的 `path_cap=4` 选中，但完整新 DAG 全部接纳。这解释了 `71 = 78 − 7`，不能把未导出当成 DAG 不覆盖。新导出的 71 类全部也由旧代表命中，没有新导出类缺少旧见证。

历史 cache-fuzz 是较早程序的 148 路径快照，紧邻第 2 块的 baseline 为 146 路径；两者不是同一份类目录。

## 交付与边界

第 2 块在本轮 E-cfg LOAD、旧 582 份 corpus entry 和新 71 个导出类代表范围内，**按简报判据通过**。未发现需要修复的第 2 块语义 bug；没有修改验证配置来消除失败，没有生产源码改动或额外测试。

已在 [impl-2-result.md](impl-2-result.md) 末尾追加订正，作废“必须仍有 146 条解释器路径”的口径，原报告及原停止记录保留。未将有限见证认证推广为全符号 LOAD／STORE 或未截断全部类的证明。

所有本轮 recorder／timeout 进程均已退出，见 [收尾检查](impl-2b-evidence/final-process-check.json)；没有单步达到 30 分钟，没有遗留后台任务，没有提交、推送、合并或修改其他树。
