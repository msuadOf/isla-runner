# T2 研究报告：XiangShan 运行时反馈信号与 Sail 解空间取点引导

## 核心结论先行

1. **现成 `build/emu` 不重编就已内置两套高分辨率微架构信号，比结构型 RTL 覆盖更准且更快**：一是已编入硬件的 **22,593 个模块级 `[PERF ]` 计数器**（用 `-W <指令数>` 可在初始化后清零）；二是每拍写入 C++ 缓冲的 **27 类 Difftest 硬件探针包**（含默认未消费的 `L2TLB` 8 页表项扇区合并事件，0 重编可落盘，或仅花 **5 秒重链 C++** 在内存零开销提取）。相反，`--dump-db` / `--cst-file` 在当前镜像中是空函数桩，Verilator 行/翻转覆盖需重编 30 分钟且已被文献消融证伪。
2. **此前小实验 X3 看到“类内无区分度”是输入与采样偏差所致，不是硬件信号没用**：备份数据把访存基址锁死在 `x1=0x20000000`（页内偏移恒为 0，不跨任何硬件边界），且脚本按字典序全挑了 1GB/2MB 大页类（0 个 4KB 类，硬件天生不进最后一跳 `LLPTW`），外加 `MINH=1` 在异常进 M 态时有 5 拍关闸 vs 10–14 拍计数延迟的截断丢失。我们只读复核 X3 现存 57×2 份日志证实：`[PERF ]` 同输入重复一致性为 **100%（57/57 全同）**，且即便锁死虚地址，已有同守卫类样本因物理页号 `PPN` 不同触发不同的 L2 预取页表计数。
3. **反馈指导 Sail 解空间取点的核心抓手是“用微架构分叉给守卫类再分桶”**：Sail 的一个守卫类在硬件上并非单点——页内偏移跨越 8B/16B/64B/4KB 四道阈值、相邻 7 个兄弟叶 PTE 触发 8-PTE 扇区合并、`PPN` 落入不同物理内存属性（PMA）段，都会切换 RTL 状态机。把这些运行时微事件做成 `(守卫类, 微架构子桶)`，就能直接驱动 `isarch/fuzz/` 的权重调度、局部触发形态 A/B 取点、去重筛除与双指令组合。

---

## 1. XiangShan `emu` 运行时可采信号全景（源码核查）

我们对当前 `MinimalConfig` 镜像及源码做了逐项核对，按性价比排序如下：

