# Rust isarch 测试用例导出与 L1 编译

<!-- 实测汇总 -->

## 历史参考

旧 campaign 在 Rust 完成认证后，将单条 samples v1 写入 `input-NNNNNN/certified.jsonl`，把平台描述、平台锁、文件清单及观察器路径传给 `tools/fuzz/paging_worker.py`。worker 读取该样本，调用历史 `paging_replay.platform_case` 与页表解码器，从 `satp` 根页和 VA 找出实际访问的 PTE。常规平台重放沿用 PTE 原物理地址和值，在可放置的相邻空槽添加诱饵。Python 骨架写入初始内存，设置 CSR 和特权桥接，执行单条访存，并用已登记的统一成功出口和各失败出口核对陷阱、目的寄存器及内存。worker 编译后启动香山，按退出状态、日志中的命中 PC 和 NEMU 追踪整理结果与差异。这是历史 campaign 的链路。

## Rust 输入与输出

| 输入或已有接口 | 正式导出中的用途 |
| --- | --- |
| corpus JSONL 中的 `Sample` | 读取裸 samples v1 或 `sample` 包装。元数据保留样本编号、路径签名和可能为空的类号。文件行号作为目录排序键，相同样本编号也可对应独立目录。 |
| `Sample.pre_registers`、`pre_memory` | 指令构造子提供操作数和宽度。前态寄存器及原地址上的稀疏小端字节交给原有构造器。 |
| `Sample.result`、`post_registers`、`post_memory` | 提供期望 cause、tval、rd 和初始化字的期望后值。可独立核对的数据地址进入 `expected_physical_address`，否则该字段为 `null`。页表遍历推导出的叶 PA 仍可在 `construction.stop` 查到。 |
| 运行配置的 `platform`、`compiler`、`input_domain` | 复用 `Platform`、`TestcaseOptions` 与 `InputDomain` 的数据结构。相对路径以配置文件所在目录为基准。编译器缺省为 PATH 上的 `riscv64-unknown-elf-gcc`。 |
| `Generated::writes`、`Construction::walk` | 直接记录原 PTE 的地址及完整值、遍历级别、下一级基址和停止原因。写入前核对每个完整八字节字的允许区间及保留区，包括既有骨架加入的诱饵。 |
| 原有 `generate`、`build` | 共用构造和 L1 编译实现，链接后检查统一出口布局。正式入口在测试用例目录内使用相对文件名，并固定 GCC 临时对象名。 |

此前缺少对 corpus JSONL 的正式 CLI、可独立复现的编译元数据和逐行拒绝汇总。现在 `case-<六位行号>-<sample_id>/` 包含 `program.S`、`xiangshan.ld` 和 `metadata.json`。通过 L1 检查后还有 `program.elf`、编译日志、符号表和反汇编。无法构造时，目录内写 `reject.json`，批次另有 `rejected.jsonl` 和按输入排序的 `summary.json`。编译失败保留可用的源文件和错误详情，汇总报告 `build_failed`。拒绝、编译失败或空 corpus 的命令退出码为 1。

沿用 MPRV 的 U/S 有效数据访存路径，保留原 `satp`、PTE 与已知样本字节。元数据同时记录样本 `mstatus` 位串和骨架实际设置的值。骨架通过陷阱位置、cause、tval、rd 和字级内存检查观察后态。未记录的旧字节、补零及诱饵沿用原构造策略，来源均记录在 `construction.bytes`。运行配置可加约束，但导出阶段只检查具体样本和初始化字，通用 SMT 寄存器约束和认证仍由模型侧的 judge 处理。

输入样本的 `truncated` 为 true 时沿用现有构造门槛。抽样器可能把守卫类枚举上限记在该标记中，导出器保留输入原样，使用全 DAG judge 后归档的 `executable-corpus.jsonl` 作为可执行输入。页表字节不完整、所需槽落入保留区或范围外，以及检测到数据和成功预期直接矛盾的样本均记录拒绝。

## 验证

工作树分支为 `feat/rust-testcase-loop-20261124`，起点 `b73f8539`。受测工具为 Rust、Cargo 1.93.1，官方 Z3 5.4.0（`d6c9b4fbb`），RISC-V GCC 14.2.0（`14.2.0+19`）及 GNU binutils 2.45.50.20251209。复用现有 release target。测试和 CLI 命令均在本工作树里执行。

```sh
export CARGO_TARGET_DIR=../target-fuzz-witness-20261119
test_z3_lib="$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
export RUSTFLAGS="-L native=$test_z3_lib -C link-arg=-Wl,-rpath,$test_z3_lib"
cargo test --release --lib fuzz::testcase -j 8
cargo test --release --test testcase_export_cli -j 8
cargo fmt
cargo fmt --check
git diff --check
```

实现前的局部红测退出 101。当时缺少正式入口且测试尚未正确引用已有 fixture。接通入口后，字节比较仍失败。用 `readelf -aW` 对比确认 ELF 的 FILE 符号包含 GCC 每次生成的随机临时对象名。正式导出加用 `-save-temps=obj -dumpdir ./` 固定对象名，编译后清理中间文件。最终的回归测试比较两次独立导出的整棵目录，包括 ELF、反汇编、元数据和汇总。[红测日志](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/red.log) · [首次字节比较日志](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/green.log) · [最终局部测试日志](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/green-fixed.log)

真实短测用已认证归档的 LOAD 样本 `0,1,4` 和 STORE 样本 `0,1,2`。LOAD 选入一条成功访存，顺序遵循原归档。另从 LOAD、STORE 旧域 `initial-corpus.jsonl` 各取第一条，核对截断标记导致的拒绝。短测使用冻结共同输入域和已有平台配置。[受测输入归档清单](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/smoke/sources.tsv) · [共同输入域](raw/merged-run/input-domain.json) · [本次运行配置](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/smoke/runtime.json)

<!-- 实测命令与证据 -->
