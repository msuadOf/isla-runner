# 实现：resident judge 分批恢复路径，判完释放，降低 judge 阶段内存

## 背景（目标：让语义签收不再受内存线性于路径数的限制）
resident judge 把探索保存的全部路径各自恢复出一个求解器并常驻，再逐输入判定：内存随保存路径数线性增长。证据：延迟作用域签收（result.md「延迟作用域语义签收（第二次，15 分钟窗口）」）2810 条路径峰值 68.8 GiB；共享合并历史版（result.md「合并历史共享」）3683 条路径在 96 GiB 上限 OOM（恢复 31.3 秒后判定阶段迅速增长）。这使每次语义签收都要 >60–100 GiB 的节点，且路径越多越容易 OOM（越快的探索反而越容易撞线）。第一次延迟作用域 judge 内存分析里已给出最小通用方向："只常驻并行度内的求解器，分批恢复、判完两输入后释放，同时保留全路径扫描、接纳计数与唯一性判定"。

## 工作树
`.worktree/isla-resident-batch-20261118`，分支 `perf/resident-batch-restore-20261118`，基于 `isarch@caa1b084`（已建好，干净）。独立于 `perf/shared-merge-history-20261118`（不要碰那个工作树）。

## 要求
1. **只读设计（先写一页）**：读 `src/isarch/resident.rs`、`src/isarch/exec.rs`（约 2025–2046 保存 `ResidentPath`、`checkpoint(&mut solver)`）、`isla-lib/src/executor/samples.rs`、`merge_enumeration.rs` 等 judge/接纳判定的调用链；列出每条路径在 judge 阶段需要的状态（路径条件/守卫/事件迹/求解器）、哪些必须常驻、哪些可以按需恢复；"唯一性（guard_unique/post_unique）判定"和"全路径扫描计数"依赖哪些全局信息。给出分批恢复方案：批大小（≈并行度 T，可配置：TOML/flag，不用环境变量）、批内并行恢复→对所有输入判定→释放；需要跨路径比较的唯一性信息如何保留（只保留所需摘要，如接纳计数、已接纳路径的指纹/后态摘要）。**判定结果必须与现状逐字段等价**（接纳集合、guard_unique/post_unique、后态/内存/返回值）。若需改变判定语义或大范围重构（>约 800 行），停下写方案，等用户定。
2. **TDD**：先写失败/特征化测试（合成 IR/小夹具：若干路径，两份输入，一份被其中 1 条路径接纳、一份无接纳、一份被 2 条路径接纳触发唯一性失败；分批大小 1、2、全量的结果一致；峰值常驻 solver 数 ≤ 批大小，用计数断言）。`cargo fmt`；区域 118、去重/义务 14、转储 7、配置 59、CLI 3、isarch exec 76＋7 缺 IR 既有失败保持不变。默认批大小（建议 = T，即 `-T` 线程数）下，同冻结输入的默认单行样本逐字节一致。
3. **对照实验**（走 scheduler，本机 `public-Super-Server`，96 GiB scope 写法见 `raw/lazy-judge-signoff-20261118/attempt2-15m/`；一台机器一次）：用延迟作用域+defer+witness 开启的 PMP=2 judge（与上次签收同配置，逐路径 30 秒、窗口 15 分钟、包装 900 秒、外限 1000 秒；提交前写明），改前（`isarch@caa1b084` 的 release，已有上次结果 68.8 GiB 峰值，可不重跑，除非其它条件变了）vs 改后：记录探索/恢复/判定三阶段耗时与 scope 内存曲线；改后判定结果与已签收结果逐字段一致（sample0 未接纳、sample1 接纳一次且 guard_unique/post_unique 为真，后态一致）。
4. 若时间允许且内存低：用同一改后二进制在 4090（物理 62 GiB）上跑一次同一 judge，看能否在 62 GiB 内完成（这是目标：judge 不再依赖大内存节点）。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 通用；防御性编程不写 fallback；不加无用下划线变量；新开关用 flag/TOML，不用环境变量。
- 构建/测试用独立 `CARGO_TARGET_DIR`（`RUST_MIN_STACK=67108864`，官方 Z3 库路径同前）。实验走 scheduler，本回合内轮询到出结果；不得 nohup/setsid/& 或自写排队脚本；每次提交前写明程序限时与外限。
- 结果追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md 新章节「resident judge 分批恢复」（写前重读、局部编辑，有其它任务也在追加），原始数据放 raw/resident-batch-20261118/；中文，先结论后证据，写清未验证项。
- 停止判据：需改判定语义/大范围重构（见 1）、改后判定结果不一致（写反例并停）、单步 30 分钟无进展。不过度测试。术语：fuzzing 语境写 corpus / corpus entry。
