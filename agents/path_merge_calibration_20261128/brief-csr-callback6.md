# 简报：`const_primops` 支持替换 Sail 定义的函数，跳过 CSR 回调里的名称映射（sol high，2026-11-29）

## 背景

- [clause 筛查](result-clause-screen.md)里 CSRImm、CSRReg 在 120 秒到限，最后在途位置是 `csr_name_map_forwards` 和 `hex_bits_12_forwards`（`sail/lib/hex_bits.sail:80`）。
- 原因（Claude 已读源码）：`sail-riscv/model/core/callbacks.sail:60-75` 的 `csr_id_write_callback`、`csr_id_read_callback` 对 CSR 号调用 `csr_name_map(csr)`，把 4096 种取值映射成字符串，再交给 `csr_full_write_callback`／`csr_full_read_callback`。这两个 extern 是空操作，名字算出来直接扔掉。CSR 号为符号时，这个字符串映射展开很重。`csr_name_*_callback` 反向从名字查号，`long_csr_write_callback` 等同理。
- 现有 `[const_primops]`（`isla-lib/src/config.rs:1330` 解析，`isla-lib/src/ir.rs:1650` 起经 `insert_instr_primops` 改写调用）只能替换 **extern**；`csr_id_write_callback` 等是 Sail 里有函数体的普通函数，配置填了也不生效。

## 目标

让 `[const_primops]` 的键也能命中 **Sail 定义的函数**：加载 IR 时把对该函数的每个调用改写为"把配置的常量赋给返回值"，不再执行函数体。然后在 `isla/configs/riscv64_xiangshan_fullsym.toml` 里把只做回调、结果无用的函数设为 `"()"`，CSRImm、CSRReg 在 120 秒内完整出 DAG。

## 步骤

1. 工作树 `.worktree/isla-csr-callback6-20261129`、分支 `perf/csr-callback6-20261129`，基于 isarch 最新（`edc514af`，含配置补丁）。
2. **实现**：
   - 复用 `ir.rs` 现有 const_primops 改写路径（`primops.consts`、`insert_instr_primops`），找到 extern 调用改写为常量的现成写法，对"名字在 const_primops 中、在 symtab 中是有函数体的 Sail 函数"的 `Instr::Call` 用同样的改写。不要新建平行机制。
   - 效应分类沿用 `primop::const_primop_effect`。
   - 键既不是 extern 也不是函数时，保持现有报错行为（BITYPE 曾报 `Function ... does not exist`，那条路径不动）。
   - 同时检查 isarch 的区域静态分析、效应摘要、调用图（`ir/regions/` 等）是否会因函数体仍在 IR 里而把它当成被调用；被改写的调用点应与 extern 常量调用点一样处理。
3. **配置**：通读 `sail-riscv/model/core/callbacks.sail`，列出所有"参数里计算字符串或名字、最终只传给空 extern 回调"的 Sail 函数（至少 `csr_id_write_callback`、`csr_id_read_callback`、`csr_name_write_callback`、`csr_name_read_callback`，以及 `long_csr_write_callback` 一类）。在 fullsym 配置的 `[const_primops]` 里设为 `"()"`，每项注释来源行。只替换返回 unit、函数体除回调外无状态效应的函数；有寄存器写、异常或断言的不碰，报告里列出判断依据。
4. **先红后绿**：Rust 单测：构造一个 Sail 函数（函数体做昂贵或可观测的事，例如写寄存器），const_primops 配置它为常量后，调用点不执行函数体、返回配置值；未配置时行为不变。
5. **复验**（只用本机，`-T 32`，程序限时 120 秒，外限 150 秒）：用 [clause 筛查](result-clause-screen.md)"复现与原始数据"一节的入口和冻结 IR，但换成本分支的 isarch release 和打了补丁的场景（冻结 `scenario.toml` 加上 `edc514af` 的两行和本任务新增的 const_primops）。跑 CSRImm、CSRReg、CSRW 类相关 clause，以及 MRET、SRET、ECALL 各一项做对照；记录完成性和耗时。再跑全量回归前先看这几项结果，若 CSR 两项仍到限，报告新的卡点位置后停止。
6. **回归**：`make -C isla test-path-merge`（从上层，输出放数据盘，不放 `/dev/shm`）逐格一致；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。不要改主工作区的 `agents/findings.md`、`docs/RESULTS.md`、`specs/TODOs.md`、`agents/overview.md`，只写本任务报告。
- 不硬编码函数名到 Isla 里；不改 Sail 模型；不加开关、环境变量。
- 判据不看成功根、路径、终态、叶数量本身，看完成性与耗时。
- 并行任务 `seg-defs5`、`shared-prefix5` 在改 `smt/finite_domain/`、`ir/regions/loop_control.rs`、`executor/region_merge/loop_control.rs`；本任务不碰这些文件，必须改时在报告写明。`c-2h-now` 和 clause 续筛占用 scheduler，复验只用本机短测，注意内存。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。构建放 `/tmp` 独立目录，用完删。

## 汇报

`agents/path_merge_calibration_20261128/result-csr-callback6.md`，中文：先结论（改了什么、替换了哪些函数、CSRImm／CSRReg 修后耗时），再写实现（文件:行号）、函数清单与判断依据、测试、提交号。
