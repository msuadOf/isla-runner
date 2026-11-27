# LOAD / STORE 入口实验：共享访存、地址分片与导出覆盖

**保留基线实现。** 合并有无符号入口可以省去一次访存推演。在对齐 Sv39 对照中，LH 和 LHU 分开共用 12.05 CPU 秒，合并用 6.48 CPU 秒；LW 和 LWU 从 12.33 降到 6.30 CPU 秒。但直接合并会丢一个合法编码的 corpus entry：同一地址上两条指令都触发页故障，原入口各导出一份，合并后只导出 LH。原来的 LHU 样本仍能被合并缓存接纳。[双胞胎计时][csv] · [交叉校验][cross]

**地址分片在 Bare 单页有数量级收益，Sv39 的最长根收益仍未证实。** Bare 单页 LD 整根 68.33 秒，11 片全都结束，最慢片 2.19 秒。Sv39 的 LD 对齐片 4.76 秒、跨页 `0xffc` 片 15.21 秒，但页内奇地址和跨页 `0xff9` 在 600 秒窗口结束时仍在途，SD 的 `0xff9` 也未完成。未取得简报目标负载上最长根缩短 10 倍的证据。独立进程的最长片耗时也不能当作单进程 T64 调度 11 片的总墙钟。[逐场数据][csv]

## 双胞胎是否真的重复读

对没有固定编码的 LOAD / STORE，先在每个编码检查点上枚举 SMT 谓词 `word[14:12] == k` 的八个取值。每个根恰好只接纳一个 funct3。LOAD 实测七个根依次是 LW、LH、LB、LWU、LHU、LBU、LD；STORE 四个根是 SD、SW、SH、SB。顺序仅描述本次记录。简报中的五个历史 LOAD 慢根及 LB/LBU 用时属于原长测配置。[LOAD 入口][load] · [STORE 入口][store] · [历史长测](result-late-roots-diagnosis.md)

`exec.rs` 先构造指令载荷，再运行 `encoding_paths` 的正向编码映射。映射以 `TaskState::new().for_validation()` 单独执行，成功检查点分别进入 `zexecute`。因此这里拆开的是执行前的合法编码域。LOAD 的第 14 位来自 `bool_bit(is_unsigned)`，有效守卫只允许宽度小于 XLEN 字节数的无符号读。冻结 IR 的 `rv64d.ir:292280–292293` 先以寄存器、偏移和宽度调用 `vmem_read`，读成功后才用符号位决定零扩展或符号扩展。STORE 只有宽度，没有这对入口。[Sail 映射与执行][sail] · [编码映射][enc] · [根调度][exec]

下表每格是**墙钟秒 / CPU 秒**。两种地址域都保持 Sv39。对齐组仅增加 `x6[2:0]=000`。读长时间点是数据访问到达 `sail_mem_read@78`，探针排除调用栈上含 `pt_walk` 的页表读。终点是全部入口任务及 ExecuteAs 延续返回。起点都在编码结束、入口交给执行器之前。未收尾时，墙钟给出入口至截止的下界，CPU 给出窗口消耗，包含终止收尾。双胞胎用真实回编逐一核对两个机器字，确认载荷仅差一个布尔值；仅在这两个已核对的固定操作数组合上让该布尔值自由，调度一个根。[观测补丁][patch] · [双根原映射][both-log]

| 指令 | 自由地址，首轮读长 | 自由地址，300 秒窗终点 | 对齐，首轮读长 | 对齐，整根结束 |
| --- | ---: | ---: | ---: | ---: |
| LH | 8.97 / 8.95 | >298.1 / 299.0 | 5.04 / 5.02 | 6.24 / 6.22 |
| LHU | 7.83 / 7.81 | >298.4 / 299.3 | 4.62 / 4.59 | 5.87 / 5.84 |
| LH+LHU | 8.06 / 8.04 | >298.4 / 299.2 | 5.32 / 5.26 | 6.55 / 6.48 |
| LW | 8.42 / 8.40 | >298.0 / 298.9 | 4.98 / 4.95 | 6.36 / 6.34 |
| LWU | 8.33 / 8.28 | >298.3 / 299.3 | 4.74 / 4.72 | 6.01 / 5.99 |
| LW+LWU | 9.90 / 9.87 | >298.0 / 299.0 | 5.06 / 5.04 | 6.33 / 6.30 |

