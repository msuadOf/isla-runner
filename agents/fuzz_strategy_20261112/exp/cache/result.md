# LOAD / STORE 探索缓存

**结论：已有真正跳过探索的缓存读写功能，已生成 LOAD、STORE 双格式快照，但两份均为 partial；LOAD 的 12 个检查输入本机／远端一致，STORE 在现场和缓存两侧均因路径身份变化而认证失败，尚未达到完整验收。按 brief 停止实现并报告，不改 Rust。**

## 现状与版本

| 对象 | 当前能力 |
| --- | --- |
| 根 `isla/`、campaign 的 randfill / testcase | `fuzz/dag.rs` 写出 DAG JSON 并重读核对；`resident.rs` 接收本进程探索所得路径，没有磁盘恢复入口。两个 campaign 实际程序的帮助也没有缓存选项。 |
| 样本 binary 后端 | `execution_limits.merge_enumeration.outputs` 的 `format="binary"` 写具体值骨架和增量，即 `samples.bin`，不是完整符号检查点。见 [格式说明](../../../../isla/agents/path_merge_call_support/sample-outputs.md)。 |
| 独立 path-cache / 集成版本 | `src/isarch/path_cache.rs` 与 `isla-lib/src/executor/path_cache/` 序列化检查点、SMT 定义、路径、守卫、前后态、访存与 Target 元数据；`exec.rs` 在创建探索任务前恢复路径、进入 fuzz 并提前返回，确实跳过探索。 |

实际入口：

```text
--path-cache-write DIR --path-cache-format both
--path-cache-read DIR --path-cache-encoding bin
--path-cache-crosscheck
--path-cache-export-dag
--path-cache-recompute-facts
```

读取要求 `fuzz` 子命令及非空已有 corpus，不能直接用于 `solve-state`，也没有“从缓存独立枚举全类并导出初始 corpus”的入口。`fuzz/corpus.rs` 的 `seed-map.json` 来自传入且已认证的 corpus，不能把它的长度当作全守卫类数。

本次只读复用 `.worktree/integration-bin-loopregion-20261111/isarch-integration-round9`，复制到 `bin/isarch`，没有构建或改源码。冻结版本来源见 [第九轮记录](../../../../.worktree/isla-integration-20261110/agents/loop_region_integration_20261111/round9/status.md)。根主线与两个 campaign 树的 HEAD 均为 `a38c5e0232d721da46bc80b230e9eeff274c57ee`，两个 campaign 树另有各自未提交修改；不以同一 HEAD 证明程序相同。

帮助与实际动态依赖记录在 `inputs/*-help.txt`、[cli-audit.json](inputs/cli-audit.json)、[ldd.txt](inputs/ldd.txt)。

## 做了什么与实际命令

全部 argv、环境、PID、退出码与墙钟记录在 `runs/<轮次>/{command,environment,process,execution}.json`，stdout / stderr 独立保存。机器汇总见 [data.json](data.json)。

1. 读取主线、两个 campaign 工作树及已有缓存实现，运行三个实际程序的 `--help`。
2. 沿用 campaign 的原 IR、Sv39、ISA 配置和 LOAD `0x0000b103` / STORE `0x0020b023`。`E2-campaign.toml` 实际在 campaign 根目录，本次复制到 `inputs/`。删除原命令的 `--prestate x1=...`，没有新增 GPR 固定值；保留场景 satp 和环境 CSR。页表内容为符号值。原配置已有 PMP、mstatus 部分位、U/S 集合、对齐、PMA 和内容区域限制，因此不把所有机器状态称为全符号。
3. 初次探索 4 / 枚举 4 按路径嵌套开池，实际超过 8 个求解线程，已主动 TERM 并保留记录；这是本轮资源约束偏差。第二轮探索 2 / 枚举 2 被我错误添加的 1500 秒总外限中止，留下 1,439 条代表样本，不能作为完整类总数。任务要求的是 30 分钟无进展才停，后续已取消该总外限。第三轮探索 1 / 枚举 7 收到 SIGTERM，墙钟 470.209 秒，监督器未记录自身触发停止，信号来源未确定。这三轮均未发布缓存。
4. 将代表样本枚举与路径快照生成分开：`inputs/judge.toml` 仅关闭 `merge_enumeration`，不修改模型输入域；一次一个 clause、T2，生成 `load/`、`store/`。之后本机最多三个 T2 检查运行同时存在，求解并发不超过 6。
5. 分别运行现场探索和 `--path-cache-read --path-cache-encoding bin --path-cache-crosscheck --path-cache-export-dag --path-cache-recompute-facts`，使用 Rust 原生 judge-only 认证检查输入。
6. 只在 public-4090server 运行一次 LOAD 缓存读取。实际命令、运行库和取回结果见 [远端步骤](remote.md) 与 `remote/load/`。

