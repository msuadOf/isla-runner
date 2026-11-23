# 全符号长根：页表／PMP 循环保留嵌套区域（2026-11-22，只读）

## 结论

STORE 的 4 个长根和 LOAD 的 7 个长根是同一个根站点：
`translateAddrWithPBMT@13`，即 `sys/vmem.sail:388` 的 `if mode == Bare`。
它们不是 4／7 种独立的卡点。

每个根把 Bare 与分页翻译的存活前沿合在一起。
分页一侧继续进入 `pt_walk`，并反复进入 `pmpCheck` 的 64 项 `foreach`。
最新采样中，每个根保留 26 或 30 个在途区域。
因此“在途区域持续增长”的直接原因是循环展开后的嵌套区域没有收束，不是 `pt_walk` 的有限层级递归本身，也不是 `split_misaligned` 的多分支。

当前 `1ea3b6e1` 的滚动收敛已实际作用于 `pmpCheck@80`。
日志持续出现 `loop_iteration_fold`，且 `logical_frontiers=2`。
但同一事件的 `returned_records` 和 `continuation_records` 仍增至数十万，所以它没有让本批根的已保留记录和嵌套层数收束。

STORE 在 2,700 秒后不再增加 `regions_finished`，但 4 个根仍活动到 RSS 限制终止。
LOAD 的完成速率从每秒约 11.61 个区域降至 1.68 个；原始日志继续显示 7 个活动根和增长的 RSS。
这解释了根数平台、在途区域和内存同步增长的现象。

本报告只流式读取既有日志、IR 和 Sail 源码。
没有运行 cargo、isarch 或 scheduler，也没有干预仍在运行的 LOAD。

## 取证范围

- 受测版本：`isarch@75390184`。
- 配置：本机 `-T 64`，单路径与程序预算均为 7,200 秒。
- STORE 日志在约 3,717 秒处被 48 GiB RSS 限制终止。
- LOAD 在读取时仍运行。以下 LOAD 的 15 分钟表截至 3,600 秒；原始日志的后续内存和区域快照也一并列出。
- 根站点的 SourceLoc 文件号 `72` 在本次 IR 的 `files` 表中对应 `sys/vmem.sail`。

原始证据：

- [STORE `raw.log`](../../../../../.worktree/isla-store-probe-20261122/artifacts-full2h-STORE/B-retry/raw.log) 与 [STORE `progress.tsv`](../../../../../.worktree/isla-store-probe-20261122/artifacts-full2h-STORE/B-retry/progress.tsv)
- [LOAD `raw.log`](../../../../../.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD/B-retry/raw.log) 与 [LOAD `progress.tsv`](../../../../../.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD/B-retry/progress.tsv)

## 长根身份与运行时间

`merge_root_start` 与没有对应 `merge_root_end` 的记录给出以下根。
运行时间以相应日志最后可见的最高诊断时钟减去入口时钟计算。
STORE 的时钟终点为 3,716.915 秒，LOAD 的时钟终点至少为 4,178.402 秒。

| clause | task | root attempt | 入口秒 | 截止时已运行 | 根站点与来源 |
| --- | ---: | ---: | ---: | ---: | --- |
| STORE | 276 | 17 | 3.067 | 3,713.8 秒 | `translateAddrWithPBMT@13`，`sys/vmem.sail:388` |
| STORE | 275 | 1,511 | 8.133 | 3,708.8 秒 | 同上 |
| STORE | 274 | 1,555 | 8.961 | 3,708.0 秒 | 同上 |
| STORE | 273 | 4,559 | 16.171 | 3,700.7 秒 | 同上 |
| LOAD | 276 | 26 | 3.232 | 至少 4,175.2 秒 | `translateAddrWithPBMT@13`，`sys/vmem.sail:388` |
| LOAD | 279 | 29 | 3.236 | 至少 4,175.2 秒 | 同上 |
| LOAD | 278 | 3,056 | 10.344 | 至少 4,168.1 秒 | 同上 |
| LOAD | 275 | 3,070 | 10.528 | 至少 4,167.9 秒 | 同上 |
| LOAD | 280 | 6,079 | 19.007 | 至少 4,159.4 秒 | 同上 |
| LOAD | 274 | 6,093 | 19.214 | 至少 4,159.2 秒 | 同上 |
| LOAD | 277 | 6,103 | 19.346 | 至少 4,159.1 秒 | 同上 |

