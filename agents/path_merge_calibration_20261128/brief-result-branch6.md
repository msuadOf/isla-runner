# 简报：访存返回后 `Ok` 分支可行性查询单次数千秒（sol high，2026-11-29）

## 背景

[c-2h-now](result-c-2h-now.md)（isarch `d995a40c`，2 小时）找到分段循环之外的最大单项耗时：

- STORE SH（task 275）在 `execute STORE`（`sail-riscv/model/extensions/I/base_insts.sail:324` 的 `match`）判 `Ok(_)` 分支可行性，一次 `CheckSatAssuming` 用 **5,071.4 秒**，结果 `sat`。日志：`/data1/baiyifan/tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log` 第 340855 行附近。`depth0_check` 记录：`purpose=branch_feasibility`，`assertions_and_assumptions=[1044,1]`，`eval_ms=11.16`（witness 求值做了，但没能直接判定），`native_result=sat`。
- LOAD task 275 在 `execute LOAD`（同文件 :292，`Ok(data)`）同类查询 **2,469.7 秒**。日志 `.../LOAD-verified/raw.log` 第 295331 行附近。
- 这两处都在合并区域外，分支条件是"访存函数返回的合并值的构造子是 `Ok`"。该合并值来自路径合并：各分量在合并时已分别可行。结果为 `sat`，即"走得通"本来有现成证据，却交给 Z3 在 1,044 条断言上从头求解。

## 步骤

1. 工作树 `.worktree/isla-result-branch6-20261129`、分支 `perf/result-branch6-20261129`，基于 isarch 最新（`f8838649`）。
2. **先查清**（读代码和日志即可，不跑长测）：
   - 这类区域外分支可行性查询的代码路径（`depth0_check`、`branch_feasibility`、witness 求值 `eval_ms` 的出处，`witness_eval` 配置项）。
   - witness 求值为什么没判定：是没有候选模型、模型不满足当前 1,044 条断言（例如合并后新增断言）、还是求值遇到未赋值符号就放弃？
   - 分支条件的结构：构造子判定在合并值 `Ite(g1, Ok(..), Ite(g2, Err(..), ...))` 上能否化为各 `Ok` 分量守卫的析取？这些守卫在合并时是否已有可行证据（模型或已认证的 sat 结果）？
3. **修复**，按查清的原因对应：
   - **witness 缺失或过期**：合并提交时为每个分量保留它的可行模型（或沿用已有 witness 机制的存储），区域外分支判定时先用这些模型对当前全部断言求值；满足即判 sat，不调 Z3。不满足再走原路径。
   - **构造子条件可化简**：把"合并值构造子 = `Ok`"在翻译前化为分量守卫的析取，并交给有限域投影／已有的守卫缩写，避免 Z3 展开整棵合并值。
   - **以上都不是**：停下来写报告，不自行选修法。
   语义不变：只在有确凿证据（满足全部当前断言的模型）时省掉查询；`unsat` 侧与 `unknown` 处理不变。不加开关、白名单、探索限制；不改 Sail 模型。
4. **先红后绿**：在 `test/path-merge` 加 Sail 场景或 Rust 单测：被调函数里多路径合并出 `Ok`／`Err` 并集，调用方 `match` 结果。断言修后该分支判定不发出原生 Z3 检查（计数为 0），两侧结果与修前逐输入一致。
5. **复验**：有冻结 SD／LOAD 探针时（沿用 `.worktree/isla-seg-carry3-20261129/artifacts/` 或 c-2h-now 的冻结输入），本机 `-T 32` 短档确认改动不影响已到达的位置即可；不要求复现 5,071 秒的查询（它出现在 2 小时末尾）。若能从日志或缓存构造出该查询的近似小复现，优先用小复现测时。
6. **回归**：`make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）逐格一致或仅新增场景 PASS；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 判据不看成功根、路径、终态、叶数量本身，看查询次数、单次耗时、完成性。
- 并行任务 `seg-defs5` 在改 `smt/finite_domain/`、`smt.rs` 的定义化简；本任务尽量不碰，必须改时报告写明。`clause-screen2` 占用 scheduler，短测用本机，注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-result-branch6.md`，中文：先结论（查询为什么慢、witness 为何没判定、选了哪项修法、修后该类查询是否还发 Z3），再写实现（文件:行号）、测试、提交号。