在对齐组，合并后的首轮及整根耗时均接近单条指令。自由地址组的首轮读长也在同一数量级，六场均未在 300 秒内结束。CPU 为同一进程所有线程之和。共享机器负载会影响各场墙钟，表内保留实测差异。[运行参数及计时实现][run]

## 十一个地址分片

固定 `ld x7,0(x6)` 或 `sd x5,0(x6)`，所以本次有效虚拟地址就是完整的 64 位 `x6`。真实输入分片须使用 `X(rs1) + sign_extend(imm)`。设页内偏移为地址的低 12 位。对齐片取低三位 000，三个页内非对齐片分别取表中的低位模式并附加偏移 ≤ `0xff8`，最后七片分别固定一个跨页偏移。独立 Z3 对并集与整个地址域不等的公式返回 UNSAT，55 条片间交集均 UNSAT，11 片分别 SAT。这项证明同时适用于八字节读和写。[SMT 输入][smt] · [完整回答][smt-log]

冻结 IR 中 `sys_misaligned_allowed_within_exp=0`、`sys_misaligned_byte_by_byte=false`、`sys_misaligned_order_decreasing=false`。因此对齐、页内低三位 100、低两位 10、奇地址的计划拆分分别为 1×8、2×4、4×2、8×1 字节。跨页从哪个子访问开始也由具体偏移唯一确定。实际遇到异常时可以提前返回。页翻译、TLB、物理访问检查和守卫合并仍随符号前态变化。[拆分及访问顺序][vmem]

每格是**入口至整根结束的墙钟秒**，来自 120 秒短窗，`>` 表示到限仍在途。Bare 列另外限定了一个物理 DRAM 页内的起始地址，所有 4096 个起始偏移仍然可取，末尾七个仍可跨页。按片分别测量，不含排队和各进程的 IR 初始化。[每片 CPU、窗口及回边数][csv]

| 起始地址 | Sv39 LD | Sv39 SD | Bare 单页 LD | Bare 单页 SD |
| --- | ---: | ---: | ---: | ---: |
| 整根 | >117.9 | >117.2 | 68.33 | >118.8 |
| 对齐 | 4.76 | 5.08 | 2.19 | 2.55 |
| 页内，低三位 100 | 15.26 | 29.53 | 0.14 | 0.13 |
| 页内，低两位 10 | 100.66 | >118.3 | 0.37 | 0.20 |
| 页内，奇地址 | >118.8 | >118.9 | 0.29 | 0.31 |
| 跨页，`0xff9` | >118.6 | >118.6 | 0.25 | 0.25 |
| 跨页，`0xffa` | 109.13 | >118.3 | 0.20 | 0.16 |
| 跨页，`0xffb` | >118.8 | >118.3 | 0.47 | 0.24 |
| 跨页，`0xffc` | 15.21 | 19.59 | 0.19 | 0.12 |
| 跨页，`0xffd` | >118.6 | >118.3 | 0.32 | 0.25 |
| 跨页，`0xffe` | 103.66 | >118.7 | 0.22 | 0.17 |
| 跨页，`0xfff` | >118.9 | >118.5 | 0.25 | 0.24 |

单进程整根对比独立进程最慢片，Bare 的 LD 墙钟比为 31.2，SD 在 118.80 秒仍未完成，墙钟比下界为 46.5。Bare 单页 LD 各片合计 4.88 CPU 秒，整根 93.80 CPU 秒。SD 各片合计 4.62 CPU 秒，最慢 2.55 墙钟秒。此组去掉了页表遍历，限定了起始物理页，适合定位拆分循环本身的成本。

Sv39 的 300 秒和 600 秒对照均保留符号页表。600 秒场中，LD 整根还没有记录循环回边，页内奇地址和跨页 `0xff9` 两片各记录了 7 次，均未返回终态。LD 整根、奇地址片、`0xff9` 片的窗口 CPU 分别为 599.65、600.04、598.83 秒，平均各约 1 核；SD 整根与 `0xff9` 片分别为 1276.35、640.96 秒，约 2.14 和 1.07 核。该数据衡量单个选定入口的进度，无法推出完整 LOAD / STORE 并行后的核利用率或最长根加速比。[600 秒原始记录][long] · [汇总][csv]