核心命令形态如下；原 IR、前态、指令等参数以实际 JSON 为准：

```text
bin/isarch [原场景参数，去掉 x1 固定值] -T 2
  --execution-limits-config inputs/judge.toml --path-merging
  --path-cache-write <load或store新目录> --path-cache-format both
  solve-state --clause=<LOAD或STORE> --tastic qfaufbv

bin/isarch [相同场景参数] -T 2
  --path-cache-read <缓存目录> --path-cache-encoding bin --path-cache-crosscheck
  --path-cache-export-dag --path-cache-recompute-facts
  --fuzz-mode judge-only --fuzz-corpus <检查输入> --fuzz-inputs <检查输入>
  --fuzz-output <新目录> --fuzz-certify-all fuzz --clause=<LOAD或STORE>
```

## 数据

文件大小单位为字节，不含其他日志和程序：

| 数据 | LOAD | STORE |
| --- | ---: | ---: |
| 保存的完成路径 | 148 | 148 |
| 共享检查点段 | 365 | 365 |
| DAG 守卫记录，**不是守卫类数** | 18,332 | 18,602 |
| `segments.bin` | 1,009,604 | 1,011,031 |
| `paths.bin` | 6,267,856 | 6,298,204 |
| 二进制合计 | 7,277,460 | 7,309,235 |
| 两份可读 JSON 合计 | 75,466,160 | 75,481,136 |
| `manifest.json` | 715,581 | 715,584 |
| 快照生成的探索时间，秒 | 135.487 | 131.307 |
| 独立现场对照的探索时间，秒 | 173.988 | 160.740 |
| 本机二进制解析，秒 | 0.0244 | 0.0323 |
| 本机进入读取分支至 DTO 重建完成，秒，含双格式核对 | 2.123 | 1.654 |
| 快照生成进程总墙钟，秒 | 150.298 | 140.234 |
| manifest 完整性 | partial | partial |
| 探索错误 | 68 | 68 |
| 执行／SMT 超时、未完成路径 | 0 / 0 / 0 | 0 / 0 / 0 |
| 检查子集的显式类身份一致性 | 12 / 12 | 认证失败 |
| 完整守卫类总数与身份全集 | 未验证 | 未验证 |

读取时间和探索时间是不同阶段，不把二进制解析时间称为整个 fuzz 启动时间。两次本机读取各额外花约 90 秒重导 DAG；LOAD 到认证完成、准备进入循环为 104.146 秒，整个读取验证为 111.021 秒。不开 DAG 导出的远端 LOAD 整次运行 24.943 秒，其中解析 0.0444 秒，checkpoint 重放 3.388 秒，至循环开始 13.565 秒。共享主机下测量，没有做重复性能基准。

收尾报告前，本目录全部文件约 952.8 MB，低于 10 GB；包括复用程序、运行库、IR、双格式快照、DAG 和中止证据。

## 验证结果与边界

**双格式结构检查通过**：两个 clause 的 JSON / bin 逐字段交叉检查、路径 DTO 重建与静态事实重算一致。148 个路径签名和各路径守卫数量在现场／缓存运行中一致。这只证明保存和恢复一致，不能代替完整模型语义验收。

**LOAD 子集通过**：从中止枚举里选每路径 class_id=0 的 12 个既有输入，现场、缓存、远端均通过原生完整认证。12 个 `(scenario_config_id, path_signature, guard_vector)`、输入、后态和返回值的 JSON 字段完全相同；本机 `path-index.json` 的 148 项也相同。远端与本机的 `seed-map.json`、`path-index.json`、`corpus-judged.jsonl`、`judged.jsonl` 逐字段相同。

