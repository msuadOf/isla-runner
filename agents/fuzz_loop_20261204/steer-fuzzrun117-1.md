用户追加要求（优先于原步骤中冲突的部分）。先查你自己已提交的 scheduler 项，别留下无人等待的任务。下面的相对路径以主仓根目录为基准（你只读取，不写主仓）。

## 一、corpus 改从现成的 Store／Load DAG 缓存来

现行 isarch 最新提交是 394bbf5d（origin/isarch 相同），你的工作树基于它，不需要换基线。不要再把主要时间花在重新探索受限前态上。已经导出的受限 corpus 可以拿来做冒烟；不再需要的导出任务自行取消。主数据改用下面两份现成缓存（均 schema 9、complete、certification=checked，IR 是 `output/frozen-v3-atomic-20261202/rv64d.ir`）：

- LOAD（`ld`，`0x0000b103`）：`.worktree/isla-vmem-pmp108-20261203/codex-out/vmem108r2/base-final-long/LOAD/`，其中 `rv64d.ir`、`scenario.toml`、`cache/dag`。
- STORE（`sd`，`0x0020b023`）：缓存 `.worktree/isla-reccompact104-20261203/codex-out/reccompact104/formal1-sd-baseline/cache/STORE`，配置 `output/frozen-v3-atomic-20261202/sd.toml`。

缓存复制进你的工作树 codex-out/ 再读。配置与 IR 用缓存自己的那一套。

你观察到 corpus 导出是逐类实时写出的。所以**不要等枚举完成**：对完整缓存启动导出（程序限时先 2 分钟、10 分钟，够用就停，最多 30 分钟），拿已经写出的 corpus entry 起 campaign，启动时照常认证。记录导出速率（entry／分钟）、第一条出现的时间、认证耗时与通过率、认证或 testcase 生成失败的分类（例如前态里 PMP 全符号、MMIO 地址、mip／mtime 缺失导致 testcase 造不出来）。确实一条都导不出时写清卡在哪个阶段，带日志证据。

## 二、不要求复现，禁止为复现性牺牲并发与随机性

用户明确：fuzz loop 不需要按种子复现；变异过程欢迎随机性；禁止为了复现性拖累并发性能或随机性。每条结果仍要保存输入本身、退出码、终止标记，能单独重放。

因此在取到一次现状基线（4 个变异体冒烟 + LOAD 30 分钟主档；若主档已经在跑就让它跑完）之后，把主循环改成**完成即处理**：

- 去掉“整批收齐、按编号排序后接纳 corpus”的屏障（`src/isarch/fuzz/difftest.rs` 的 `submit`／`drain`，`src/isarch/fuzz/campaign.rs` 约 360–510 行）。任一硬件结果返回就立刻记录、更新反馈与 corpus、补进下一个输入。不排序，不固定接纳顺序。
- 变异求解／判定与 testcase 构建要和 emu 仿真重叠：生产端持续往有界队列里备货，emu 槽位不等求解器。先用日志量出各阶段耗时，再决定生产端开几个线程。
- 新 corpus entry 仍须先经模型认证。预算（`--fuzz-budget`、程序限时）到达时不再派新输入，收完在途结果后退出；超时与进程组清理行为不变。
- 不加开关、不保留旧批次路径。依赖批次语义的参数（如 `--fuzz-batch-size`）若失去意义就删掉，旧参数报错。依赖固定顺序的单测改为核对与顺序无关的固定结果。
- TDD：先写失败单测（至少：一个慢例不阻塞其他结果被处理和补位；每个输入恰好处理一次；预算耗尽后无遗留进程）。按功能分开提交。

## 三、测量顺序

1. LOAD：现状 30 分钟主档（workers 4）。
2. 改完后同样 workers 4 跑 10 分钟，再按原步骤 5 跑 workers 8、16 各 10 分钟。原步骤 5 的“同一随机种子”和步骤 6 的 batch 大小对比取消。
3. STORE：用最好的配置做 4 个变异体冒烟，再跑 10 分钟。
4. 总时长上限放宽到从你本轮开始起 7 小时。报告照原要求写 `codex-out/result-fuzzrun117.md`，加上改造前后对比（每小时例数、emu 槽位空闲占比、新增 corpus entry 数）。