## 为什么合并后会少一个 testcase 输入

固定 Supervisor、Sv39、`x6=0x0000008000000000`。这是非规范 Sv39 虚拟地址，LH 和 LHU 都返回相同的 `E_Load_Page_Fault`，在检查数据读长前就返回。使用同一布尔符号、同一配置和同一二进制，仅改变是否合并两个合法编码检查点。两次均完整发布 schema 7 二进制缓存。

| 检查 | 保留两个编码根 | 合并一个编码根 |
| --- | ---: | ---: |
| 缓存正常终态 / 执行错误叶 | 2 / 0 | 1 / 0 |
| Rust isarch 按 `class_cap=1` 导出的 corpus entry | 2，LH 与 LHU | 1，LH |
| 实际守卫类（各自守卫向量均为空） | 2 个不同路径签名 | 1 个路径签名 |
| 各自的 `--check-samples` | 2/2 接纳，后态一致 | 1/1 接纳，后态一致 |
| 用合并缓存复核原来的两份样本 | — | 2/2 接纳，后态一致 |

直接读取每份 Sample 的 `pre_registers["$instruction"]` 核对符号位。异常路径没有执行 `extend_value`，因此没有新的符号位守卫能把 LH 和 LHU 分成两类。`with_path_root` 原本为两个入口赋予不同签名；合并后，按路径签名与守卫向量取一个代表，只导出 LH。读回器及 judge 均能保留原 LHU 的语义，常规 corpus 导出已经失去生成这个 LHU testcase 的输入。这个反例足以否决直接合并入口。[原 corpus 类目录][both-map] · [合并类目录][pair-map] · [原样本检查][both-check] · [合并样本检查][pair-check] · [交叉校验][cross]

单独运行旧的 `solve-state` 用例输出，两种入口均生成 LH（`0x00031383`）和 LHU（`0x00035383`），各一条。旧 `gen` 在终态再次运行编码映射，所以这条路径上保留了两个机器字。对该输入，已实际复现的覆盖损失发生在 Rust isarch 的 corpus 导出。这里核对到用例 JSON 的具体编码，未运行 DUT。[原入口 gen][gen-before] · [合并入口 gen][gen-after]

## 实施边界和复现

- 指定 Isla 分支 `perf/entry-split-20261125`，基线 `e900dacf`。沿用冻结 RV64D IR、官方 Z3 `d6c9b4fbb`、参考脚本的 T64 和求解选项，在本机运行，不绑定 CPU。导出缓存的 manifest 记录的 IR SHA-256 是 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。[冻结参数][argv] · [来源与缓存][manifest]
- Sv39 从 `scenario-B-retry.toml` 派生。PMP 条目总数从 64 调到 0、可用数从 32 调到 0，移除针对这些条目的 64 条 NA4 断言；固定 Supervisor、MPRV=0、satp.MODE=8，ASID、PPN 与所有地址位仍为符号。保留九段 PMA、原内存模型和合并策略。双胞胎固定 rs1=x6、rd=x7、imm=0；SD 固定 rs2=x5。Bare 单页另固定 Machine、satp=0 及起始地址高 52 位，起始页为 `0x80000000`。[派生规则][config] · [实际运行脚本][run]
- 先以旧日志确认计时验收脚本报红，再构建观测版；对齐 LH/LHU 与 LW/LWU 两次合并日志均通过同一检查。构建命令为 `CARGO_PROFILE_RELEASE_DEBUG=0 cargo build --offline --locked --release --features smt-thread-interrupt --bin isarch -j 12`。观测代码已格式化，保存为可逆补丁后从源码树移除。没有新增产品开关。[红测][red] · [检查脚本][check-script] · [补丁][patch]
- 配置预跑 30/45、90/105 秒，正式短测 120/135 秒，长片依次放宽至 300/315、600/615 秒（程序预算 / 外限）；保留参考命令的逐路径 3600 秒配置。计时场在执行器发出结束戳后就终止进程，退出信号与缓存发布分开记录。对完整缓存的校验场则等待发布。最初 120 秒的读回受阶段日志同步写盘影响而到限；复验只把阶段日志暂存在 memfd，进程退出后写回，缓存与样本仍直接写盘。最终结果以完整认证和校验报告为准。[认证脚本][cert] · [每场证据][artifacts]
- `SolveBatch` 目前按批顺序调用执行器；删除单批断言不能使 11 片并行。schema 7 的读回器要求每种编码各有且仅有一份固定名的 segments 和 paths 文件，两者都绑定同一批次。现有发布器在全部终态上用一个 `TracePlan` 分配段号、统一校验并最后发布 manifest。各片独立写多个 bin 文件后直接追加 manifest 会被旧读回器拒绝。若继续试验，可让并行片共用初态声明，在发布时统一编号、汇总为旧格式的两份文件。若要求每片独立文件直接列在 manifest，则需要格式决策。[单批与串行调度][exec] · [读回约束][reader] · [发布器][writer]
- 本轮保留实验补丁和证据，没有把入口合并或调度改动留在产品源码中。继续做语义等价的双胞胎合并，需要在导出时恢复两个原编码域的代表，并同时复核提前返回和成功写回；地址分片可以独立评估。简报中随正式实现触发的两套 Rust 回归、Sail I1–I6、MRET、区域臂组及完整配置的 600 秒改前/改后对照未启动。工作树未提交，根仓 `STATUS.md` 未修改。

