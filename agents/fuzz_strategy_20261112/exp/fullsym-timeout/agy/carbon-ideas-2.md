# LOAD／STORE 全符号 DAG 剩余瓶颈的深层洞察与新点子清单（carbon-ideas-2）

## 核心结论（先说人话）

当前前态全符号的 `LOAD` 与 `STORE` 跑不进 2 小时，**不是单一函数慢，而是四层机制叠乘把本该做 1～2 次的工作放大了几十到几百倍**：
1. **轮次与微结构状态被严重低估**：过去大家盯着第 2 轮，但奇地址的 `LD`／`SD` 实际要跑满 **8 轮**；更糟的是非架构缓存 `tlb`（64 槽）在第 1 轮被符号索引写入污染后，迫使第 2..8 轮每一轮都套着 64×64 的嵌套 `ite` **同时跑“TLB 命中 + TLB 未命中（5 层页表遍历）”两条完整路径**，而 `tlb` 在单指令结束后根本不输出。
2. **顶层区域入口前藏着“看不见的原生求解墙”**：在进入 `region_merge::try_region` 之前，`executor.rs:2627,2643` 先对分支正反两侧跑两次完整原生 Z3 `CheckSatAssuming`；这部分算在 `outside_smt` 里（不进任何区域计时），吃掉了整场原生 SMT 耗时的 **82%～86%**（Sv39 单次就卡 `53.2s`，Sv57 单次最高 `279.8s`），直接造成历史日志里 `translateDataAddr@6` 结束到 `vmem_read_addr@149` 启动之间上千秒的“静默空窗”。
3. **增量重写合入后，`ConstBinding` 的“首次读取化简”成了头号 CPU 吞噬者**：本轮探针实测，`smt/const_binding.rs:46` 独占全部 `Z3_simplify` 时间的 **88%**（90 秒内调用 53 万～61 万次），因为 98.2% 的 `DefineConst` 紧接着就被下一条指令读取，“惰性化简”退化成了**每拼一步 AST 就把上万节点的历史子图重扫一遍**，其中 **40.5% 的调用输出与输入一模一样**。
4. **必死断言叶与重复编码把算力和内存成倍浪费**：64 项 PMP 因初态切片否定约束（禁止 `NA4`）未被有限域识别，每轮白白生成 320～448 个必死错误叶（8 轮达 3,584 个），叠加 `ArmErrorReplay` 漏设 `replaying_arm_entry = true` 逐叶重跑化简，单次根提交就白花 50 秒；而 `LOAD` 在译码入口把 `is_unsigned` 提前拆开，让 `LH/LHU`、`LW/LWU` 把几千秒的 `vmem_read` **100% 原样算了两遍**，同时机器上 80% 以上的 CPU 核空转。

只要针对这四层动手（免除顶层合并前冗余 `CheckSatAssuming`、消除单指令非对齐 8 轮重复翻译与 `tlb` 污染、把 `ConstBinding` 逐步化简改为消费点按需化简、掐死 PMP `NA4` 必死叶并合并/分片利用空闲核），不需要加任何探索限制，就有充足余量把 `LOAD` 和 `STORE` 都压进 2 小时以内。

---

## 1. 你看到的 insight

> 每条均显式标注来源：**【来自代码】**、**【来自实验数据】**、**【推断】**。

### Insight 1：第 2 轮只是冰山一角——`LD`／`SD` 实际必须跑满 8 轮，且第 2..8 轮每轮比第 1 轮重 7 倍

- **【来自代码】** 读 `sail-riscv/model/sys/vmem_utils.sail:82-107, 165-204, 226-277` 与冻结 IR `rv64d.ir:58550-59033`：平台开启 `plat_enable_misaligned_access = true`、`sys_misaligned_allowed_within_exp = 0`、`sys_misaligned_byte_by_byte = false` 时，`split_misaligned(vaddr, width)` 按地址末尾零个数切分单拷贝原子访问粒度。一旦 `vaddr[0] == 1`（奇地址，`ctz = 0`），`bytes_per_access = 1`，循环次数 `n = width / 1 = width`。因此：
  - `LB/LBU/SB`（`width = 1`）：最多 **1 轮**（所以 `LB/LBU` 225 秒就跑完了）；
  - `LH/LHU/SH`（`width = 2`）：最多 **2 轮**；
  - `LW/LWU/SW`（`width = 4`）：最多 **4 轮**；
  - `LD` 与 `SD`（`width = 8`）：必须跑满 **8 轮（`i = 0..7`）**！而且当页内偏移落在奇数页尾 `0xfff / 0xffd / 0xffb / 0xff9` 时，跨 4KB 页边界分别发生在 **`i = 1`（第 2 轮）、`i = 3`（第 4 轮）、`i = 5`（第 6 轮）、`i = 7`（第 8 轮）**，迫使符号执行在这些偶数/奇数交替轮次反复触发新页面的完整 5 层 `pt_walk`。
- **【来自代码 + 来自实验数据】** 为什么历史日志里 `vmem_read_addr@149` 第 1 轮仅执行 45,364 步（合入增量重写后约 300s），第 2 轮却暴涨到 >327,176 步（>1,550s 仍未完）？核对 `rv64d.ir:58599`（`@149`）可知：`@149` 是第 1 轮 `translateDataAddr` 返回**之后**的 `jump zz460 is zErr`！也就是说，第 1 轮的地址翻译早已在 `@149` 之外作为独立根跑完，`@149` 的第 1 轮体内只剩 `mem_read`；而从回边 `goto 115` 进入第 2..8 轮起，**每一轮都在 `@149` 循环区域内部把整套 `translateDataAddr` + `lookup_TLB` + 5 层 `pt_walk` + `add_to_TLB` + 两次 64 项 `pmpCheck` + `mem_read` 从头跑一遍**。
- **【推断】** 即便单轮稳定在增量重写后的 ~1,500 秒且表达式完全不膨胀，`LD`／`SD` 的第 2..8 轮（共 7 轮）串行累加也要 **>10,500 秒**（实际上定义链每轮还在叠加）。因此只靠 20%～40% 的常数级修补在数学上进不了 7,200 秒，必须砍掉跨轮重复工作或把单轮开销降一个数量级。

---

### Insight 2：非架构微结构缓存 `tlb`（64 槽）制造了严重的跨轮次自污染——第 1 轮写脏全部 64 槽，迫使第 2..8 轮同时跑“TLB 命中 + 未命中”

- **【来自代码】** 核对 `sail-riscv/model/sys/vmem.sail:19-28, 309, 355`、`vmem_tlb.sail:73-161` 与 `isla/src/isarch/target.rs`：
  1. Sail 注释明确写明：*“TLBs are not part of the RISC-V architecture specification... Without TLBs, this 'match' expression can be replaced simply by: 'Ok(translated, ext_ptw)'”*。
  2. `isarch` 的 `target.reg_list()` 中**根本没有 `tlb`**——它既不在前态符号化，也不在后态导出，更不参与差分测试比对；每次 `solve-state` 启动时，`ztlb` 都是 64 个具体 `None()`。
  3. 正因第 1 轮入口时 `ztlb` 全为 `None()`，第 1 轮的 `lookup_TLB` 直接返回具体 `None()`，`translate_TLB_hit` 分支完全死掉不执行！但第 1 轮翻译成功末尾调用 `add_to_TLB`，用符号索引 `index = unsigned(vpn_0[5..0])` 执行 `tlb[index] = Some(ent_0)`，落到 `isla/isla-lib/src/primop.rs:3106-3121` 的 `vector_update`——**一口气造出 64 个 `DefineConst` 比较条件，把挂着整套 5 层 PTW 符号表达式的 `Some(ent_0)` 用 `build_vector_ite` 广播进全部 64 个 TLB 槽位**！
- **【来自代码 + 来自实验数据】** 到了第 2 轮，`lookup_TLB(vpn_1)` 调 `primop.rs:2703-2714` 的 `vector_access`，在 64 个已被污染的槽位上再构造一层 **64 路嵌套 `ite`**（共 64×64 种路径组合），返回符号构造子 `Some | None`。结果：
  - 第 2..8 轮的 `translate@5` 必须**同时推演 `translate_TLB_hit` 和 `translate_TLB_miss`（完整 5 层 `pt_walk`）两条臂**，再把两臂结果合并；
  - 每轮 `translate_TLB_miss` 结束时，`add_to_TLB` 又把新一轮的 `PTW_Output` 叠进 64 个槽位的 `ite` 树里！
  - 查增量重写合入后的 2400s 基线日志（`load-32028a56-baseline/raw.log`），**`translate_TLB_miss@129`（`add_to_TLB` 汇合点）仅 12 次调用就消耗独占时间 `1,745.8s`（单次最高 `329.6s`），高居全程序独占耗时第 1 名**；7200s 日志中更是高达 `5,158.9s`（单次最高 `818.6s`）！而在 `scenario-B-retry.toml:56` 中 `plat_enable_dirty_update = false`，页表遍历从不写回 PTE，单条指令内的 `tlb` 纯属作茧自缚的模拟器加速缓存。

---

### Insight 3：隐藏在区域统计之外的“千秒空窗”真凶——顶层 `Instr::Jump` 在进入 `try_region` 前先跑两次完整原生 Z3 `CheckSatAssuming`，占掉全部 SMT 耗时的 82%～86%

- **【来自实验数据】** 本轮探针 `exp4-ld-sv39-75s` 与 `exp5-sd-sv39-75s`（钉 `satp.MODE = Sv39` 观察单根推进）抓到了直接证据：
  - `translateAddrWithPBMT@13`（含完整 3 层 PTW + 192 次 PMP 检查 + 提交认证）在 **`40.61s`** 就全部跑完提交；
  - 紧接着线程走到 `sys/vmem_utils.sail:126`（`translateDataAddr@6`: `jump zz40 is zErr`），**光这一条分支第 1 侧的原生 `CheckSatAssuming`（`purpose = branch_feasibility`）就硬生生算了 `53.24 秒`**，两侧合计超过 **106 秒**——比刚才整套 3 层页表遍历加 PMP 执行本身还慢 **2.6 倍**！
  - 回查两份长跑日志的 `merge_timing_summary`：
    - 2400s 基线（`load-32028a56-baseline`）：全部原生 SMT 耗时 `all_smt = 2,262.18s`，其中不在任何合并区域内的 **`outside_smt = 1,949.45s`（占 86.2%！仅 199 次查询，单次最高 `257.14s`）**；
    - 7200s 日志（`load2h-relaxed`）：`all_smt = 3,969.38s`，其中 **`outside_smt = 3,263.78s`（占 82.2%！仅 201 次查询，单次最高 `279.82s`）**。
  - 这彻底解释了此前所有报告都没解释清的现象：为什么 7200s 日志里 7 个 `translateDataAddr@6` 根各用 20～230 秒结束，但 5 个 `vmem_read_addr@149` 根却要等到 **1,260～1,500 秒**才出现在 `merge_root_start` 里？因为中间那 **1,000 秒**全卡在 `@149` 入口前的 `outside_smt` 分支可行性查询上！
