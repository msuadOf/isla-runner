# 向量密码 clause 回退定位与修复

## 结论

同机对照复现了 Isla 执行器回退。固定新 IR 时，d995a40c 五项均完成，d77c384c 五项均到 300 秒限时。固定 d77c384c 时，新旧 IR 两侧五项也都到限。最清楚的第一父链边界是 VSHA2MS_VV，541f49db 用 124.56 秒完成，合入按轮数分组的 9a5aebd3 后到 300 秒限时。

候选在同轮数循环片中固定下标与上界的共同高位，五项在 300 或 600 秒档均写出完整、已认证的 DAG。**120 秒验收仍为 0/5**，五项也都比历史完成用时长。性能对照以 d77c384c 为基线，受测实现提交为 0891500f。交付提交 706ac691 已变基到 isarch 281b06ac，保留在私有分支 perf/crypto-regress50-20261201。 [同机对照与站点分账](../../output/crypto-regress50-20261201/runs/summary.txt)

## 新旧 IR 与 Isla 对照

保持 retest42 的全符号 TOML，和上轮补两行后的冻结 TOML 逐字节一致。每组在同一节点启动，各成员用 -T 32，启动相差毫秒，逐路径预算为 7,200 秒。300 秒档调度外限为 345 秒。三版本对照安排本机，4090 有 48 核。两成员组优先派 4090。单进程 RSS 采样保护为 16 GiB，共享节点负载有波动。

| clause | 新 IR / d995a40c | 新 IR / 7c61e199 | 新 IR / d77c384c | 4090 上 d77c384c 旧 → 新 IR |
| --- | ---: | ---: | ---: | --- |
| VAESKF1_VI | 54.34 秒完成 | 322.80 秒，到限 | 305.49 秒，到限 | 310.21 → 303.92 秒，均到限，49 → 49 条未完成 |
| VAESKF2_VI | 97.86 秒完成 | 160.21 秒，内存保护终止 | 303.86 秒，到限 | 302.45 → 302.67 秒，均到限，49 → 49 条未完成 |
| VAESEM | 143.01 秒完成 | 首次被终止，重跑 308.19 秒到限 | 305.75 秒到限，重跑 304.95 秒到限 | 302.21 → 302.23 秒，均到限，3 → 3 条未完成 |
| VSHA2MS_VV | 84.06 秒完成 | 147.92 秒完成 | 303.17 秒，到限 | 301.82 → 301.85 秒，均到限，1 → 1 条未完成 |
| ZVKSHA2TYPE | 67.55 秒完成 | 原二进制路径失效，重建后 162.28 秒触及内存保护 | 306.57 秒到限，重跑 304.56 秒到限 | 302.84 → 303.05 秒，均到限，23 → 2 条未完成 |

两份 IR 的文本差异只落在 encdec_nfields_backwards 和 encdec_nfields_backwards_infallible 两个映射。新 IR 增加 nf > 0 和 nf <= 8 类型假设，并调整这两个函数体的局部变量编号和跳转位置。向量密码指令相关 IR 无文本变动。ZVKSHA2TYPE 在两份 IR 上的到限进度有差异。 [IR 来源与哈希](result-ir-regen27.md) · [旧筛查](result-clause-screen2.md) · [新筛查](result-clause-screen3.md) · [IR 对照批次](../../output/crypto-regress50-20261201/runs/batch-clean.json)

## 第一父链定位

- 918de317 的 99584ed2 开始在循环入口按起点、上界的有限值组合拆片。该合入的 isla-lib/src/executor/region_merge/loop_control.rs:607 组装组合，同文件第 656 行检查合取守卫的可行性。同机 120 秒窗口中，VAESKF1_VI 在 zvkned_insts.sail:274 的原生查询由 7 次、0.30 累计秒增至 740 次、82.46 累计秒，登记 608 个组合片。300 秒对照两侧均到限，RSS 从 1.68 GiB 增至 12.88 GiB，未完成路径从 4 增至 71。其父 465e5a93 已慢于 d995a40c。该版本一条任务的约 241 秒活动墙钟中，约 233 秒计入求解器准备，最后记录在 get_V_bits@12（vext_regs.sail:233）。较早的耗时差尚未定位到单个合入。 [120 秒前后对照](../../output/crypto-regress50-20261201/runs/bisect/VAESKF1_VI) · [300 秒前后对照](../../output/crypto-regress50-20261201/runs/first-parent-pre/VAESKF1_VI)
- 9a5aebd3 在该文件第 690 行改按轮数分组，第 446 行恢复片时保留符号下标和上界。以 VSHA2MS_VV 为例，在 zvknhab_insts.sail:43 的片数 2,016 → 63，入口原生查询 2,664 次／21.51 累计秒 → 2,680 次／25.38 累计秒。循环体第 44 行的断言由 0 次原生查询增至 35 次／41.26 累计秒，符号下标也进入每轮的数据读写。同机同时启动的 541f49db 用 124.56 秒完成，9a5aebd3 和 d77c384c 分别在 304.74 和 311.83 秒写出部分结果。轮数分组减少了片数和内存，同时增加了片内符号算术和求解成本。线程累计查询秒数可超过进程墙钟。 [三版本同机对照](../../output/crypto-regress50-20261201/runs/first-parent/VSHA2MS_VV)