[csv]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/measurements.csv
[cross]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/cross/check.json
[load]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/sv39/LOAD/raw.log
[store]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/sv39/STORE/raw.log
[patch]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/observer.patch
[both-log]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HBOTH/raw.log
[run]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/run.py
[smt]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/partition.smt2
[smt-log]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/partition.log
[long]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/sv39-600
[both-map]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HBOTH/cert-export/corpus/seed-map.json
[pair-map]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HPAIR/cert-export/corpus/seed-map.json
[both-check]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HBOTH/cert-check/check.json
[pair-check]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HPAIR/cert-check/check.json
[manifest]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HBOTH/cache/LOAD/manifest.json
[red]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/observer-red.log
[check-script]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/check-probe.py
[cert]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/certify.py
[artifacts]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/.
[gen-before]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HBOTH/gen-result/output/rv64_zLOAD.json
[gen-after]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split/noncanonical/HPAIR/gen-result/output/rv64_zLOAD.json
[reader]: ../../../../../.worktree/isla-entry-split-20261125/src/isarch/path_cache.rs#L812
[writer]: ../../../../../.worktree/isla-entry-split-20261125/src/isarch/path_cache/publish.rs#L157
[enc]: ../../../../../.worktree/isla-entry-split-20261125/src/isarch/encoding.rs#L121
[exec]: ../../../../../.worktree/isla-entry-split-20261125/src/isarch/exec.rs#L1540
[sail]: ../../../../../sail-riscv/model/extensions/I/base_insts.sail#L271
[vmem]: ../../../../../sail-riscv/model/sys/vmem_utils.sail#L82
[argv]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/argv.json
[config]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/merge-32028a56/make-short-config.py

## 产品实现

**两对 LOAD 已各自共享一次访存，提前页故障仍导出两个原机器字。Bare 单页 LD、SD 的探索分别快 27.3 倍和 84.7 倍。完整符号前态下出现退化：600 秒内，LOAD、STORE 的 CPU 分别增至基线的 2.86、3.97 倍，已检查终态从 4、3 个都降到 0。** 缩小 Sv39 的 LD、SD 分别完成 6/11、4/11 片，最长片的完整耗时仍未知。

本节的交付版本为独立工作树内的 `e900dacf` 加未提交修改，产品二进制 Build ID 为 `96a861e8b5336441e58990a46fe2e74f84ef5b31`。前文的“保留基线”对应第一轮直接合并的实验。`perf/candidate-*` 和 `perf/final-*` 对应两个中间构建，本节产品数值来自 `perf/product-*`。对照基线从干净的 `e900dacf` 单独构建。

### 入口和外部契约

