已启动 4 个 `argon` 只读子 agent 并行核查 XiangShan 访存 RTL（MMU/TLB/PMP/PMA 与 LSU/DCache/Sbuffer/MMIO）、Isla 解空间取点与配置以及访存相关文献，待返回后交叉核实并完成实验方案设计。
已收到文献与消融方法学子 agent 报告，继续等待其余 3 个源码核查子 agent 返回。
已收到 Isla 解空间配置与骨架核查子 agent 报告（查明 4000 例 campaign 零分歧的直接原因为 `x1` 仍固定 `0x20000000` 且 60.1% 因超宽 `PPN` 落入 Access Fault，并核清了 `RegionMergeRecord` 守卫函数映射与 3 个现成 `emu` 版本），继续等待其余 2 个 XiangShan RTL 子 agent 返回。
已收到 MMU/TLB/PMP/PMA 源码核查子 agent 报告（查清了 PR #6903 在 `TLB.scala:572-622` 的精确边界，并解释了 E1 同守卫类内 `llptw_ppn_af1` 分化的 RTL 根因：Sail 的单一物理范围守卫在硬件上拆成了 `LLPTW` 48 位超宽检查、TLB 回填后的 `PMAChecker` 8TB 边界检查及 `PMP` 对齐检查三条不同硬件路径），等待最后 1 个 LSU/DCache/Sbuffer/MMIO 子 agent 返回。
# 访存特化微架构反馈量与消融实验设计

## 一、核心结论先行

