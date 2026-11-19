# 四臂反馈实验状态

08:10–11:10 CST 重开实验窗口。独立 release 已完成，16 项 LOAD／STORE × 314159／42 × B0／B1／B2／T 已追加，程序 600 秒、scheduler 外限 660 秒、T32。首对 B0 在 public-4090server 和 preston 各运行一项，正在建立初始观察。见[队列](raw/scheduler/queue-600s-window2.json)及[事件](raw/scheduler/window2-events.jsonl)。

上一窗口未派发，观察器定向单测 14 项通过。历史 B0 复算 1920 个 mutant、275 个平台差异、238 条旧 bucket 错标、0 个独立新候选。四臂效果待本轮数据。

## 08:34 CST 监控记录

前四项（314159 的 B0／B1）均已自然到达 600 秒并取回，归档与解包目录在 `raw/scheduler/archives/`、`raw/scheduler/fetched/`。没有异常退出、没有重投或本机运行；B2 两项仍在 public-4090server／preston 运行，其余十项仍排队。

| 子句 | 臂 | 初始硬件观察 | mutant | 说明 |
| --- | --- | ---: | ---: | --- |
| LOAD | B0 | 56／64 | 0 | 600.261 秒时仍在初始阶段 |
| LOAD | B1 | 56／64 | 0 | 600.260 秒时仍在初始阶段 |
| STORE | B0 | 64／64 | 136 | 160 次尝试，24 次基础设施观察未形成有效 mutant |
| STORE | B1 | 64／64 | 142 | 160 次尝试，18 次基础设施观察未形成有效 mutant |

LOAD 的初始硬件重放已经连续在 B0、B1 用完 10 分钟，尚未进入变异；这是本轮比较反馈效果的设计瓶颈，不是某个反馈臂的结论。后续阶梯建议由 Claude 决定，优先采用可回退的 20 分钟程序限时；若仍需控制预算，可先缩小初始 corpus，或把初始观察与变异拆分并行。已在队列的 12 项保持原 600／660 秒设置，不擅自新增或修改。

## 09:38 CST 全部取回后的初步统计

16／16 项均自然结束并已取回到 `raw/scheduler/fetched/`（归档在 `raw/scheduler/archives/`）；所有任务只在 public-4090server／preston 运行，没有异常退出、重投或本机运行。离线统计在 `raw/analysis/window2-final-20261119/`：CSV、JSON 已写出。当前 Python 环境缺少 `matplotlib`，所以 `analysis.py` 在出 PNG／SVG 前退出 1；已写出的 `run-summary.csv`、`curves.csv`、`common-prefix.csv`、`paired-effects.csv`、`field-families.csv`、`divergence-candidates.csv` 和 `analysis.json` 可用。这是统计环境缺件，不改实验程序；后续补齐绘图库后可直接重跑出图。

| 可比较子句／随机初值 | 臂 | 有效 mutant | 留出签名新增 | corpus 新增 | 平台差异 | 独立新分歧 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LOAD／42 | B0 | 148 | 14 | 0 | 13 | 0 |
| LOAD／42 | B1 | 138 | 12 | 99 | 9 | 0 |
| LOAD／42 | B2 | 140 | 14 | 0 | 12 | 0 |
| LOAD／42 | T | 144 | 14 | 8 | 11 | 0 |
| STORE／314159 | B0 | 136 | 13 | 0 | 24 | 0 |
| STORE／314159 | B1 | 142 | 12 | 97 | 36 | 0 |
| STORE／314159 | B2 | 137 | 13 | 0 | 24 | 0 |
| STORE／314159 | T | 136 | 16 | 11 | 19 | 0 |

按共同 mutant 前缀，LOAD／42 的 B1 比 B0 少 2 个留出签名但多 99 个 corpus entry；T 与 B0 的留出信号相同而多 8 个 corpus entry。STORE／314159 的 B1 比 B0 少 2 个留出签名但多 95 个 corpus entry；T 比 B0 多 3 个留出签名并多 11 个 corpus entry。每个子句只有一个可比较随机初值，均只能作为线索；`divergence-candidates.csv` 为空，平台差异已单列并排除，不构成新收获。

另外八项不能参与四臂比较：314159 的四个 LOAD 仅完成 56／56／57／56 个初始 corpus entry；42 的四个 STORE 仅完成 56／56／52／52 个。它再次证明 64 个初始 corpus entry 的硬件重放会吞掉十分钟窗口。后续先采用 20 分钟程序限时的可回退阶梯；若预算不足，再评估缩小初始 corpus 或把初始阶段与变异并行。此次已完成的队列不修改、不追加。

## 初始观察一次准备与单臂复用（完成）

块 3 已完成。LOAD／STORE 各一次 `prepare_only` 均生成 64/64 条可复用观察（初始观察分别为 597.58／273.31 秒）；八个 B0／B1／B2／T 单臂均读取 64/64 条缓存、初始 emu 重放为 0。LOAD 在 600 秒内从上一窗口的 0 个有效 mutant 提升到 96–112 个；STORE 四臂均完成 200 个。LOAD 的四臂仍是程序内 600 秒限时的部分批次，不能据此判定反馈臂优劣；STORE 的 B1 corpus 新增 112、T 新增 11 仅是单随机初值线索。无独立新分歧候选。完整数据、首次任务封装错误的修正和限制见[结果](result-initobs.md)。

## 初始观察长窗复测（2026-11-19，完成）

三个初值 × LOAD／STORE × B0／B1／B2／T 的 24 项均自然完成 200／200；每项复用 64／64 初始观察、初始 emu 重放 0，程序限时无截断，独立新分歧为 0。上一轮的 42/B1/B2/T 与初值 7 的空缺由 14 个 `-r2` 新 ID 补齐，均为 `success`、`execution_confirmed=true`；daemon 未再次退出。三初值数据只作描述，不下反馈优劣结论。完整表、均值／范围和新归档路径见[结果](result-initobs-long.md)。