- **共享读和恢复位置。** 从真实编码映射的检查点中识别 LH/LHU、LW/LWU。将各自守卫和机器字表达式投影到共同初态，分别固定符号位，证明操作数的可行域相同、两个机器字只差第 14 位。符号位在访存期间保持自由，读返回后、执行扩展前恢复各自的签名和约束。共享阶段的分叉同步推进两个旧签名；提前结束的路径按仍可满足的符号位恢复。证不出等价时沿用原入口。LD 和 STORE 没有可配对的无符号编码。[入口识别][prod-entry] · [恢复与收集][prod-exec]
- **地址和调度。** 仅用前态已有的寄存器绑定计算 64 位有效地址 `X(rs1) + sign_extend(imm12)`，x0 恒为零。2、4、8 字节分别有 3、6、11 个规范分片。以八字节为例，对齐一片、页内非对齐三片、跨页七片。官方 Z3 对三个宽度分别证明并集覆盖全域、每片可满足，3、15、55 对交集均不可满足。已受前态限制时剔除不可满足的片；若只有一片可行，沿用旧签名和原检查点，避免把恒真的地址约束加入后续求解。一个外层求解批的所有片共用初态、线程池和收集器。有限选样配额或控制流预算保留旧入口，避免改变按签名选样和扣除预算的结果。[分片实现][prod-shards] · [独立 SMT 证明][prod-proof]
- **缓存发布。** 现有发布器已能将一批内各终态的父链纳入同一张 `TracePlan`。调整任务的创建和收集位置后，每种编码格式仍各写一份 segments 和 paths，最后发布一份 manifest。显式配置的多批可有不同 Target 前态，继续要求每份缓存只关联一个外层批；违反时由 CLI 报错并返回失败。未新增开关，schema 版本和读回格式保持 7。[发布代码][writer] · [读回器][reader] · [兼容性验收][prod-cache]

### 提前返回、成功写回与 gen

以同一冻结 RV64D 的执行体为准，夹具只收窄正向编码映射中的操作数取值，使两个编码都真实可行。非规范地址 `0x0000008000000000` 使 LH/LHU 和 LW/LWU 都触发页故障。每组只派发一个标有共享编码的任务，仍从空守卫向量下的两个旧路径签名各导出一个 corpus entry。半字为 `0x00031383`、`0x00035383`，字为 `0x00032383`、`0x00036383`。Bare 成功写回时也逐类相同。将读取值的最高位置 1 后，LH/LW 的 x7 分别为 `0xffffffffffff8000`、`0xffffffff80000000`，LHU/LWU 分别为 `0x8000`、`0x80000000`。固定地址 SD 仍为一个旧签名，写回八个字节。五组均核对了 `seed-map.json`、实际机器字、逐样本双向 judge 和旧 `gen` 的输出。[功能验收和夹具][prod-qa]

此前两个中间版本分别暴露了统计器把恢复编码当成 Sail 分叉、模型识别未处理断言改写的问题。前者已区分续执行和真实分叉，后者验证原生断言处理块的控制流后才允许共享。功能验收同时检查实际 `ENTRY_TASK` 和输出，两份样本也可能来自两个独立入口。[中间版本和最终验收][prod-qa]

### 对齐 Sv39 的双胞胎 CPU

冻结执行体中，原来耗时长的 LH、LHU、LW、LWU、LD 五个编码域只需三个独立访存前缀。LB 和 LBU 仍各自执行。下表是对齐 Sv39 的实测秒数，单根取有符号指令，同场旧双根及产品共享根均覆盖两种编码。旧双根和共享根均产生 4 个终态。执行路径 CPU 在同一任务中取终态累计 CPU 最大值，避免多算共用前缀；整进程 CPU 另计所有线程、编码规划、认证和缓存发布。[产品与对齐基线][prod-cpu]

| CPU 口径 | LH 单根 | LH/LHU 旧双根 | LH/LHU 产品 | LW 单根 | LW/LWU 旧双根 | LW/LWU 产品 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 执行路径 CPU 秒 | 5.80 | 8.23 | 7.05 | 4.99 | 7.14 | 5.26 |
| 整进程 CPU 秒 | 8.02 | 11.75 | 11.30 | 7.27 | 10.57 | 10.01 |
| 探索墙钟秒 | 6.28 | 6.30 | 7.86 | 5.45 | 5.66 | 6.08 |

按执行路径 CPU，半字和字的共享根是单条的 1.22、1.05 倍，比旧双根分别节省 14%、26%。整进程 CPU 节省约 4%、5%。此前构建在重负载窗口和单独对照窗口的测量也有差异，同一构建的 LH/LHU 路径 CPU 从 7.25 秒到 5.04 秒。机器共享、缓存同步写盘，保留各组原始数值；这些结果支持共用一次读，未得到整进程 CPU 减半的结果。[前一构建的两组对照][prod-qa]