- **【来自代码】** 根因就在 `isla/isla-lib/src/executor.rs:2627, 2643, 2686`：
  - 当执行处在顶层（`frame.region_execution.is_none()`）时，`solver.deferred_region_queries` 为 `false`。
  - 遇到符号 `Instr::Jump` 时，第 2627 行和第 2643 行**先**调 `region_merge::feasible(&test_true)` 与 `feasible(&test_false)`——把刚拼出来的 5 层 PTW + 64 项 PMP + `SeqMemory` 字节数组的 `Ok/Err` 标签丢进原生 Z3 做完整位爆破求解；等花几百秒算完确认两侧都 `Sat` 之后，**第 2686 行才调 `region_merge::try_region` 把两侧合并回一个 `ite`**！
  - 讽刺的是：一旦进入 `try_region` 内部（`depth >= 1`），所有内层分支都靠 `deferred_region_queries = true` 免除了这项查询——因为 `ite(cond, arm_a, arm_b)` 在某一臂不可满足时依然 **100% 语义正确**（只要该臂的断言/范围义务带上守卫 `cond => obligation`）。唯独最外层区域入口白白挨了这两记最重的原生求解闷棍。

---

### Insight 4：6 项增量重写合入后，`ConstBinding::ast` 的首次读取化简独占全部 `Z3_simplify` 耗时的 88%，且 40.5% 的调用一个节点都没改

- **【来自实验数据】** 在最新 `isarch`（`f0a1a6e8`）上给 `Ast::simplify` 加上 `#[track_caller]` 与输入/输出指针比对，三组 90 秒探针结果高度一致：
  - `exp1-load-90s`：总计 `747,758` 次 `Ast::simplify`（`200.17` CPU 秒），其中 **`smt/const_binding.rs:46` 独占 `533,044` 次、`177.38` 秒（占总化简耗时的 88.6%）**；
  - `exp2-store-90s`：总计 `820,939` 次（`214.81` 秒），**`smt/const_binding.rs:46` 独占 `610,463` 次、`188.79` 秒（占 87.9%）**；
  - `exp3-ld-fixed-90s`（单条 `ld x7, 0(x6)` 单线程跑）：总计 `236,662` 次（`67.35` 秒，占该单线程总墙钟的 **63%**），**`smt/const_binding.rs:46` 独占 `176,946` 次、`59.24` 秒（占 88.0%）**！
- **【来自代码 + 来自实验数据】** 为什么设计成“惰性首次取值化简”的 `ConstBinding`（`isla/isla-lib/src/smt/const_binding.rs:36-45`）会变成头号瓶颈？
  1. **98.2% 的 `DefineConst` 根本不“惰性”**：`exp1` 新建了 `542,637` 个 `pending = true` 的绑定，其中 `533,068` 个（**98.2%**）马上就被下一条 IR 指令消费。于是沿着一条长度为 $K$ 的表达式构造链，Z3 的 `Z3_simplify` 被逐层调用了 $K$ 次；而 Z3 C API 每次调用都会新建并销毁一个 `th_rewriter`（内部哈希表不跨调用保留），导致第 $k$ 步把前 $k-1$ 步已经扫过的几千到两万个历史 DAG 节点又从头遍历一遍，形成实打实的 $O(N^2)$ 重扫，且 **`40.4%～41.0%` 的调用返回 `after == before`（完全无变化）**！
  2. **紧随其后的“三连化简”冗余**：在 `executor.rs:2518`，每条符号 `Jump` 调 `solver.structural_bool(&Exp::Var(v))`——第一步 `translate_exp` 调 `ConstBinding::ast()` 刚跑完一次 `Z3_simplify` 得到不动点 `S`；第二步 `Ast::structural_bool`（`no_smt.rs:183`）查 `StructuralBoolCache` 未命中，立刻对同一个 `S` **再跑第二次 `Z3_simplify`（实测 `28,729` 次中 `99.5%` 完全无变化！）**；第三步进入 `dedup.rs:49` 检查反侧 `Not(Var(v))`，构造新节点 `Z3_mk_not(S)` 未命中缓存，**又跑第三次 `Z3_simplify`（实测 `29,018` 次中 `70.8%` 无变化）**！

---

### Insight 5：每轮 320～448 个必死 PMP `NA4` 错误叶 + `ArmErrorReplay` 漏设标志位，吞掉每次根提交一半时间并撑爆近 20 GiB 内存

- **【来自代码 + 来自实验数据】** 把 `scenario-B-retry.toml:53, 146-210`、`sail-riscv/model/pmp/pmp_control.sail:65-78`、`isla/isla-lib/src/executor/region_engine.rs:72-105` 和本轮 `probe_query_event` 串起来，抓到了一条完整的因果链：
  1. 配置中 `sys_pmp_grain = 10`（>= 1），且初态约束已对全部 64 个 `pmpcfg_n[0..63]` 声明了 `not (= ((_ extract 4 3) pmpcfg_n[i].bits) #b10)`（架构上禁止 `NA4`）。
  2. 但在推演区域内，`pmpcfg_n[i]` 是 8 位符号位向量（256 值），有限域索引既不从否定等式提取切片锚点，后续 `pmpAddrMatchType_encdec` 又把它映射成了四值枚举 `OFF | TOR | NA4 | NAPOT`。因此每次 `pmpCheck` 循环 64 次，**64 个条目无一例外全部闯入 `NA4 => assert(sys_pmp_grain < 1)`（即 `assert(false)`）**！
  3. 在 `region_engine.rs:78`，`solver.structural_bool(&reach)` 只孤立化简 `reach` 而不看初态否定断言（耗费 `6.08s`、平均 7,194 节点却判不出 `false`），于是每次都克隆执行帧并调 `arm_error_snapshot` 入队——第 1 轮 5 次 `pmpCheck` 就塞进 **320 个必死叶**（另有 `vmem_pte.sail:143` 冗余的 `assert(pte_W ==> pte_R)` 死叶，其实已被调用方 `pte_is_invalid` 排除，却在提交期单次 `CheckSatAssuming` 耗时 `7.2s～9.2s`！），8 轮 `LD`/`SD` 累计产生 **3,584 个必死叶**（这正是此前 `findings.md` 记录 `arm_error_snapshot` 占 19.76 GiB 堆内存的源头）。
  4. **代码级 Bug 放大器（`arm_error_replay.rs:20-21` + `smt.rs:3350-3352`）**：`smt.rs:3350` 原本写了旁路优化 `if !self.replaying_arm_entry || self.replay_assertions.is_none() { ast.simplify(); }`，意图是在回放时不重复跑 `Z3_simplify`；但 **`ArmErrorReplay::new` 只设了 `verifier.replay_assertions = Some(Vec::new())`，忘设 `verifier.replaying_arm_entry = true`**！加上 `parallel_errors.rs:51` 每个认证工作线程新建 `Context::new` 从头重译整条 23 万步前缀，导致本轮实测每叶原生 `CheckSatAssuming` 只需 **`0.16～0.31ms`**，回放准备却花掉 **`35～40ms`**（额外放大超 **100 倍**，在 Sv57 单次根提交就白耗约 **50 秒**）！

---

### Insight 6：物理几何错配与双重检查——8 字节访问最多跨 2 个 4KB 页却做最多 8 次 PTW；非对齐路径同一地址连做两次 64 项 PMP 检查

- **【来自代码】** 两个被模型写法掩盖的几何事实：
  1. **最多两页定理**：`width <= 8` 的 `[vaddr, vaddr + width - 1]` 至多跨越一个 4KB 页边界，涉及的虚拟页号永远只有 `vpn_0 = vaddr[63:12]` 和（仅当 `vaddr[11:0] > 4096 - width`，占页偏移不到 `0.2%` 时）`vpn_1 = vpn_0 + 1`，**绝不可能出现第 3 个虚拟页**。按字节循环逐次调 `translateDataAddr(vaddr + k)` 把一个“至多 2 页”的几何问题硬拆成了最多 8 次独立翻译。
  2. **同址双重 PMP+PMA 检查**：看 `sail-riscv/model/sys/vmem_utils.sail:130-141` 与 `185`（写侧 `238` 与 `263`）：当 `misaligned == true` 时，`translateDataAddr` 先调 `phys_access_check(access, priv, paddr, 1, false)`（跑满 64 次 `pmpMatchAddr` + `pmaCheck`）；返回 `Ok(paddr)` 后仅隔 5 行，`mem_read`／`mem_write_value` 又对**完全相同的 `(access, priv, paddr)`** 再调一次 `phys_access_check(access, priv, paddr, bytes, false)`（再跑 64 次 `pmpMatchAddr` + `pmaCheck`）！在奇地址 `bytes == 1` 的 8 轮里，这两次检查 **100% 重复**；在 `bytes > 1` 时后者区间 `[paddr, paddr + bytes)` 也已包含 `[paddr, paddr + 1)`（仅需留意 `misaligned_pma_check` 与访问异常优先级顺序，见下文点子 7）。
  3. **PMP 条目解码循环不变量重复计算 56 次**：单条 `LOAD`／`STORE` 执行期间，`pmpcfg_n[0..63]` 和 `pmpaddr_n[0..63]` **恒定不变**，但每次 `pmpCheck` 都重新调用 `pmpReadAddrReg(i)`（粒度掩码）并重新计算 NAPOT 的 `mask = pmpaddr ^ (pmpaddr + 1)` 与起止边界——在 `LD` 的 8 轮 × 每轮 7 次 `pmpCheck` 中，完全相同的 64 个 PMP 地址区间被重复解码了 **56 遍（共 3,584 次）**。

---

### Insight 7：入口译码预分叉让 `LOAD` 白干一倍活，而 85% 以上的 CPU 核全程闲置

