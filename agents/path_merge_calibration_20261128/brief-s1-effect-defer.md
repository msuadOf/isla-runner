# 简报：1.2 S1——依赖当前控制流的直接原语效应推迟到可达指令的 preflight（sol high）

工作树：`.worktree/isla-s1-effect-defer-20261128`，分支 `perf/s1-effect-defer-20261128`，基点 isarch `a2cecf68`（已含第 0 阶段测试入口与场景、Force 缓存键、拒绝产生点 4.1、S2、见证池）。

## 问题（已由 4.1 的诊断确认）

STORE 300 秒短测里剩余拒绝全部是 `vmem_write_addr@106／@218／@291 → vmem_write_addr@135` 的 `StateEffect`，子原因 `static_reset`、配置原语 `match_reservation`（[结果](result-force-provenance.md)）。源码 `sail-riscv/model/sys/vmem_utils.sail:246` 为 `if res & not(match_reservation(bits_of(paddr))) then …`；普通 STORE 传 `res=false`，`&` 短路，`match_reservation` 不会执行。配置把它设成 `undefined : %bool`，加载成 `PrimopReset(Uninit)`，入口静态扫描（`executor/region_summary.rs` 约 274、290 行）把当前函数里的这条直接原语算作状态效应，整区域拒绝。

## 方案（Claude 已定，按 Astra 评审的约束）

- 入口静态扫描遇到**当前函数里的直接原语效应**（`static_reset`／`static_primitive` 类）时，不再整区域拒绝，改为在真正执行到该指令时，由 `region_merge::preflight`（约 433 行）判定是否拒绝；拦截必须仍发生在执行不可回滚效应之前。
- 确定的结构屏障（回边、出口、`Custom` 区等）照旧在入口拒绝。
- 共享拒绝缓存只存与路径无关的结论：不能用前一次死臂的“放行”放过本次可达的效应，也不能用上一次的拒绝永久封住死臂。读 `region_merge.rs` 约 487、748、765、790 行的缓存与检查，分清静态和动态条件。
- reset 类原语的“新鲜值每次调用新鲜”语义不变；任意 reset 闭包仍按真实契约处理。
- 默认已对普通被调函数推迟传递效应，复用那条路径的写法，不要新造机制。
- 不新增开关，不用环境变量。

## 测试与验收

- TDD：C15 场景（`test/path-merge/scenarios/C15-unreachable-reset.*`，当前 recursive／flat 为 XFAIL，实测 2 叶，`do_write@6` 对不可达的 `reserved@15` 报 `StateEffect`）应转为 PASS（1 叶），把场景元数据里的 xfail 去掉。另补：
  - 可达的不可回滚回调负例：效应真的可达时，仍在执行前拒绝（已有 Rust 负例，确认仍通过）；
  - 若可回滚的新鲜声明被放行：同一区域内两次调用的值可以独立取值（逐输入检查）。
- `make -C isla test-path-merge`（从上层运行，覆盖通用缺省、长跑、B64、B129）：除 C15 由 XFAIL 转 PASS 外，与基点逐格一致（H5 长跑 recursive／flat 的既有 FAIL、B15、I8 的 XFAIL、D2 的 TODO 不变）。可先用 `PATH_MERGE_FILTER` 跑受影响场景。
- `cargo fmt --check`；`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`；`cargo test -p isla -- --test-threads=8`（工作树根链接 `rv64d.ir`：`ln -s /data1/baiyifan/workplace/isla-runner/.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir rv64d.ir`，不提交）；`make -o build-isarch solve-MRET -j 8 THREADS=8`。
- STORE 1800 秒同窗对照：基线 isarch `a2cecf68` vs 候选，`merge2h-store` 冻结输入与配置，release，`-T 64`，程序限时 1800 秒，外限 1890 秒，走 scheduler 同时起跑。报：`@135` 的 `static_reset` 拒绝次数（目标 0）、放行后这些根是否完成、时间去了哪里（新的拒绝或最耗时的检查）、成功根、未完成路径、原生 Z3 检查次数与累计秒、CPU、RSS、发布叶数，以及每个发布叶导出一个样本跑 `--check-samples` 的接纳与一致情况（沿用 S2 报告的逐叶表格式）。

## 硬性规则

- 中文提交、中文注释；TDD；`cargo fmt`；防御性编程，内部不变量违反直接 panic，不加 fallback。
- 只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针；可在本私有分支按功能提交。
- `TMPDIR=/data1/baiyifan/tmp-codex`；产物全放 `/data1`；`CARGO_TARGET_DIR` 用本工作树 `target`，`CARGO_INCREMENTAL=0`、`CARGO_PROFILE_TEST_DEBUG=1`。/data1 用户配额紧，遇 `Disk quota exceeded` 先清本工作树可重建产物再重试，不删别处文件。
- Codex 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交 scheduler 提交，在本回合内轮询 scheduler 状态直到出结果、写入报告后才结束回合；确实等不了，在最终消息里写明还有哪些进程在跑、结果写到哪。节点选择全交给 scheduler。
- 单步 30 分钟无进展就停下写明卡点。不要过度测试。报告控制在 300 行以内，原始大表放 artifacts 只给链接。

## 汇报

写 `/data1/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/result-s1-effect-defer.md`：先结论（改了什么、C15 与矩阵结果、STORE 1800 秒对照表、逐叶样本复核），再给遗留问题。
