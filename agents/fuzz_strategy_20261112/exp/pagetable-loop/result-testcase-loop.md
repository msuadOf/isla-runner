# Rust isarch 测试用例导出、运行与 DiffTest

**已认证 corpus 的 6 个 testcase 均已生成、交叉编译，并实际交给 `xiangshan@a13efc877` 的 emu 与匹配 NEMU SO。短档（100,000 cycle、每例 35 秒、T32）确认 LOAD case 0、STORE case 0 和 STORE case 2 到统一 GOODTRAP，直接 DiffTest 一致；STORE case 1 在 `0x80000130` 处触发 XiangShan/NEMU 差异（最小复现已保留）；LOAD case 1 到 35 秒未出口，LOAD case 4 因运行器的停止标记被前一超时继承，未获得完整窗口。后两项均不宣称无差异。** 旧三方观察器路径在三例 LOAD 首条提交后 SIGSEGV，已确认同一 ELF 用原生 `emu --diff <NEMU>` 可到 GOODTRAP，故本轮正式结果采用 Rust runner 的显式 `direct_difftest` 模式；它仍复用 Rust 的 ELF、超时、日志与结果路径，只把匹配 NEMU SO 直接交给 emu，且只有 GOODTRAP 才记为一致。

## 实际 emu / DiffTest 结果

运行配置固定使用 `difftest-xiangshan/emu-baseline-a13efc877-20261112/emu` 与同目录 `riscv64-nemu-interpreter-so`；未重新构建 XiangShan。为给旧导出补足新的 `sample.json` 完整性契约，先从同一 corpus 重新导出到 `actual-*-run-ready/`，并对六个 `program.elf` 与上一轮 `actual-*/` 对应文件逐一执行 `cmp`，均一致。

| 类别 | case / sample | emu 结果 | DiffTest 结论 | 用时与证据 |
| --- | --- | --- | --- | --- |
| LOAD | `case-000001-0` / 0 | GOODTRAP，2,811 guest cycles | 一致 | 3.37 s；[Rust 结果](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/run-load-a13-direct/case-000001-0/fixed/result.json) |
| LOAD | `case-000002-1` / 1 | 35 s 未到出口 | 未验证，不是“无差异” | [结果](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/run-load-a13-direct/case-000002-1/fixed/result.json)；已满足单例可升至 2 分钟的条件 |
| LOAD | `case-000003-4` / 4 | 未获完整窗口 | 未验证 | 前一例超时后停止标记被继承，0.35 s 即停止；[结果](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/run-load-a13-direct/case-000003-4/fixed/result.json) |
| STORE | `case-000001-0` / 0 | GOODTRAP，2,959 guest cycles | 一致 | 3.47 s；原生日志保留在 [stdout](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/run-store-a13-direct/case-000001-0/fixed/stdout.log) |
| STORE | `case-000002-1` / 1 | DiffTest 在提交 PC `0x80000130` 后退出 1 | **XiangShan/NEMU 差异** | 2.94 s；最小 ELF 为 [program.elf](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/actual-store-run-ready/case-000002-1/program.elf)，日志含 commit trace：[stdout](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/run-store-a13-direct/case-000002-1/fixed/stdout.log) |
| STORE | `case-000003-2` / 2 | GOODTRAP | 一致 | 3.50 s；[Rust 结果](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/run-store-a13-direct/case-000003-2/fixed/result.json) |

差异的最小复现命令为：

```sh
difftest-xiangshan/emu-baseline-a13efc877-20261112/emu \
  -i .worktree/isla-testcase-loop-20261124/output-testcase-loop/actual-store-run-ready/case-000002-1/program.elf \
  --diff difftest-xiangshan/emu-baseline-a13efc877-20261112/riscv64-nemu-interpreter-so -C 100000
```

初步归因只到边界层：该 ELF 通过静态出口与样本/PTE 一致性核对，emu 与 NEMU 已在同一指令流的提交比较中分歧；目前没有三方 trace，因此不能归因到页表语义、STORE 后态或某个硬件模块。观察器 SO 的 SIGSEGV 与该差异分开记录，不能用它解释该 case。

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

| 验证 | 结果 |
| --- | --- |
| `cargo test --release --lib fuzz::testcase -j 8` | 退出 0，9 项通过。其中 3 项覆盖新增导出功能。 |
| `cargo test --release --test testcase_export_cli -j 8` | 退出 0，1 项通过。以实际 `isarch` 二进制调用正式命令，确认它在无 IR 参数时进入导出器，并对不存在的配置返回 1。 |
| `cargo fmt`、`cargo fmt --check`、`git diff --check` | 均退出 0。 |
| 已认证 LOAD corpus 的 3 条 CLI 短测 | 退出 0，`generated=3`、`compiled=3`、`rejected=0`。 |
| 已认证 STORE corpus 的 3 条 CLI 短测 | 退出 0，`generated=3`、`compiled=3`、`rejected=0`。 |

正向测试通过与实际命令共用的参数解析和导出入口读取两行 JSONL，生成 LOAD `case-000001-42` 和 STORE `case-000002-7`。两次调用均返回 0，两份汇总均为 `generated=2`、`compiled=2`、`rejected=0`。两份输出目录的文件名和内容逐字节一致。三条拒绝输入覆盖 PTE 字节缺失、整字与保留区相交以及样本缺字段，导出返回 1，无 ELF。编译器启动失败的用例同样返回 1，保留汇编、链接脚本和错误元数据。[第一次导出](../../../../.worktree/isla-testcase-loop-20261124/target/testcase-export-tests/2074327-1795536729493053841-golden/first/summary.json) · [第二次导出](../../../../.worktree/isla-testcase-loop-20261124/target/testcase-export-tests/2074327-1795536729493053841-golden/second/summary.json) · [逐行拒绝](../../../../.worktree/isla-testcase-loop-20261124/target/testcase-export-tests/2074327-1795536729493146445-reject/out/rejected.jsonl) · [编译失败汇总](../../../../.worktree/isla-testcase-loop-20261124/target/testcase-export-tests/2074327-1795536729493017920-compiler/out/summary.json) · [实际 CLI 进程测试](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/cli.log)

正式入口的命令形态如下。输出目录须是新目录。

```sh
isarch fuzz --fuzz-mode emit-testcase --fuzz-corpus corpus.jsonl \
  --fuzz-inputs runtime.json --fuzz-output testcase-out
```

真实短测使用已认证 `executable-corpus.jsonl` 的前三条 LOAD 和前三条 STORE，均沿用冻结共同输入域与已有平台配置。两次正式 CLI 都退出 0，分别生成、编译 3 个 testcase，未发生拒绝或编译失败；输出清单和元数据位于 [LOAD 汇总](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/actual-load/summary.json) 与 [STORE 汇总](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/actual-store/summary.json)。本轮证据覆盖具体构造、RISC-V 交叉编译和静态出口布局；香山 emu 与 difftest 均未运行，不能据此声称已到统一出口或无硬件差异。[预备输入归档清单](../../../../.worktree/isla-testcase-loop-20261124/output-testcase-loop/smoke/sources.tsv) · [冻结共同输入域](raw/merged-run/input-domain.json)

`git diff --stat` 显示现有文件 5 个，新增 141 行、删除 38 行。3 个未暂存的新文件另有 456 行，分别为导出实现、导出单测和 CLI 进程测试。改动留在实施分支的工作树。
