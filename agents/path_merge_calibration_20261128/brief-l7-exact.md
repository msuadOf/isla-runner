# 简报：L7 每轮守卫写死为精确形状，并修到完全一致（sol high，2026-11-29）

## 背景

`isla/test/path-merge/scenarios/L7-round-guard-no-growth.sail` 是 STORE 分段写的最小复现：4 轮"检查地址→通过则写 1 字节→读回 `0x8000` 计算下一轮地址"，任一轮检查失败即返回。

各轮的语义完全确定：首轮在 `0x8000` 写 `0x01`，后续每轮读回的都是 1，所以地址依次为 `0x8000`、`0x8001`、`0x8002`、`0x8003`，`check(addr)` 依次只取决于 `path_cfg[0..3]`。进入第 k 轮 `step` 时的路径条件**应当精确为**：

| 轮 | 期望守卫 |
| --- | --- |
| 0 | `true` |
| 1 | `path_cfg[0] == 1` |
| 2 | `path_cfg[0] == 1 ∧ path_cfg[1] == 1` |
| 3 | `path_cfg[0] == 1 ∧ path_cfg[1] == 1 ∧ path_cfg[2] == 1` |

现在测的是"四轮入口断言 DAG 节点数相对首轮 ≤ 1.5 倍"。实测节点数为 1／13／53／91，8 格 XFAIL。这个判据本身也不对：即使做到理想，比值也约为 5。用户要求（2026-11-29）：这种结果确定的场景，**预期形状和数量必须写死，实测必须完全一致，有偏差就是缺陷**。

推测的偏差来源（需核实）：第 1 轮地址 `0x8000 + load(0x8000)`。`load` 读到的是首轮带守卫写入的值，形如 `ite(cfg[0], 0x01, 旧值)`。继续侧 `cfg[0]` 已成立，按 R6 应选取 `0x01`，使地址成为具体值 `0x8001`；若没有选上，地址保持符号，`check` 的 4 项比较带着旧定义展开，每轮多约 40 个节点。seg-defs5（isarch `734a5699`）在真实 SD 回边做了历史读条件／已写寄存器值缩写，但 L7 数字在其前后不变，原因也要查清。

## 步骤

1. 工作树 `.worktree/isla-l7-exact-20261129`、分支 `perf/l7-exact-20261129`，基于 isarch 最新（`811d3cff` 或之后）。
2. **改判据（先红）**：在 `test/path-merge/run_scenarios.py` 的 `round_guard` 检查里，支持对每轮写出精确期望。L7 的 `.sail` 头部改为逐轮列出期望守卫（如 `expected_round_guards = ["true", "path_cfg[0]", ...]` 或等价的结构化写法）。检查要求每轮实际守卫**与期望逻辑等价**（可用求解器证等价），且**结构上就是这几项原子的合取**，原子个数恰为 k，不含 `ite`、RAM 选择或 `check` 循环的残留。删掉 `max_round_guard_ratio` 和两条 `capability_xfails`，不再允许 XFAIL。这一步跑出来应为 FAIL。
3. **查因**：逐轮导出实际守卫表达式，指出多出来的节点来自哪里（RAM 读值没有按已成立守卫选取？`check` 的 `foreach` 合并值？地址加法？还是统计时把缩写展开了？），并解释为何 seg-defs5 的回边缩写对 L7 不起作用。
4. **修复（后绿）**：按查因修，使 L7 在全部模式（off 对照除外）和 B64／B129、缺省／长跑配置下精确一致。语义不变；不加开关、白名单、探索限制；不改其他场景的期望。修法若涉及 R6 选边、回边缩写或守卫化简，写清楚是对哪条已有机制的补全。
5. **盘点（只列不改）**：检查 `test/path-merge/scenarios/` 中其他结果确定、却只用宽松代理判据（比值、上限、"不超过"）的场景，列成表（场景、现判据、可写死的精确期望），写进报告，由 Claude 决定是否后续改。
6. **回归**：`make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）：除 L7 由 XFAIL 转 PASS 外逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。若修复影响真实 SD，本机 `-T 32` 冻结 SD 600 秒短测确认无回退即可。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交，判据修改与代码修复分开提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 并行任务 `seg-width7`（`region_merge/loop_control.rs`、`primop/sym_bits.rs`、`primop.rs`）、`prefix-share8`（`smt/deferred_assertions.rs`、`executor/stats/region_progress.rs`）、`clause-screen2`（scheduler 批量）在跑；尽量不碰这些位置，必须改时报告写明，提交前 rebase 到最新 isarch。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-l7-exact.md`，中文：先结论（每轮实际守卫修前修后各是什么、偏差来源、修法），再写判据改动、实现（文件:行号）、盘点表、测试、提交号。
