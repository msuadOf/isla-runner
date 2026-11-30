# 主线修复后的七项 clause 复测（2026-12-01）

七项复测全部已收尾。`RIVVTYPE`、`MVVMATYPE`、`F_MADD_TYPE_D` 写出完整 DAG，执行错误和未完成路径均为 0。`F_MADD_TYPE_D` 的 `accrue_fflags` 原慢查询站点记录 0 次原生查询。`AMO` 在程序到限时峰值 RSS 为 26.69 GiB，未触发内存保护。`VAESDM` 装入 1,824 片后触发内存保护，两个向量浮点 clause 均被外限终止。

## 逐项结果

耗时从 isarch 启动计，强制终止项采用调度器墙钟。错误数取 isarch 最终汇总，强制终止时缺少汇总的项标为未知。RSS 取 `wait4` 峰值与 `/proc` 采样高水位的较大者。到限站点取最后可定位的在途采样。区域独占耗时扣除嵌套区域，线程秒允许超过进程墙钟。 [调度终态](../../output/retest42-20261201/queue-status.json)

| clause | 程序／外限 | 结果 | 耗时（秒） | 错误／未完成路径 | 峰值 RSS（GiB） | 到限时 Sail 站点 |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `RIVVTYPE` | 600／660 | 完成，退出 0 | 342.51 | 0／0 | 4.34 | — |
| `MVVMATYPE` | 600／660 | 完成，退出 0 | 445.92 | 0／0 | 3.04 | — |
| `VAESDM` | 600／660 | RSS 保护终止，退出 143 | 508.89 | 未知 | ≥43.55 | 最后路径快照为 `get_V_bits@12`（邻近 `extensions/V/vext_regs.sail:233:60`），最后合并区域为 `execute@45263`（`extensions/vector_crypto/zvkned_insts.sail:103:6`）。保护触发点无更新的 Sail 采样 |
| `F_MADD_TYPE_D` | 1200／1260 | 完成，退出 0 | 54.79 | 0／0 | 0.86 | — |
| `AMO` | 1200／1260 | 程序到限，退出 124 | 1212.97 | 0／164 | 26.69 | `read_ram@16`，`core/phys_mem_interface.sail:131:6`，24／32 个活动任务 |
| `FVFMATYPE` | 600／660 | 外限强杀，退出 137 | 701.30 | 未知 | 2.90 | `riscv_f64_result_bits`（`extensions/FD/softfloat_symbolic_f64.sail:12:3`）、`riscv_f32_symbolic_bits`（`extensions/FD/softfloat_symbolic_f32.sail:12:2`）、`riscv_f16MulAdd`（`extensions/FD/softfloat_symbolic_f16.sail:43:39`），各 8 个可定位任务 |
| `FVFMTYPE` | 600／660 | 程序到限写出部分 DAG，外限强杀，退出 137 | 699.52 | 0／43 | 2.33 | `accrue_fflags`（`extensions/FD/fdext_regs.sail:522–523`）6 个，`ieee_operand_invalid`（`core/ieee_fp_exceptions.sail:56:2`）5 个，另有 `fp_gt`（`extensions/V/vext_fp_utils_insts.sail:258:20`）3 个、`fp_ge`（同文件第 270 行）2 个 |

`FVFMATYPE` 最后一个快照仅能定位 24 个任务，三个位置均为 `finish_arrivals`，最老位置的采样年龄 83 秒。外限于 660 秒发送 TERM，宽限后由监督器确认进程组清理并退出 137。到限前日志未见 panic 或执行错误，最终路径错误数未知。掩码条件 `extensions/V/vext_fp_insts.sail:1081:7` 返回 65 次原生布尔证明，累计 30.43 个线程秒。 [原始日志](../../output/retest42-20261201/FVFMATYPE/evidence/raw.log) · [在途与查询统计](../../output/retest42-20261201/FVFMATYPE/evidence/observations.json)

