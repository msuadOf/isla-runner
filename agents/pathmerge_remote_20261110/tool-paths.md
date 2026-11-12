# 外部工具调用与惰性解析（2026-11-10）

实现位于独立 Isla 集成树；以下路径以该树为根。`isla-lib/src/config.rs` 原先在读配置时解析四个工具，导致 solve-state 在没有 binutils 的节点启动失败。按用户纠正撤销 scheduler 工具链缓存，改为真正调用时解析。

| 实际入口 | 汇编器 | 链接器／objdump／nm | 调用路径 |
| --- | --- | --- | --- |
| isla-footprint 的汇编文本输入 | 需要 | 不需要 | src/footprint.rs → assemble_instruction → assemble(reloc=false) |
| isla-client 的 execute_asm | 需要 | 不需要 | src/client.rs → assemble_instruction → assemble(reloc=false) |
| isla-axiomatic 的含汇编 litmus | 需要 | 需要 | src/axiomatic.rs → Litmus::parse → assemble(reloc=true) |
| isla-litmus-dump 的含汇编 litmus | 需要 | 需要 | src/litmus-dump.rs → Litmus::parse → assemble(reloc=true) |
| 无汇编线程／section 的 litmus | 不需要 | 不需要 | assemble 现有空汇编分支直接返回 |
| isarch 全部子命令 | 不需要 | 不需要 | src/isarch/ 与 isarch_main.rs 无工具调用点 |
| isla-property／129、isla-preprocess／129、isla-execute-function、zencode | 不需要 | 不需要 | src/ 下核对无工具调用点 |
| isla-footprint 的 hex／partial／from-file／elf 输入 | 不需要 | 不需要 | 已有分支不调用 assemble_instruction |

四个实际执行点集中在 `isla-axiomatic/src/litmus.rs`，统一通过 `sandbox::SandboxedCommand::from_tool`。原生 `Tool::command` 在生产调用链中没有调用方，但公共接口也使用相同的惰性解析。

## 实现与文件

- `isla-lib/src/config.rs`：保存未解析的程序名与参数；未配置明确表示为 None；Tool::resolve／command 接收调用用途，仅此时查 PATH；找不到或未配置时带程序、用途和所需命令报错。格式错误、空字符串仍在读配置时报错。
- `isla-axiomatic/src/sandbox.rs`：构造真正执行的命令时调用 resolve，错误向上传递；沙箱绑定使用解析后的路径。
- `isla-axiomatic/src/litmus.rs`：四个调用点分别传汇编／链接／反汇编／符号用途，缺工具直接返回错误；objdump 不能用软失败文本掩盖缺工具。
- `src/client.rs`：execute_asm 保留底层工具错误，避免改写成“无法解析 opcode”。
- `isla-lib/src/executor.rs`、`test/float_ir/runner/src/state.rs`、`test/softfloat_legacy/runner/src/main.rs`：测试夹具跟随 Tool 的显式未配置状态；保留其他既有修改。

没有按模型、平台或 clause 分支，也没有修改 solve-state 的模型语义、路径预算或初态。

## 验证状态

先失败：PATH 隔离子进程加载配置、允许省略未使用工具；实际调用接口与绝对路径缺失。对应实测目录 lazy-tools-*-red.log。修复后5项配置测试及实际 SandboxedCommand缺工具调用测试通过；isla-lib 854项单元、集成与3项doctest通过，顶层233通过／仍仅原7项缺IR失败，axiomatic 14项、sandbox feature编译与release通过。

基线 isla-lib 849 单元通过，顶层 233 通过／7 个原有缺 IR 失败。首轮 doctest 因 RUSTDOCFLAGS 未指定官方 Z3，错误加载 Conda 4.13.3 而失败；补齐与 RUSTFLAGS 相同的链接及 rpath 参数后复验，不把环境失败当代码回归。

4090 原系统 PATH 中 `riscv64-linux-gnu-as` 不存在；新二进制 isarch-lazy-tools 在 PATH无汇编器、manifest无工具链的条件下C_ADD finished/1，退出0、无错误和未完成路径；证据在 remote-4090-lazy-smoke。另做三节点7项代表回归，29个旧样本全部接纳且后态一致。
