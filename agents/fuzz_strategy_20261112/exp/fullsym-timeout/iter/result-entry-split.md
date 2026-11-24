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
