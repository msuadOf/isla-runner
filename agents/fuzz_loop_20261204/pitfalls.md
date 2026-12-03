# 协作者 fuzz loop 踩过的坑：对我们 Rust loop 的提醒（2026-12-04）

来源：haiku subagent 对协作者仓库的只读扫描。下文路径都相对协作者仓库根目录；`SMF` 指 `agents/semantic_mutation_fuzzing`，`MCD` 指 `agents/multi_core_difftest`，`FM` 指 `agents/findings.md`。

主会话只抽查了并行与采集类几处（`SMF/status.md:62/67/298`、`failure-triage-v2-class-seed-24h-20261119.md:46/52`、`FM:463/465/586`、`difftest-xiangshan/pipeline.py:1118-1125`），原文与转述一致。其余条目未核对。“我们要做的事”是建议，尚未对照我们的 Rust 实现确认是否已经做到。

## 执行与结果采集

| 他们遇到的问题 | 出处 | 我们要做的事 |
| --- | --- | --- |
| 进程退出后，日志读取线程只等 30 秒，不确认读完就分类；一条日志里有 mismatch 的结果被记成其他失败，且没存退出码，事后查不回来 | `SMF/failure-triage-v2-class-seed-24h-20261119.md:46,52` | 读完日志再分类；每条结果保存退出码、终止标记、读取是否完整 |
| 新版 emu 把 `HIT GOOD TRAP` 写到 stderr，不合并会误判 | `difftest-xiangshan/pipeline.py:1118` | stdout 与 stderr 一起采集 |
| emu 和 NEMU 有子线程，超时只杀父进程会残留 | `pipeline.py:1125`，`FM:414` | 超时按整个进程组清理 |
| 40-worker 的 24 小时任务几小时后静默停止，原因没查明 | `SMF/status.md:62` | campaign 要有心跳和停止原因记录 |
| 续跑时旧进程还在写同一结果目录，ID 与产物冲突 | `MCD/plan.md:53` | 结果目录加独占锁，或续跑换新目录 |
| worker panic 后计数没归还，进程挂了约 34 小时 | `FM:463-465` | worker 边界处理 panic，先归还计数再抛出 |
| 共享 `/tmp` 被写满，emu 看起来像挂死 | `FM:586` | 产物放工作树内（已是本仓规矩） |
| 传相对 ELF 路径给 emu，换目录后打不开 | `SMF/isla-family-growth-20261117.md:12` | 传给 emu 的路径一律用绝对路径 |

## 误报来源

| 问题 | 出处 | 我们要做的事 |
| --- | --- | --- |
| NEMU 模拟 8 TiB RAM，超出 DUT 内存属性范围的地址产生假差异 | `FM:246`，`SMF/status.md:287` | 访存地址限定在两侧共同的 RAM 区域，区域外单独归类 |
| 非对齐与访问异常的优先级属实现自由（mcause 6→7、4→5），大量噪声吞掉算力 | `FM:249` | 单独归类，且不给反馈加分 |
| 已知问题过滤过宽，纯 vadd 差异也被标成已知访存 bug 后丢弃 | `SMF/review-20261105.md:7` | 过滤只标“疑似”，不直接丢 |
| 分类器只看 mcause 和指令文本，不看出错 PC，把对齐 `lw` 归成非对齐问题 | `SMF/mismatch-triage-v3-diverse-20261117.md:24` | 分类要定位到出错指令 |
| 启动代码与 trap handler 的差异造成读值不同（53 例 `mtvec`） | `MCD/mismatch-audit-20261127.md:15` | 两侧用同一份包装代码 |
| 调用了另一工作区的 emu／NEMU，1322 条全过的结论作废 | `agents/difftest_xiangshan_v/status.md:10` | 结果里记录实际用的二进制路径 |

## 反馈与 corpus

| 问题 | 出处 | 提醒 |
| --- | --- | --- |
| 只按状态组合的新颖度打分，会偏向挂死类路径；后来改成只给可信结果记分、跳过已知类、保留随机探索、滑动衰减 | `SMF/status.md:298` ⑧ | 设计反馈时直接参考这四条 |
| boot ROM、包装代码、trap handler 的 CSR 变化制造假新颖度 | `SMF/xiangshan-csr-instrumentation-feasibility-20261031.md:50` | 覆盖统计限定在被测指令范围 |
| 原始 ID 和全宽 trace 当特征，产生大量无效新颖度 | `SMF/microarchitecture-feedback.md:71` | 特征要分桶、有界 |
| 结果行只存父本整数 ID，无法重放原样本 | `FM:67` | 每条结果能独立重放 |
| 179 条因新颖入池的父本没再带来任何新覆盖，静态候选用完就退出，24 小时只是上限 | `FM:47` | 记录每个 corpus entry 的后续产出，区分“跑满预算”与“候选耗尽” |

## 用例构造（访存相关）

- 标称“锁定 PMP 拒绝”的用例实际是全许可配置，全部通过并不说明覆盖到了拒绝（`SMF/review-20261105.md:10`）。
- 包装代码的 trap handler 把任何异常都转成 GOODTRAP，通过可能只说明两侧都报了非法指令（同文件 `:5,:11`）。
- 内存初态可能覆盖代码窗口（`difftest-xiangshan/README.md:120`）。

向量、Ara／CVA6 相关条目与我们当前的访存 loop 无关，未收录。

## 他们记录里仍未解决的

采集器的读取竞态与退出码缺失、已知类过滤过宽、40-worker 静默停止原因。出处同上。
