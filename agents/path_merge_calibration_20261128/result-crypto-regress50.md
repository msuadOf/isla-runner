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

## 第二轮

第二轮从已合入首轮修复的 isarch 084beb2f 开始，沿用同一任务工作树。目标是在保留同轮数合片和片内高位收窄的情况下，让五项恢复 120 秒完成或追平 d995a40c。同机、同时启动、T32。定位探针先用 120 秒程序档和 165 秒调度外限，复用第一轮冻结 IR、TOML、Z3 和采集脚本。

### 循环入口方案

先按原来的起点、上界值域构造组合，对每个轮数组的整条析取守卫确认可行性。组内仍用原组合守卫及整数公共高位。首轮试过的距离公式会把原先可直接使用的相等事实藏进一个全宽减法，第二轮保持等式析取。组合域查证与较早的求解器准备回退分别量化，单独比较。

入口红测构造 8×8 个候选，并用起点小于上界约束排除不可能轮数组。原执行器给出正确的 7 个轮数组，触发 56 次原生检查，超过每组至多一次的判据。首跑因测试重复安装有限域索引提前失败，移除重复安装后重跑才取得上述红测。 [红测批次](../../output/crypto-r2-20261201/runs/batch-red-corrected.json) · [调度证据](../../output/crypto-r2-20261201/runs/scheduler/results.jsonl)

### 早期回退的第一父链

4090 的起点对照复现差距，d995a40c 在 64.93 秒完成，465e5a93 在 120 秒程序限时到限，退出时有 4 条未完成路径。第一次中点对照用 f41ed31b，最久的任务活动时间为 17.67 秒，求解器准备 9.57 秒。配对 d995a40c 分别是 16.73 和 9.51 秒。中点在本机墙钟到限时已登记 0 条未完成路径，不能从墙钟一项判断它有同样的 233 秒准备开销。缩小到 f41ed31b 之后的提交继续对照，并在两端补采调用栈。 [起点对照](../../output/crypto-r2-20261201/runs/batch-start.json) · [中点对照](../../output/crypto-r2-20261201/runs/batch-red-entry.json)

轮数组整体查证的第一版通过入口红绿测试，但吞吐未达。120 秒同机窗里，VAESKF1_VI 在 zvkned_insts.sail:274 的原生查询从 736 次、14.97 累计秒降为 131 次、3.96 秒，未完成路径从 24 增至 63。VSHA2MS_VV 在 zvknhab_insts.sail:43 从 2,655 次、27.14 秒降为 657 次、9.47 秒，第 44 行错误臂批证从 59.16 秒增至 187.37 秒，峰值 RSS 从 3,733 增至 5,183 MiB。两组都到限。第一版未提交，下一版改为先确认各端点的边际可行值，再按轮数组批证完整组合析取。这样，无法单独出现的端点也不会进入循环片的守卫和高位计算。 [第一版对照](../../output/crypto-r2-20261201/runs/r2-entry)

第一父链缩至 bf1a85fa..f676ccf8。4090 同一组的 f41ed31b、bf1a85fa 分别用 69.74、72.28 秒写出完整 DAG。f676ccf8 与子提交 75fdeb2e 在本机同组均到限，均剩 4 条路径，采样均落到寄存器选择构造。定位用的原生栈包括 Z3_simplify、ConstBinding::ast、Solver::translate_exp、build_vector_ite、read_register_from_vector。正在比较中间的 c1e042ae 和 c622a7df。 [同机早期对照](../../output/crypto-r2-20261201/runs/r2-mid-bf) · [含 Rust 符号的采样](../../output/crypto-r2-20261201/runs/r2-bisect-parent)

入口第二版已移植到 93ea3c22，边际及轮数组单测通过。会话切换时首个普通模式调度器的 driver 退出，本机队列无法继续派发。保留已完成证据，取消该队列中未派发的三项，在持久模式调度器重排两项合并后的构建任务。两份构建都使用本任务工作树内同一份 Cargo target。 [新调度器](../../output/crypto-r2-20261201/runs/scheduler-live)

### 早期回退边界与修法

第一父链的直接父子已确认。c1e042ae 与 bf1a85fa 同机分别用 81.78、82.80 秒完整交付。c622a7df 与子提交 f676ccf8 同机分别用 84.82 秒完成、124.57 秒到限，未完成 0 → 4，执行错误均为 0。c622a7df 在 vext_regs.sail:244 的 set_V_bits 记录 15 次 UnknownDeferredMode，转常规执行后能完成。f676ccf8 由零扩展前的位宽证明写入下标后，解除这处拒绝，复杂循环能继续合并。随后四个 worker 的栈落在 vext_regs.sail:233 的 get_V_bits、read_register_from_vector 和 Z3_simplify。该边界先于普通断言索引提交 75fdeb2e。 [直接父子对照和栈](../../output/crypto-r2-20261201/runs/r2-bisect-write)