## 保留的实现

以下源码路径相对于 Isla。

- isla-lib/src/executor/region_merge/loop_control.rs:740 在已有入口组合上按轮数分组，同时记录每个控制量在组内一致的高位。同文件第 475 行的续接函数进入片后，以组内公共高位替换原值的高位，低位仍取原符号值。组内定值直接成为具体值。整数仍按原 64 位表示，沿用原守卫、轮数和退出认证。
- isla-lib/src/executor/region_merge/loop_control_tests.rs:362 在基线先复现失败，原代码仍引用完整符号下标。候选用 SMT 核对片内下标与原值等价，并检查高位。Sail 回归 shifted-bounds-share-iterations.sail 仍核对三次循环体调用及全部逐输入结果，其中两轮区间的下标现在可具体化为 0、1。 [红测](../../output/crypto-regress50-20261201/runs/red-fixed.log)
- 另试了按轮数公式直接检查组可行性。它压低入口查询次数，例如 VAESKF1_VI 从 743 降至 148，但循环体断言的累计原生时间从 8.42 升至 55.73 秒。相同短档中 VAESEM 峰值 RSS 从 2,807 升至 6,901 MiB，VAESDM 从 521.94 秒完成变为 600 秒到限。最终保留公共高位收窄版本。 [试验对照](../../output/crypto-regress50-20261201/runs/batch-final-gates.json) · [断言分账](../../output/crypto-regress50-20261201/runs/summary.txt)

## 验收

120 秒档的五项均到限。长档的基线和候选均使用相同 IR、TOML、Z3 和线程数，成对同机启动。

| clause | 上轮完成秒数 | 120 秒档候选 | 长档预算 | 长档 d77c384c → 候选 |
| --- | ---: | --- | ---: | --- |
| VAESKF1_VI | 60.13 | 到限 | 300 | 305.97 到限 → **149.85 完成** |
| VSHA2MS_VV | 68.35 | 到限 | 300 | 311.99 到限 → **265.66 完成** |
| VAESKF2_VI | 81.69 | 到限 | 600 | 604.68 到限 → **264.78 完成** |
| VAESEM | 106.81 | 到限 | 600 | 605.08 到限 → **359.42 完成** |
| ZVKSHA2TYPE | 73.64 | 到限 | 600 | 603.42 到限 → **454.86 完成** |

以 VSHA2MS_VV 的 300 秒档为例，两侧都登记 63 片，zvknhab_insts.sail:44 的断言原生查询从 16 次／158.21 累计秒降至 0。入口第 43 行仍有 2,675 次原生查询，累计 77.77 秒。 [300 秒探针](../../output/crypto-regress50-20261201/runs/narrow-long) · [600 秒补测](../../output/crypto-regress50-20261201/runs/narrow-follow)

| 保护项 | d77c384c → 候选 | 观察 |
| --- | --- | --- |
| RIVVTYPE | 88.23 → 85.12 秒 | 两侧完整 |
| MVVMATYPE | 41.40 → 42.31 秒 | 两侧完整，实测慢 0.91 秒 |
| VAESDM | 606.99 秒到限 → 352.52 秒完整 | 两侧程序限时 600 秒 |
| 冻结 SD | 606.53 → 606.64 秒，均到限 | 两侧均进 4 片，vmem_write_addr@106 成功 3 次，峰值 RSS 3,209 → 3,178 MiB |
| 冻结 LOAD | 606.10 → 604.89 秒，均到限 | 两侧均进 4 片，vmem_read_addr@149 成功 3 次，峰值 RSS 2,472 → 2,457 MiB |