`sys/vmem.sail:388` 只是根的分支入口，不是最深的执行位置。
STORE 的调用链为 `execute@881 → vmem_write@22 → vmem_write_addr@94 → translateDataAddr@1 → translateAddrWithPBMT@13`。
LOAD 的对应链为 `execute@802 → vmem_read@22 → vmem_read_addr@137 → translateDataAddr@1 → translateAddrWithPBMT@13`。

## 嵌套形状

根的分页一侧遵循同一条深链：

```text
translateAddrWithPBMT@13 (sys/vmem.sail:388)
  └─ pt_walk (sys/vmem.sail:72；非叶 PTE 可在 :128 递归)
      └─ 物理 PTE 访问和 pmpCheck (pmp_control.sail:99)
          └─ foreach i = 0 .. sys_pmp_count - 1 (:118)
              └─ pmpMatchAddr → pmpRangeMatch
```

最后一个 STORE `merge_inflight` census 有 108 项，按根为 task 273／274／275 各 26 项、task 276 有 30 项。
最后一个 LOAD census 有 198 项，按根为 task 274／277／280 各 26 项、task 275／276／278／279 各 30 项。
`progress.tsv` 的较早全局快照分别为 104 和 182 项；两种数值来自不同采样时刻，不能混为一个精确总数。

26 项的最深活动区域停在 `pt_walk`。STORE 为 `pt_walk@36`；LOAD 为 `pt_walk@55` 或 `@73`。
30 项的最深活动区域停在 `pmpRangeMatch@11`，其区域来源为 `pmpMatchAddr@46`。
这给出根到最深层的函数链，不需要把 `pmpRangeMatch` 误认为新的顶层根。

两项最后的 `region_depth_summary` 都报告 `max_depth=32`、`max_call_depth=29`、`max_transaction_depth=62`。
STORE 最后五次快照中，深度 27 的计数固定为 1,088；深度 28 从 1,060 增至 1,095，深度 29–32 从 25／18／18／6 增至 67／39／46／34。
LOAD 最后五次快照中，深度 27 从 1,897 增至 1,913；深度 28 从 1,841 增至 2,093，深度 29–32 从 28／21／21／7 增至 328／177／221／191。

`pt_walk` 的递归层数受页表级数限制，不能单独产生持续的深度增长。
相反，`pmpCheck@80` 的连续 `loop_iteration_fold` 记录显示同一循环反复创建和保留前沿。
STORE 的 `pmpCheck` 记录出现 `returned_records=244,323→244,767`，同时 `continuation_records=244,340→244,440`；LOAD 也持续记录十余万 returned／continuation records。
这与上述深度尾部增长一致。

## 推进速度

全局 `regions_finished` 的 15 分钟差分如下。该计数是所有根的总和，不应平均后当作单根完成数。

| clause | 区间 | regions_finished | 增量速率 |
| --- | --- | ---: | ---: |
| STORE | 900–1,800 秒 | 23,936 → 29,904 | 6.63 / 秒 |
| STORE | 1,800–2,700 秒 | 29,904 → 35,868 | 6.63 / 秒 |
| STORE | 2,700–3,600 秒 | 35,868 → 35,868 | 0 / 秒 |
| LOAD | 900–1,800 秒 | 41,880 → 52,324 | 11.61 / 秒 |
| LOAD | 1,800–2,700 秒 | 52,324 → 61,247 | 9.92 / 秒 |
| LOAD | 2,700–3,600 秒 | 61,247 → 62,761 | 1.68 / 秒 |