两个机制探针仍到限。合并寄存器读取的整条 ITE 为一条定义，定向测试由 31 条选择定义降到 1 条，并逐一证明 32 路输出和抽象读取事件。历史版本的热点移到读取各臂时的首次化简，未完成仍是 4。只对向量写回值加等价缩写，热点又移到有限域构图，未完成仍是 4。这两个试验都不在当前交付分支。 [整条选择式](../../output/crypto-r2-20261201/runs/r2-historic-read-fused) · [写回值缩写](../../output/crypto-r2-20261201/runs/r2-historic-write-alias)

当前修法复用写入已有的无符号结构上界，先证明读取的全宽索引，再进行截断。只有全宽安全性尚未证成时登记原区域出口义务。红测在 5 位零扩展至 128 位、32 项读取时多登记一个义务。候选消除该义务并核对具体读取值。将表缩至 31 项或改成符号扩展时仍登记义务，且出口能给出越界见证。候选 21ab5b20 已通过绿测。 [红测和绿测](../../output/crypto-r2-20261201/runs/scheduler-live/results.jsonl)

### 入口模型枚举

第一版的分组守卫合入了大量不可行上界。例如 VAESKF1_VI 的一个入口，原来的 64 对成了 560 对，公共高位收窄也随之变弱。改为保留起点的完整上界，先枚举当前前缀下可行的循环上界，查完后一次排除所有未出现值，再按原等式析取逐轮数组查证。选择依据是该工作负载每次已有 32 个起点，实际可行上界只有 1 至 9 个。测试覆盖相关端点、不可行轮数组和逐输入的轮数覆盖。 [候选 51fff745 的 120 秒对照](../../output/crypto-r2-20261201/runs/r2-entry-model-only)

| 入口 | 原生 general 次数 | general 累计秒 | 守卫组合数 |
| --- | ---: | ---: | ---: |
| VAESKF1_VI 第 274 行 | 736 → 32 | 12.95 → 7.94 | 608 → 608 |
| VSHA2MS_VV 第 43 行 | 2,656 → 96 | 23.34 → 8.33 | 2,016 → 2,016 |
| VAESEM 第 213 行 | 2,213 → 97 | 49.84 → 31.92 | 1,824 → 1,824 |

以上只有入口计数达标。独立测试中 VAESKF1_VI 两侧均剩 24 条。VSHA2MS_VV 的基线在到限时剩 0 条但 manifest 仍为 partial，候选剩 22 条。候选在同一入口另外记到 62.74 累计秒的未分类查证。VAESEM 剩余 74 → 80，循环体第 214 行错误臂批证 33.33 → 63.89 累计秒。回头对照发现较早名为 entry-marginal 的单独二进制因两个构建交错使用 Cargo 的顶层产物路径，第一次复制实际取到了未启用入口批证的二进制。该批不能作为启用批证后的独立对照。之后的构建和复制共同持有本任务文件锁，独立入口版用 51fff745 对应的实现重做。

完整验收已排入持久调度器。五项用 d995a40c 同机 120／165 秒对照，RIVVTYPE 和 MVVMATYPE 用当前基线 93ea3c22 同机 120／165 秒，VAESDM、冻结 SD 与 LOAD 用 600／645 秒。所有探针为 T32。正式矩阵和缺省并发库测试运行在 21ab5b20。矩阵以源码树与 93ea3c22 相同的 56b6f7fd 的 2,232 格为逐格对照。其中 28 个既有硬失败归断言和字符串相关任务。 [验收批次](../../output/crypto-r2-20261201/runs/batch-read-index-validation.json)

### 21ab5b20 的整体验收

该版本在 isarch 93ea3c22 上保留按可行上界和轮数组认证入口、按全宽结构上界证明寄存器读索引两项修改。VSHA2MS_VV 同机对照中，后者消除了区域退出摘要里 455 个读索引义务，剩余 1,190 个普通范围义务仍由原流程认证。直接回植到 f676ccf8 时，两侧仍剩 4 条路径，说明这个修法只去掉后续冗余认证，尚未消除首次读取选择式的大图化简。 [结构证明对照](../../output/crypto-r2-20261201/runs/r2-index-effect) · [回植对照](../../output/crypto-r2-20261201/runs/r2-historic-index-proof)

| 120 秒档 | 节点 | d995a40c | 21ab5b20 |
| --- | --- | --- | --- |
| VAESKF1_VI | 本机 | 到限，0 条未完成，manifest partial | 到限，39 条未完成 |
| VAESKF2_VI | 4090 | 到限，2 条未完成 | 到限，24 条未完成 |
| VAESEM | 本机 | 到限，3 条未完成 | 到限，3 条未完成 |
| VSHA2MS_VV | 4090 | 78.05 秒完整交付 | 到限，22 条未完成 |
| ZVKSHA2TYPE | 本机 | 到限，0 条未完成，manifest partial | 到限，36 条未完成 |

