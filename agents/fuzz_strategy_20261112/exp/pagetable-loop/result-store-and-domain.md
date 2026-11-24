# STORE 四臂补跑与输入域宽度核对

## 结论

STORE 的 B0、B1、B2、T 四臂均已完整结束：四项都是 `200/200` 个有效 mutant、返回码 0，未触及 1,200 秒程序限时或 1,260 秒 scheduler 外限。它们使用同一随机初值 `314159`、`-T 32`、预算 200、同一份 12-entry 初始 corpus 和复用的初始硬件观察。单一初值只陈述下表数据，不据此比较反馈策略优劣。

把旧共同输入域改为按 XiangShan 九段 PMA 写出的宽域后，在本轮固定的 64 个抽样守卫类上，LOAD 的 `empty_in_domain` 仍为 55、corpus entry 仍为 6；STORE 仍为 47、11。四次导出都在 120 秒程序限时／150 秒 scheduler 外限内自然结束，因此没有升到 300 或 600 秒，也没有替换冻结的共同输入域或重跑四臂。

## STORE 四臂

正式队列项均在 session `t2` 的 preston 上自然结束，scheduler job 分别为 `73a2504e191b406595b868928fcb1388`、`f02be98901cc4502ad51a17c5f6e3785`、`a374ad4ff1304b999df31e33273e2a3f`、`327bfcf4881b423ebd2935ec40eb7632`。campaign 用时来自各臂 `summary.json`；lineage 代数由 `parent_generation + 1` 统计。独立新分歧取 `R_XS_001_first`；旧平台噪声按 `nemu_cause ∈ {5,7} && xs_cause = 0` 从 `lineage.jsonl` 单列。

| 臂 | 有效 mutant／尝试 | 留出签名 | corpus 新增 | 完整 | 独立新分歧 | 旧平台噪声 | campaign 秒数 | lineage 代数；最长链 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- |
| B0 | 200／200 | 40 | 0 | 是 | 0 | 34 | 441.69 | 1:200；`[211,7]`，无接纳项 |
| B1 | 200／200 | 31 | 28 | 是 | 0 | 67 | 520.23 | 1:144, 2:56；`[211,99,1]` |
| B2 | 200／200 | 41 | 1 | 是 | 0 | 31 | 498.00 | 1:186, 2:14；`[207,146,2]` |
| T | 200／200 | 32 | 8 | 是 | 0 | 19 | 483.34 | 1:137, 2:56, 3:7；`[206,103,14,2]` |

四臂的结构化结果和完整 scheduler 归档位于 [raw/store-v2/fetched/](raw/store-v2/fetched/)，队列定义为 [raw/store-v2/arms-r3.json](raw/store-v2/arms-r3.json)。正式定义以 schema-3 JSON 读回路径缓存；四个已归档任务的 `accepted.json` 均记录 `--path-cache-encoding json`。

## 旧域与宽域的导出对照

四项均为 `class_cap=1`、`path_cap=1`、64 类抽样、`domain_witness=true`、`-T 32`。宽域配置见 [raw/domain-width/input-domain-wide.json](raw/domain-width/input-domain-wide.json)：DRAM 为 `[0x80000000, 0x80000000000)`，其余八段非 DRAM PMA 区间列为 `reserved_ranges`。数字直接取每项的 `sampling-summary.json`、`export-complete.json` 和 `initial-corpus.jsonl` 行数。

| 子句 | 域 | original_ok | replaced | empty_in_domain | budget_exhausted | classes_total | corpus entries | 导出秒数 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LOAD | 旧域 | 5 | 1 | 55 | 3 | 64 | 6 | 29.74 |
| LOAD | 宽域 | 5 | 1 | 55 | 3 | 64 | 6 | 16.03 |
| STORE | 旧域 | 3 | 8 | 47 | 6 | 64 | 11 | 19.20 |
| STORE | 宽域 | 3 | 8 | 47 | 6 | 64 | 11 | 16.83 |

对应 scheduler job 为 LOAD 旧／宽域 `ec894746fc854f02be002ba4fd0a9c6a`／`64d0e77e55184853a8d7a0b63929b257`，STORE 旧／宽域 `cb36727a0012449384faf35a791fd8d6`／`fb8249b004d840fab669f65c1504a0f5`；均为返回码 0。完整归档在 [raw/domain-width/fetched/](raw/domain-width/fetched/)。

## 异常、修复与完成边界

- 未沿用最初两个失败定义。120 秒 B0 冒烟的退出码 127 是任务级 `LD_LIBRARY_PATH=./lib` 传给了外层 `/usr/bin/timeout`，使其加载打包 libc，stderr 为 `undefined symbol: __tunable_is_initialized`。正式定义移除了该环境污染。
- 另一项退出码 125 是 schema-3 路径缓存以 `--path-cache-encoding bin` 读入，在 `path_cache.rs:898` panic。正式项和域导出均改为 JSON 读回。
- r3/r4 冒烟仅用于诊断，不算成功运行：r4 的命令行预算 1 被旧 `runtime.json` 的 200 覆盖而在外限截断。最终有效冒烟是 B0 r5：45.14 秒、`1/1`、完整结束，读入 12 个 corpus entry 并复用 12 条初始硬件观察，且写出了 lineage。其归档见 [raw/store-v2/fetched/](raw/store-v2/fetched/)。
- 本轮没有未完成 scheduler 项、没有代码或 scheduler 修改，也没有提交 Git。域宽度结果只说明这批固定抽样的计数未变，不构成替换冻结域或重跑四臂的依据。
