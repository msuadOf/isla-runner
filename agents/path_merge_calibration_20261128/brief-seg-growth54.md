# 简报：后续 segment 耗时增长（R10 ≤ 1.5 倍）（astra high，总时长上限 4 小时，2026-12-01）

## 目标

[loop-capability/capability.md](loop-capability/capability.md) 的 R10 有两条要求：

1. 冻结 SD／LOAD 的完整 DAG 在 2 小时内写出。[arm-error-fix48](result-arm-error-fix48.md) 已达成：SD 3,628 秒，LOAD 1,967 秒。
2. 同一 slice 的每个后续 segment，写侧（LOAD 为读侧）PMP 和 translate 的单次耗时都不超过首个 segment 的 1.5 倍。此前测得 `n=4` 第 4 个 segment 是首个 segment 的 2.3–2.5 倍，尚未达成。

本任务把比值降到 1.5 以内，并缩短 SD／LOAD 的总时长。

## 已知

- **增长来源**：[seg-account14](result-seg-account14.md) 和 [translate-growth7](result-translate-growth7.md) 认为，增长来自两处：
  - 历史断言逐段累积；
  - 原生子图投影重算，节点数从 18 万涨到 1,100 万。
- **已合入的缓解**：
  - PMP 上界索引（`75fdeb2e`）；
  - COI 剪枝（`f41ed31b`）；
  - native 子图共享（`79d97c83`）；
  - 窄字段构图（`c6febf46`）；
  - 投影前缀索引（`541f49db` 的一部分）。
- **错误臂公式**：[arm-error37](result-arm-error37.md) 显示，每多一个 segment，公式增加 321 条前提。
- **STATUS 中的候选思路**：幸存候选的有界摘要。回边只保留上一 segment 对活跃输入的关系，丢弃无关历史，语义保持不变。

## 要做的

1. **先测量**：
   - 在 isarch 最新头（`d77c384c` 或之后）上跑冻结 SD／LOAD，1,200 秒，`-T 32`，同机同时启动。
   - 给出 `n=4`、`n=8` 每个 segment 的 translate 和 PMP 墙钟、后续 segment 与首个 segment 的比值、原生化简次数和单次耗时、投影节点数。
   - 先用 30 秒、120 秒档迭代拿数据，确认数据够用再跑长档。
2. **定位**：说明后续 segment 多出来的工作是什么、在哪个站点（文件:行号）、量各是多少。要分清两种情况：
   - 公式确实变大，语义上需要更多约束；
   - 处理了与当前 segment 无关的历史。
3. **设计并实施**：给出能把比值降到 1.5 以内的通用改法。可以是回边有界摘要，也可以是更好的方案，在报告里写明取舍。
   - **不变量**：
     - 逐输入结果不变；
     - 摘要必须是精确等价，或是蕴含方向正确、只用于证明不可达的抽象；
     - 不得丢掉影响后续可达性的约束。
   - **测试**：先写红绿测试。用最小 Sail 场景复现"段数越多、单段越慢"，写死逐段的结构计数（如每段断言数不随段号增长），不写死墙钟。
4. **复验**：冻结 SD／LOAD 跑两小时正式运行，与 isarch 同机对照。
   - 报告逐 segment 比值、交付时刻、`completeness`、错误／panic／未完成路径、峰值 RSS。
   - SD／LOAD 必须仍写出完整 DAG，且总时长不变慢。

## 规则

- **工作树**：`.worktree/isla-seg-growth54-20261201`，分支 `perf/seg-growth54-20261201`，基于 isarch 最新头。用 git worktree，不复制源码，cargo target 放在 worktree 内。
- **提交**：一个功能一个提交，实现和测试放在同一个提交里，说明用 `类型(范围): 中文描述`。代码和提交说明里不出现计划编号或任务名。
- **禁止事项**：
  - 不改 isarch、STATUS.md、子模块指针；不 push、不 merge；
  - 不加开关、白名单、探索限制、环境变量；
  - 不改 Sail 模型；不在 Isla 里硬编码模型函数名。
- **库测试**：`cargo test -p isla-lib -- --skip i128_to_i64`，缺省并发；全矩阵逐格一致。
- **资源**：
  - 另有约 10 个任务在改执行器，注意内存；交付前 rebase 到 isarch 最新头。
  - `/data1` 有用户磁盘配额，`target` 只保留一份，探针输出写完就压缩或清理。
- **长任务**：交给 scheduler，节点优先 4090，不指定 preston。不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。不得产生二级子代理。
- **报告**：写到 `agents/path_merge_calibration_20261128/result-seg-growth54.md`，中文，专业词汇保留英文。先写结论，再写实现（文件:行号）、测试、证据和提交号。