### 分片后的 corpus 类

固定 Bare 单页 LD 和 SD 各做了一次新旧缓存交叉读回。两种指令各从旧整根导出 5 个 corpus entry，新入口各导出 12 个。新样本在新旧缓存均为 12/12 接纳且后态一致，旧样本在新缓存为 5/5。逐个样本投回旧缓存后，命中的签名与守卫向量集合恰好是原来的 5 类。新增的七个代表来自七个跨页偏移。双格式发布各有 25 个段、11 条终态，共用的第 2 号段有 11 个子段，旧二进制通过 `--path-cache-crosscheck`。[LD 类映射][prod-class-ld] · [SD 类映射][prod-class-sd] · [发布和交叉接纳记录][prod-cache]

### 单进程 T64 的性能与完整性

在本机使用冻结 RV64D、官方 Z3 `d6c9b4fbb`。大场复用完整 `scenario-B-retry.toml`，自由选取指令操作数和前态。每场探索进程的程序预算为 600 秒，外限 615 秒，逐路径限时沿用 3600 秒。平均核数为所有线程的 CPU 秒除以总墙钟秒。共享机负载、尤其是阶段日志同步写盘，会影响总墙钟。[运行脚本和参数][prod-run] · [逐场汇总][prod-summary]

| 完整前态指标 | LOAD 基线 | LOAD 产品 | STORE 基线 | STORE 产品 |
| --- | ---: | ---: | ---: | ---: |
| 物理入口 | 7 | 22 | 4 | 21 |
| 成功区域根 | 47 | 88 | 30 | 110 |
| 已检查终态 | 4 | 0 | 3 | 0 |
| CPU 秒 | 4,346.55 | 12,411.09 | 3,015.15 | 11,982.65 |
| 平均核数 | 7.23 | 20.57 | 5.02 | 19.81 |
| 峰值 RSS（GiB） | 10.64 | 21.53 | 6.22 | 21.83 |
| 总墙钟秒 | 601.53 | 603.26 | 600.93 | 604.88 |

完整前态四场都到时间上限，没有 manifest。表中的区域根只表示某个 IR 区域完成一次合并，一个指令入口可经过许多次。产品 LOAD 的 22 个任务来自半字共享读 3 片、字共享读 6 片、LD 11 片及两个字节读，STORE 为 1+3+6+11 片。分片在地址翻译前入队，`translateAddrWithPBMT@13` 成功次数由 7、4 增至 22、21。每片在进入非对齐循环前先重复执行翻译与 PMP；投入的核数增加，窗口内的整条指令进度反而下降。此处按简报保留原生分片调度，并记录这个代价。[产品 LOAD 明细][prod-full-ld] · [产品 STORE 明细][prod-full-sd]

| Bare 单页，整根 → 同进程 11 片 | LD | SD |
| --- | ---: | ---: |
| 探索墙钟秒 | 65.96 → 2.41 | 194.07 → 2.29 |
| 含初始化和缓存发布的总墙钟秒 | 119.03 → 44.70 | 243.10 → 43.70 |
| 全进程 CPU 秒 | 91.26 → 7.20 | 279.52 → 6.84 |
| 完整片数 | 11/11 | 11/11 |

两个产品 Bare 场均退出 0 并发布完整 schema 7。前一中间版本的两场总墙钟分别为 59.38、59.40 秒，首版均为 221.65 秒；三轮候选的探索均在约 2.2–2.4 秒内结束。在这台共享机上，探索提速和包含发布的整场提速应分别使用。[产品 LD][prod-bare-ld] · [产品 SD][prod-bare-sd] · [前两轮同配置][prod-perf]

### Sv39 未完成的分片

固定 Supervisor、Sv39 和访存指令，PMP 条目数降到 0，地址、ASID、PPN、页表保留符号。600 秒内，基线 LD、SD 分别有 0、9 个已检查终态，产品分别有 6、37 个。两组均未发布完整 DAG。下表按每个入口所有返回分支的份额求和，1 表示该片全部返回。[产品 LD 分片][prod-sv-ld] · [产品 SD 分片][prod-sv-sd]

