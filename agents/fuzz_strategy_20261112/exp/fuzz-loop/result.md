# 四臂反馈消融结果

**本轮实验未完成，无法判断哪种反馈更有效。** 四臂 Rust 入口已有，本轮修正了三方观察器并准备了 16 项单臂任务。共享 scheduler 在实验窗口内退出，08:01 CST 恢复时已超过 05:31 截止。16 项都未提交。历史 B0 数据只提供一条变异方向线索：改变特权级的 mutant 更常带来新留出签名。四组样本中只有 60 个 mutant 改了特权级，且往往同时改变其他字段。历史复算按新口径得到 0 个独立新候选，本轮没有新的 judge 或硬件重放证据。

任务窗口为 2026-11-19 02:31–05:31 CST，共三小时。约 02:49 完成定向验证及历史统计，获知 scheduler 恢复后于 08:02 复核，距起点约 5 小时 31 分钟。三个小时内新增实验执行时间为 0。

## 四臂的实现和本次验证

| 臂 | 决定是否新增 corpus entry 的信号 |
| --- | --- |
| B0 | 无反馈，按父 corpus entry 的选择次数轮转 |
| B1 | 守卫类内的新 Sail PTE 字段取值桶，或新分歧签名 |
| B2 | 从候选池随机抽取的 10 个 PERF 计数器的量化组合，或新分歧签名 |
| T | 冻结的 10 个 LSU／DCache 脉冲计数器的量化组合，或新分歧签名 |

B1、B2、T 在获得新覆盖时把当前 mutant 加入 corpus，父 corpus entry 加 1 分，最高 5 分。新评分影响后续选父，并从同一父 corpus entry 优先请求 A／B／A／B 四次变异。无邻类时 B 请求改用 A，筛选也可能淘汰其中一些请求。T 与 B2 各计数器量化成 0、1、≥2。12 个执行单元／ICache 留出信号与两组反馈信号分开，统一用于评估。现有观察器只在修复版三方一致时读取 PERF，表中同时给出有效 mutant 与 PERF 可用例数。四臂本轮无端到端执行。

`fuzz/exp/loop-feedback-20261119` 从 `7cc31eb8` 创建。观察器修复留在 `.worktree/fuzz-loop-observer-20261119` 的独立分支 `fuzz/feat/ablation-observer-agreement-20261119`，未提交。独立 NEMU 看到 `unexpected_trap`、Isla 与 XiangShan 一致时，修复后得到 `agree=false`、`bucket=nemu!=expected` 和实际失败原因。`agree` 仍是三方一致统计的依据。平台排除只用于统计，完整观察仍计入有效 mutant 分母，原有反馈定义照简报保留。

受测为 `7cc31eb8` 加[观察器补丁](raw/observer.patch)，使用独立 `CARGO_TARGET_DIR` 与历史同款官方 Z3。先加入针对性用例，红测报缺少待实现函数。最终 `cargo fmt --check`、`git diff --check` 和 `cargo test --release --lib fuzz::ablation --jobs 12` 通过，14 项单测全过。`cargo build --release --bin isarch --jobs 12` 日志停在编译期，检查时无 release 二进制，独立构建未完成。没有在本机直接执行 isarch 或 emu。[红测](raw/observer-red.log) · [最终单测](raw/observer-green-final.log) · [构建日志](raw/observer-build.log)

## 历史 r5 B0 复算

以下全部来自旧批次。每组初始 corpus 为 64，运行后仍为 64，四组都只有 A 形态。签名是 12 个留出计数器的量化值组合。新签名率的分母为该组全部有效 mutant，两种随机初值的最终有效例数差异较大。

| 子句／随机初值 | 有效 mutant | 有 PERF／三方一致 | 留出签名 | 新签名率 | 留出桶 | 平台差异 | 旧 bucket 错标 | 独立新候选 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LOAD／314159 | 832 | 750 | 19 → 57 | 38／832（4.57%） | 24 → 26 | 82 | 0 | 0 |
| STORE／314159 | 836 | 471 | 14 → 45 | 31／836（3.71%） | 26 → 27 | 157 | 208 | 0 |
| LOAD／42 | 128 | 116 | 19 → 32 | 13／128（10.16%） | 24 → 25 | 12 | 0 | 0 |
| STORE／42 | 124 | 70 | 14 → 27 | 13／124（10.48%） | 26 → 27 | 24 | 30 | 0 |

![历史 r5 B0 的留出签名、留出桶与 corpus 曲线](raw/analysis/historical-v3-r5/coverage-and-corpus.png)

横轴是完整观察的 mutant 数。两个子句的签名继续增长，留出桶增长 1–2 个。按 `isla_cause ∈ {5,7}` 且 `xs_cause=0` 单列的旧平台差异有 275 个。另有 238 个 STORE 的旧记录为 `bucket=agree`、`agree=false`，实际 cause 为 Isla／XiangShan／NEMU = 0／0／7。两个 STORE 的初始 corpus 均已出现同一 NEMU 分歧签名，各 16 例。已知 R-XS-001 在历史四组均记 case 0。历史数据总计 1920 个有效 mutant，按上述口径没有初始 corpus 之外的新候选。[逐组数据](raw/analysis/historical-v3-r5/run-summary.csv) · [曲线数据](raw/analysis/historical-v3-r5/curves.csv) · [候选表](raw/analysis/historical-v3-r5/divergence-candidates.csv)

| 子句／随机初值 | 改特权级且有新签名／改特权级数 | 其余 mutant 的新签名数／总数 |
| --- | ---: | ---: |
| LOAD／314159 | 6／13 | 32／819 |
| STORE／314159 | 7／39 | 24／797 |
| LOAD／42 | 1／2 | 12／126 |
| STORE／42 | 2／6 | 11／118 |

改特权级的 60 例中 16 例带来新留出签名。其余是 79／1860。legacy mutant 同时改变多个字段族，且历史样本多为同一形态，结果只能支持继续观察特权级这一方向。[逐字段族统计](raw/analysis/historical-v3-r5/field-families.csv) · [离线脚本](analysis.py)

## 调度和未完成项

共享 scheduler 最初 `running=false`、退出 125，日志指向一份其他批次已删除的任务 JSON。用户通知 Claude 修复旧队列并以 `--continue-on-timeout --continue-on-error` 重启。到 08:02 复查，PID `4181777` 活跃，`ready.json` 的就绪时刻为 08:01，已过本轮截止。共享队列和状态表中均有 0 项 `fuzz-loop-` 任务，无本轮在途任务或待取回结果。本轮保留了 16 份单臂模板，未改全局队列、其他工作树、T1 或 sail-riscv。[截止前状态](raw/scheduler/status-initial.json) · [恢复后状态](raw/scheduler/status-after-deadline.json) · [未提交的预算及节点清单](raw/scheduler/budget-plan.json)

模板沿用旧冻结模拟器、3c 缓存、每子句 64 个已认证的抽样 corpus entry 和共同输入域。各任务程序 600 秒、外限 660 秒、`-T 32`、硬件并发 4、最多 200 个完整观察。每波在 `public-4090server` 和 `preston` 各排一项，同子句同随机初值固定节点。首轮四臂覆盖、corpus 增长、同长度比较、第二随机初值复核及新分歧认证均未完成，升档也未发生。材料可用于新的运行窗口；正式派发前需完成候选 release 构建并核对冻结输入，首波仍使用 600／660 秒。
