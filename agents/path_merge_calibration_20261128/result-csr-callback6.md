# CSR 回调常量替换

**CSRImm 用 82.77 秒、CSRReg 用 82.17 秒生成完整且已认证的 DAG，满足 120 秒内完成的验收要求。** Isla 加载 IR 时可按 `[const_primops]` 替换有函数体的 Sail 函数调用。香山全符号配置将 CSR 号读写回调、CSR 名称读写回调和 64 位 CSR 写回调共五项设为 `"()"`。代码提交为 `cbceeaab`，分支为 `perf/csr-callback6-20261129`，基点为 `edc514af`。 [配置](../../.worktree/isla-csr-callback6-20261129/configs/riscv64_xiangshan_fullsym.toml#L66)

## 实现

- `initialize_architecture` 在建立共享状态前调用 `insert_primops`。加载器对配置键做 Sail 名称编码并查符号表，再核对实际的 `Def::Fn`。它在原有遍历中处理函数体、顶层 let 和寄存器初始化里的调用，将匹配调用改成同一种 `Instr::PrimopReset`，保留目标及源码位置。改写复用 `primops.consts` 中的闭包，执行器用其返回值写入原目标。extern 分派及未解析调用的 `Function … does not exist` 路径沿用原实现。 [加载入口](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/init.rs#L241) · [调用改写](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/ir.rs#L1575) · [函数匹配](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/ir.rs#L1662) · [执行](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/executor.rs#L3313) · [缺失函数报错](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/executor.rs#L1944)
- `config.rs:1343` 继续用 `const_primop_effect` 分类。五个 unit 值均为 `Pure`，`undefined` 仍归 `WritesState`。区域控制流图把 `PrimopReset` 视作含目标赋值的顺序指令，静态常量分析沿用原语规则。效应摘要读取指令上的分类，调用图只从 `Instr::Call` 建边，保留的函数体由此不会向已改写的调用点传播效应。 [配置取值](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/config.rs#L1330) · [分类](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/primop/effects.rs#L346) · [区域控制流图](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/ir/regions.rs#L175) · [常量分析](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/ir/regions/constants.rs#L69) · [效应摘要和调用图](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/executor/region_summary.rs#L39)

## 配置范围和依据

五项均返回 unit。完整读写回调在 Sail 声明为 C++ 回调，冻结 IR 中的两个函数体都返回 `()`。 [Sail 回调定义](../../sail-riscv/model/core/callbacks.sail#L34)

| 配置键 | Sail 源码 | 调用所做的事 |
| --- | --- | --- |
| `csr_name_write_callback` | `callbacks.sail:60–63` | 把名称查成 CSR 号，交给空写回调。 |
| `csr_id_write_callback` | `callbacks.sail:64–67` | 把 CSR 号转成名称，交给空写回调。 |
| `csr_name_read_callback` | `callbacks.sail:68–71` | 把名称查成 CSR 号，交给空读回调。冻结 RV64D IR 已裁剪这个未使用的函数。 |
| `csr_id_read_callback` | `callbacks.sail:72–75` | 把 CSR 号转成名称，交给空读回调。 |
| `long_csr_write_callback` | `callbacks.sail:80–84` | 按 XLEN 切取位段后调用按名称写入的回调。RV64 只取低 XLEN 位，RV32 另交付高 32 位。 |

CSR 号的正向映射用十六进制文本覆盖其余取值。反向映射对任意无效字符串可能匹配失败，因此核对了实际调用点。冻结 IR 中，按名称写入共有 19 个调用点，其中 18 个传入已登记的字面名称，另一个由长值回调传入。长值回调的 6 个调用点都传 `mstatus`、`mstatush`，两名均已登记。按名称读取没有调用点。实际 CSR 访问检查、寄存器读写和非法指令处理仍由 `doCSR` 执行。 [映射末项](../../sail-riscv/model/postlude/csr_end.sail#L9) · [CSR 执行](../../sail-riscv/model/extensions/Zicsr/zicsr_insts.sail#L43) · [冻结 IR 来源](result-clause-screen.md#冻结配置)

## 短测

用筛查的 RV64D 冻结 IR（Sail `446fb477`、Sail-RISC-V `2edce019`，VLEN 128、ELEN 64）和同一动态加载器及 Z3 5.4.0 `d6c9b4fbb`。本机 `-T 32`，程序限时 120 秒，外限 150 秒，单路径限时 7200 秒。沿用筛查的路径合并及二进制 DAG 缓存入口，每次最多并发两项。候选场景只在冻结 TOML 上增加 `edc514af` 的实验扩展开关、PC 低位约束和五项回调替换。候选与直接基点均使用 Rust 1.93.1，通过 `cargo build --locked --release --bin isarch -j 8` 构建，临时构建省去调试信息。 [原入口](result-clause-screen.md#复现与原始数据) · [测试入口](../../../../tmp-codex/csr-callback6-20261129/run-screen.py) · [配置与版本](../../../../tmp-codex/csr-callback6-20261129/inputs/)

| 项目 | 对照总墙钟（秒） | 候选总墙钟（秒） | 候选完成性 |
| --- | ---: | ---: | --- |
| CSRImm，整项符号执行 | 130.31，首轮 120 秒到限 | 82.77 | [完整且已认证](../../../../tmp-codex/csr-callback6-20261129/candidate/CSRImm/screen-result.json) |
| CSRReg，整项符号执行 | 135.18，首轮 120 秒到限 | 82.17 | [完整且已认证](../../../../tmp-codex/csr-callback6-20261129/candidate/CSRReg/screen-result.json) |
| CSRW，`csrrw x0, mscratch, x1` | — | 20.43 | [完整且已认证](../../../../tmp-codex/csr-callback6-20261129/candidate/CSRW/screen-result.json) |
| MRET | 16.20 | 18.36 | [完整且已认证](../../../../tmp-codex/csr-callback6-20261129/candidate/MRET/screen-result.json) |
| SRET | 16.20 | 26.15 | [完整且已认证](../../../../tmp-codex/csr-callback6-20261129/candidate/SRET/screen-result.json) |
| ECALL | 8.13 | 24.36 | [完整且已认证](../../../../tmp-codex/csr-callback6-20261129/candidate/ECALL/screen-result.json) |

候选六项均退出 0，manifest 为 `complete / checked`，执行错误、超时和未完成路径均为 0。CSRW 是 `CSRReg` 中 `CSRRW` 且 `rd=x0` 的纯写分支，因此用 `--clause=CSRReg --instruction-bits=0x34009073` 单独验收，保留符号前态。CSR 两项历史到限数据来自 `d995a40c` 和首轮场景，MRET、SRET、ECALL 使用直接基点 `edc514af` 及只含两项既有配置补丁的场景作对照。 [历史数据](result-clause-screen.md#到限位置) · [纯写分支](../../sail-riscv/model/extensions/Zicsr/zicsr_insts.sail#L31) · [直接基点日志](../../../../tmp-codex/csr-callback6-20261129/matched-base/)

三项对照的探索耗时分别为 3.49→3.38、3.43→3.62、3.30→4.21 秒。从探索完成到缓存写入阶段结束的耗时为 3.12→9.80、3.18→16.59、0.33→14.17 秒。候选的总墙钟增加主要出现在这一段。两版在本机分时运行，墙钟可能受共享机负载影响。CSRImm、CSRReg 的探索分别为 46.79 和 46.32 秒，峰值 RSS 均约 3.20 GiB。 [分阶段计时](../../../../tmp-codex/csr-callback6-20261129/timings.tsv)

## 回归

- 新增单测走 TOML 解析、IR 加载和实际执行器。无覆盖时返回 7、PC 写为 1。旧加载器在配置覆盖值 42 后仍得到 `(7, 1)`，触发红测。改写后得到 `(42, 0)`，测试通过。 [单测](../../.worktree/isla-csr-callback6-20261129/isla-lib/src/init.rs#L314) · [红测](../../../../tmp-codex/csr-callback6-20261129/red.log) · [绿测](../../../../tmp-codex/csr-callback6-20261129/green.log)
- `cargo test --locked -j 8 --manifest-path isla/Cargo.toml -p isla-lib -- --skip i128_to_i64` 通过。1,555 项库单测、54 项集成测试、3 项文档测试通过。库单测 27 项忽略，3 项过滤。 [库测试日志](../../../../tmp-codex/csr-callback6-20261129/lib.log)
- 从临时 Isla 源码上层运行 `make -C isla test-path-merge`，输出放在数据盘。常规缺省与长跑配置在 B64、B129 上共 1,260 格逐格一致，两版均为 1,240 PASS、8 XFAIL、12 TODO。对照复用 `4fc6865b` 的已验矩阵。`edc514af` 在其后只改了全符号 TOML，矩阵使用 `configs/plain.toml` 和各场景配置。 [候选矩阵](../../../../tmp-codex/csr-callback6-20261129/matrix/scenarios.md) · [逐格比较](../../../../tmp-codex/csr-callback6-20261129/matrix-comparison.json) · [基准矩阵](../../.worktree/isla-history-cost4-20261129/artifacts/matrix-final/results.json)
- `cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。代码提交保留在私有分支。 [工作树](../../.worktree/isla-csr-callback6-20261129/)

临时构建目录已清理，运行配置、日志和回归结果保留在数据盘。 [原始数据](../../../../tmp-codex/csr-callback6-20261129/)