五项执行错误均为 0。120 秒目标为 0/5，保留同机 300 秒补测来区分历史版在本轮共享负载下的完整耗时。 [120 秒逐项终态](../../output/crypto-r2-20261201/runs/r2-accept)

| 保护项 | 同机基线 → 候选 | 窗口进度 |
| --- | --- | --- |
| VAESDM | 608.97 → 605.68 秒，均到限 | 未完成 25 → 20，两侧执行错误 0 |
| RIVVTYPE | 97.89 → 105.74 秒 | 两侧完整，候选本轮慢 7.85 秒 |
| MVVMATYPE | 69.41 → 54.32 秒 | 两侧完整 |
| 冻结 SD | 607.53 → 613.06 秒，均到限 | 两侧进入 4 片，vmem_write_addr@106 各成功 3 次，第四片入口 320.70 → 321.45 秒 |
| 冻结 LOAD | 605.42 → 605.54 秒，均到限 | 两侧进入 3 片，vmem_read_addr@149 各成功 2 次，第三片入口 373.79 → 375.69 秒 |

冻结组均为零执行错误及 1 条未完成，实际比较的是窗口进度。进片时间取该事件前最近的带墙钟事件。 [600 秒与保护项证据](../../output/crypto-r2-20261201/runs/r2-protect)

正式 Makefile 全矩阵的 2,232 格与 93ea3c22 逐格同态，2,056 PASS、148 XFAIL、28 FAIL。硬失败仍为 assertion-with-normal-join 12 格、formatted-string-predicate 12 格和 early-return-guarded-reference-format 的 4 格。缺省并发库单测 1,634 通过、28 忽略、按约定过滤 3 项，集成与 3 项文档测试也通过。 [全矩阵](../../output/crypto-r2-20261201/runs/validate-read-index/matrix/results.json.gz) · [逐格状态比较](../../output/crypto-r2-20261201/runs/validate-read-index/matrix/comparison.json) · [库日志](../../output/crypto-r2-20261201/runs/validate-read-index/library/library.log.gz)

### 同机 300 秒补测与其它试验

| clause | d995a40c | 21ab5b20 |
| --- | ---: | ---: |
| VAESKF1_VI | 70.78 秒完整 | 265.31 秒完整 |
| VAESKF2_VI | 131.00 秒完整 | 298.81 秒完整 |
| VAESEM | 122.90 秒完整 | 313.25 秒到限，22 条未完成 |
| VSHA2MS_VV | 83.51 秒完整 | 150.43 秒完整 |
| ZVKSHA2TYPE | 74.43 秒完整 | 301.19 秒完整 |

五组均在同机上用 T32 同时起跑，程序限时 300 秒，外限 345 秒。完整项均有 checked DAG、零执行错误及零未完成路径。候选在完成的四项仍慢约 1.8 至 4.0 倍。RIVVTYPE 120 秒保护项补跑两边都到限，均登记 0 条未完成，manifest 均仍为 partial。前一轮双方完整的 +7.85 秒仍是可比较记录。 [300 秒配对](../../output/crypto-r2-20261201/runs/r2-relative) · [RIVVTYPE 补跑](../../output/crypto-r2-20261201/runs/r2-protect-repeat)

- 试过只压缩零轮守卫，让正轮数保留原析取。VAESKF1_VI、VAESEM 进展相同，VSHA2MS_VV 未完成 16 → 22，均到限。对普通向量读取和位区间更新再用结构上界，SHA 的普通范围义务从 1,190 减到 487，但两侧仍各剩 22 条。按有限域缩短普通向量选择也未改善窗口进展。这些试验留在输出目录。 [零轮守卫](../../output/crypto-r2-20261201/runs/r2-zero-only) · [范围义务](../../output/crypto-r2-20261201/runs/r2-range) · [向量选择](../../output/crypto-r2-20261201/runs/r2-vector-domain)
- 从各寄存器的前序写回识别出相同写入值后，纯结构比较在前 64 次尝试中证成 0 次读写同址。增加只含下标关系、有资源上限的独立求解后，45 秒样本证成 49/64，新增查询累计 10.44 秒。120 秒档回植版仍剩 4 条，父提交 c622a7df 同机用 68.76 秒完成。继续测试把整组按下标写回移出读选择式，利用等价条件保留不同下标的值。 [纯结构识别](../../output/crypto-r2-20261201/runs/r2-historic-forward) · [45 秒有界证明确认](../../output/crypto-r2-20261201/runs/r2-historic-forward-proved) · [120 秒回植](../../output/crypto-r2-20261201/runs/r2-historic-forward-full)