- **【来自代码】** `isla/src/isarch/exec.rs:1913` 在调 `zexecute` 之前先跑 `encoding_paths`（不开启路径合并），把 `LOAD` 按 `(width, is_unsigned)` 拆成 7 个独立根任务（`LB, LBU, LH, LHU, LW, LWU, LD`）。但核对 `rv64d.ir:292280-292292`（对应 `base_insts.sail:291-294`）：
  ```sail
  match vmem_read(rs1, offset, width, Read(Data), false, false, false) {
    Ok(v)  => { X(rd) = extend_value(is_unsigned, v); RETIRE_SUCCESS },
    Err(e) => e,
  }
  ```
  `is_unsigned` **在整个 `vmem_read` 期间根本没被碰过一下**，只在最后写回 `X(rd)` 时决定零扩展还是符号扩展！因为入口提前拆成了两个任务，**`LH` 和 `LHU` 把两轮 `vmem_read` 完全重复算了两遍，`LW` 和 `LWU` 把四轮 `vmem_read` 完全重复算了两遍**。
- **【来自代码 + 来自实验数据】** 另一方面，`LOAD` 后期仅剩 5 个在途任务、`STORE` 仅剩 3～4 个在途任务，在 `-T 32`／`-T 64` 下有 **27～59 个核完全空闲**；现有嵌套臂并行 P-G（`parallel_arms.rs:67, 203`）对带回边的循环（`vmem_read_addr@149`）和带内存写的事务（`STORE`）直接禁用，对内层极度偏斜分支（如 `Bare` 0.01s 对分页 40s）也无法获得加速。

---

### Insight 8：有限域 `ground::AstEvaluator` 的三个盲区与守卫换代抖动；以及 `STORE` 写链对跨页读表的潜在污染

- **【来自代码 + 来自实验数据】** 检查 `isla/isla-lib/src/smt/finite_domain/ground.rs:79-138, 322-364`、`projection.rs:158-200` 与 `prefix_index.rs:378-402`：
  1. **非短路全树求值**：`ground::evaluate` 先把 `And`/`Or`/`Ite` 的所有子节点压栈求值；只要大守卫里任意一个无关分支含有自由符号变量（如 `vaddr`、`satp`、`mem`），第 94 行 `term(node)?` 立即中止整棵树返回 `None`，哪怕第 1 个合取项已经是 `(= 48 39) -> false`。
  2. **完全不识别枚举常量（`SortKind::Datatype`）**：`AstEvaluator::constant` 和 `projection::fold_bool` 只处理 `Bool` 与 `BV` 字面量，遇到 `cur_privilege == Machine`、`SATPMode == Bare` 等枚举构造子 100% 返回 `None`，退回 Z3 重建与化简。本轮在探针中加入支持 `Datatype` 与 Kleene 三值短路的影子求值器（`kleene_shadow_eval`），实测 **`mismatches = 0`**，即使在浅层前段也直接把 `ground` 命中数提高了 **2.6x～4.2x**。
  3. **守卫换代一刀切清空**：`guards_changed` 每次内层切换分支都把 `cache.active` 整层清空，`Rewrites` 仅保留 `current`/`previous` 两代，嵌套超过两层就把外层 1.8 万节点大守卫的锚点投影反复淘汰重算。
- **【来自代码 + 来自实验数据】** `STORE`（`exp2-store-90s`、`exp5-sd-sv39-75s`）的专属特征：前段翻译开销与 `LOAD` 完全同构（4 个宽度根 `SB/SH/SW/SD`，无 `is_unsigned` 重复），但进入 `vmem_write_addr` 后，每轮调 `SeqMemory::symbolic_write`（`isla/isla-lib/src/memory/sequential.rs:280-302`）逐字节套 `Exp::Store` 更新 `memory_var`。一旦后续轮次跨页触发 `read_pte`，`Select(memory_var, pte_addr)` 会被迫穿过前几轮数据写入的 `Store` 链（因为全符号物理地址下 Z3 必须考虑“刚写的数据字节是否恰好改写了下一页的页表项”——这在 RISC-V 真实硬件里属于自修改页表边界，却让 SMT 数组项复杂度陡增）。

---

## 2. 点子清单（按综合价值从高到低排序，共 12 条）

---

### 点子 1：【执行器层】免除顶层可合并区域入口前的双侧原生 `CheckSatAssuming`（先进入推演合并，死臂随延迟义务统一处理）

- **想法**：在 `executor.rs` 处理顶层符号 `Instr::Jump` 时，若当前分支策略允许路径合并（`mode != MergeMode::Off` 且静态 `FunctionRegions` 判定该 `pc` 是合法可合并区域），**跳过进入 `try_region` 之前那两次耗时的原生 `region_merge::feasible(&test_true)` / `feasible(&test_false)` 查询**（仅保留零成本的 `structural_bool` / `finite_domain_bool` 常数剪枝），直接进入 `region_merge::try_region` 推演两臂；只有在 `try_region` 发生推演拒绝需要回退成真正路径分叉（Fork）时，才补做原生可行性查询。
- **为什么有用**：直接砍掉占整场原生 SMT 时间 **82%～86%** 的 `outside_smt` 巨型查询，消除 `translateDataAddr@6` 与 `vmem_read_addr@149` 入口前每次数十秒到上千秒的阻塞，且 `isla-lib` 完全通用、与具体 ISA 无关。
- **涉及源码位置**：
  - `isla/isla-lib/src/executor.rs:2623-2695`（将 `mode` 与静态可合并区域判定提前到 `feasible` 原生查询之前）
  - `isla/isla-lib/src/smt/dedup.rs:39-60`（新增轻量只做结构/有限域判定的 `check_definitional_dead_branch`，或在预探可合并区域时临时启用 `skip_query`）
  - `isla/isla-lib/src/executor/region_merge.rs:1380-1565`（若 `try_region` 返回 `Separate` 回退分叉，在交付分叉任务前补验两侧可行性）
- **最小例子**：
  ```text
  现状：translateAddrWithPBMT 返回 r = ite(ok_cond, Ok(pa), Err(e))（含 5 层 PTW + 320 次 PMP）。
        紧接着 translateDataAddr@6 执行 `jump r is Err`：
        1) 先调原生 Z3 CheckSatAssuming(r is Err)      -> 卡 53s (Sv39) / ~200s (Sv57)
        2) 再调原生 Z3 CheckSatAssuming(!(r is Err))   -> 又卡 53s (Sv39) / ~200s (Sv57)
        3) 两边都 Sat，调 try_region 把结果重新拼回 ite(r is Err, Err(e), Ok_checked(pa))！
  改后：structural_bool 判非恒假 -> 直接进 try_region 推演两臂并拼成 ite，0 次入口原生查询！
  ```
- **预计收益依据**：实测 `exp5-sd-sv39-75s` 单次 `translateDataAddr@6` 双侧查询耗时 **>106s**（占前段总时间 72%）；2400s 基线 `outside_smt` 达 **`1,949.5s / 2,262.2s`（86.2%）**，7200s 日志达 **`3,263.8s / 3,969.4s`（82.2%）**。省掉后每个复杂根可直接节省 **300～600 秒**墙钟时间。
- **风险**：若某一臂实际上在路径约束下不可达（`Unsat`），推演执行该死臂可能触发本不该发生的范围/构造子义务或错误叶。但现有内层区域（`depth >= 1`）**本来就是这么工作的**：死臂内的义务全部以 `arm_guard => obligation` 形式登记（当 `arm_guard` 不可满足时蕴含式恒真，出口验证仍为 `Unsat` 无反例），死臂产生的错误叶在根提交时经 `ArmErrorQueries` 判 `Unsat` 自动丢弃。唯一要注意的是：若推演中途因 `Unknown` 切前缀回退分叉（`Separate`），必须在分叉出口补做可行性检查，避免放出 `Unsat` 路径。

---

### 点子 2：【模型层】非对齐访存的“至多双页分解”（最多做 2 次地址翻译，彻底消灭 `LD`／`SD` 的 8 轮重复 PTW）

- **想法**：利用“`width <= 8` 的连续虚拟地址区间 `[vaddr, vaddr + width - 1]` 最多跨越 1 个 4KB 页边界”的严格不变量，重构 `sail-riscv/model/sys/vmem_utils.sail` 中的 `vmem_read_addr` 与 `vmem_write_addr`（仅针对普通 `res == false` 的 `LOAD`/`STORE`）：
  1. 判断是否跨页：`crosses_page = (unsigned(vaddr[11..0]) + width > 4096)`。
  2. **页内情形（`!crosses_page`，覆盖全部对齐访问 + 99.8% 非对齐访问）**：只调用 **1 次** `translateDataAddr(vaddr, access, misaligned)` 得到基准物理页帧 `pbase`；后续拆分的 `n` 个子访问物理地址直接由页内偏移相加 `paddr_i = (pbase & ~0xfff) | (vaddr + i * bytes)[11..0]`，无需再跑第 2..8 次页表遍历与 TLB！
  3. **跨页情形（`crosses_page`）**：按 `misaligned_order` 先翻译首页起始地址（**第 1 次**翻译），在跨越 `0x1000` 边界的那个子访问处翻译次页首地址 `(vaddr & ~0xfff) + 0x1000`（**第 2 次**翻译），其余同属首页或次页的子访问全部直接复用对应页的 `(ppn, pbmt)`，只对各自字节做物理内存读写/PMP 检查（且若首页第一个子访问报页异常或 PMP 异常，立即按原顺序早退返回该异常，严格保持异常优先级与失败虚拟地址 `stval = vaddr + offset * bytes` 不变）。
- **为什么有用**：把 `LD`／`SD` 从“8 轮完整 5 层 PTW + 8 次 TLB 更新”直接降维成“**页内 1 次 PTW、跨页最多 2 次 PTW**”，从根源上砍掉第 3..8 轮的所有页表遍历与状态膨胀。
- **涉及源码位置**：
  - `sail-riscv/model/sys/vmem_utils.sail:151-206`（`vmem_read_addr`）
  - `sail-riscv/model/sys/vmem_utils.sail:215-280`（`vmem_write_addr`）
  - 重新生成 IR 时遵循 `specs/ir-workflow.md` 记录来源。
