# 协作者 fuzz loop 的设计与并行，对照我们的 Rust 实现（2026-12-04）

来源：Codex `fuzzsurvey115` 的只读调研（原始报告在工作树 `isla-fuzzsurvey115-20261204` 的 `codex-out/result-fuzzsurvey115.md`），加主会话对关键处的源码核对。协作者路径相对其仓库根目录。踩坑清单见 [pitfalls.md](pitfalls.md)。

## 结论

- 协作者有**两条**带反馈的连续 fuzz loop，结构相同：一个 Python 调度线程加线程池，每个线程跑一个外部仿真进程。
  - XiangShan + NEMU：`agents/semantic_mutation_fuzzing/tools/two_inst_fuzzer.py`（默认 `--jobs 40`）。**这条和我们最接近。**
  - Ara／CVA6 + Spike：`agents/multi_core_difftest/tools/run_ara_wide_seed_migration.py`（长跑用 48 并发），最近仍在更新。
- 原始 Codex 报告称协作者没有在 XiangShan 上跑带反馈的变异，只提到 `difftest-xiangshan/pipeline.py` 这条纯回放线。**这一说法不对**，它漏了 `two_inst_fuzzer.py`。
- **没有“攒一批再更新 corpus”**。两条 loop 都是完成一个就处理一个、立刻补一个（`wait(FIRST_COMPLETED)`；`two_inst_fuzzer.py:3343-3359`，Ara runner `:7046-7060`）。反馈滞后只来自已经派出去的用例用的是旧分数，数量不超过并发数。按条数周期落盘（`--state-every 100`）的只是持久化快照，不影响调度。

## 分阶段（以 XiangShan 那条为主）

| 阶段 | 做法 |
| --- | --- |
| 准备 / 初始 corpus | 多种来源的指令对（手写生成器、Isla 求解的单指令及状态组合），按签名去重；可从上次的 coverage、父本分数、进化父本续跑 |
| 挑父本 | 按历史新增覆盖加权；另留固定概率给随机探索（`--epsilon`）、没采过的、首次发现某覆盖键的、最近进化的、优先指令家族 |
| 变异 | 改特权级与 mstatus 位、委托、GPR 边界值、内存数据、加长依赖链、vl／vstart 等；另有“向后求解长链”（solve-grow） |
| 求解与执行解耦 | 求解走后台服务；固定比例的“消费车道”优先挑后台已经解好的父本（`:3214-3246`），仿真线程不等求解器 |
| 生成与执行 | 每例生成汇编、编译、跑 emu 对 NEMU，单例超时默认 900 秒 |
| 反馈 | 只有可信类别（默认 valid、mismatch）记分；重复的 mismatch 签名、已知或疑似已知问题不记分、不进化（`:3248-3279`） |
| 回灌 | 带来新覆盖的变异体进入父本池（默认上限 4000）；覆盖类型有 uarch、csr、指令对、向量配置、异常、竞争、语义 |

Ara 那条的差别：只有结果为通过且有新覆盖点、新语义特征或足够稀有的用例才进父本池；失败与超时单独分诊。

## 和我们 Rust 实现的差距

| 项目 | 我们现在 | 说明 |
| --- | --- | --- |
| 本机并发上限 | 写死 4（`isla/src/isarch/fuzz/options.rs` 的 `EmuHost::max_workers`）；scheduler 宿主只能 1 | 本机 128 核，emu 约 4 线程一个，上限明显偏低（实际能开多少要看当时负载） |
| 批次屏障 | `drain()` 等整批全部返回、按编号排序后才接纳（`fuzz/difftest.rs`、`fuzz/campaign.rs`） | 一个慢例拖住整批；好处是同一随机种子下 corpus 演化可复现 |
| 判定与仿真是否重叠 | Codex 报告称先判定、再仿真，串行 | 主会话未逐行核对，等跑通任务的分阶段耗时来确认 |
| 续跑 | corpus 从 `--fuzz-corpus` 或 path cache 读入并重新确认 | 报告称缺少跨轮持久的父本池与随机状态 |
| 反馈 | 按守卫类欠服务比调度，新条目须先经模型认证 | 认证优先应保留；可借鉴“已知问题与重复签名不记分” |

## 可选的并行改法（未定，等耗时数据）

1. 放开本机并发上限，改成可配置。改动最小。
2. 变异与判定提前做下一批，和当前批的仿真重叠。反馈固定滞后一批，仍可复现。
3. 改成完成即处理（协作者做法）。慢例不再拖批，但 corpus 演化依赖完成顺序，不能按种子复现。

## 他们的发现与误报

协作者记录的发现以向量类为主（XiangShan `vsetivli` 置 `vill` 对应既有 #6594；Ara 浮点舍入差 1 ULP 等），都未经本次复验。反复出现的误报：RAM 区域外地址的异常优先级差异、检查程序自身的比较宽度错误、tail／mask 的实现自由、把超时当挂死。