1. **4000 例 campaign 零分歧的根源是“配置锁死了跨界/PMP/MMIO 半壁硬件 + 无反馈随机取点被浅层越界淹没”**：核查 [export-command.json](file:///data1/baiyifan/workplace/isla-runner/agents/rust_testcase_20261112/campaign-20261112/sv39-load/export-command.json#L15-L26) 与 [E2-campaign.toml](file:///data1/baiyifan/workplace/isla-runner/agents/rust_testcase_20261112/campaign-20261112/E2-campaign.toml#L76-L96) 确认，该批次仍固定 `x1=0x20000000` 与 `ld/sd`（跨页、跨缓存行、非对齐均为 **0/1000**），PMP 钉死全开，MMIO 排除；且因未压制 44 位随机 `PPN`，`sv39-load` 中 **60.1% 落在 8TB DRAM 外报 Access Fault**，正常退休仅 14.5%（`sv39-store` 仅 7.2%）。
2. **源码彻底查清了 E1 的两个关键现象——哪些信号是真硬件分叉、哪些是伪噪声**：
   - **真分叉例子**：Sail 只用单一 `range_subset` 守卫判物理地址合法，但香山把物理检查拆在三处——`PAddr >= 256TB`（`PPN[43:36]!=0`）在末级页表遍历器当场置 `llptw_ppn_af`（[MMUBundle.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/cache/mmu/MMUBundle.scala#L808)）；而 `8TB <= PAddr < 256TB` 在 `LLPTW` 判无错、正常回填 L1TLB，直到访存流水线经 `PMAChecker`（[SoC.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala#L58-L62)）才报 Access Fault。这正是 E1 同类同周期样本出现 `llptw_ppn_af1 = [1, 1, 0]` 的精确电路根因。
   - **伪噪声例子**：E1 中波动的 `sbuffer:dcache_req_valid`（[Sbuffer.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/sbuffer/Sbuffer.scala#L996)）和 `missQueue:L1DMLP_Total_1_2`（[MissQueue.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/cache/dcache/mainpipe/MissQueue.scala#L2240)）**均非事件次数，而是高电平持续周期累加器**（前导写页表残留在 Sbuffer 排空时被阻塞 4 拍还是 6 拍）。**反馈必须严守源码级 `fire` 纯脉冲白名单，剔除一切电平/占用累加项。**
3. **在 2000 例预算下测出反馈真效，必须修掉当前调度器的两个源码瓶颈**：① [campaign.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/campaign.rs#L78-L85) 按 `(counts+1)/score`（`score ∈ [1,5]`）逐类轮询，面对 1359～2074 个守卫类会耗尽前 70%～100% 预算做每类 1 次冷启动，且第 495 行只按 `list[0]` 给整类打分，淹没了类内新 `corpus entry`；② [sample_mutation.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/sample_mutation.rs#L363-L371) 形态 A 每次只放开单个 8 位切片，无法跨字节凑出 `VA[11:0] > 0xFF8` 或 `PPN < 0x8_0000`。

---

## 二、无混杂消融公共底座（所有实验共用）

为杜绝文献中“改输入域却归功于反馈”的混杂（`[论文证据]` `FCovFuzz` 161.4× 实含前置预筛，纯反馈仅 **1.51×**；`Encarsia` 固定生成器开关全局行/翻转覆盖检出 bug 100% 相同），所有实验统一遵守：

- **固定不变项**：同一实验组内的所有对比臂使用**完全相同的解锁后 TOML 配置、符号执行缓存、初始 `corpus`（`class_cap=1`）、随机种子流和候选软偏好算子库**；唯一自变量是“反馈信号与由此驱动的权重/触发选择”。Rust L1 汇编统一按 $N = \text{len}(\text{insts}) + (\text{len}(\text{writes}) - 1)\times 5 + 6$ 传 `-W <N>` 清零前导计数。
- **2000 例预算内的调度机制**：按 [merge_record.rs](file:///data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/merge_record.rs#L35-L45) 的 `RegionMergeRecord.function` 把守卫类聚成约 12 个守卫族共享饱和度（连续 $\gamma=3$ 批无新硬件桶则整族先验分 $\div 8$，`[论文证据]` `MABFuzz`/`ConFluxFuzz`），且当某 `mutant` 首次触发新硬件子桶时，接纳为 `corpus entry` 并立即分配 $k=4$ 次局部连发（2 次形态 A + 2 次形态 B）。
- **四臂标准消融（每组共 2000 例 `emu`，4 臂 × 500 例，或主实验双臂 × 1000 例）**：
  - **B0（无反馈基线）**：守卫族均匀轮询 + 随机调用软偏好/随机填值；
  - **B1（纯语义反馈）**：现行 [feedback.rs](file:///data1/baiyifan/workplace/isla-runner/isla/src/isarch/fuzz/feedback.rs) 的 Sail PTE 字段桶 + mismatch 签名；
  - **B2（防伪随机硬件对照）**：等维度随机 `[PERF ]` 计数器子集或净周期跳变 `Δmcycle`（复现 `[论文证据]` `CPCRFuzz` 随机路径对照，检验访存语义针对性）；
  - **T（实验臂）**：下述访存特化纯事件硬件反馈。
- **统一观测指标**：① `3f20ac89e` 新解锁域上的**去重真分歧数**；② 现成未修基线 `emu`（`511ca530d` 屏蔽 R-XS-001 后，及早 137 提交的 `a13efc877`）盲测**已知 bug 首次检出例数 TTFB**；③ 离线全量核对的**独立稀有访存硬件状态数**（等墙钟核时对比）。

---

## 三、六个访存特化硬件反馈量设计（源码核实）

### F1：LSU 跨界内联拆分 + 双页异构异常与 `tval` 代数桶
- **针对盲区**：`[论文证据]` 香山历史高危访存 bug（`SimFuzz` B16 非对齐遇 PTW miss 写坏 `mtval`、`FCovFuzz` #4381 非对齐与 AF 优先级颠倒、`ModFuzz` B5 `sh` 非对齐错填 `mtval`）全在跨界复合路径。源码核实香山对可缓存 DRAM **硬件内联支持非对齐拆分**（[NewLoadUnit.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala#L298-L320)、[NewStoreUnit.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewStoreUnit.scala#L186-L203)，跨页 Store 经 `NewStoreQueue.scala:896` 的 `UnalignQueue` 拼第二页物理地址），前页（Head）与后页（Tail）异常在 [NewLoadUnit.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala#L1433-L1440) 裁决 `tval`（Head 故障填首址 `fullva`，Tail 故障填后页首址 `((va>>4)+1)<<4`）。`[需先验证的前提]` 需在实验 TOML 设 `plat_enable_misaligned_access = true` 并放开 `x1` 与 `lb/lh/lw/ld`/`sb/sh/sw/sd` 宽度，否则 Sail 提前报对齐异常，走不到双页翻译。
- **信号来源（0 重编，`-W <N> --force-dump-result`）**：`NewStoreUnit.scala:243-252` 纯脉冲 `s0_unalign`、`s0_cross16Byte`、`s0_cross4KPage`、`s0_unalignTail`；Load 侧 `NewLoadUnit.scala:794` `tlb_miss`（双页缺失时为 2）与 `TLB.scala:463,470` `access*`/`ptw_resp_pf_count`；配合 `DifftestCSRState.mtval/stval`（[difftest-state.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/generated-src/difftest-state.h#L278-L279)）。
- **转成反馈**：编码 5 元组桶 `(跨界档位 ∈ {对齐, 16B内非对齐, 跨16B, 跨64B行, 跨4KB页}, dtlb_access ∈ {1,2}, ptw_pf ∈ {0,1,2}, cause, tval_rel ∈ {none, eq_va, eq_next_page, other})`。首次点亮 `跨4KB页` 且前后页状态异构（如 `dtlb_access=2, ptw_pf=1`）赋 $4\times$ 权重并触发连发。
- **指导取点（对应 `VA[11:0]`、指令宽度、双页 PTE）**：**形态 A** 同时打开 `x1[11:0]` 两个字节切片，施加软偏好 `VA[11:0] + width > 4096`（或 `VA[5:0] + width > 64`）；**形态 B** 检索 `RegionMergeRecord` 中属于**第二页** `pte_is_invalid` / `check_PTE_permission` / `range_subset` 的守卫位单步翻转，专门构造“前页命中 + 后页 PF/AF/MMIO”及反向刀锋对。
- **预期与判据 / 成本**：预期 `tval = eq_next_page` 及双页异构桶覆盖比 B0/B1 高 $\ge 3\times$；若跨 4KB 样本已生成但桶数增幅 $<15\%$ 且零新分歧，判该反馈无增益。0 重编，单组 2000 例（双机并行约 12 分钟）。

### F2：三级物理权限裁决分流桶（PTW 读表 PMP vs 叶 `PPN` 超宽 vs TLB 后 PMA/动态 PMP）
- **针对盲区**：PR #6903 刚修改 [TLB.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/cache/mmu/TLB.scala#L574-L622)（仅 `s1_pmp_af` 读页表 PMP 拒绝高于 PF，叶 `ppn_af` 低于 PF），且 [PMP.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/backend/fu/PMP.scala#L248-L260) 在访存跨越 TOR/NAPOT 边界时有 `aligned == false` 强行清零 `r/w/x` 的精密硬件逻辑（上游 #6605 即 locked PMP 漏判）。`[需先验证的前提]` 放开 `pmpcfg0`/`pmpaddr0..3`（保留前导代码区 `0x80000000..0x80300000` RWX，页表与数据区符号化）。
- **信号来源（0 重编）**：`PageTableWalker.scala:688,692` `ptw_ppn_af_count`/`ptw_mem_req_count`、`L2TLB.scala:1050-1051` `llptw_ppn_af*`/`access_fault*`、`TLB.scala:471` `refill_count`，以及默认 `--diff` 已开启的 `DifftestL1TLBEvent.valid`（`TLB.scala:495`，仅无错回填命中时为 1）。
- **转成反馈**：分流桶 `(ptw_mem_steps, ptw_or_llptw_ppn_af > 0, l2tlb_af > 0, tlb_refill > 0, l1tlb_valid, cause)`，将笼统的 Access Fault 拆成 **PTW 读表 PMP 拒绝、叶 PPN>48b、TLB 回填后 8TB～256TB PMA 拒绝、数据侧 PMP 跨界/拒绝** 4 条电路路径；同时让占 60% 的重复 `ppn_af` 类在 3 次后自动衰减冷却（无需写死 `avoid_known_ppn_overflow`）。
- **指导取点（对应 `PPN[43:0]`、`pmpcfg/pmpaddr`、`U/S/M`）**：**形态 A** 整段打开叶 PTE `PPN[43:0]`，轮流施加 8TB 顶界 `0x800_0000_0000`、48 位顶界 `0x1_0000_0000_0000` 及物理地址压 `pmpaddr` 边界的软偏好；**形态 B** 在同时含 `pmpCheck`/`range_subset` 与 `check_PTE_permission` 的邻近类间翻转，穷尽 `TLB.scala:593-622` 异常优先级交叉点。
- **预期与判据 / 成本**：在 `511ca530d` 对照上无先验快速定位 R-XS-001 并自动冷却转向其余 3 类 AF 子桶，4 类 AF 硬件路径全覆盖（B0 预计漏掉 PMP 跨界与读表 AF）；若有效正常退休占比未比 B0 提升 $\ge 2\times$ 且子桶无增量，判没用。0 重编，2000 例。

### F3：多级页表遍历、`PageCache` 四层命中与 `L2TLB` 8-PTE 扇区合并桶
- **针对盲区**：香山 [L2TLB.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/cache/mmu/L2TLB.scala#L970-L1020) 一次取 64B（连续 8 个 4KB 叶 PTE），仅当相邻项 `ppn/pbmt/perm/v/af/pf` 一致时置 `valididx[8]` 合并，且 `PageTableCache.scala:1310-1397` 维护 `l3/l2/sp/pte` 四层缓存（E1 已测得 `spRefill` 在 28/106 同周期组分化；上游 #6669 即缓存状态异常）。Sail 只读目标 `VA` 的 1 个叶 PTE，其余 7 个兄弟槽默认全 0，`valididx` 合并逻辑从未被异构 PTE 测透。
- **信号来源**：0 重编采 `[PERF ]` 的 `PageCache:{l3_hit,l2_hit,sp_hit,pte_hit,lxRefill,spRefill}`、`ptw_fsm_req_count`、`llptw_in_count`、`L2TLB:{cache_resp_count*,ptw_resp_count*,llptw_resp_count*}`；加 `--dump-difftrace`（0 重编）或开启 `difftest/config/config.h:119` `DEBUG_L2TLB` **仅重链 C++（约 5 秒）**直读 `DifftestL2TLBEvent.valididx[8]`（[difftest-state.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/generated-src/difftest-state.h#L139)）。
- **转成反馈**：桶 `(resp_port ∈ {cache,fsm,llptw}, cache_hit_tier, refill_kind, popcnt(valididx) ∈ {0,1,2..7,8})`。部分合并 `2..7` 与 `spRefill` 赋高权重。
- **指导取点（对应 `VPN`、大页对齐位、`A/D/U/G/PBMT/N`、`SUM/MXR`）**：**形态 A** 在不触碰被测 `Sample` 已读内存地址的前提下（`SampleChecker` 100% 接纳），向叶页表 64B 行的相邻兄弟槽注入同权限 PTE 或含 `ppn_af`/`PBMT!=0`/`V=0` 的异构 PTE，直击 `L2TLB.scala:978` 合并掩码；**形态 B** 优先翻转 `pt_walk` 叶级切换位（1GB/2MB 未对齐 `PPN`、非叶 `U/A/D` 保留位、`SUM/MXR` 权限位）。
- **预期与判据 / 成本**：`popcnt(valididx) ∈ [2,7]` 从 B0 的 ~0% 升至 $>30\%$；若兄弟槽异构后硬件合并掩码与响应端口无变化，判没用。直接复用现成缓存，0 重编（或 5 秒重链 C++），2000 例。

### F4：MMIO / Uncache 外设通道与非对齐异常极性分流桶
- **针对盲区**：源码核实 [NewLoadUnit.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala#L937-L953) 存在极细微的异常极性分叉：**非对齐 MMIO 报 Access Fault（`afUnalignMMIO`），而非对齐 NC 报 Misaligned（`am`）**；对齐访问落入合法外设（[SoC.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/system/SoC.scala#L75-L80) Flash/CLINT/PLIC）走 `Uncache` 并置 `commit.skip=1`，落入 `<0x80000000` 空洞则由 `SimMMIO.scala:81` `AXI4Error` 回传总线错误触发 `afBypassDenied`/`ecc_error`（对应上游 PR #6316 类问题）。
- **信号来源（0 重编）**：`NewLoadUnit.scala:1807` `nc_exception`、`LoadQueueUncache.scala:635-636` `mmio_uncache_req`/`mmio_bypass`、`NewStoreQueue.scala:2148` `mmioCnt`/`mmio_wb_success`、`Uncache.scala:618-619` `uncache_mmio_load/store`，加 `DifftestInstrCommit.skip` 与 `DifftestUncacheMMStoreEvent.valid`（[difftest-state.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/generated-src/difftest-state.h#L115)）。
- **转成反馈**：桶 `(mmio_req, uncache_op, bypass_or_wb, nc_excp, commit_skip, cause)`。
- **指导取点（对应叶 `PPN < 0x8_0000`、`PBMT`、`VA[2:0]`）**：`[需先验证的前提]` 页表本身仍在 DRAM（前导写内存完全合法），仅允许叶 PTE 的 `PPN` 映射至只读 Flash `0x10000000` 或 `AXI4Error` 空洞页（`commit.skip=1` 时由 Sail 裁决异常与否）。**形态 A** 打开 `PPN` 高位施加 `<0x8_0000` 偏好并组合 `VA[2:0]!=0`；**形态 B** 翻转 `PTE.R/W/A/D` 或与 F1 组合“前页 DRAM + 后页 MMIO/空洞页”，检验页故障与总线/非对齐错误的优先级。
- **预期与判据 / 成本**：覆盖全部 4 条 Uncache/总线错误子路径（B0 因 $2^{-25}$ 概率命不中 `<2GB`，预计为 0）；若放开偏好后 B0 与 T 在 Uncache 子桶和异常交叉上无差异（$<1.2\times$），判反馈没用。0 重编，2000 例。

### F5：`StoreQueue → Sbuffer` 合并/新行与异常零污染脉冲桶
- **针对盲区**：`STORE` 场景正常写仅占 7.2% 且数据偏零。源码 [Sbuffer.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/sbuffer/Sbuffer.scala#L992-L997) 与 `NewStoreQueue.scala:1248` 规定：正常退休写按地址走 `sbuffer_merge`（同 64B 行合并）或 `sbuffer_newline` $\to$ `dcache_req_fire` / `miss_req_store_allocate`；异常 Store 必须被 `!entry.hasException` 拦死，绝不触发 `DifftestStoreEvent`。
- **信号来源（0 重编）**：只取纯 `fire` 脉冲 `sbuffer_req_fire`、`sbuffer_merge`、`sbuffer_newline`、`dcache_req_fire`、`miss_req_store_allocate` 及 `DifftestStoreEvent.{valid,wLine,mask}`（[difftest-state.h](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/build/generated-src/difftest-state.h#L28-L42)），同时把“异常样本出现被测 PC 的 `StoreEvent.valid=1`”直接作为投机写泄露断言。
- **转成反馈**：扣除同长度前导基线后的净脉冲桶 `(sq_sbuf_fire, merge_or_newline, store_mshr_alloc, mask_tier)`。
- **指导取点（对应 `rs2` 数据、`PA[5:0]`、`PTE.D/W`）**：**形态 A** 令被测 Store 物理地址贴近前导已写非页表缓存行（同 64B 行异字触发 `sbuffer_merge`，新行触发 `newline`）并强制 `x2` 非零掩码；**形态 B** 从刚触发 `sbuffer_merge` 或跨页 `UnalignQueue` 的 `corpus entry` 单步翻转 `PTE.D=0`/`W=0`，专测写缓冲冲刷边界。
- **预期与判据 / 成本**：正常写缓冲合并/新行/跨页冲刷组合桶提升 $\ge 2.5\times$；若仍受前导排空干扰致同输入扣除基线后信噪比不足，判该信号在单指令下没用。直接复用现成 `STORE` 缓存，0 重编，2000 例。

### F6：`LoadQueueReplay` 10 因入队脉冲与前导驻留转发桶
- **针对盲区**：`[原创推断]` 虽多指令序列暂搁置，但前导循环紧邻 `payload_ins` 前刚用 `sd` 写过目标内存与页表且中间无 `fence`，数据正驻留 `Sbuffer`/`MissQueue`，使单条被测 `LOAD` 天然能触发 [NewLoadUnit.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/pipeline/NewLoadUnit.scala#L959-L970) 的 `sbufferForward` 与 [LoadQueueReplay.scala](file:///data1/baiyifan/workplace/isla-runner/difftest-xiangshan/xiangshan/src/main/scala/xiangshan/mem/lsqueue/LoadQueueReplay.scala#L1220-L1246) 重发状态机。
- **信号来源（0 重编）**：只采 `LoadQueueReplay.scala:1220-1246` 的 10 个纯入队脉冲 `replay_{tlb_miss,dcache_miss,dcache_replay,bank_conflict,forward_fail,storeQueue_multi_match,mem_amb,rar_nack,raw_nack,nuke}`（严禁采 `*_latency_cycles`）。
- **转成反馈**：10 位重发原因位图 `(replay_mask, replay_enq_tier ∈ {0,1,2+})`。
- **指导取点（对应 VIPT `VA[13:12]`、`PA[5:4]` Bank 位、权限位）**：**形态 A** 调整 `VA[13:12]` 别名位及目标地址与页表地址的 `PA[5:4]` Bank 重合度，诱导前导刷行与被测 Load 撞上 `bank_conflict`、`dcache_replay` 或 `sbuffer` 转发；**形态 B** 对已入重发队列的 `corpus entry` 翻转 `U/SUM/MXR` 守卫位，测重发唤醒遇异常冲刷。
- **预期与判据 / 成本**：单指令下激活 $\ge 4$ 种独立重发原因组合（B0 仅常规 `tlb_miss`/`dcache_miss`）；若除 `tlb_miss/dcache_miss` 外其余 8 因触发率 $<1\%$（说明前导距离已排空完毕），判单指令下没用，留待双指令序列再用。直接复用现成 `LOAD` 缓存，0 重编，2000 例。

---

## 四、按价值排序的消融实验总表（7 行）

| 排序与代号 | 验证的反馈量 | 核心对比臂（均固定 2000 例 `emu`） | 是否需改配置重导缓存 | 核心观测指标 | “没用”的量化判据 | 预算与墙钟（12 路并行） |
| --- | --- | --- | --- | --- | --- | --- |
| **#1 `E-F1`** | F1 跨界拆分 + 双页异常 `tval` 桶 | B0 / B1 / B2(`Δmcycle`) / T(F1)，各 500 例 | 需开 `misaligned=true` + 放开 `x1`/宽度 | 新分歧数；双页异构与 `tval=next_page` 桶数 | 异构跨页桶比 B0/B1 增幅 $<25\%$ 且 0 新分歧 | 2000 例（约 12 分钟） |
| **#2 `E-F2`** | F2 三级物理检查（PTW/PMA/PMP）分流桶 | B0 / B1 / B2(随机 PERF) / T(F2)，各 500 例 | 子项 A 现成缓存；子项 B 放开 4 项 PMP | `511ca530d` 盲测 TTFB；4 类 AF 电路覆盖；有效退休率 | 4 类 AF 桶未全满，且盲测 TTFB 提速 $<1.3\times$ | 2000 例（约 12 分钟） |
| **#3 `E-F3`** | F3 多级遍历 + `PageCache` + 8-PTE 扇区桶 | B0 / B1 / T1(仅 `[PERF ]`) / T2(加 `valididx`) | **直接复用**解锁 `x1` 的 `LOAD` 缓存（5s 重链可选） | `valididx` 部分合并率；Sv39/Sv48 缓存命中层覆盖 | `popcnt(valididx)∈[2,7]` 占比与 B0 差 $<10\%$ | 2000 例（约 12 分钟） |
| **#4 `E-F4`** | F4 MMIO/Uncache 与非对齐极性桶 | B0(同偏好池无反馈) / T(F4)，各 1000 例 | 需允许叶 `PPN` 指向只读外设/空洞页 | 非对齐 MMIO vs NC、跨页 MMIO 异常一致性 | Uncache 子桶与异常交叉数较 B0 增幅 $<20\%$ | 2000 例（约 12 分钟） |
| **#5 `E-F5`** | F5 `Sbuffer` 合并/新行与异常零污染桶 | B0 / B1 / T(F5)，约 660 例 × 3 臂 | **直接复用**现成 `STORE` 缓存 | 投机写泄露断言（0 容忍）；写合并×冲刷刀锋覆盖 | 扣除前导后净脉冲与 B0 重合 $>85\%$ | 2000 例（约 12 分钟） |
| **#6 `E-F6`** | F6 `LoadQueueReplay` 10 因脉冲桶 | B0 / B2(含电平噪声计数器) / T(F6 纯脉冲) | **直接复用**现成 `LOAD` 缓存 | 激活的重发原因种类数；验证去电平噪声必要性 | 除 `TM/DM` 外其余 8 因触发率 $<1\%$ | 2000 例（约 12 分钟） |
| **#7 `E-Combo`** | `E1–E6` 胜出信号组合 vs 内联 6-HPM 快筛 | B0 / T-Full(精选纯脉冲) / T-HPM(M 态插 16 `nop` 读 `mhpmcounter`) | 复用前序已建缓存 | `a13efc877` + `511ca530d` + `3f20ac89e` 综合检错/吞吐 | 组合臂单位墙钟新状态/检错不优于单信号或 B1 | 2000 例（约 12 分钟） |

---

## 五、最该先做的 3 个实验及其预算安排

建议按**“零配置改动先跑通闭环验证调度增益 $\to$ 打开跨界深水区冲新 bug”**推进前 3 组（总计 6,000 个 `emu` 用例，本机 4 路 + 4090 4 路 + preston 4 路共 12 路并行，合计墙钟约 **35～40 分钟**）：

1. **第 1 步先做 `E-F3`（预算：Sv39 + Sv48 `LOAD` 共 2,000 例 `emu`，0 重编或 5 秒重链 C++，直接复用解锁 `x1` 的现成缓存）**：
   - **理由**：无需改 Sail/TOML 输入域，最快检验“守卫族冷却 + 局部连发 + `PageCache`/`valididx[8]` 扇区反馈”相比现有 `feedback.rs` 字段桶（B1）和无反馈（B0）的净增益，同时直接覆盖 Sv48 四级遍历与 8-PTE 合并盲区。
2. **第 2 步做 `E-F1`（预算：Sv39 `LOAD` 1,000 例 + `STORE` 1,000 例共 2,000 例 `emu`，0 重编 `emu`，单改一行 `plat_enable_misaligned_access = true` 重导缓存）**：
   - **理由**：这是 `3f20ac89e` 修复版上**最可能抓到全新真 bug** 的实验——把此前 0% 覆盖的硬件跨 16B/64B/4KB 拆分、`UnalignQueue` 双页物理拼接与 Head/Tail 异构异常 `tval` 选择一次性全部打穿。
3. **第 3 步做 `E-F2`（预算：2,000 例 `emu`：前 1,000 例直接复用现成缓存跑 `511ca530d`/`a13efc877` 盲测 TTFB 与 8TB/256TB 分流冷却，后 1,000 例放开 4 项符号 PMP 跑 `3f20ac89e`）**：
   - **理由**：既用已知真实硬件问题严格标定反馈加速比，又把 PR #6903 紧邻的 `s1_pmp_af`（读页表 PMP 拒绝）与 `PMP.aligned==false`（跨 PMP 边界拒绝）全部纳入验证。

---

## 六、证据等级切分与核实说明

- **`[论文证据]`**：全局行/翻转覆盖无益于检错且拖慢吞吐（[Encarsia 2025](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2025_Encarsia_Evaluating_CPU_Fuzzers_via_Automatic_Bug_Injection.txt)、[SoK 2026](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_SoK_You_Find_What_You_Seek_Rethinking_Oracles_Guidance_and_Input_Generation_in_Hardware_Fuzzing.txt)）；按微架构关键谓词筛选反馈显著优于随机路径子集（[CPCRFuzz 2026](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_CPCRFuzz_Adaptive_Security-Critical_Path_and_Control-Register_Guided_Fuzzing_for_Processor_Vulnerability_Detection.txt) 3.6–4.5×）；固定生成器下功能行为分桶与根因签名降权可提速 1.51× 并滤除 91–95% 重复报错（[FCovFuzz 2026](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_FCovFuzz_Enhancing_Processor_Fuzzing_via_Functional-Behavioral_Coverage_Guidance.txt)、[ConFluxFuzz 2026](file:///data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/papers/text/2026_ConFluxFuzz_Control-Flow_Restructuring_and_Freshness-Decayed_Scheduling_for_Processor_Fuzzing_IEEE_Early_Access_Author_Version.txt)）；香山真实单指令访存 bug 高度集中于跨界非对齐 + 页异常复合时的优先级与 `mtval` 写错（`SimFuzz` B16、`FCovFuzz` #4381、`ModFuzz` B5）。
- **`[原创推断]`**：① 从 RTL 源码证伪 `dcache_req_valid`/`L1DMLP` 电平噪声并锁定 E1 `llptw_ppn_af1` 分化的三级物理检查根因；② 发现 `campaign.rs` 逐类冷启动与 `sample_mutation.rs` 单字节切片对多字节边界的阻断，提出“守卫族饱和衰减 + `RegionMergeRecord` 阶段定向形态 B + 多切片边界软偏好”；③ 利用单指令前导无 `fence` 驻留写效应测试 `Sbuffer` 合并与 `LoadQueueReplay`。
- **`[需先验证的前提]`**：① 开启 `plat_enable_misaligned_access = true` 后 NEMU 参考模型对 DRAM 非对齐拆包与异常优先级的一致性；② 放开 4 项符号 PMP 后的路径探索耗时；③ 单指令前导驻留在 `LoadQueueReplay` 上对非 `TM/DM` 原因的实际激发率。

*(注：本轮共调用 4 个 `argon` 只读子 agent 分别扫描香山 MMU/PMP、LSU/Cache/MMIO、Isla 取点配置及 69 篇论文，全部关键行号与计数器触发逻辑均经主 agent 亲自复读源码核实；配套 Rust 接入蓝图已写入计划文档 [fb_mem_ablation_plan.md](file:///home/baiyifan/.gemini/antigravity-cli/brain/4d051ad7-3165-4020-ba20-e51188493a62/fb_mem_ablation_plan.md) 供审阅。)*