`FVFMTYPE` 在 697.49 秒记录程序到限，已写出 `partial` DAG 和 37 条正常路径。最后快照有 18 个可定位任务。`fp_ge` 调用区的 `execute@36527`（`extensions/V/vext_fp_vm_insts.sail:137:8`）成功 398 次，独占累计 10,360.71 个线程秒，区域内原生查询为 0。`accrue_fflags@19` 成功 2,287 次，区域内原生查询同样为 0。 [执行汇总](../../output/retest42-20261201/FVFMTYPE/output/rv64_zFVFMTYPE.json) · [DAG 清单](../../output/retest42-20261201/FVFMTYPE/cache/dag/manifest.json) · [在途与区域统计](../../output/retest42-20261201/FVFMTYPE/evidence/observations.json)

## 向量循环入口与热点

- **`RIVVTYPE`** 的归约循环（`extensions/V/vext_red_insts.sail:57`）在 24 条函数返回记录中观测到 4、8、16、32、64、128 个元素的具体上界，对应记录数 2、4、6、6、4、2。归约与 `init_masked_source`（`extensions/V/vext_utils_insts.sail:434`）均未出现新增入口拆片、装入或失败记录。掩码循环缺少直接的上界槽快照。主要耗时为 `masked_add`（`extensions/V/vext_control.sail:289:2`）720 次原生范围证明，累计 939.74 个线程秒，最长 10.94 秒。掩码初始化的前置元素分支（`vext_utils_insts.sail:438:11`）汇合 816 次，独占累计 325.18 个线程秒。全项写出 32 条正常路径。 [结果](../../output/retest42-20261201/RIVVTYPE/evidence/result.json) · [统计](../../output/retest42-20261201/RIVVTYPE/evidence/observations.json)
- **`MVVMATYPE`** 的 `execute` 循环（`extensions/V/vext_arith_insts.sail:1686`）无单独的入口拆片记录。64 条函数返回记录的控制量为 2、4、8、16、32、64、128 个元素，对应记录数 4、8、12、16、12、8、4。低半乘积截取 `mult_to_bits_half`（`core/arithmetic.sail:93:12`）有 1,680 次原生范围证明、326.58 个线程秒。`masked_select`（`extensions/V/vext_control.sail:281:2–3`）两处各 840 次，合计 277.12 个线程秒。全项写出 72 条正常路径。 [结果](../../output/retest42-20261201/MVVMATYPE/evidence/result.json) · [统计](../../output/retest42-20261201/MVVMATYPE/evidence/observations.json)

- **`VAESDM`** 在 `execute@45240`（`extensions/vector_crypto/zvkned_insts.sail:98:2`）按组起点和含端点上界拆片。共 12 次入口拆片，候选数 64、96、160、288 各出现 3 次。合计装入 1,824 片，跨入口有 288 种不同的取值组合。入口记录 2,204 次一般查询和 12 次未分类查询，合计 78.01 个线程秒。读取轮密钥的 `execute@45263` 成功汇合 435 次，独占 90.93 个线程秒。日志未见旧档的 `set_V_bits` 循环体拒绝。 [拆片与热点统计](../../output/retest42-20261201/VAESDM/evidence/observations.json)

`VAESDM` 在约 454、480、490 秒的 RSS 分别为 9.61、15.40、25.92 GiB，约 496 秒越过 32 GiB，最后单进程样本为 43.55 GiB。调度器随后按进程树 RSS 上限停止任务。最后一个快照有 3 个活动任务、12 条已保留路径，活动求解器容器估算 3.12 GiB，其中缓冲事件约 2.00 GiB。日志未覆盖峰值的分配来源，无法归因。未写出最终错误汇总，已落盘日志未见 panic 或执行错误。 [RSS 采样](../../output/retest42-20261201/VAESDM/evidence/rss.tsv) · [原始日志](../../output/retest42-20261201/VAESDM/evidence/raw.log) · [保护退出证据](../../output/retest42-20261201/queue-status.json)

## `F_MADD_TYPE_D` 与 `AMO`