- **最小例子**：
  ```text
  奇地址 ld x7, 0(x6)，x6 = 0x8000_0ff9（跨页：前 7 字节在 vpn_0，最后 1 字节在 vpn_0 + 1）：
  现状：i = 0..7 跑 8 次 translateDataAddr -> 8 次查/写 64 槽 TLB + 多轮 5 层 pt_walk。
  改后：i = 0 翻译 0x8000_0ff9 得 ppn_0（i = 1..6 直接拼 ppn_0 @ offset）；
        i = 7 跨页翻译 0x8000_1000 得 ppn_1。总共永远不超过 2 次页表遍历！
  ```
- **预计收益依据**：`LD`／`SD` 的 PTW 调用次数从最多 8 次降到最多 2 次（页内分支仅 1 次），按单轮 PTW ~1,000–1,500s 计，直接省去 **6 轮 × 1,000s+ = 6,000s～9,000s+** 的核心工作量，属于典型数量级突破。
- **风险**：必须严格保持两项架构细节等价：① 跨页时若前序字节已在 `mem_read`/`mem_write` 触发物理访问异常（Access Fault），不能提前返回次页的 Page Fault（先跑完首页全部子访问的翻译+访存，再翻译次页即可自然保证顺序完全一致！）；② 若 `plat_enable_dirty_update = true` 或在 `STORE` 中前序字节写入了次页自己的 PTE（自修改页表极端情况），次页翻译放在首页子访问写完之后执行也 **100% 保持写后读语义一致**；唯一差别是同页第 2..7 字节原本在 `tlb` 开启时也是走 TLB hit（不重读 PTE），因此连 `Event::ReadMem` 访存事件序列都与原模型完全一致！

---

### 点子 3：【模型／配置层】单指令全符号探索下旁路非架构 `tlb`（或将 64 槽稠密向量改为最多 2 槽的精确关联表）

- **想法**：提供两个可选粒度（任选其一即可）：
  - **方案 3A（当 `plat_enable_dirty_update == false` 且做单指令探索时，旁路 TLB 读写，但保留同页复用）**：按 `vmem.sail:19-28, 305-306` 官方注释的设计，通过平台配置开关（例如 `sys_enable_tlb`）令 `lookup_TLB` 在未启用 TLB 时直接返回 `None()`、`add_to_TLB` 为空操作（配合点子 2 的同页复用，既不增加同页重复 `read_pte`，又彻底消灭 64 槽 `ztlb` 的 `vector_update`／`vector_access` 与 `translate_TLB_hit` 分支）。
  - **方案 3B（若不改双页分解、保留完整 TLB 语义）**：把 `ztlb` 在符号执行下的 64 槽哈希桶向量改为**容量为 2 的 FIFO 小数组／关联表**（单条 `LOAD`／`STORE` 最多只会插入 2 个不同页的 TLB 项！）。2 槽关联查找只需 2 次 `vpn == ent.vpn` 比较，而不是 64 路 `vpn[5:0] == idx` 写广播 × 64 路读嵌套 `ite`（从 **4,096 路组合降到 2 路**，降幅 **2000 倍**！）。
- **为什么有用**：直接干掉 2400s 基线排名第 1 的独占热点 `translate_TLB_miss@129`（`1,745.8s`），并在方案 3A 下彻底消除第 2..8 轮里 `translate_TLB_hit` 的整套重复执行。
- **涉及源码位置**：
  - `sail-riscv/model/sys/vmem_tlb.sail:73-161`（`ztlb` 定义、`lookup_TLB`、`add_to_TLB`）
  - `sail-riscv/model/sys/vmem.sail:308-311, 355-360`
- **最小例子**：
  ```text
  现状：add_to_TLB 用符号 vpn[5:0] 调 vector_update 更新 64 个槽位；下轮 lookup_TLB 调 vector_access
        展开 64 层 ite，每层里面又是上一轮的 64 个条件构造子。
  方案 3B：单条指令从空 TLB 出发最多产生 2 次 miss，用 2 槽表 [slot0, slot1] 精确存最近 2 项，
        语义在 <=2 次插入内与 64 槽直接映射表 100% 等价（甚至无哈希冲突误驱逐），AST 缩小 30～60 倍！
  ```
- **预计收益依据**：2400s 基线中仅 `translate_TLB_miss@129` 独占耗时就达 **`1,745.8s`**，`translate@5` 独占 `131.4s`（7200s 中分别为 **`5,158.9s`** 与 `750.9s`）。消除 64 槽符号更新与 64 路读取后，这部分开销将下降 **1～2 个数量级**。
- **风险**：`SFENCE.VMA` 等专门测 TLB 刷新的指令若在多指令序列下需要 TLB，可通过配置项仅在单指令 `solve-state` 或 `sys_tlb_entries = 2` 下启用；单指令 `LOAD`／`STORE` 下 `tlb` 不属于架构可观察状态（`target.reg_list()` 不含 `tlb`），零外部可见差异。

---

### 点子 4：【SMT 层】终结 `ConstBinding` 的“逐步 `Z3_simplify`”瀑布——改为构造期轻量局部折叠 + 消费点按需单次化简，并修复 `Jump` 三连化简

- **想法**：分两步砍掉占总化简时间 **88.6%** 的冗余调用：
  1. **修复立竿见影的“三连化简”（零风险纯赚）**：
     - 在 `Ast::simplify` 完成时，若输出是布尔 sort（或调用方随后会查 `structural_bool`），顺手把 `(before, after, truth)` 记入 `Context` 的已化简集合（例如 `simplified_fixpoints: AHashSet<Z3_ast>` 或直接写入 `StructuralBoolCache`），使紧随其后的 `executor.rs:2518` `structural_bool(Var(v))` **100% 命中缓存，不再对刚化简完的 `S` 重跑第二次 `Z3_simplify`**（消灭 `99.5%` 无变化的重复调用）。
     - 在 `smt/dedup.rs:49` 与 `no_smt.rs:70` 中，遇到 `Exp::Not(inner)` 时，直接改查 `structural_bool(inner).map(|b| !b)`，**不再构造新节点 `Z3_mk_not(S)` 去触发第三次 `Z3_simplify`**！
  2. **把 `ConstBinding::new(ast, pending = true)` 改为“仅对含可约红基（Redex）或跨区域消费节点按需化简”**：
     - 构造 `Def::DefineConst` 时，`translate_exp` 已经做过 `rewrite::apply`。在此处补一个纯 C API 指针级的常数/恒等轻量折叠（如 `Extract`/`ZeroExtend`/`Concat`/`Bvand`/`Bvor`/`Eq`/`Ite` 在字面量或相同子节点上的 $O(1)$ 折叠，耗时纳秒级），然后默认设 **`pending = false`**（不在每次被下一个 `DefineConst` 拼接时调 `Z3_simplify`！）。
     - 只在真正的**消费边界**——即 `Ast::structural_bool_uncached`（分支条件判定）、`structural_i128`／`bitvector_range`（标量范围推导）、以及 `z3_assert`（非回放路径）——对最终拼好的根表达式调用 **1 次** `Z3_simplify`，并将化简结果回写到对应的根 `ConstBinding`！
- **为什么有用**：把长度为 $K$ 的定义链上的 $K$ 次 `th_rewriter` 全图扫描（$O(K \cdot |G|)$）压缩成消费点的 **1 次**全图扫描（$O(|G|)$），直接命中增量重写之后最大的剩余 CPU 热点。
- **涉及源码位置**：
  - `isla/isla-lib/src/smt/const_binding.rs:13-46`
  - `isla/isla-lib/src/smt.rs:3433-3440`（`Def::DefineConst`）
  - `isla/isla-lib/src/smt/no_smt.rs:69-71, 171-215`（`StructuralBoolCache` 与 `Not` 穿透）
  - `isla/isla-lib/src/smt/dedup.rs:49`
  - `isla/isla-lib/src/smt/rewrite.rs:143-203`（补充基础局部常量折叠，确保 `sign_extension_parts` 等模式匹配不因推迟化简而漏识别）
- **最小例子**：
  ```text
  IR 连续计算：t1 = a + b; t2 = zero_ext(t1); t3 = t2 << 3; t4 = (t3 == c); jump t4
  现状：读 t1 调 Z3_simplify(t1) -> 读 t2 调 Z3_simplify(t2) -> 读 t3 调 Z3_simplify(t3)
        -> 读 t4 调 Z3_simplify(t4) -> executor.rs:2518 再调 Z3_simplify(t4) -> dedup.rs:49 再调 Z3_simplify(!t4)
        共调 6 次 Z3_simplify，把 a, b 的万级节点子图重扫 6 遍！
  改后：t1..t4 直接拼 Z3 AST（Z3 内部自动哈希共享），只在 jump t4 的 structural_bool 调 1 次 Z3_simplify(t4)，
        !t4 直接复用结果。6 次降为 1 次！
  ```
- **预计收益依据**：本轮三组探针实测 `const_binding.rs:46` + `executor.rs:2518` + `dedup.rs:49` 合计占全部 `Z3_simplify` 时间的 **91% 以上**（`LOAD` 90s 中 `183.0s / 200.2s`；`LD` 单核 90s 中 `59.9s / 67.4s`，占该线程全部 CPU 的 **56%**），且 `40.5%～99.5%` 为无变化调用。消除逐步重扫预计可再砍掉 **50%～70% 的 `libz3` 化简 CPU**。
- **风险**：`smt/rewrite.rs` 的 `mask-and`、`sign-bound` 及 `no_smt.rs` 的 `bitvector_range` 若依赖子节点已完成常量折叠（如 `extract(63,63, sign_ext(x))`），需在 `rewrite::apply` 保留基础局部代数折叠，并用现有单测回归确认 `sign_extension_parts` 和 `structural_int_bounds` 命中率不退化。

---

### 点子 5：【SMT／执行器层】掐死每轮 320～448 个必死错误叶，并修复 `ArmErrorReplay` 漏设 `replaying_arm_entry = true` 的重放放大 Bug