### tests-fix56 变基

两项候选已重放到 isarch 82823b60，提交为 3f1359a9、721bdbb1。与基线相较只修改执行器和 Rust 单测，场景没有旧的 ordered_memory_events 或 expect_native_checks 字段。矩阵使用 tests-fix56 的多重集合、逐字节写序、必需形状文件和 report_native_checks 判据。参考矩阵来自 tests-fix56 私有头，其源码树与 82823b60 完全相同，共 2,280 格。会话切换取消了首次提交的三个验证项和一组历史探针，已用同一批次在用户服务内重启，保留此前成功结果。 [新验证批次](../../output/crypto-r2-20261201/runs/batch-final-start.json) · [tests-fix56 基线](result-tests-fix56.md)

整组条件移出读取选择式的历史探针命中 1–20 层连续写回。在 4090 上，c622a7df 用 66.54 秒完整交付，f676 回植候选仍到限并剩 4 条。该变换只作为历史探针。 [同机终态](../../output/crypto-r2-20261201/runs/r2-historic-factor)

82823b60 只改变回归运行器和场景等测试内容，执行器、库及冻结配置的源码相同。721bdbb1 的 isarch release 重建成功，产物与 21ab5b20 逐字节相同，旧版运行证据仍适用。补跑关闭诊断的 120 秒对照时，4090 的 VAESKF1_VI 为历史版 64.53 秒完整、候选 121.96 秒到限剩 17 条。最早的安静对照包装器在移除诊断环境变量时覆盖了结果的 name 字段，已修正。旧记录可用目录和实际二进制参数区分两侧。 [release 构建](../../output/crypto-r2-20261201/runs/build/tests56/build.log.gz) · [关闭诊断的对照](../../output/crypto-r2-20261201/runs/r2-tests56-quiet)

16:34 的调度 driver 在等待矩阵客户端退出 40 秒后超时，触发整批取消。矩阵工具的构建已完成，首轮库命令在构建锁等待中耗尽外限。随后拆开调度会话，仍遇到 controller 启动或连接超时。改用独立用户服务在本工作树运行正式 Makefile 和缺省并发库命令。实际观察到 /data1 I/O 等待高，矩阵连续四分钟只处理约 20 个场景，将场景临时产物放到任务独占的内存盘目录。结果压缩保存于原工作树，Cargo target 仍只有工作树内一份。 [调度器错误与终态](../../output/crypto-r2-20261201/runs/scheduler-final.log) · [重跑日志](../../output/crypto-r2-20261201/runs/direct-tests56)

721bdbb1 按新判据跑完 **190 个场景、2,280 格**。2,104 PASS、148 XFAIL、28 FAIL，逐格状态与 82823b60 完全一致。硬失败仍为原有断言 12 格、字符串谓词 12 格、组合场景 4 格。本轮新增硬失败为 0。矩阵的临时目录已随服务清理。 [新版矩阵](../../output/crypto-r2-20261201/runs/validate-tests-fix56/matrix-ram/results.json.gz) · [基线差异](../../output/crypto-r2-20261201/runs/validate-tests-fix56/matrix-ram/comparison.json)

新版缺省并发库测试通过，1,634 通过、28 忽略、按约定过滤 3 项，集成测试与 3 项文档测试通过。格式检查与 Git 差异检查通过。 [库测试](../../output/crypto-r2-20261201/runs/direct-tests56/library-ram-round.log.gz)

最后将未化简的操作数限定在构造寄存器选择链时复用，随后正常交给消费者和求解器。历史同机探针两侧均到限，原版和候选均剩 4 条，实测 125.83 → 131.10 秒。保留补丁和日志供复核。 [最后一组历史探针](../../output/crypto-r2-20261201/runs/r2-direct-raw-mux)

**第二轮性能验收未通过。** 保留在 perf/crypto-regress50-20261201 上的 3f1359a9、721bdbb1 分别减少入口原生查询和寄存器读索引义务。入口计数下降约 23 至 28 倍，五项 120 秒档仍为 0/5，300 秒完成项也未追平同机 d995a40c。纯结构回放与局部读写优化均未解除 f676ccf8 的 4 条长尾。继续解决这一差距需要改变重复读写的表达方式，或降低每个轮数组内部的范围义务与错误臂反证成本，同时重测原路径语义和五项完整耗时。

本轮无新的配额写满迹象。09:00–09:20 的两次写入失败已在第一轮剔除并重建。第二轮的无效入口对照已由单独加锁构建的候选重跑，新版测试的调度超时也已复跑。所有任务用户服务已停止，调度器两节点预约均为 0。压缩探针、结果及补丁留在任务目录，临时历史工作树和本任务外置运行目录已清理，Cargo target 仅留任务工作树内一份。 [运行证据](../../output/crypto-r2-20261201/runs)