STORE 在 1,200–2,400 秒，各根的 `control_steps` 约为 4.75–4.84 步／秒。
task 276 随后从 28,878 步增至 30,356 步，用时约 1,218 秒，即 1.21 步／秒。
另外三个根直到日志结束前都未发布下一条 30,000 步进度，故只能给出低于约 1.5 步／秒的上界。
它们最后已发布的平均成本为 84.6–86.0 毫秒／步；task 276 为 119.2 毫秒／步。

LOAD 在 1,200–2,400 秒的每根速率为 4.09–4.44 步／秒。
随后到约 3,651–3,787 秒变为 3.23–3.69 步／秒，下降约 10%–27%。
7 根都在 30,352 或 30,366 步附近报告，累计平均成本为 120.2–124.7 毫秒／步。
因此 LOAD 仍在推进，但不是线性吞吐；STORE 则已出现更强的停滞。

## 内存

15 分钟快照给出每增加一个在途区域的 RSS 量级：

| clause | 对比窗口 | RSS 变化 | 在途区域变化 | 每个新增在途区域 |
| --- | --- | ---: | ---: | ---: |
| STORE | 900–1,800 秒 | 18.82 → 30.94 GiB | 72 → 88 | 约 775 MiB |
| STORE | 1,800–2,700 秒 | 30.94 → 47.23 GiB | 88 → 104 | 约 1,043 MiB |
| LOAD | 900–2,700 秒 | 33.00 → 79.60 GiB | 126 → 182 | 约 852 MiB |

把最早两个窗口的斜率机械延长到 7,200 秒，STORE 会到约 118 GiB，LOAD 会到约 196 GiB。
这只是早期线性外推，不是预测：STORE 在 2,700 秒后因完成数停滞而 RSS 平台化，LOAD 则在后续原始 census 中继续增长。

最后 STORE census 的 VmRSS 为 47.85 GiB。
最后读取的 LOAD census 的 VmRSS 已到 95.10 GiB，且仍有 7 个活动根。
`resident_bytes_logical` 在两边都为 0；队列也为空。
这排除了 resident path 或队列作为主体，但不表示活动根没有内存负担。

可见的活动根逻辑容量很小于 RSS：

| clause | 活动帧 | checkpoint | solver container | 每根事件缓冲与 guard | 解释 |
| --- | ---: | ---: | ---: | --- | --- |
| STORE | 157 MiB | 2 MiB | 394 MiB | 约 72 MiB + 19 MiB | 4 根 |
| LOAD | 276 MiB | 4 MiB | 703 MiB | 约 72 MiB + 19–20 MiB | 7 根 |

`memory_stats` 明确未统计 Z3 的不透明 solver／AST／model 存储、分配器空隙、`Arc` 头、区域工作栈和多类表达式日志。
因此可见字段只能说明“主要不是 resident／队列”，不能把 47.85／95.10 GiB 的其余部分归因给某一单独结构。

## 最小改动方向（意见，未实施）

1. 先把 `pmpCheck@80` 的滚动收敛做成真正有界的记录收敛。`1ea3b6e1` 已证明该循环进入滚动路径，但 `logical_frontiers=2` 下 returned 和 continuation 记录仍增长。最小验证是只为这个无架构写入的循环记录每轮的保留 record 数、入／出层数和合并失败原因；确认后再让已完成轮次释放不再需要的前缀。这个方向直接针对 26／30 个嵌套区域和持续的记录增长。

2. 在 `translateAddrWithPBMT@13` 的 Bare／分页汇合点前，评估是否可将仍在执行 `pt_walk` 的分页区域 Separate 或部分提交。Bare 臂已不需要等待深层 PMP 循环时，提前提交可避免一个顶层根同时持有两侧的长事务。验证必须保持原守卫、rollback 与最终可见结果；用同一 `-T 64` 的短窗比较根完成数、在途区域、RSS 与样本语义。没有该对照前，不宣称收益。

两项都应在独立候选树中验证。它们不改变当前运行中的源码、IR 或实验。