- **想法**：从“源头剪枝”和“提交加速”两端同时下手：
  1. **一行修复 `ArmErrorReplay` 重放化简 Bug**：在 `isla/isla-lib/src/smt/arm_error_replay.rs:21` 创建 `verifier` 时补上 `verifier.replaying_arm_entry = true;`（并对回放期的 `ConstBinding` 不触发 `Z3_simplify`，直接用 `raw_ast` 交给原生求解器），同时对同一线程内的错误叶复用主 `Context` 已翻译好的前置断言切片，避免 `parallel_errors.rs:51` 每个线程新建 `Context` 把 23 万步前缀重新翻译化简一遍。
  2. **在有限域索引中纳入初态“单切片不等式”排除（源头消灭 3,584 个 PMP `NA4` 死叶）**：`scenario-B-retry.toml:146-210` 已有初态断言 `not (= ((_ extract 4 3) pmpcfg_n[i].bits) #b10)`。在 `PrefixIndex` 登记初态断言时，对形如 `(not (= (extract hi lo sym) const))` 且 `hi - lo + 1 <= 4` 的窄位切片自动注册有限域排除值，使 `pmpAddrMatchType_encdec` 遇到 `ent[A] == 0b10` 时当场由 `finite_domain_bool` 判 `Unsat` 剪掉，**根本不进入 `NA4` 分支、不触发 `assert(sys_pmp_grain < 1)`、不产生快照**！
  3. **入队前用当前活动守卫做轻量局部矛盾消解（消灭 `vmem_pte.sail:143` `pte_W ==> pte_R` 死叶）**：在 `region_engine.rs:78` 准备调昂贵的 `arm_error_snapshot` 前，检查失败条件是否已被外层活动守卫子句直接否定（例如外层守卫含 `!(R==0 & W==1)`，当前失败条件是 `W==1 & R==0`，小规模布尔传播即可在微秒级证伪，省掉提交期 `7.2s～9.2s` 的整图 `CheckSatAssuming`）。
- **为什么有用**：既省掉每次根提交 **40～65 秒**的错误叶重放与求解时间，又一举消掉 `arm_error_snapshot` 高达 **19.76 GiB** 的内存占用，防止长跑触发栈/内存压力。
- **涉及源码位置**：
  - `isla/isla-lib/src/smt/arm_error_replay.rs:19-24`
  - `isla/isla-lib/src/smt.rs:3349-3353, 3435-3438`
  - `isla/isla-lib/src/executor/region_merge/parallel_errors.rs:29-63`
  - `isla/isla-lib/src/smt/finite_domain/prefix_index.rs`（窄 `Extract` 否定初态约束索引）
  - `isla/isla-lib/src/executor/region_engine.rs:76-86`
- **最小例子**：
  ```text
  现状：pmpcfg_n[0..63] 虽有初态约束 A != 0b10，但 64 项每次 pmpCheck 全进 NA4 触发 assert(false)，
        单次 translateAddrWithPBMT 攒下 320 个错误叶；提交时 ArmErrorReplay 因 replaying_arm_entry=false
        逐叶调 Z3_simplify，每叶 check 仅 0.2ms 却花 40ms 重放，外加 pte_W==>pte_R 单叶卡 9.2s！
  改后：A == 0b10 在解码处直接被有限域判假剪枝 -> 320 个 NA4 错误叶降为 0！剩余少量错误叶免重放化简，耗时 <0.5s！
  ```
- **预计收益依据**：实测 `exp2-store-90s` 中 `SB` 的 `translateAddrWithPBMT@13` 提交期花掉 **~50s**（占该根总时长 `104.7s` 的一半），`exp4/exp5` Sv39 提交期花掉 **~21s**（含 `vmem_pte.sail:143` 单次 `7.2s～9.2s`）；8 轮 `LD`/`SD` 共有 56 次 `pmpCheck`（3,584 个死叶），剪除后可省下数千秒 CPU 与近 20 GiB 内存。
- **风险**：`arm_error_replay.rs:74` 已有专门单测断言 `cached.replay_assertions` 与 `old` 的字符串/语义一致——注意该单测第 122 行直接用 `assert_eq!(actual, expected)` 比较了 `Z3_ast` 指针！因此若打开 `replaying_arm_entry = true` 跳过 `z3_assert` 的 `simplify()`，需同步把单测中的“指针相等断言”改为“语义等价断言”（正如 `smt.rs:3349` 注释所写：*“只需恢复等价的断言，原生求解器在消费这些 AST 时处理它们”*）。

---

### 点子 6：【调度／入口层】合并 `LOAD` 有无符号双胞胎任务（砍掉 40% 重复根），并对 `LD`／`SD` 按对齐拆分粒度做子域并行分片（吃满 40+ 空闲核）

- **想法**：把“减少无谓分叉”和“增加有效并行度”结合起来：
  1. **消除 `LOAD` 的 `is_unsigned` 预分叉双倍白干**：在 `exec.rs:1913` 入口编码阶段，对同一 `width` 的 `(LB, LBU)`、`(LH, LHU)`、`(LW, LWU)` 保留 `is_unsigned` 为符号布尔值进入 `zexecute`（`vmem_read` 完全共享同一棵合并 DAG，最后在 `extend_value(is_unsigned, val)` 用 1 个 `ite` 合并写回 `X(rd)`；出口缓存/枚举已原生支持符号 `is_unsigned`）！慢根数量立刻从 **5 个（`LH, LHU, LW, LWU, LD`）减为 3 个（`width=2, 4, 8`）**！
  2. **把空闲的 40+ 核真正用在对数级重根上（完备子域正交分片，零探索限制）**：对 `width = 4` 和 `width = 8`（尤其 `LD` 与 `SD`），按互斥完备的低位对齐/跨页谓词在 `solve-state` 内部自动切成正交子批次并行跑（全部子批次并集 == 100% 原始全符号域，不丢任何一条路径！）：
     - 分片 1（自然对齐，`vaddr & (width - 1) == 0`）：`n = 1`，**只需 1 轮**，预计 ~100–200s 完成；
     - 分片 2（非对齐且页内，`vaddr & (width - 1) != 0 && vaddr[11:0] <= 4096 - width`）：可进一步按 `ctz(vaddr[2:0])` 切成 `bytes = 4 (n=2)`、`bytes = 2 (n=4)`、`bytes = 1 (n=8)` 三个具体循环次数子片！**注意一旦 `n` 和 `bytes` 在子片内变成具体常数，`split_misaligned` 的符号循环边界和 `read_ram`／`subrange_bits` 的动态位宽全部坍缩成具体常数**！
     - 分片 3（非对齐且跨 4KB 页，`vaddr[11:0] > 4096 - width`，对于 `LD` 只有 `0xff9..0xfff` 共 **7 个具体页内偏移**！）：甚至可以直接把这 7 个偏移拆成 **7 个并发子任务**扔给空闲的 40 个核并行跑，每个子任务里 `n`、`bytes`、连第几轮跨页（`i_cross`）都是 **100% 具体常数**！
- **为什么有用**：不仅消灭了 `LH/LHU`、`LW/LWU` 的双倍重复计算，而且**一举把动态循环次数、动态读写位宽、跨页轮次位置三大符号不确定性通过“7+4 个完备正交分片”全部变成具体常数，同时把闲置的 40+ 个核吃满**！
- **涉及源码位置**：
  - `isla/src/isarch/exec.rs:1520-1670, 1910-1925`（编码入口合并与正交谓词分片批调度，可直接复用现有 `SolveBatch` 与增量缓存/合并框架，但放开 `path_cache` 对多正交分片写入同一目录的限制）
  - `isla/src/isarch/path_cache.rs`（允许同一 clause 的互斥正交分片汇总写入同一份 DAG 缓存段）
- **最小例子**：
  ```text
  LD（width=8）全符号域 ≡ 互斥完备并集：
    Batch 0: vaddr[2:0] == 0b000                           (对齐: n=1, bytes=8, 不跨页)   -> 1 核 ~120s
    Batch 1: vaddr[2:0] == 0b100 & vaddr[11:0] <= 0xff8    (n=2, bytes=4, 页内)           -> 1 核
    Batch 2: vaddr[1:0] == 0b10  & vaddr[11:0] <= 0xff8    (n=4, bytes=2, 页内)           -> 1 核
    Batch 3: vaddr[0]   == 0b1   & vaddr[11:0] <= 0xff8    (n=8, bytes=1, 页内)           -> 1 核
    Batch 4..10: vaddr[11:0] == 0xff9, 0xffa, ..., 0xfff   (7 个跨页具体偏移，各自并行！) -> 7 核
  总共只用 11 个核（机器有 32～64 核），无任何探索裁剪，每个核内部连 split_misaligned 和跨页位置都完全具体化！
  ```
- **预计收益依据**：仅合并 `LH/LHU` 与 `LW/LWU` 就立省 2 个数千秒慢根；正交分片把原本单核串行扛下全部 `{n=1,2,4,8} × {页内, 第2/4/6/8轮跨页}` 混合 `ite` 的超级单根拆成 11 个轻量具体循环根并行执行，在 32 核上预计带来 **5x～15x** 墙钟缩短。
- **风险**：需要扩展 `path_cache` 支持单个 clause 多个互斥分片的 DAG 段追加（目前 `exec.rs:1540` 有 `assert!(!samples.path_cache.enabled() || batches.len() == 1)`，改为分片独立子段并入 manifest 即可）。

---

### 点子 7：【模型层】合并非对齐路径同一地址的双重 `phys_access_check` + 将 PMP 64 项解码与特权模式计算外提到循环外

- **想法**：对 `sail-riscv/model/` 做两处严格等价的去重重构：
  1. **消除每次非对齐子访问的同址双倍 PMP+PMA 检查**：在 `vmem_utils.sail:133` 与 `185`（及 `vmem_write_addr:238, 263`），当 `misaligned == true` 时，`translateDataAddr` 调完 `phys_access_check(access, priv, paddr, 1, false)` 和 `misaligned_pma_check` 后，紧接着 `checked_mem_read/write` 又对同一 `paddr` 调 `phys_access_check(access, priv, paddr, bytes, false)`。因为子访问宽度 `bytes` 来自 `split_misaligned`，当 `bytes == 1` 时两次检查完全等同；即便 `bytes > 1`，只需先做一次 `phys_access_check(access, priv, paddr, bytes, false)` 再做 `misaligned_pma_check(paddr, access, pbmt)`（注：若 `[paddr, paddr+bytes)` 后半段触发 PMP Access Fault 而起始字节是 NC Alignment Fault，核对 `mem.sail:154-168` `highestPriorityAlignmentOrAccessFault` 可知 **Access Fault 优先级为 1 高于 Alignment Fault 的 0**，合并成一次宽度为 `bytes` 的检查不仅少跑 64 次 PMP，且优先级与规范一致！稳妥起见对 `bytes == 1` 更是 100% 恒等）。
  2. **PMP 64 项配置与地址区间预解码外提**：在单次 `vmem_read_addr`／`vmem_write_addr` 入口（甚至指令入口），`cur_privilege`、`mstatus`、`satp`、`pmpcfg_n[0..63]`、`pmpaddr_n[0..63]` 全部是只读不变量。预先算好 `priv = effectivePrivilege(...)`、`sv_mode = translationMode(priv)`，以及 64 个 PMP 项的 `(match_type, begin_nat, end_nat, allowed_bool)` 数组传入内层，避免在 5 层 PTW + 8 轮访存里把相同的 `effectivePrivilege`、`translationMode`、`pmpReadAddrReg` 和 NAPOT 掩码重算 **56 遍**。
