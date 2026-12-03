# 续跑：把 Rust fuzz loop 真正跑通并取时间预算数据（fuzzrun117）

接着 `fuzzrun116`（报告 `codex-out/result-fuzzrun116.md`）做。原简报 `brief-fuzzrun116.md` 的约束全部有效（只改本工作树、构建与临时文件在工作树内、不用 `/tmp`、不用 here-document、不 push、不合并、不改子模块指针、中文、TDD、`cargo fmt`）。

## 一处事实更正

共享 scheduler daemon **没有退出**。它 00:17:58 起一直在运行。受限沙箱里 `sched_ctl.py status` 连不上 systemd 用户总线（输出里有 `query_error: Failed to connect to user scope bus`），因此报 `running:false`、`identity:absent`，这是假阴性。

- 判断任务进展只看自己队列项的 `state`／`return_code` 和输出目录日志的更新时间。
- 不要因为 `running:false` 取消队列项或放弃运行。`fuzzrun116-build-retry` 的结果里 `cancelled: true`，运行 80 秒就结束；如果是你取消的，在新报告里写明并更正上次结论。
- 仍然不要自己起、停、重启 daemon。

## 步骤

1. **fuzz 单测**：经 scheduler 重跑 `cargo test --lib isarch::fuzz::`（32 GiB 保护自带），等到队列项终态。上次被取消前的日志里有 `replay.rs:37`、`corpus.rs:32/56/77`、`difftest.rs:444`、`difftest/observe.rs:175/179` 的 panic。给出通过／失败数，逐个说明这些 panic 是测试里预期的，还是真失败；真失败查明原因。只修由迁移（旧路径、缺资产）或明显小缺陷引起的，其他记录下来。
2. **重新生成受限前态 corpus**：旧 `sv39-load` corpus 的 `pma_regions` 是 10 字段，与当前 11 字段 IR 不兼容。不要补默认字段改旧数据。用当前 IR（先确认 `codex-out/assets/rv64d.ir` 就是当前原子化版本，否则用主仓 `output/frozen-v3-atomic-20261202/rv64d.ir`）和旧 campaign 的前态约束（固定 `x1`、`satp`、`menvcfg`、`senvcfg`、`mseccfg`、固定 LOAD 编码；配置里的 PMA 字段按当前 IR 的结构更新，取值抄现行仓内配置）重新探索、写 path cache、导出 `class_cap=1` 的 corpus。时间预算由小到大：30 秒、2 分钟、10 分钟。记录路径数、守卫类数、corpus entry 数、各阶段耗时。导不出来就进一步限定前态（例如 PMP 只放开 1–2 项），写清每档限定了什么。
3. **冒烟**：4 个变异体，端到端到 emu 对比 NEMU。至少有一例真实启动了 emu 并得到判定。资产路径全部用显式 `--difftest-*` 参数，传绝对路径。
4. **30 分钟主档**：程序限时 30 分钟，外限 40 分钟，`--difftest-workers 4`。报告：
   - 分阶段墙钟：启动与读缓存、corpus 认证、变异求解／判定、testcase 汇编编译、emu 仿真、反馈更新；说明判定与仿真是串行还是重叠（给代码行号和日志时间戳两种证据）。
   - 单例 emu 耗时分布（最小、中位、最大）、总例数、每小时例数、判定分布、超时与生成失败数、新增 corpus entry 数。
   - 结果行是否保存了退出码与终止标记；日志是否读完才分类。
5. **本机并发上限**（主档数据到手后做）：现在 `src/isarch/fuzz/options.rs` 的 `EmuHost::Local` 上限写死 4，默认值等于上限。改为：默认仍是 4，上限为 `available_parallelism() / 4`（至少 4，emu 构建为 4 线程）。先写失败的单测再改；超出范围的报错信息带上实际范围。不加环境变量或新开关。单独提交，提交说明 `类型(范围): 中文描述`。然后在同一 corpus、同一随机种子上各跑 10 分钟的 workers 4／8／16，scheduler 队列项按 `workers × 5` 申请核数，一次只跑一档。报告吞吐、单例 emu 耗时中位数、批末等待最慢例的空闲时间占比，以及运行时机器负载。
6. batch 大小对比：用步骤 5 里吞吐最好的 workers，`--fuzz-batch-size` 取 32 和 256 各 10 分钟。

未修复 emu 的阳性对照本轮不做。

## 停止条件与汇报

- 总时长上限 5 小时；任一步 30 分钟没有进展就写明卡点，跳到仍可做的步骤。
- 回合结束前自己的 scheduler 项必须全部终态；提交队列项后在本回合内等结果。
- 报告 `codex-out/result-fuzzrun117.md`：中文，先结论（跑没跑通、每小时多少例、时间花在哪、并发提到多少有效），再数据表、问题清单、复现命令、提交号。