| 起始地址 | LD 返回份额 | SD 返回份额 |
| --- | ---: | ---: |
| 对齐 | 1 | 1 |
| 页内低三位 100 | 1 | 1 |
| 页内低两位 10 | 1 | 7/8 |
| 页内奇地址 | 0 | 7/8 |
| 跨页 0xff9 | 0 | 7/8 |
| 跨页 0xffa | 1 | 1 |
| 跨页 0xffb | 0 | 7/8 |
| 跨页 0xffc | 1 | 1 |
| 跨页 0xffd | 0 | 15/16 |
| 跨页 0xffe | 1 | 7/8 |
| 跨页 0xfff | 0 | 15/16 |

LD 页内奇地址和四个跨页奇偏移的最后登记点均在八次单字节访问的出口合并，记录 130,315 步。SD 返回了部分终态，未完成片的剩余分支仍跨过时间上限。[逐片位置][prod-sv-ld] · [前两版的观测][prod-perf]

进一步在同一原片上做 T32、30/45 秒及 120/135 秒对照。仅固定根页表 PPN 低位或将整个 PPN 固定在可读 RAM，LD 五个长片仍受出口合并限制。将页内奇地址、`0xff9` 的 `x6[17:12]` 固定为 0 后，SD 分别在 63.67、64.34 秒完成；另外三个跨页奇偏移仍到限。六位同时进入 TLB 槽和最低层 PTE 索引，结果只覆盖槽值 0。根 PPN 固定到 PMA 拒绝区可在约 3 秒完成故障路径。Sv39 初始页表级别恒为 2，实际叶级别在读取 PTE 后才确定，因此未把页表级别或某个 VPN 值写成新的入口限制。[二次切分的逐场输入和结果][prod-perf]


### 回归、版本与交付

产品版按 TDD 复现了提前返回丢编码、入口签名、地址域分片、单片复用原检查点、有限预算保留原入口等问题。模型或预算不满足条件、`--no-smt` 模式、非 RV64 入口均保留原执行方式。库测试还覆盖符号位只剩单一取值时剔除不可达的一支，以及兄弟片局部同号符号的缓存读回。[红测与黑盒命令][prod-qa] · [预算红测][prod-red] · [预算绿测][prod-green] · [分片测试源码][prod-shards]

release 构建使用 `--offline --locked --features smt-thread-interrupt`。最终回归中，`isla-lib` 1,430 项通过，25 项按原配置忽略，依简报跳过 1 项已知 `i128_to_i64`；`isla` 库 312 项、`isarch` 26 项通过，集成测试和文档测试通过。Sail I1–I6 的三个模式共 18/18 通过，MRET 生成 2 条用例，区域臂组 29 项通过、1 项忽略。`cargo fmt --all -- --check` 与 `git diff --check` 通过。代码保存在指定工作树，未提交，未改根仓 `STATUS.md`。[最终回归目录][prod-reg] · [构建记录][prod-build]

[prod-entry]: ../../../../../.worktree/isla-entry-split-20261125/src/isarch/exec/entry.rs
[prod-exec]: ../../../../../.worktree/isla-entry-split-20261125/src/isarch/exec.rs
[prod-shards]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/address_shards.rs
[prod-proof]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/shards/proof-official-summary.txt
[prod-cache]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/cache/result.md
[prod-class-ld]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/cache/product/classes/LD/class-map.json
[prod-class-sd]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/cache/product/classes/SD/class-map.json
[prod-perf]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/report.md
[prod-qa]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/qa/README.md
[prod-cpu]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/qa/product-aligned-comparison.json
[prod-run]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-run.sh
[prod-summary]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-summary.log
[prod-full-ld]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-full/LOAD/summary.json
[prod-full-sd]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-full/STORE/summary.json
[prod-bare-ld]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-bare/LD/summary.json
[prod-bare-sd]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-bare/SD/summary.json
[prod-sv-ld]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-sv39/LD/shards.tsv
[prod-sv-sd]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/perf/product-sv39/SD/shards.tsv
[prod-reg]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/qa/regression-product/
[prod-build]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/integration/single-shard-build.log
[prod-red]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/integration/budget-red.log
[prod-green]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-2/integration/budget-green.log

## 最终保留共享访存入口