- **为什么有用**：本轮 `exp1-load-90s` 实测中，仅第 1 轮前 90 秒里 **`pmpMatchAddr` + `pmpCheck` + `pmpReadAddrReg` + `pmpRangeMatch` 的独占区域耗时就高达 `332.5 秒`**（远超 `pt_walk` 本身！）。砍掉非对齐双倍检查直接省一半，预解码再省掉每轮 64 次位掩码与寄存器读取构造。
- **涉及源码位置**：
  - `sail-riscv/model/sys/vmem_utils.sail:120-145, 178-196, 234-270`
  - `sail-riscv/model/sys/mem.sail:211-296`（提供已通过物理权限检查的内部读写入口）
  - `sail-riscv/model/pmp/pmp_control.sail:56-133`
- **最小例子**：
  ```text
  奇地址 LD 跑 8 轮（bytes = 1）：
  现状：每轮 PTW 5 次 pmpCheck + translateDataAddr 1 次 pmpCheck(width=1) + checked_mem_read 1 次 pmpCheck(width=1)
        = 每轮 7 × 64 = 448 次 pmpMatchAddr，8 轮共 3,584 次（若配合点子 2 双页分解 + 去重，直接降到 2×5 + 8×1 = 18 × 64 = 1,152 次，且每项无需重算 NAPOT 掩码）！
  ```
- **预计收益依据**：90 秒探针实测 PMP 系列站点占全部区域独占时间的 **66% 以上**（`332.5s / 500.7s`），7200s 日志中 `pmpMatchAddr@46` 独占 `853.2s`、`effectivePrivilege@17` 独占 `341.5s`。合并双重检查 + 预解码预计减少 PMP 相关耗时 **50%～75%**。
- **风险**：对于 `bytes in {2, 4}` 的非对齐子访问，需用 1 个微型夹具核对“第 0 字节落在 `misaligned_fault = AlignmentFault` 区域、第 1 字节越过 PMP 禁止边界”时的异常优先级是否与原分步写法完全一致（若只想零风险，仅在 `bytes == 1` 或已传已检标志时跳过第二次检查，也能覆盖最慢的 8 轮奇地址情况）。

---

### 点子 8：【SMT 有限域层】将 `ground::AstEvaluator` 升级为支持 `Datatype` 枚举与位向量吸收律的 Kleene 三值惰性短路求值器

- **想法**：改造 `isla/isla-lib/src/smt/finite_domain/ground.rs` 与 `projection.rs:158-200`：
  1. 用自顶向下带记忆化的三值域 `Val3 { Bool(bool), Bits(B129), DtCtor(Z3_ast), Unknown }` 替代现有的全地面求值器：遇到自由符号变量或 `Select` 返回 `Unknown` **而不中止整棵树**。
  2. 对 `And`（见 `false` 立返 `false`）、`Or`（见 `true` 立返 `true`）、`Ite`（先算条件，条件为真/假时**根本不访问另一侧上万节点的符号子树**；条件为 `Unknown` 时若两侧求得相同具体值也直接返回该值）、`Bvand`（见全 0 掩码立返 0）、`Bvor`（见全 1 立返全 1）做严格短路。
  3. 在 `constant` 与 `fold_bool` 中支持 Z3 零元枚举构造子 `SortKind::Datatype` + `DeclKind::DT_CONSTRUCTOR`（同一 `Context` 内 Z3 对构造子哈希驻留，两个零元枚举构造子相等当且仅当 `Z3_ast` 指针相等！），并在 `projection::fold_bool` 中补齐具体位向量算子折叠。
- **为什么有用**：彻底打通 `cur_privilege`、`SATPMode` 等枚举锚点的直接求值盲区，并在第 2..8 轮含 1.8 万节点的大守卫上直接短路判定，避免回退 `Z3_update_term` + `Z3_simplify`。
- **涉及源码位置**：
  - `isla/isla-lib/src/smt/finite_domain/ground.rs:79-222, 297-414`
  - `isla/isla-lib/src/smt/finite_domain/projection.rs:79-96, 158-200`
  - `isla/isla-lib/src/smt/finite_domain/rewrites.rs:191-199, 248-253`
- **最小例子**：
  ```text
  守卫 G = (and (= cur_privilege Supervisor) <18,000 节点的 PTW 符号公式>)
  代入候选 cur_privilege -> Machine：
  现状：AstEvaluator 不认识枚举 Machine，且遍历右子树遇到自由变量 vaddr 立即返回 None -> 重建 AST 调 Z3_simplify！
  改后：左子式 DtCtor(Machine) == DtCtor(Supervisor) 求得 Bool(false)，And 立即短路返回 Some(false)，耗时 <1 微秒，右子树 0 访问！
  ```
- **预计收益依据**：本轮在 `.worktree/isla-carbon-ideas-20261125` 实装影子三值求值器（`carbon_probe.rs`），5 组探针共测试数千次未命中调用，**不一致数 `mismatches = 0`**，`AstEvaluator` 命中数提升 **2.6x～4.2x**；在 2400s/7200s 第二轮进入深层切片投影阶段（`result-z3-simplify-callers.md` 中 `narrow` + `excludes_branch_candidate` 占 60.5% 化简栈），收益会进一步放大。
- **风险**：极低。三值 Kleene 逻辑与 `B129` 精确位运算均为保守健全推导（无法确定时返回 `Unknown` 走原路径），且已在真实 `LOAD`/`STORE` 上实测零偏差。

---

### 点子 9：【数据结构层】按 `guard_depth` 栈式管理 `AnchorProjection` 与容量淘汰缓存（消除内层分支切换对外层大守卫投影的反复清空）

- **想法**：
  1. 在 `PrefixIndex`（`isla/isla-lib/src/smt/finite_domain/prefix_index.rs:378-402`）中，把单一扁平的 `cache.active: ProjectionLayer` 改成按事务守卫深度索引的栈 `active_layers: Vec<ProjectionLayer>`。当第 $d$ 层切换分支调 `guards_changed(depth)` 时，**只 `truncate(depth)` 弹出内层新增守卫层，完整保留 `0..depth` 外层大守卫（如第 1 轮未返回守卫、外层翻译成功守卫）已经建好的 `dependencies`、`affected` 节点集与候选残余缓存**！
  2. 将 `StructuralBoolCache`（`no_smt.rs:196`，满 16,384 条整表 `clear`）和 `Rewrites::subgraphs`（`rewrites.rs:408`，满 65,536 条整表 `clear`）改为双桶世代交替（2-bucket clock/aging：新桶写满时丢弃旧桶、保留当前桶热项），消除悬崖式整表失忆。
- **为什么有用**：本轮 90 秒探针中 `guards_changed` 就被调用了 **`239,413` 次**（`LOAD`）和 **`137,145` 次**（`STORE`）！每次内层 `pmpCheck` 或 `pt_walk` 翻一个分支，就把外层大守卫的锚点依赖图全盘抹掉，导致后续锚点一遍遍重扫 1.8 万节点的外层守卫。
- **涉及源码位置**：
  - `isla/isla-lib/src/smt/finite_domain/prefix_index.rs:110-165, 361-403`
  - `isla/isla-lib/src/smt/finite_domain/rewrites.rs:70-120, 408-413`
  - `isla/isla-lib/src/smt/no_smt.rs:156-205`
- **最小例子**：
  ```text
  深度 1 挂着 18,000 节点的大守卫 G_loop；深度 8 在 pmpCheck 里连翻两次小分支：
  现状：guards_changed 清空整个 cache.active，且 Rewrites 只有 current/previous 两代，2 次翻转后 G_loop 的投影彻底丢失，第 3 次重扫 18,000 节点。
  改后：深度 8 翻转只弹出 layer[8..]，layer[1] 上的 G_loop 依赖索引与单锚点投影全程常驻！
  ```
- **预计收益依据**：消除深层循环内对稳定外层守卫的 $O(\text{分支数} \times |G_{\text{outer}}|)$ 重复图遍历与重复投影化简；双桶交替避免长跑越过 16K/64K 阈值后的周期性抖动，且内存上限严格可控（不像全局打开增量选择图那样涨 36% RSS）。
- **风险**：栈式分层必须严格与 `choice_guards` / `transaction_conditions` 的截断深度 `depth` 对齐，确保被回滚的守卫 AST 引用及时 `Z3_dec_ref` 不泄漏。

---

### 点子 10：【内存模型层｜针对 `STORE`】`SeqMemory` 连续多字节写的词法偏移快路与跨页 `read_pte` 别名隔离

- **想法**：针对 `STORE`（尤其 8 字节 `SD`）进入多轮写循环后的两个专属膨胀点：
  1. **同基址偏移读取/写入的代数消解**：在 `SeqMemory`（`isla/isla-lib/src/memory/sequential.rs:68-80, 280-292`）或 `smt/rewrite.rs` 中，对形如 `Select(Store(M, base + c1, b1), base + c2)`（其中 `c1 != c2` 且 `|c1 - c2| < 4096` 为具体常数偏移）直接静态穿透为 `Select(M, base + c2)`，避免 Z3 保留冗余数组嵌套。
  2. **合入对齐子域/双页分解后按整块提交 `Store` 链**：配合点子 2，同一页内的连续字节在所有权限检查通过后一次性更新 `memory_var`，避免每写 1 字节就刷新一次 `ram_version` 触发区域内存版本合并。
- **为什么有用**：减少 `SD` 8 轮循环中 `DefineConst(memory_var, Store(...))` 的版本层数，并避免跨页第 2 次 `pt_walk` 的 `read_pte` 在无需别名时背负前序字节的 `Store` 条件链（对可能别名的地址仍保留精确 `Store` 语义）。
- **涉及源码位置**：
  - `isla/isla-lib/src/memory/sequential.rs:68-80, 255-303`
  - `isla/isla-lib/src/smt/rewrite.rs`
