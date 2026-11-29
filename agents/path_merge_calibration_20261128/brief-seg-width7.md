# 简报：拆片后特化唯一段宽，`SymBits` 定下标取位不再证明唯一位宽（sol high，2026-11-29）

## 背景

[clint-admit6 诊断](result-clint-admit6.md)：STORE SD／SW 的 2 小时长跑卡在 `clint_store` MSIP 真臂的 `data[0]`（冻结 IR `@454`，`vector_access(data, 0)`）。原因：

- 拆片只具体化了段数 `n`，每段字节数 `bytes`（`clint_store` 的 `'n`）仍是符号定义（短测 SD 槽 `zz418=1`、`zz419=s746`、`zz427=0`）。数据切片 `data[(8*(offset+1)*bytes)-1 .. 8*offset*bytes]` 因此得到携带数据／长度／容量的 `SymBits`（`isla-lib/src/primop/sym_bits.rs:423`）。
- 取位时二元原语预处理走 `sym_bits::concretize` → `concrete_length` → `resolve_scalar_in_scope`（`executor.rs:3184` 一带），在延迟事务里证不出唯一位宽就交给标量重试（`executor.rs:2391`、`executor/symbolic_length.rs:942`），旧长跑单次 974 秒，0 次 SAT 检查，时间全在有限域投影、候选代入与原生化简。
- 在 `734a5699` 上 `n=1`、`offset=0` 首段就复现，与 seg-defs5 的回边缩写无关。

## 目标

两项都做（通用、语义保持，都合入），按顺序：

1. **拆片恢复时特化唯一的段宽**（主修）：在循环控制量恢复和安装处（`executor/region_merge/loop_control.rs:320` 一带的 `resume`／`install`，含 `retry.shared` 分支与 `shared_prefix::Recovery::install`），识别与段数同源的段宽槽（`bytes`）。仅当原宽度、段数和 `原宽度 == n * bytes`（Sail `vmem_utils.sail:79` 的分段契约，经 IR 的定义关系或当前片已证事实得到）足以推出唯一合法值时，把该槽换成具体值。保留原片守卫和全部义务；证不出就不动槽。识别靠 IR 定义关系、静态分析已有的段数槽追踪（`ir/regions/loop_control.rs`、`ir/regions/loop_control/shared_prefix.rs` 已追踪"同次调用返回的宽度字段、拷贝、结构体字段和整数转换"），**不靠函数名、PC、变量名**。
2. **`SymBits` 具体下标取位直接取位**（补强）：在 `vector_access` 与二元原语接入处（`primop.rs:2594`、`primop/sym_bits.rs:668` 的白名单一带），下标为具体值且活动条件能用已有范围事实证明 `0 <= index < len` 时，直接从承载位向量取该位，结果定长 1 位；证不出时保持现有路径（空串、越界、未证明边界的原结果不变）。复用已有的范围事实接口，不新开 Z3 查询。

## 步骤

1. 工作树 `.worktree/isla-seg-width7-20261129`、分支 `perf/seg-width7-20261129`，基于 isarch `734a5699`。
2. **先红后绿**：
   - Sail 场景（`test/path-merge`）或 Rust 单测：按段数拆片的循环里，段宽由 `width / n` 得来并用于切片与 `'n` 类型参数；断言拆片后各片段宽槽为具体值、切片结果定长，消费者（宽度比较、取位）不再触发标量重试（计数为 0），各片结果与修前逐输入一致。另测证不出唯一段宽时槽不变。
   - Rust 单测：`SymBits` 长度为符号、下标 0 且有 `len >= 8` 事实时，`vector_access` 直接返回 1 位且不进标量重试；无范围事实时行为不变。
3. **复验**（本机 `-T 32`）：用 [clint-admit6](result-clint-admit6.md) 的 734a5699 短测输入（`/data1/baiyifan/tmp-codex/clint-admit6-734a5699.36EaYk/`），程序限时 120 秒起步，确认 `@454` 不再标量重试、`@38` 区域独占时间下降；再冻结 SD 1200／1260 秒（沿用 seg-defs5 的探针与输入），记录 `n=1/2/4/8` 各段译址、写侧 PMP、RAM 写入时刻、单片与整组 `@298`。冻结 LOAD 600／630 秒记录各段与 `@277`。数据够判断即取消。
4. **回归**：`make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）逐格一致或仅新增场景 PASS；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`python3 -m unittest discover -s test/path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交，两项分开提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不加开关、白名单、探索限制；不改 Sail 模型；不硬编码函数名。防御性编程：内部不变量违反直接 panic，不做 fallback。
- 判据不看成功根、路径、终态、叶数量本身，看墙钟、单次代价、重试次数、完成性。
- 并行任务：`result-branch6`（区域外分支可行性，可能改 `executor.rs` 的分支判定与 witness）、`translate-growth7`（只读诊断）、`clause-screen2`（scheduler 批量）。本任务若必须改 `executor.rs` 分支判定附近，在报告写明。提交前 rebase 到最新 isarch。短测用本机，注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-seg-width7.md`，中文：先结论（段宽是否被特化、`@454` 重试是否消失、SD／LOAD 各段与汇合出口），再写实现（文件:行号）、测试、提交号。