**LH/LHU、LW/LWU 各共用一次访存，地址分片已从产品代码移除。** 在冻结 RV64D、自由操作数的入口短测中，LOAD 实际调度 5 个入口，其中 2 个共享；STORE 调度原有的 4 个编码入口。页故障和成功写回时，每对 LOAD 仍各导出两个机器字，路径签名、守卫向量和样本数逐类与基线一致。[入口计数][shared-count] · [逐场输出][shared-fixtures]

地址分片在 Bare 单页减少了拆解非对齐访问的耗时，但会让完整符号前态在每片上重做地址翻译和 PMP 检查。第二轮 T64、600 秒对照中，LOAD、STORE 的 CPU 分别增至基线的 2.86、3.97 倍，已检查终态从 4、3 个均降为 0。这组数据决定移除入口分片。第三轮只验证入口和语义，前述长场计时仍归属第二轮版本。[第二轮完整对照][prod-summary]

### 最终改动清单

| 位置 | 第三轮交付状态 |
| --- | --- |
| `src/isarch/exec.rs`、`src/isarch/exec/entry.rs` | 验证两种编码只差符号位且操作数可行域相同后，共享访存；每个计划入口直接提交一个任务。有限预算或无法证明配对时沿用原编码入口。删除按有效地址计算、筛选、并行提交分片的产品模块。 |
| `isla-lib/src/executor.rs`、`executor/frame.rs`、`executor/execution_limits.rs`、`executor/stats.rs` | 保留共享阶段的双签名递推、恢复两种编码的续执行和统计处理。恢复基线的入口签名算法，删除地址片编号和按片统计返回份额的日志。 |
| `isla-lib/src/smt.rs`、`isla-lib/src/ir/regions.rs` | 保留共享读所用的编码域证明、符号位可达性检查及 IR 操作数检查。提前终结时按可达的原编码身份收集。 |
| 缓存、配置和测试 | 恢复原有单批缓存约束。`src/isarch/path_cache*` 与基线一致，继续使用 schema 7。没有增加配置字段或开关。移除仅用于地址分片的规划、编号和兄弟片缓存测试，保留共享读的编码域、固定编码、有限预算、签名和可达性测试。 |

第二轮实验数据、二进制、SMT 证明和逐片记录均保留；原分片模块及其单测已归档，旧报告链接指向归档副本。[分片源码与单测][prod-shards] · [原兄弟片缓存测试][shared-archive] · [原始测试结果][prod-perf]

### 第三轮验证

受测版本为 Isla `e900dacf` 加本轮工作树改动，release Build ID 为 `8f19b26668cc2459ab5037f7ae1a3b7595ed6967`，Z3 为 `d6c9b4fbb`。[构建日志][shared-build]

- **入口与导出。** 同一计数检查先在第二轮日志得到 LOAD 22、STORE 21，本轮在本机 T64、30 秒预算／45 秒外限得到 5、4。Sv39 非规范地址页故障和 Bare 成功写回分别覆盖两对 LOAD，另用一组 SD 核对写回。五组共 9 个 corpus entry，新旧缓存双向 `--check-samples` 均接纳且后态一致；高位置 1 的四条 LOAD 样本通过符号／零扩展检查。旧 `gen` 每个预期机器字各输出一次。[旧版计数红测][shared-red] · [本轮计数][shared-count] · [语义验收日志][shared-blackbox]
- **回归。** `cargo fmt --all`、格式检查与 `git diff --check` 通过。`isla-lib` 单元测试 1,429 项通过、25 项既有忽略，按简报跳过已知的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，同包集成与文档测试通过。isarch 共享读规划及有限预算定向测试 3 项通过。Sail I1–I6 的 off、recursive、flat 三种模式 18/18 通过，`make solve-MRET` 生成 2 条用例。[Rust 全库][shared-lib] · [共享入口测试][shared-tests] · [Sail][shared-sail] · [MRET][shared-mret]

[shared-count]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/entries-green.log
[shared-fixtures]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/fixtures/
[shared-archive]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/sibling-shards-test.patch
[shared-build]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/build.log
[shared-red]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/entries-red.log
[shared-blackbox]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/fixtures.log
[shared-lib]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/isla-lib.log
[shared-tests]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/entry-tests.log
[shared-sail]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/sail/scenarios.md
[shared-mret]: ../../../../../.worktree/isla-entry-split-20261125/artifacts/entry-split-3/mret/output/rv64_zMRET.json