- **最小例子**：
  ```text
  SD 写 addr+0, addr+1, ..., addr+6 后，第 7 字节跨页触发 read_pte(pte_addr)：
  pte_addr 低 3 位恒为 0b000（8 字节对齐 PTE），而奇地址写入的 addr+0 (低位非0) 等明显不对齐字节或同基址不同偏移字节可直接消去无关 Store 层。
  ```
- **预计收益依据**：降低 `STORE` 后段终态见证求解（`QF_AUFBV` 数组理论）的 `Store/Select` 深度，防止 `SD` 在第 2..8 轮完成合并后卡在出口/终态数组求解。
- **风险**：**绝不能**无条件假设数据写地址 `paddr` 与次页 `pte_addr` 不重叠（全符号前态允许写操作覆盖页表页本身！），只可消去代数上可证不等的索引（如 `base + c1` 与 `base + c2`，或低位对齐矛盾的字节）。

---

### 点子 11：【Z3 接口层｜非常规角度】维护 `Context` 级“已达化简不动点”位集（`is_simplified_fixpoint`），零成本拦截无变化重复化简

- **想法**：此前 `findings.md` 发现 Z3 `d6c9b4fbb` 对极少数等式（如 `(= #xff (bvshl #xfe k))`）二次调用 `Z3_simplify` 会交换左右两边，因此不能假定**所有**化简输出再次化简都指针不变；**但是反过来有一个 100% 成立的数学事实**：如果某次调用 `out = Z3_simplify(ctx, in)` 返回了 **`out == in`（指针完全未变，占比高达 40.5%！）**，那么在同一组参数下再次调用 `Z3_simplify(ctx, in)` **必然永远返回 `in`**！更进一步，即使 `out != in`，只要把 `(in -> out)` 存入轻量级 `(Z3_ast_id -> Z3_ast)` 缓存，并对 `out == in` 的节点在 `BitSet`（按 `Z3_get_ast_id` 索引）中打上 1 bit 标记，后续任何入口（`ConstBinding`、`z3_assert`、`structural_bool`、`dedup`、`projection`）再碰到该 AST，**只需 1 次位图查询（2 纳秒）即可直接返回，连 C FFI 和 `th_rewriter` 构造都不用进**！
- **为什么有用**：哪怕在点子 4 实施前或实施后，多个不同调用点（定义链、分支去重、断言缓冲、有限域残余）仍会反复接触同一批 Z3 AST 节点；1 bit/AST 的不动点位图几乎不占内存（100 万个 AST 仅 128 KB！），却能通杀全仓所有 `Ast::simplify` 调用点的重复无用功。
- **涉及源码位置**：
  - `isla/isla-lib/src/smt.rs:1397-1432`（`Ast::simplify`）
  - `isla/isla-lib/src/smt.rs:1060-1099`（`Context` 内挂载按 `(ast_id, is_default_params)` 索引的不动点集合；注意只有保活或带弱校验 `Z3_ast` 指针一致时命中，防止 AST 释放后 ID 复用误判——存 `AHashSet<(usize, u32, bool)>` 或仅对存活于 `decls`/`StructuralBoolCache` 的节点标记即可 100% 防 ID 复用）。
- **最小例子**：
  ```text
  ast S 经 ConstBinding 化简后返回 S 自身（before == after）：记录 fixpoint.insert(S)。
  随后 executor.rs:2518、z3_assert、projection 再次对 S 调 simplify() -> 查表命中直接 return！
  ```
- **预计收益依据**：本轮全量实测所有 `Ast::simplify` 调用中有 **`35.1%～37.4%`（`279,291 / 747,758` 次）** 返回 `before == after`（其中 `executor.rs:2518` 高达 `99.5%`、`rewrite.rs:135` 高达 `95.9%`、`dedup.rs:49` 高达 `70.8%`、`smt.rs:3351` 高达 `48.8%`）。
- **风险**：Z3 释放死 AST 后可能回收 `ast_id`；只要缓存条目自身持有 `Z3_inc_ref`（配合固定上限双桶淘汰，如 65,536 条），Z3 保证存活期间指针与 ID 唯一，零误判风险。

---

### 点子 12：【架构／函数级摘要层｜出人意料的角度】单指令内纯观察子函数的符号模板实例化（1 次符号执行 + $k$ 次 AST 代入，替代 $k$ 次重跑）

- **想法**：跳出“怎么把第 2..8 轮跑快一点”的思维定式——问一句：**为什么第 2..8 轮要重新解释执行一遍 IR？**
  在单条 `LOAD` 指令中（旁路非架构 `tlb` 后，且 `plat_enable_dirty_update = false`），`translateDataAddr(v, Load(Data), true)` 所读取的全部环境状态（`satp`、`mstatus`、`cur_privilege`、`menvcfg`、`senvcfg`、`mseccfg`、`pmpcfg_n[0..63]`、`pmpaddr_n[0..63]`、初始内存数组 `initial_memory`）在整个循环期间 **100% 只读不变**！唯一变化的参数只有 64 位虚拟地址 `v`！
  因此，如果对一个全新自由占位符符号 `v_param : BitVec(64)` **只符号执行并合并 1 次** `translateDataAddr(v_param, Load(Data), true)`，得到其合并返回值 `Result(v_param)`、延迟义务 `Oblig(v_param)` 和带守卫的页表读事件模板 `Events(v_param)`；那么循环第 $k$ 轮（或双页分解的第 1、第 2 页）调用 `translateDataAddr(vaddr_k)` 时，**只需做一次 `Z3_substitute(template, v_param -> vaddr_k)` 实例化即可直接拿到精确结果**！
- **为什么有用**：单次 `translateDataAddr` 符号执行要跑 23 万条 IR 指令、几千个合并点、耗时几十到上千秒；而对合并后的 1.5 万节点结果 DAG 做一次 `Z3_substitute` 只需 **几毫秒**——把跨轮次重复调用的开销直接压缩 **10,000 倍**！不仅对标量 `LOAD` 有效，将来做 RVV 向量段访存（`VLSEG`/`VSSEG`、`VLX`/`VSX`，一条指令 8～64 个元素全在调同一个 `translateDataAddr`！）更是王炸级通用武器！
- **涉及源码位置**：
  - `isla/isla-lib/src/executor/region_merge.rs`（对满足“无全局寄存器写、无内存写、`ram_version` 未变”的函数调用建立 `(fn_id, const_args, env_version) -> ParametricSummary` 缓存）
  - `isla/isla-lib/src/smt.rs`（参数符号替换与带守卫 `ReadMem` 事件克隆替换）
- **最小例子**：
  ```text
  第一次调 translateDataAddr(e0, Load(Data), true)：
    用 fresh v_param 跑完 1 次完整合并，缓存 Summary(v_param) -> 用 v_param := e0 实例化得第 0 轮结果。
  第二次调 translateDataAddr(e1, Load(Data), true)（环境版本未变）：
    命中缓存！直接把 Summary(v_param) 中的 v_param 替换成 e1，耗时 <10ms，跳过全部 234,838 步 IR 执行！
  ```
- **预计收益依据**：把原本 $N$ 次完整符号执行降为 **1 次符号执行 + $N$ 次毫秒级 AST 替换**。对 `LD`（$N=8$）省去 7/8 的翻译执行；若后续扩展到向量访存（$N=16..64$），就是百倍级加速。
- **风险**：实现复杂度高于点子 1～7（需要精确克隆并替换模板内的 `Event::ReadMem` 符号、`ArmError` 错误叶公式与合并记录 `RegionMergeRecord` 中的守卫符号，且 `STORE` 每轮写内存改变 `ram_version` 后不能直接跨写复用含内存读的摘要，除非如点子 2 先完成双页翻译再集中写内存——**注意：RISC-V 允许在跨页写时，先对 `vpn_0` 和 `vpn_0 + 1` 用同一个写前内存状态实例化？不行，万一首页写改了次页 PTE 呢？但首页写前先不写，只有真跨页且写地址可能命中次页页表时才失效；而在 `LOAD` 上内存全程只读，100% 无条件成立！**）。建议先落地点子 1～7，把点子 12 作为通杀标量+向量访存的中期大招。

---

## 3. 你做过的实验

所有编译、临时探针与实验产物均隔离在专用工作树 `.worktree/isla-carbon-ideas-20261125`（基于 `isarch` `f0a1a6e8`，已包含原生 `SymBits` 与默认开启的 6 项增量重写），主仓 `isla/` 与 `sail-riscv/` 零修改，未做任何 `git commit`。为避免干扰同机正在 `0-31`、`32-63` 上运行的其他任务，所有实验均通过 `taskset -c 96-127 nice -n 5` 绑定在空闲的 NUMA1 逻辑核 `96-127` 上运行，统一 `-T 32`，外限 = 程序限时 + 20 秒。

### 3.1 实验命令与窗口汇总

统一基础命令模板（详见 `.worktree/isla-carbon-ideas-20261125/artifacts/run_probes.py`）：

```bash
LD_LIBRARY_PATH=$Z3_LIB taskset -c 96-127 nice -n 5 \
  .worktree/isla-carbon-ideas-20261125/target/release/isarch \
  -A .worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir \
  -C <CONFIG_TOML> \
  -T 32 --tastic default --path-merging --verbose -D s \
  --merge-diagnostics detail --memory-stats \
  --path-cache-only --path-cache-write cache/<NAME> --path-cache-format bin \
  --solver-on-unknown panic --on-path-timeout dead --symbolic-scalar-resolver=true \
  solve-state <SOLVE_ARGS> --timeout <PROG_LIMIT>
```