- **`F_MADD_TYPE_D`** 的 DAG 有 24 条正常路径。全场记录 245 次原生查询。`accrue_fflags` 的比较、分支和写回范围（`extensions/FD/fdext_regs.sail:520–527`）记录 0 次，全部 20 次执行均成功交付。全场无达到 1 秒的慢 SMT 操作。 [结果](../../output/retest42-20261201/F_MADD_TYPE_D/evidence/result.json) · [查询统计](../../output/retest42-20261201/F_MADD_TYPE_D/evidence/observations.json) · [DAG 清单](../../output/retest42-20261201/F_MADD_TYPE_D/cache/dag/manifest.json)
- **`AMO`** 的 `checked_mem_read@13`（`sys/mem.sail:224:6`）对 `within_mmio_readable` 分支执行前缀认证，记录 33 次返回的 `CheckSatAssuming`，累计 13,342.45 个线程秒，最长 863.48 秒。该站点另有 21 次区域尝试以 `ProgramStopped` 结束。上游 `translateAddr` 在处理 `Ok` 返回（`sys/vmem.sail:442:4`）时记录 10 次返回的分支可行性查询，累计 4,249.48 个线程秒，最长 727.39 秒。两个站点的计数为已返回事件。到限快照的 `read_ram@16` 是嵌套区域位置，多个任务最后一次更新已过去约 900 秒。 [结果](../../output/retest42-20261201/AMO/evidence/result.json) · [查询和在途统计](../../output/retest42-20261201/AMO/evidence/observations.json)

AMO 的 RSS 在约 200 秒达到 4.85 GiB，300 秒达 12.02 GiB，450 秒达 20.86 GiB，600 秒达 21.35 GiB，900 秒达 25.10 GiB，1200 秒达 26.69 GiB，退出收尾下降到约 4.48 GiB。本次沿用调度器本机进程树 RSS 默认上限 32 GiB。旧 `d995a40c` 档在约 205 秒触发的是 16 GiB 上限。 [RSS 曲线](../../output/retest42-20261201/AMO/evidence/rss.png) · [采样表](../../output/retest42-20261201/AMO/evidence/rss.tsv) · [旧档诊断](result-amo-diag27.md)

## 运行版本与证据

- 共用正式验收已建成的干净 detached worktree release 构建，isarch `7c61e1995a475306e86c06df0d7fa990b5abc3fa`，Rust 1.93.1，Z3 5.4.0.0 `d6c9b4fbb`。相关主线改动为循环控制量拆片 `99584ed2`、嵌套区域共享事件载荷 `34d7a7ca`、延后符号比较 `94718ea0`。 [构建日志](../../output/formal-2h35-20261201/build/job.log) · [构建命令](../../output/formal-2h35-20261201/build/run.sh)
- RV64D IR 取 `output/ir-regen27-20261130/rv64d.ir`，SHA-256 来源记录 `9df191a643bd5b8dee7a13086d81469534a5a7ed95a9c4be3d5eca1ac0b5cd27`，Sail `446fb477`，Sail-RISC-V `2edce019`，VLEN 128、ELEN 64。使用该批 VSXSEGTYPE 复测的全符号 TOML，已逐字节核对与上一批 clause 筛查 TOML 一致。 `-T 32 --tastic default --path-merging --path-cache-only`，每条路径限时 7200 秒，沿用筛查的内存、合并与 SMT 诊断。 [IR 来源](result-ir-regen27.md) · [场景 TOML](../../output/ir-regen27-20261130/VSXSEGTYPE/scenario.toml) · [实际运行参数](../../output/retest42-20261201/run.py)
- 4090 的 32 线程档位由正式 SD 验收占用。复用同一持久队列并允许调度器使用本机余量，七项实际均在 `public-Super-Server` 运行。共享机负载可能影响耗时，所有作业均有调度器确认的退出证据。 [批次](../../output/retest42-20261201/batch.json) · [调度终态](../../output/retest42-20261201/queue-status.json) · [统计脚本](../../output/retest42-20261201/summarize.py)