**STORE 子集失败**：先在独立目录现场导出每路径一个具体输入，再选正常／异常各 6 个。源样本未启用类枚举，`class_id=null`；为了给每路径一个检查输入建立临时子集目录，赋 `class_id=0`，没有改符号路径、前态或后态；这不是完整守卫类的规范类号。来源和改动记录见 [store-corpus-selection.json](inputs/store-corpus-selection.json)。认证在比较 class_id 前便失败：

```text
输入 sample_id=21，原 path_signature=214823850352480523
缓存侧接纳路径：17102370135455046763
现场侧接纳路径：16003517050656401394
两侧均在 fuzz/corpus.rs:32 触发“corpus entry 路径改变”，退出 -6。
```

因此不能认定 STORE 输入已获得完整认证，也不能将失败归因于二进制损坏。两侧都发生了路径身份变化；是否还涉及输入记录完整性，尚未完成排查。不能直接删除路径断言或自动把失败输入算作接纳。

**全 DAG 等价性未证明**：[dag-comparison.json](dag-comparison.json) 对每个 clause 的 148 个 DAG 做 JSON 内容检查，各只有 22 个完全相同；126 个有定义差异，LOAD / STORE 分别有 118 / 114 个后态表达式差异。已见差异含 `__monomorphize` 取值排除断言的次序；忽略 definitions 数组顺序仍不能使全部数据相同。未做 SMT 等价证明，不能把文本不同直接写成计算错误，也不能声称全守卫类集合一致。

**探索本身失败**：两个 clause 均出现地址落入配置排除区域的 BadRead，STORE 另有 BadWrite，摘要 errors=68、status=partial，快照生成均退出 1。读取／fuzz 的某些运行即使退出 0，日志仍保留 partial；不以退出码覆盖摘要。没有宣称 LOAD / STORE 全域 PASS。

## 需要补齐的最小方案（仅方案，未实施）

首先保持当前 Sv39 场景及自由 GPR，不通过固定 x1、扩大排除范围或把 partial 改标 complete 来绕过问题。

1. **修正跨探索的路径身份处理**。在允许的独立 Rust 工作树内，优先修改 `src/isarch/fuzz/{classifier,corpus}.rs`，新增小型身份适配模块放在 `fuzz/`。先保留 sample_id=21 的实际输入，分别记录其接纳路径的约束、守卫和后态；语义认证通过后才能建立新旧身份映射。约 150–300 行实现、80–150 行定向测试。若最终须改变底层分叉签名，再单列 `isla-lib/src/executor.rs` / `execution_limits.rs` 范围；当前 `__monomorphize` 签名只区分“取当前求解值／剩余值”，具体求解值并未成为该分叉身份的一部分，是需排查的风险点，尚非本轮完整根因证明。
2. **缓存读取后导出类目录与初始 corpus**。复用已有检查点恢复、守卫枚举和 SamplePath 具体化；将读取侧所需的薄适配放进 `src/isarch/fuzz/`，接入 `options.rs` / `classifier.rs`，不要复制枚举算法或重建整套 LocalFrame。若既有 helper 必须抽离，再明确 `isla-lib/src/executor/{merge_enumeration,merge_parallel}.rs` 的基础层范围。估计 200–400 行适配与 100–200 行测试，沿用既有约 3,200 行缓存序列化实现，不从头实现。
3. **验证**：先做小模型的取值枚举顺序交换与错误后态拒绝两项回归，再用本次 STORE 失败输入复验；最后在同场景 T≤8 下比较现场与缓存的完整类数、语义类身份全集、正常／异常代表输入。地址排除产生的 68 个错误须单独解释或修复；未解决前继续保留 partial。无需先跑全 clause 回归。

上述行数仅为方案量级，不是实施结果。没有改 Rust、模型、scheduler 或 Git；未验证 preston，未验证两个 campaign 程序直接读这些缓存，未完成全类一致性，不能交付为已验收的完整探索缓存。