冻结 SD、LOAD 使用正式验收的 IR、TOML 与指令位 0x0020b023、0x0000b103。600 秒窗里两侧观察到相同进展。窗口外的完整 DAG 耗时待测。 [保护项日志与终态](../../output/crypto-regress50-20261201/runs/gates)

## 矩阵、库测试与变基

- 0891500f 对应的执行器完成路径合并矩阵 1,836/1,836 格。覆盖 B64、B129、通用与长跑配置、关闭／递归／平铺合并。库单测 1,626 通过、28 忽略、3 过滤，集成及文档测试通过。首轮矩阵的 8 格仅报两个下标仍预期为符号值。更新判据后用原始证据重核了这 8 格，再重跑全矩阵。工作树内连续测试在编译或写场景结果时进度慢，最后用同一任务工作树的属性测试程序、六个分片和内存盘输出跑完，随后清理了内存盘输出。 [全矩阵](../../output/crypto-regress50-20261201/runs/matrix-selected/results.json) · [首次结果复核](../../output/crypto-regress50-20261201/runs/matrix-recheck.txt) · [库测试](../../.worktree/isla-crypto-regress50-20261201/output/crypto-regress50-validation/library.log)
- 第一次变基后的 b7c6c153（基线 f2716604）通过 1,848/1,848 格全矩阵。库单测 1,627 通过、28 忽略、3 过滤，集成及文档测试通过。五项 120 秒复跑均到限。 [全矩阵](../../output/crypto-regress50-20261201/runs/rebased-matrix-final/results.json) · [库测试](../../.worktree/isla-crypto-regress50-20261201/output/crypto-regress50-rebased/library.log) · [120 秒终态](../../output/crypto-regress50-20261201/runs/scheduler-rebased/results.jsonl)

- 交付提交 706ac691 已变基到 281b06ac，release 构建、格式检查、定向测试和全库测试通过。库单测 1,628 通过、28 忽略、3 过滤，集成及文档测试通过。最终全矩阵 **1,860/1,860** 通过。五项在 120 秒程序限时、165 秒调度外限内均到限，退出码 124，执行错误为 0。长档表和冻结 SD／LOAD 600 秒表使用 d77c384c 上的受测实现 0891500f，末次变基复验了 120 秒档、全矩阵和库测试。 [最终全矩阵](../../output/crypto-regress50-20261201/runs/delivery-matrix-final/results.json) · [最终库测试](../../output/crypto-regress50-20261201/runs/delivery-matrix-final/library.log) · [交付版本终态](../../output/crypto-regress50-20261201/runs/scheduler-delivery/results.jsonl)
- 本任务的调度器均已退出，两个节点预约归零。 [末轮探针](../../output/crypto-regress50-20261201/runs/scheduler-delivery/status.json) · [末轮矩阵](../../output/crypto-regress50-20261201/runs/scheduler-delivery-matrix/status.json)

## 配额核查与复现

- 09:00–09:20 的 EDQUOT 造成两次构建批次中断，调度器也取消了同批其余请求。已从实测剔除。迁至临时独立构建目录后，465e5a93、918de317、d77c384c 三个 release 构建均退出 0。之后又重建 7c61e199 与 541f49db，补测失效的历史二进制。旧包装器的缺输入链接和远端预建目录也只影响启动，修正后重跑。 [配额前后调度结果](../../output/crypto-regress50-20261201/runs/scheduler-active/results.jsonl) · [有效调度结果](../../output/crypto-regress50-20261201/runs/scheduler-clean/results.jsonl)
- 新旧 IR 来自 Sail 446fb477、Sail-RISC-V 2edce019，RV64D、VLEN 128、ELEN 64。release 使用 Rust 1.93.1、Z3 5.4.0 d6c9b4fbb。各组脚本记录实际参数和每个进程的退出。120／300／600 秒程序档分别对应 165／345／645 秒调度外限。候选及对照的探针日志已压缩，保存终态摘要后清理缓存段，Cargo target 只保留任务工作树内的一份。 [配对包装器](../../output/crypto-regress50-20261201/runs/scripts/run_pair_final.py) · [批次清单](../../output/crypto-regress50-20261201/runs/batch-acceptance.json)
