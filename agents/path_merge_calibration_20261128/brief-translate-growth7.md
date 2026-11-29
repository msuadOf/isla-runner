# 简报：后续段译址墙钟仍随段增长——分账定位（sol high，先诊断，2026-11-29）

## 背景

isarch `734a5699`（[seg-defs5 结果](result-seg-defs5.md)）：同片后续段写侧 PMP 的**单次原生化简代价**已降到共享首段的 1.05–1.23 倍，达标。但**译址整段墙钟**仍在增长（冻结 SD，本机 `-T 32`）：

| 片与段 | 译址秒 | 写侧 PMP 秒 |
| --- | ---: | ---: |
| 共享首段 | 34.72 | 6.76 |
| `n=2` 第 2 段 | 97.80 | 10.26 |
| `n=4` 第 2 段 | 153.12 | 15.26 |
| `n=4` 第 3 段 | 187.40 | 8.29 |
| `n=4` 第 4 段 | 276.64 | 8.80 |

LOAD 同样：共享首段译址 48.56 秒，`n=2` 第 2 段 134.32 秒，`n=4` 第 2 段 209.70 秒。PMP 只占译址的一小部分，增长主要在 PMP 之外。验收门槛是后续段 ≤ 首段 × 1.5。

## 步骤

1. 工作树 `.worktree/isla-translate-growth7-20261129`、分支 `perf/translate-growth7-20261129`，基于 isarch `734a5699`。复用 seg-defs5 的站点探针（`.worktree/isla-seg-defs5-20261129/artifacts/`，探针提交 `aeaaa9c5`／`08a8bf2d`）。
2. **分账**（冻结 SD，本机 `-T 32`，程序限时 600 秒起步，必要时 1200 秒；拿到共享首段与 `n=2` 第 2 段、`n=4` 第 2 段译址窗口即可取消）：把译址窗口（`@94` 进入到返回）按以下维度拆开，首段与后续段并列：
   - Sail 子函数（`pt_walk` 各层、PTE 读取 `read_pte`／`checked_mem_read`、PMA `matching_pma_bits_range`／`range_subset`、TLB `lookup_TLB`／`match_TLB_Entry`／TLB 填充、CLINT 路径、PMP）各自墙钟；
   - 原生化简次数与单次代价、Z3 `check` 次数与耗时、有限域投影次数与耗时、`solver_setup`、区域合并（汇合、候选、出口义务）各自耗时；
   - 每段读到的 PTE 笔数、TLB 命中与否、页表读取经过 CLINT／PMA 的次数。
3. 回答：后续段比首段多出来的时间，是**做的事更多**（例如 TLB 状态由首段写入后变成符号合并值，`lookup_TLB` 分叉更多；或 PTE 读取要在首段写过的 RAM 版本上做别名判断），还是**同样的事每次更贵**（哪个调用的单次代价在涨）。给出前 5 名增量及其 Sail 函数＋源码行。
4. **给出修法候选**：对前 1–2 名写出候选修法（文件:行号、语义为什么不变、预计省多少），**不实施**，由 Claude 定夺后再派。若增量来自与 seg-defs5 同类的"历史定义被重复展开"，指出是哪类定义未被现有两项缩写覆盖。

## 规则

- 只读诊断：探针可在独立工作树加计数（不进生产提交），不改生产源码、配置、模型；不 push、不 merge。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`、`STATUS.md`。
- 判据不看成功根、路径、终态、叶数量本身。
- 并行任务 `result-branch6`（写代码）、`clint-admit6`（诊断）、`clause-screen2`（scheduler 批量）在跑；短测用本机，注意内存。长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-translate-growth7.md`，中文：先结论（多出来的时间在哪、是做得更多还是更贵、前 5 名增量、候选修法），再写分账表、证据位置。