| 实验编号 | 目标与配置 | `SOLVE_ARGS` | 程序限时 / 外限 | 实际墙钟 | 产物目录 |
| --- | --- | --- | --- | --- | --- |
| `exp1-load-90s` | 全符号 `LOAD`（冻结 `scenario-B-retry.toml`，7 根） | `--clause=LOAD` | `90s` / `110s` | `111.37s` | `.worktree/isla-carbon-ideas-20261125/artifacts/exp1-load-90s/` |
| `exp2-store-90s` | 全符号 `STORE`（冻结 `scenario-B-retry.toml`，4 根） | `--clause=STORE` | `90s` / `110s` | `110.82s` | `.worktree/isla-carbon-ideas-20261125/artifacts/exp2-store-90s/` |
| `exp3-ld-fixed-90s` | 单条 `ld x7, 0(x6)`（前态全符号，隔离单根行为） | `--clause=LOAD --instruction-bits 0x00033383` | `90s` / `110s` | `111.46s` | `.worktree/isla-carbon-ideas-20261125/artifacts/exp3-ld-fixed-90s/` |
| `exp4-ld-sv39-75s` | 单条 `ld x7, 0(x6)` + 钉 `satp.MODE=Sv39`（快速穿过首轮 PTW 观察后续阶段） | `--clause=LOAD --instruction-bits 0x00033383` | `75s` / `95s` | `95.37s` | `.worktree/isla-carbon-ideas-20261125/artifacts/exp4-ld-sv39-75s/` |
| `exp5-sd-sv39-75s` | 单条 `sd x5, 0(x6)` + 钉 `satp.MODE=Sv39`（对照 `STORE` 后续阶段） | `--clause=STORE --instruction-bits 0x00533023` | `75s` / `95s` | `95.42s` | `.worktree/isla-carbon-ideas-20261125/artifacts/exp5-sd-sv39-75s/` |
| 离线日志对账 | 核对历史 7200s（`load2h-relaxed`）与增量重写后 2400s（`load-32028a56-baseline`） | 见各自 `raw.log` | `7200s` / `2400s` | — | `.worktree/isla-load2h-relaxed-20261124/`、`.worktree/isla-scalar-persist-20261124/` |

---

### 3.2 关键实测数据表

#### （1）增量重写合入后 `Ast::simplify` 调用点分账（`[CARBON_PROBE]` 实测）

| 调用位置（`isla-lib/src/`） | 语义角色 | `exp1-load-90s` 调用数 / CPU 秒（无变化率） | `exp2-store-90s` 调用数 / CPU 秒（无变化率） | `exp3-ld-fixed-90s` 调用数 / CPU 秒（无变化率） | 采样平均 / 最大 AST 节点数 |
| --- | --- | --- | --- | --- | --- |
| **总计 `Ast::simplify`** | 全部原生化简 | `747,758` / **`200.17s`** (`37.4%`) | `820,939` / **`214.81s`** (`35.4%`) | `236,662` / **`67.35s`** (`35.1%`) | — |
| `smt/const_binding.rs:46` | `DefineConst` 首次取值化简 | `533,044` / **`177.38s`** (`40.4%`) | `610,463` / **`188.79s`** (`40.5%`) | `176,946` / **`59.24s`** (`40.5%`) | `1,268` / `21,804` |
| `smt.rs:3351` | `z3_assert`（含 `ArmErrorReplay` 漏设标志位重放！） | `14,156` / **`9.23s`** (`48.8%`) | `22,249` / **`18.47s`** (`46.8%`) | `6,551` / **`6.41s`** (`48.6%`) | `3,465` / `13,504` |
| `executor/region_engine.rs:78` | 错误叶入队前孤立 `structural_bool(&reach)` | `2,292` / **`6.08s`** (`0.2%`) | `1,311` / **`3.11s`** (`0.2%`) | `328` / **`0.68s`** (`0.3%`) | `7,194` / `11,593` |
| `smt/dedup.rs:49` | 分支可行性 `Not(Var(v))` 第三次化简 | `29,018` / **`2.92s`** (`70.8%`) | `16,582` / **`1.54s`** (`70.9%`) | `4,149` / **`0.32s`** (`70.8%`) | `475` / `6,533` |
| `executor.rs:2518` | `Jump` 剪枝 `Var(v)` 第二次化简 | `28,729` / **`2.68s`** (`99.5%`!) | `16,413` / **`1.46s`** (`99.5%`!) | `4,087` / **`0.30s`** (`99.5%`!) | `490` / `13,510` |

- `ConstBinding` 生命周期计数（`exp1`）：新建 `pending = 542,637`，首次读取触发化简 `533,068`（**98.2% 立即被读**），其中 `215,325` 次（**40.4%**）输出 AST 指针与输入完全相同。
- 守卫切换计数：`guards_changed` 在 90 秒内触发 `239,413` 次（`LOAD`）/ `137,145` 次（`STORE`），反复清空活动锚点层。
- 影子 Kleene 三值求值器验证（`exp1`）：原 `ground::AstEvaluator` 命中 `247 / 4,402`（`5.6%`）；对未命中的 `4,155` 次运行 `kleene_shadow_eval`（含 `Datatype` 枚举支持与短路），额外直接判定 `406` 次（总命中数提升至 `653` 次，**2.64 倍**），与 Z3 结果对比 **`mismatches = 0`**。

#### （2）单根时间线拆解：直接抓获“错误叶重放放大”与“顶层 `outside_smt` 53 秒阻塞”（`exp4` / `exp5` / `exp2`）

| 阶段 | `exp4-ld-sv39-75s`（`ld`，Sv39） | `exp5-sd-sv39-75s`（`sd`，Sv39） | `exp2-store-90s` `attempt=17`（`sb`，Sv39/48/57/Bare） |
| --- | --- | --- | --- |
| 进入 `translate_TLB_miss` 到进入 `add_to_TLB`（完成全部 PTW + PMP 推演步） | `2.14s -> 15.41s`（仅 **`13.3s`**，140,213 步） | `2.17s -> 14.24s`（仅 **`12.1s`**） | `0.14s -> 41.77s`（**`41.6s`**，234,885 步） |
| `region_deferred_exit`（出口延迟义务认证） | **`4.71s`**（66 项义务，`Unsat`） | **`~4.7s`**（66 项义务，`Unsat`） | **`13.24s`**（145 项义务，`Unsat`） |
| 根提交错误叶回放与认证（`pmp_control.sail:77` `NA4` + `vmem_pte.sail:143`） | `196` 次查询耗墙钟 **`~21.2s`**（其中 192 个 `NA4` 叶每叶 Z3 仅 `0.3ms`、回放花 `40ms`；`vmem_pte.sail:143` 单叶卡 `7.23s`），`41.31s` 提交 | `196` 次查询耗墙钟 **`~21.7s`**（`vmem_pte.sail:143` 单叶卡 `9.21s`），`40.61s` 提交 | `328` 次查询耗墙钟 **`~49.7s`**（原生 Z3 合计仅 `4.12s`，其余 ~45s 全在重放与 `z3_assert` 化简！），`104.72s` 提交 |
| 提交后走到 `vmem_utils.sail:126`（`translateDataAddr@6`）入口前的 **`outside_smt` 单侧 `CheckSatAssuming`** | `41.31s -> 95.37s+`（**`>54.1s` 未完**） | `40.61s -> 94.10s`（单侧 **`53.24s`** 完成，随即开始第 2 侧） | 刚提交即触 90s 时限 |

#### （3）历史长跑日志中的 `outside_smt` 与第 2 轮热点复核

| 日志 | 总时长 | `outside_smt` 墙钟 / 占 `all_smt` 比例 / 单次最大 | 区域独占耗时 Top 3（`merge_timing_site`） |
| --- | --- | --- | --- |
| `load-32028a56-baseline`（合入增量重写后） | `2400s` | **`1,949.45s` / `86.2%`** (`1,949.5 / 2,262.2s`) / max **`257.14s`** | 1. `translate_TLB_miss@129`: **`1,745.8s`**（12 次，max `329.6s`）<br>2. `translateAddrWithPBMT@13`: **`794.0s`**<br>3. `pmpMatchAddr@46`: **`589.6s`**（9,920 次） |
| `load2h-relaxed`（增量重写前） | `7200s` | **`3,263.78s` / `82.2%`** (`3,263.8 / 3,969.4s`) / max **`279.82s`** | 1. `privLevel_bits_forwards@22`: **`6,365.4s`**<br>2. `translate_TLB_miss@129`: **`5,158.9s`**（max `818.6s`）<br>3. `translateAddrWithPBMT@13`: **`994.8s`** |

---

## 4. 觉得不值得做的方向及原因

1. **专门优化 `MemoryOpResult_add_meta<b>@1` 的 `finish_arrivals`**：
   - **原因**：`findings.md` 与 `load2h-relaxed` 逐快照计数均已证实，它频繁出现在最后位置快照里只是因为“内层最后一次完成的快速打点会留在外层状态栏上”，其单次完整合并仅 **69～102 毫秒**，不是耗时瓶颈。
2. **继续调整二元嵌套臂并行（P-G `parallel_arms`）的启发式阈值**：
   - **原因**：外层访存循环带回边（`has_back_edge`），`STORE` 带内存写事务（`transaction_has_memory_writes`），按契约都不能走二元分臂；而内层无副作用分支（`Bare` vs 分页、`Ok` vs `Err`、MMIO vs RAM）两侧工作量相差百倍以上（`0.01s` vs `50s`），二元并行时间下界是 $\max(t_A, t_B) \approx t_B$，无论怎么调阈值都榨不出 40 个空闲核的算力。多核并行应当走**点子 6 的入口合并 + 完备正交子域分片**。
3. **对联合有限域做“完整替换向量 `(Vec<Replacement>, Z3_ast)`”的大容量持久化缓存**：
   - **原因**：随着内层符号编号递增，完整替换向量几乎不逐字重现（此前测量完整键跨调用重复率为 0%），盲目扩大整键表只会白涨内存；真正有效的是**点子 8（Kleene 三值短路 + 枚举支持）**与**点子 9（按守卫深度分层保留单锚点投影）**。
4. **全局关闭 SMT（`--no-smt`）或强行压低单次查询超时／Z3 `rlimit`**：
   - **原因**：关 SMT 会放出大量不可达分支与未认证（`uncertified`）路径，反而加剧后续轮次的组合爆炸；压低超时则会触发 `solver_timeout_dropped_paths` 作废退出，违背“不出错、不加探索限制”的目标。应当用**点子 1**直接消除不必要的顶层预查询，而不是限时硬杀它。
5. **在通用 `isla-lib` 执行器里继续堆砌硬编码 RISC-V 函数名的 Rust builtin（如手写 `vmem_read_addr` / `pmpMatchAddr` builtin）**：
   - **原因**：既破坏 `isla-lib` 作为通用符号执行引擎的边界，又极易在访存事件顺序、异常构造子形态、寄存器读取迹上产生难以自动核对的细微偏差（历史 `findings.md` 中 `pmaCheck` builtin 已踩过此坑）。属于模型自身的冗余（如非对齐双页分解、非架构 `tlb`、同址双重 PMP 检查），直接改 Sail 模型重新生成可溯源 IR，语义透明且零维护债。