| 信号类别 | 反映的硬件状态 | 采集方式与重编成本 | 单例额外成本与确定性 | 与 Sail 解空间位置的关系 |
| --- | --- | --- | --- | --- |
| **① 模块级 `[PERF ]` 统计**（[LogPerfEndpoint.sv](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/rtl/LogPerfEndpoint.sv)，22,593 项） | DTLB、PageCache 五级命中、`PTW`/`LLPTW`（含叶 PTE 物理超宽 `llptw_ppn_af`）、PMP、`LoadQueueReplay` 10 种重发原因、Sbuffer、ROB 冲刷 | **0 重编**。正常退出自动打印到 stderr；加 `-W <N>`（[emu.cpp](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/src/test/csrc/emu/emu.cpp#L506-L511)）在第 $N$ 条指令处硬件清零初始化计数；若平时想省 I/O 可传 `-e 0` 静默 | 打印约 2.5MB 文本（+30～80ms I/O；5 秒改 C++ 仅输出非零项可降至 <1ms）。**100% 确定性**（X3 57×2 次实测零波动） | **强相关**：直接响应页内偏移跨界、4KB vs 大页、扇区命中、`PPN` 越界/落入非缓存区 |
| **② Difftest 27 类 DPI-C 探针**（[difftest-state.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/generated-src/difftest-state.h#L397-L568)） | `l1tlb[7]`、**`l2tlb[2]`（含 8-PTE 扇区 `valididx[8]`）**、`refill[3]`、`store[3]`、`sbuffer[2]`、`lrsc`、`commit[16].nFused`、`trap`（注：无 Load 地址） | **0 重编**传 `--dump-difftrace=DIR`（支持 `--no-diff`）；或打开 [config.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/difftest/config/config.h#L119) / 写聚合钩子后**仅重链 C++（约 5 秒，<1GB 内存）** | 落盘每例数毫秒；C++ 内存聚合 **~0ms**。**100% 确定性** | **强相关**：`l2tlb.valididx[8]` 直接反映 Sail 未约束的同缓存行兄弟叶 PTE 状态；`store/sbuffer` 反映写合并与拆分 |
| **③ 架构 HPM 与私有控制 CSR**（[NewCSR.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/NewCSR/NewCSR.scala#L1394-L1462)、[CSRCustom.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/NewCSR/CSRCustom.scala#L17-L59)） | `mhpmcounter3..31` 覆盖前端 26、后端 59、访存 146、L2 16 项事件（PMP/PMA/StoreUnit 未接 HPM），支持 4 事件 `ADD(OPTYPE=4)` 求和（[MachineLevel.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/NewCSR/MachineLevel.scala#L846-L862)） | **0 重编**，骨架内 `csrr` 直读。**源码陷阱**：① `MINH=1` 按当前特权级门控（`MPRV` 不生效），且异常后 5 拍关闸，而事件树有 **10–14 拍 `RegNext` 延迟**，必截断异常前夕的 ROB/LSQ 脉冲；② [Sbuffer.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/sbuffer/Sbuffer.scala#L545-L546) 中 `smblockctl` 阈值已注释写死为 9，`HD_MISALIGN_*` 悬空，但 `slvpredctl(0x5C2)`、`srnctl.FUSION(0x5C4)` 真实有效 | 约 104 拍（**<1ms**），**100% 确定性**（修掉 `MINH` 截断需在 M 态入口先跑 16 个 `nop` 再读，且不用 `MINH` 瞬时关闸） | **强相关**（选对事件时）：如访存域 `#1+#9+#17`（Load 发射次数）在跨界拆分时直接翻倍，`#49..#57` 区分 9 类 Load 重发 |
| **④ 提交轨迹与净周期数**（`--dump-commit-trace`、`mcycle`） | 退休序列 `pc/inst/wen/dst/data/robIdx/lqIdx/sqIdx`、异常号及总拍数 | **0 重编**；注意 `--dump-commit-trace` **必须开 `--diff`**（`--no-diff` 跳过检查器不打印） | <5ms，**100% 确定性** | **中相关**：周期跳变反映 PTW 层数、跨页双查表与重发停顿；`lqIdx/sqIdx` 反映拆分数 |
| **⑤ Verilator 结构覆盖**（`EMU_COVERAGE=1` + `--dump-coverage`） | 全芯片 RTL 行覆盖与信号翻转（toggle） | 当前未编入（`VM_COVERAGE=0`）；开启需跑 `vtransform.py` 改 `.sv` 并重编 Verilator（**约 30 分钟，~40GB 内存**） | 仿真慢 1.3–2×，落盘 `.dat` 大；100% 确定性 | **弱相关**：初始化代码把全芯片常见翻转刷满，淹没单条被测指令的局部状态差异 |
| **⑥ `ChiselDB` / `Constantin` / 波形**（`--dump-db`、`--cst-file`、`--dump-wave`） | 数据库事务表 / 运行时常数改写 / 全信号波形 | **当前均不可用**：[chisel_db.cpp](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/chisel_db.cpp#L425-L440) 中 78 个写表函数全为空桩 `{}`，`VM_TRACE=0`；重开需 Chisel/Verilator 全量重编（**30–45 分钟，~38GB 内存**） | 波形慢 5–20×、每例数十 MB | 仅适合抓到 mismatch 后的离线单点排障，不适合在线反馈闭环 |

---

## 2. 反馈信号指导解空间取点的 4 个具体机制

源码核查表明，**同一个 Sail 守卫类内部**存在 4 组硬件分叉坐标：① 虚地址低位 `VA[11:0]` 的四道阈值（[NewLoadUnit.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala#L261-L320)：非对齐拆成 2 次微操作、跨 16B Bank、跨 64B 缓存行 `>0x38`、跨 4KB 页 `>0xFF8` 双查 DTLB）；② `VA[13:12]` VIPT 别名位；③ [L2TLB.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/cache/mmu/L2TLB.scala#L985-L1021) 一次取 64B（连续 8 个 4KB 叶 PTE）按相邻项权限/`PPN` 是否一致做扇区合并 `valididx[8]`；④ 各级 `PPN` 落入 `<0x8000_0000` 的非缓存/无权限 PMA 段（[SoC.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala#L59-L73)）。基于此，设计 4 个与 `isla/src/isarch/fuzz/` 直接咬合的机制：

### 机制 M1：把 `(守卫类, 微架构子桶)` 作为采样权重与饱和冷却依据
- **落点与衔接**：在 [campaign.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/campaign.rs#L400-L419) 保留精选硬件特征 `uarch_sig`（约 45 项 MMU/LSU `[PERF ]` 非零键哈希 + `l2tlb.valididx` 掩码），传入 [feedback.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/feedback.rs#L9-L94) 的 `CoverageFeedback`，把覆盖特征从单一 `ClassIdentity` 扩为 `(ClassIdentity, uarch_sig)`。在 `FeedbackScheduler` 中按“单位 `emu` 耗时产出的新微架构子桶数”给守卫类和类内 `corpus entry` 赋分；若某类连续 $\gamma=3$ 次取点未产生新 `uarch_sig`，执行饱和降权；若某类触发已知 mismatch 签名 `(instr, cause, diff_field)`，同步降权防止刷屏。
- **验证预算与判据**：跑 **1,500 例 `emu`** 对比“M1 调度 vs 现有均匀轮询”。**有用**：累计独立 `(ClassIdentity, uarch_sig)` 桶数高 $\ge 25\%$，或稀有硬件事件（如 `LoadQueueReplay`、`llptw_ppn_af`）首次检出例数提前 $\ge 1.5\times$；**没用**：总桶数增幅 $<10\%$。

### 机制 M2：新硬件行为触发局部深挖（形态 A 软偏好再取点 + 形态 B 定向邻近类）
- **落点与衔接**：先放开生成配置中锁死的 `x1=0x20000000`，让基址寄存器进入符号解空间。当某个 `mutant` 首次触发非平凡硬件信号（如 `replay_* > 0`、双发射 `s0_in_fire >= 2`、`llptw_ppn_af > 0` 或扇区部分合并 `1 <= popcnt(valididx) <= 7`），立即在 [mutator.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/mutator.rs#L48-L85) 调用 `PathMutator`（复用 `query(solver, &(class ∧ preferred))` 软约束接口，不破坏守卫类合法性）执行两步：① **形态 A 类内深挖**：保持当前 `guard_vector`，追加面向该硬件模块的边界软偏好（如触发 `LLPTW` 则偏好 `PPN` 贴近 `0x8000_0000`/48 位上限或同缓存行兄弟 PTE 异构；触发 LSU 则偏好 `VA[11:0] > 0xFF8`）取新解；② **形态 B 定向邻近类**：在 `Directory::neighbors` 中优先挑选翻转该硬件阶段对应守卫位（如 L0 权限/A/D/保留位）的汉明距离 1 邻类取解。
- **验证预算与判据**：跑 **800 例 `emu`** 对比“触发式软偏好 A+B vs 同类无偏随机 `sat.phase=random`”。**有用**：每百例触发的新重发原因/边界异常组合数 $\ge 2\times$；**没用**：软偏好与无偏随机产出的 `uarch_sig` 集合重合度 $>90\%$。

### 机制 M3：硬件行为去重与上 `emu` 前的等价投影筛除
- **落点与衔接**：分两级节省 `emu` 预算并净化 `corpus`：① **`emu` 后入库去重**：不同解点若产出的 `(ClassIdentity, uarch_sig)` 与已有 `corpus entry` 完全相同，`CoverageFeedback` 判 `potential=false`，绝不入库膨胀类内队列；② **上 `emu` 前投影筛除**：对已测过 $\ge 3$ 次的饱和守卫类，提取解点的硬件敏感投影键 `(VA[11:0] 跨越档位, VA[13:12], 各级 PPN 所属 PMA 区间, 扇区掩码)`；若新解点落在已饱和的同一投影格，且快速参考模型预跑无新 `(cause, tval)`，直接跳过 `emu`。
- **验证预算与判据**：抽 **600 例**本来会被投影筛掉的 `mutant` 强行上 `emu` 盲测。**有用**：筛除率 $\ge 50\%$ 且被筛样本的新 `uarch_sig` 率 $<2\%$、零新 mismatch；**没用**：被筛样本中仍有 $>5\%$ 触发新 `uarch_sig`（说明投影键漏掉了硬件敏感位，只保留入库去重、取消预筛）。

### 机制 M4：用微架构活跃角色指导双指令守卫类序列组合
- **落点与衔接**：单指令测不到乱序核最脆弱的跨指令竞争（Store-to-Load 转发失败、同扇区 PTW 读写冲突、指令融合）。根据单指令阶段采到的 `uarch_sig` 给守卫类打上微架构活跃角色标签（`PTW_Walk`、`Sbuffer_Write`、`Split_Replay`、`Trap_Flush`），优先采样未覆盖的跨类组合 $\tau = (\text{Class}_1, \text{Role}_1) \to (\text{Class}_2, \text{Role}_2)$，并在求解时加跨指令地址耦合软偏好（同物理地址测转发回滚 `stld_rollback`、同 `VPN[8:3]` 测 8-PTE 扇区命中、异 `VA[13:12]` 同物理页测 VIPT 别名）。
- **验证预算与判据**：跑 **1,000 例双指令 `emu`**（角色耦合配对 vs 随机双类拼接）。**有用**：`stld_rollback`、`replay_forward_fail`、`PTW_rwHarzad`、`nFused` 等跨指令微事件触发率高 $\ge 3\times$；**没用**：触发率无显著差异（$<1.2\times$）。

---

## 3. 不依赖 RTL 结构覆盖的 DUT 侧信号与潜力排序

完全绕开 Verilator 行/翻转覆盖，XiangShan 上可采的纯 DUT 信号按**带来新 bug 发现的概率**从高到低排序如下：

1. **MMU/LSU 局部决策与重发微事件向量（潜力最高）**：即 `[PERF ]` 中约 45 个关键计数器（`PageCache` 五级命中、`PTW/LLPTW` 内存请求与 `llptw_ppn_af`、PMP 拒绝、`LoadQueueReplay` 10 类重发、`sbuffer` 合并/冲刷）加 Difftest `L2TLBEvent.valididx[8]`。**理由**：它们直接刻画 Sail 语义层不存在的硬件拆包、缓存扇区合并与重发状态机，已知的叶 PTE 超宽 bug 正好直接点亮 `llptw_ppn_af`。
2. **扩展异常与投机写存足迹元组 `(trap_mode, cause, tval_rel, store_sbuffer_footprint)`（第 2）**：不仅看异常号，还编码 `tval` 与虚地址/页偏移的代数关系（例如跨页访问高半页出错时 `tval` 是填了页首地址还是基址 `VA`——香山历史上真出过非对齐 `sh` 填错 `mtval` 的 bug），并检查异常提交时 `DifftestStoreEvent` / `SbufferEvent` 是否残留未冲刷干净的脏写。
3. **提交轨迹微结构签名 `(nFused, lqIdx_span, sqIdx_span)`（第 3）**：从 `DifftestInstrCommit` 提取指令融合标记与队列跨度。**理由**：专门捕捉前端译码融合（香山曾出过 `LUI+Load` 同寄存器依赖融合算错地址 bug）和跨界双微操作退休边界。
4. **修复截断后的 HPM 组合向量与同类归一化周期离群值 `Δcycle`（第 4）**：适合零 I/O 在线快筛，但周期本身是汇总标量，发现某解点比同守卫类均值慢 $>3\sigma$ 时，需联动第 1 类细分事件定位是发生了额外 PTW 还是重发死循环。

---

## 4. 三个按价值排序的最小本地实验方案

备份目录 `/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/output/fuzz-step7` 与 `fuzz-step8` 现存 5,000 条认证 `corpus entry` 与 10,064 条硬件 `mutant`。合并后仅 Sv39 LOAD 就有 **144 个 4KB 叶页（`leaf_level=0`）守卫类各自拥有 $\ge 3$ 个不同具体输入**（7 个类有 8–9 个输入），立即可测：

1. **实验 E1（最高价值，约 600 例 `emu`，8 核约 5 分钟，零重编零求解）：复测 4KB 类的 `[PERF ]` 与无截断 HPM 分辨率**
   - **做法**：从备份 `sv39-load`（合并 `corpus-judged.jsonl` 与 `step7|8/mutants.jsonl`）筛出 `leaf_level=0` 或 `stop_level=0` 的前 120 个类（每类取 5 个现成输入，共 ~600 例），用 `-W <初始化指令数> --force-dump-result` 采集 `[PERF ]`，同时对比原 `MINH=1` 与“M 态入口插 16 个 `nop` 后读计数器”的 HPM。
   - **成功标准**：① `LLPTW` 非零率从 X3 的 `0%` 升至 $>80\%$；② $\ge 15\%$ 的守卫类在锁死 `VA` 下仍因 `PPN`/页表布局差异产生类内 `[PERF ]` 分裂；③ 异常类找回被 `MINH=1` 吞掉的 `rob_exception_num` / `TOTAL_FLUSH`。
   - **失败归因判定**：若跨类 MMU 状态（正常/各级缺页/访问异常）能精准区分，仅类内 `LoadUnit` 计数全同，**这是备份数据把 `x1` 锁死在 `0x20000000` 的实验局限（立刻进 E2），不是信号没用**；若连跨类页表行走深度都分不开，才是信号本身无效。
2. **实验 E2（次高价值，900 例 `emu`，约 8 分钟）：放开 `x1` 符号位，验证软偏好类内取点（机制 M2/M3）**
   - **做法**：从备份 `sv39-load/corpus-judged.jsonl` 选 30 个 4KB 守卫类，放开 `x1` 为符号寄存器，每类分别用“无偏随机 `sat.phase=random`”与“四阈值跨界 + 8-PTE 扇区异构 + `PPN` 贴近 `0x8000_0000` 软偏好”各求 15 个解（各 450 例），采 45 项 `[PERF ]` 与 `L2TLBEvent.valididx[8]`。
   - **成功标准**：软偏好组触发的独立 `(ClassIdentity, uarch_sig)` 桶数比无偏随机高 $\ge 2.5\times$，且实测观察到双微操作拆分（`s0_in_fire=2`）、跨页双查表与扇区部分合并（`1 <= popcnt(valididx) <= 7`）。
   - **失败归因判定**：先核对生成汇编中 `x1[11:0]` 与相邻页 PTE 是否确实随软偏好改变——若未变是求解掩码或汇编生成接错（设计问题）；若地址已跨 `0xFF8` 页界但硬件 DTLB/LSU 计数毫无变化，则判定该硬件信号无响应（信号没用）。
3. **实验 E3（第三价值，1,200 例 `emu`，约 10 分钟）：双指令跨守卫类耦合反馈（机制 M4）**
   - **做法**：从备份 `sv39-store` 与 `sv39-load` 的 `corpus-judged.jsonl` 各取 20 个高活跃 `corpus entry` 拼成双指令序列，对比“随机配对 600 例”与“同物理地址/同 8-PTE 扇区/VIPT 别名耦合 + 微架构转移桶调度 600 例”。
   - **成功标准**：耦合引导组激活的 `LoadQueueReplay`（转发失败/违例回滚/Bank 冲突）及 `PageCache` 扇区命中转移桶数是随机组的 $\ge 3\times$。
   - **失败归因判定**：检查提交轨迹中两指令的 `robIdx` 是否同窗并发（未被前一条异常或序列化指令隔断）；若已同窗并发但重发/冲突计数与随机组无异，则说明该跨类转移信号无实际增益。

---

## 5. 最相关的 7 篇文献与证据边界核查

从本目录 69 篇论文中筛选与“反馈如何指导生成/取点”证据最扎实的 7 篇（严格拆解混淆归因）：

1. **[Encarsia (2025)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt)（辅以 [2026 SoK](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_SoK_You_Find_What_You_Seek_Rethinking_Oracles_Guidance_and_Input_Generation_in_Hardware_Fuzzing.txt)）**：`[论文证据]` 固定生成器只开关覆盖反馈，在 Rocket（10/30）和 BOOM（15/30）注入 bug 上检出集合 **100% 相同**且开全局结构覆盖更慢；原因是 mux-toggle 丢失事件次序与协议上下文。
2. **[CPCRFuzz (2026)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_CPCRFuzz_Adaptive_Security-Critical_Path_and_Control-Register_Guided_Fuzzing_for_Processor_Vulnerability_Detection.txt)**：`[论文证据]` 只对静态筛选的前 20% 6 类安全谓词路径（含 PTW/PMP、原子保留、ROB 冲刷/重放）采反馈并绑定对应变异算子，固定变异器下检错快 **3.6–4.5×**；**把该路径集换成等大小随机路径后优势完全消失**，证实“按微架构关键谓词筛选信号”是有效根源。
3. **[DRVFuzz (2026)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_DRVFuzz_Data-Sensitive_RISC-V_CPU_Fuzzing.txt)**：`[论文证据]` 四变体严格解耦：关掉敏感操作数仅检出 8 个 bug $\to$ 开敏感操作数但无反馈检出 15 个 $\to$ 单指令敏感状态反馈检出 18 个 $\to$ **相邻双指令状态转移 $\tau_k = \sigma_k \to \sigma_{k+1}$ 检出全部 22 个 bug**（多出的 4 个全是多指令流水线交互污染 bug）。
4. **[FCovFuzz (2026)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_FCovFuzz_Enhancing_Processor_Fuzzing_via_Functional-Behavioral_Coverage_Guidance.txt)**：`[论文证据]` 摘要的“161.4×”混入了前置操作数构造与 Spike 逐指令预筛；在其固定原生成器的**纯反馈替换消融**中，ISA 功能行为桶真实检错加速为 **1.51×**，在香山检出 11 个 bug（含 `LUI-load` 融合 #B8），并证实规避已知 mismatch 签名可防浅层 bug 阻塞。
5. **[ModFuzz (2026)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_ModFuzz_Adaptive_Module-Level_Fuzzing_of_Processors.txt)**：`[论文证据]` 追踪单次模块激活并挑激活上游依赖模块的 `corpus entry`，使覆盖提升 **4.16×**（香山检出 3 个 `mtval`/访存异常 bug），但原文承认随机变异依然穿不透强约束的 `PTW` 模块。
6. **[ConFluxFuzz (2026)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_ConFluxFuzz_Control-Flow_Restructuring_and_Freshness-Decayed_Scheduling_for_Processor_Fuzzing_IEEE_Early_Access_Author_Version.txt)（及 [MABFuzz 2024](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2024_MABFuzz_Multi-Armed_Bandit_Algorithms_for_Fuzzing_Processors.txt)）**：`[论文证据]` 正交消融证实“单位仿真时间新状态效率 $\Delta C_i/T_i$ × 稀疏度自适应新鲜度衰减”独立提速覆盖收敛 **2.21×**、检错快 **1.33×**，根因签名过滤掉 **91–95%** 重复报错；MABFuzz 证实连续 $\gamma=3$ 次零增益饱和重置提速 **3–5.4×**。
7. **[FuSS (2025)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_FuSS_Coverage-Directed_Hardware_Fuzzing_with_Selective_Symbolic_Execution.txt) 与 [ProcessorFuzz (2023)](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2023_ProcessorFuzz_Processor_Fuzzing_with_Control_and_Status_Registers_Guidance_Published.txt)**：`[论文证据]` FuSS 在覆盖平台期抽 1,000 个难激活点，证明从**已达状态局部做 1–2 步符号求解**激活率达 **0.81**（继续盲目变异仅 0.12，从头属性检查仅 0.43）；ProcessorFuzz 则暴露反面教训：靠参考模型粗粒度 CSR 转移丢弃 67% 样本会漏掉“ISA 无新转移但 RTL 微架构出错”的 bug。

- **三层边界切分**：① `[论文证据]`：全局结构覆盖无益检错；谓词筛选的局部硬件事件、连续双指令状态转移、单位耗时新状态衰减调度与 $\gamma=3$ 饱和淘汰、从已达前态做局部重求解均有干净消融支撑。② `[原创推断]`：用 Sail 守卫类补齐 ModFuzz 穿不透 `PTW` 的短板，反过来用香山 `[PERF ]`/Difftest 局部微事件把单守卫类拆成微架构子桶（M1–M4）。③ `[需先验证的前提]`：放开 `x1` 后香山单指令/双指令下 `uarch_sig` 的真实子桶基数与投影筛除漏报率（即实验 E1–E3）。

---

## 附：子 Agent 协作与核实说明

本次研究共派生 **4 个 `argon`（`gemini-4-argon-high`）研究子 agent**（外加按协议配套的 1 个防卡死监控节点，全程严格只读）：① `xs-emu-csrc` 通读 `Makefile`、`emu.cpp`、`difftest/` 与 `build/` 产物，核清命令行信号与重编边界；② `xs-rtl-uarch` 通读香山 `NewCSR`、`HardwarePerfMonitor`、`L2TLB`/`PageTableWalker`、`NewLoadUnit`、`Sbuffer` 源码，整理 247 项 HPM 事件映射、`MINH` 10–14 拍延迟截断与私有 CSR 真假连接；③ `isla-backup-iface` 核查 `isarch/fuzz/` 接口与备份库 15,064 条样本的页级分布；④ `papers-feedback` 扫描全部 69 篇论文并逐行拆解核心消融表。主 agent 亲自复读源码核实了全部关键结论（包括独立查明 `chisel_db.cpp` 78 个空函数桩、`L2TLB.scala` 8-PTE 扇区合并与 `llptw_ppn_af` 探针、`Sbuffer.scala` 阈值注释），并在 X3 现存 114 份运行日志上完成了确定性与类内差异的交叉复核。
<!-- 完 -->
