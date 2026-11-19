# 香山 fuzz loop 与页表构造设计调查

**香山已经跑通过“求解 → 构造页表 → 硬件重放 → 反馈 → 再变异”的闭环。** 最直接的证据来自 11 月 19 日的 STORE／T 臂。第 2 个有效 mutant `3474` 通过完整 judge 和三方比较，产生新反馈，corpus 从 64 增至 65。第 93 个有效 mutant `3565` 的 `parent_sample_id` 正是 `3474`，它也通过了完整 judge 和三方比较。该批共有 10 个有效 mutant 使用了本轮新加入的 corpus entry 作父输入。[第 2 例与第 93 例的认证记录](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/raw/scheduler/fetched/fuzz-loop-store-314159-t-600s-20261119-024339-333719/51cacf6dbc5040e29b9205a0cf3b4441/attempt-49fe4c2736b74a939670bf4e24e1e250/work/root/agents/fuzz_strategy_20261112/exp/fuzz-loop/raw/scheduler/fuzz-loop-store-314159-t-600s-20261119-024339-333719/run/T-seed-314159/certified.jsonl:93)

**目前能原样构造的是一条指令实际用到的页表项。** SMT 给出物理地址和字节值，Rust 把它们写到原地址，香山用样本里的 `satp` 和虚拟地址自行查表。r5 有三级普通页写入和提前命中 1 GiB 巨页的成功实例。困难集中在两个边界：哪些字节必须在硬件上有可写的物理位置，以及模型预期在某一级报错时，哪些后续页表和数据根本不应该补出来。

**推荐先保留原地址，补构造检查和初始硬件观察复用。** 需要增加输入约束时，优先走路线 A，在原守卫类内重新求一个硬件能执行的输入。路线 B 会改变具体前态，适合作为可关闭的后续实验。最紧迫的吞吐问题在 LOAD：同一批 64 个初始 corpus entry，四个单臂任务花完各自的 600 秒，只分别完成 56、56、57、56 个初始观察，全部还没开始变异。待定的是首轮是否覆盖真 S 态、是否试做重定位，以及四臂正式比较如何共享这 64 个初始观察。

本报告按简报的只读交付方式完整列在回复中。源码核对的是 `.worktree/isla-ablation-judge` 的 `fuzz/feat/ablation-base-20261119`，提交 `7cc31eb8`。r5 是历史冻结批次；11 月 19 日单臂批次使用了另存的观察器修订。工作区没有写权限，未生成 `design.md`。本次只读源码、JSONL、汇编和已有结果，未运行 Cargo、isarch、emu 或 scheduler，也未重算哈希。[任务简报](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/pagetable-loop/brief-design.md) · [观察器修订](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/raw/observer.patch)

## 一、从求解结果到硬件查表

| 步骤 | 当前行为 | 对页表构造的意义 |
|---|---|---|
| 1. 导出初始 corpus | 从缓存恢复路径，按抽样设置选路径和守卫类，`class_cap=1`。每个选中类导出一个满足解。`export-corpus` 的代表解回调不加硬件输入域。 | 某个代表在硬件上放不下，只说明这个具体输入放不下。类内仍可能有可执行解。r5 每个子句取的 64 条也只代表抽样范围。[sampling.rs:23](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/sampling.rs:23) · [classifier.rs:105](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/classifier.rs:105) |
| 2. 在目标类内求 mutant | 从父输入所在路径的 checkpoint 恢复求解器，联立目标守卫向量、可选输入域、适用的字段约束和历史输入排重。保留已有模型给出的标量值，为任意的底层布尔量和位向量填值，再做一次 SAT 检查。 | 地址、PTE 内容、操作数和结果来自同一满足解。随机填值本身没有“分配一页真实 RAM”的功能。普通 `campaign` 的生成池默认输入域为 `true`，消融入口才传入 runtime 的输入域。[generation.rs:46](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/generation.rs:46) · [mutator.rs:55](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/mutator.rs:55) · [sample_mutation.rs:254](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/isla-lib/src/executor/sample_mutation.rs:254) · [sample_random.rs:7](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/isla-lib/src/executor/sample_random.rs:7) |
| 3. 具体化地址和字节 | `SamplePath::materialize` 用最终求解模型具体化寄存器、结果和活动访存事件。按小端拆字节，以物理地址为键。首次读得到已知前态，首次写的旧值可为 `null`，末次活动事件给出后态。 | `pre_memory` 是稀疏字节集合。一页有 512 个槽，样本可能只给其中一个。别名地址合并为同一个键；导出格式没有保存完整页表树或每个别名的用途。[samples.rs:295](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/isla-lib/src/executor/samples.rs:295) |
| 4. 还原访问路径 | 从编码取基址寄存器和有符号立即数，按 64 位回绕计算 VA。按 `satp.MODE` 选择 Sv39 或 Sv48，取 `satp.PPN << 12` 为根。对规范、自然对齐的 VA，从高层往下，用该层的 9 位 VPN 找 8 字节槽。从原始前态读出完整 PTE，遇到合法中间项按其 PPN 继续，遇到叶或无效项停止。 | 中间项和叶都沿用求解值。应读的槽缺少已知字节会报错；代码另有“整项缺失、地址在配置的 hole、预期 cause 5/7”这个提前终止条件。当前遍历主要定位 PTE，没有逐例独立证明叶翻译得到的最终 PA 就是所记录的数据事件。[testcase/sample.rs:190](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:190) · [同文件:344](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:344) |
| 5. 写成物理内存 | 前后态地址集合必须相同，后态字节必须已知。按 8 字节槽整理，一项记录原地址、初值、期望末值。首次写且旧值未知的字节用 `post_byte ^ 0xff` 初始化，槽内未记录字节补零。若相邻 PTE 槽在可写范围内且原样本完全没占用，加入 `0xa55aa55aa55aa55a` 诱饵。 | 已知 PTE 的原地址和全部位都得到保留。补零、反填和诱饵是测试骨架加的字节，应当能与求解字节区分。`initial_memory` 是地址和值的清单；启动代码用 `sd` 把值真正写到这些物理地址。[testcase/sample.rs:344](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:344) · [testcase.rs:134](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase.rs:134) · [program.S:22](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/program.S:22) |
| 6. 启用翻译并执行 | 骨架先在 M 态关闭翻译和 MPRV，设置 trap handler、关闭委托和中断、开放 PMP，完成物理写入并执行 `fence`。随后写入样本的完整 `satp`，执行 `sfence.vma x0,x0`，恢复整数寄存器，最后设置 `mstatus` 并执行样本指令。消融使用 MPRV，让数据访问具有样本的 U/S 有效特权，骨架仍可在 M 态取指。 | MODE、ASID、根 PPN 一起写入，没有将 ASID 强制清零。桥接会调整 MPP、MPRV、MIE、MPV 等位，不能把这一步解释成复现了所有 CSR、PMP、TLB 和取指前态。真 S 态入口另有 `mret` 和取指映射逻辑。[testcase.rs:79](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase.rs:79) · [testcase/sample.rs:430](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:430) · [ablation/emu.rs:161](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/emu.rs:161) |

**地址范围有三层，三者确实会给出不同答案。**

- **求解层。** 冻结输入域对活动 `ReadMem`／`WriteMem` 检查首字节、末字节和地址回绕。r5 配置区间换成半开表示是 `[0x80100000, 0x80000000000)`。这能约束发生的访存事件。若旧模型在 PMA 检查时已经抛异常，后续根本没有数据事件，这条约束就看不到叶项拼出的候选 PA。[input_domain.rs:130](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/input_domain.rs:130) · [冻结输入域](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/input-domain.json)
- **构造层。** `Platform::ram` 检查完整 8 字节槽位于配置的 RAM，并硬编码了 `0x80100000` 下界和 `2^43` 上界。链接脚本把代码、handler 和初始化清单限制在 `[0x80000000, 0x80100000)`。冻结平台 JSON 虽有 `harness.root_tables`，当前 Rust `Harness` 只读取 `reserved`；数据访问的根表来自样本 `satp`，没有分配固定根表页。[testcase/sample.rs:21](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:21) · [testcase.rs:136](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase.rs:136) · [冻结平台](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/frozen-assets/platform.json)
- **模型和硬件层。** r5 样本里的旧 PMA 把 RAM 定为 `[0x80000000, 0x100000000)`。香山和 NEMU 在 `0x100000000` 仍有可读写 DRAM。把某个数具体化成合法的 64 位地址，不能证明该地址在这三层具有相同的访问结果。[旧样本 PMA 与地址核对](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/mut-explore/mismatch-report.md:43) · [硬件物理地址探针](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/physmap/result.md:53)

## 二、三个 r5 样本

以下行号对应 `certified.jsonl` 中的有效例次。`case-*` 目录名用的是 `sample_id`，两种编号不能混用。

**1. STORE `3474`，三级页表，写入成功。** 这是 STORE／314159／B0 第 2 行。指令是 `sw x0,1612(x0)`，VA 为 `0x64c`。`satp=0x83b4b00000091e3a`，即 Sv39、ASID `0x3b4b`、根表 `0x91e3a000`。三个实际槽依次为：

| 级别 | 槽物理地址 | 样本与汇编中的 64 位值 | 得到的地址 |
|---|---:|---:|---:|
| L2 | `0x91e3a000` | `0x3b820701` | 下一级表 `0xee081000` |
| L1 | `0xee081000` | `0x39660201` | 下一级表 `0xe5980000` |
| L0 | `0xe5980000` | `0x2ad3e1ff` | 数据页 `0xab4f8000` |

四个目标字节位于 `0xab4f864c` 至 `0xab4f864f`，前态均为 `null`，后态均为零。汇编在对齐槽 `0xab4f8648` 写入 `0xffffffff00000000`。若漏执行这条 STORE，末态检查就能看到高四字节仍为 `ff`。归档记录的 Isla／香山／独立 NEMU cause 为 `0/0/0`。[认证第 2 行](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-store-314159/864728717ee145f9b36f17cb44ca5981/attempt-f8acffb85cfe4cfcb3d9de0641c8abda/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-store-314159-20261116-r5-c64-b200/run/B0-seed-314159/certified.jsonl:2) · [实际初始化清单](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-store-314159/864728717ee145f9b36f17cb44ca5981/attempt-f8acffb85cfe4cfcb3d9de0641c8abda/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-store-314159-20261116-r5-c64-b200/run/B0-seed-314159/case-003474/program.S:192)

**2. LOAD `6186`，Sv48 在 L2 命中 1 GiB 巨页。** 这是 LOAD／314159／B0 第 4 行。指令 `lb x0,840(x0)` 访问 VA `0x348`。`satp=0x94bce000000ce000`，ASID `0x4bce`。L3 槽 `0xce000000` 中的 `0x34f71e01` 指向 `0xd3dc7000`；该处 L2 项 `0x300000fb` 已是叶。巨页物理基址为 `0xc0000000`，加偏移得到 `0xc0000348`。样本该字节为 `0x26`，汇编在同一地址写了 `0x26`，三方 cause 为 `0/0/0`。由于目的寄存器是 `x0`，这例见证了巨页访问正常完成，对载入值写回的验证应另选非零目的寄存器。[认证第 4 行](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-load-314159/9c77ba7f58ae4b68a4855643e603e78e/attempt-9181c0b81e2045938987c50f42658580/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-load-314159-20261116-r5-c64-b200/run/B0-seed-314159/certified.jsonl:4) · [实际初始化清单](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-load-314159/9c77ba7f58ae4b68a4855643e603e78e/attempt-9181c0b81e2045938987c50f42658580/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-load-314159-20261116-r5-c64-b200/run/B0-seed-314159/case-006186/program.S:188)

**3. LOAD `6206`，PTE 原样写对，旧平台预期仍不同。** 这是同组第 24 行。`lh x31,0(x0)` 访问 VA `0`。`satp=0x8c27e000000bc223`，根表 `0xbc223000`。根槽中的 `0x400003fb` 是 L2 叶，拼出 PA `0x100000000`。汇编写了该 PTE 和相邻诱饵；样本没有目标数据字节。这个 PA 恰在旧模型 RAM 的上界，香山与独立 NEMU 却都能读取。实际 cause 为 `5/0/0`，两者均走 `fail_missing_trap_trap`。按用户已定口径，保留记录，单列平台差异，不计新发现。若构造器自动把叶挪回旧 RAM，输入的含义就变了。[认证第 24 行](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-load-314159/9c77ba7f58ae4b68a4855643e603e78e/attempt-9181c0b81e2045938987c50f42658580/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-load-314159-20261116-r5-c64-b200/run/B0-seed-314159/certified.jsonl:24) · [实际初始化清单](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-load-314159/9c77ba7f58ae4b68a4855643e603e78e/attempt-9181c0b81e2045938987c50f42658580/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-load-314159-20261116-r5-c64-b200/run/B0-seed-314159/case-006206/program.S:182)

还有一个决定约束写法的边界。STORE `3479` 的 Sv48 VA `0x1080000000092` 不规范，根 PPN 为 `1`，`initial_memory` 完全为空，三方都得到页异常 `15`。硬性要求“所有样本的根表都在 DRAM”会直接删掉这个可执行输入。约束必须跟随实际访问的阶段生效。[认证第 7 行](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-store-314159/864728717ee145f9b36f17cb44ca5981/attempt-f8acffb85cfe4cfcb3d9de0641c8abda/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-store-314159-20261116-r5-c64-b200/run/B0-seed-314159/certified.jsonl:7) · [空初始化清单](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3-r5/x-store-314159/864728717ee145f9b36f17cb44ca5981/attempt-f8acffb85cfe4cfcb3d9de0641c8abda/work/root/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/v3-formal-store-314159-20261116-r5-c64-b200/run/B0-seed-314159/case-003479/program.S:171)

## 三、可构造性应在哪一步保证

| 问题 | 求解阶段应保证 | 构造阶段应做 |
|---|---|---|
| 物理放置和范围 | 对确实需要初始化或检查的字节，整段落入可重放 RAM，排除代码、handler、初始化清单和其他保留区。对成功访存，要求整个数据访问都可实现。对预期故障，保留到达故障点所需的前缀。 | 用实际写入宽度再验一次。今天用 8 字节 `sd`，因此即使模型只读一个字节，也要检查对齐后的整个槽。只检查段首会漏掉跨界。 |
| 多层表和缺项 | 活动中间项指向的下级槽必须与同一解里的读取地址、值一致。到页异常、访问异常或巨页叶后，终止后续要求。 | 从原根、VA 和实际级别核对每个已走过的槽。缺少必须读取的字节就记录地址和级别。非规范 VA 等可在查表前终止的情况允许空表。 |
| 重叠和别名 | 保留同一物理字节在模型里的相等关系。只排斥互不相容的值、写进骨架的冲突，以及目标平台确实无法实现的重叠。 | 同地址同值只写一次。数据页与表页共页、两个引用指向同页都应保留。若一个槽兼作 PTE 和数据，要用前后态和访问顺序核对。当前 judge 将活动读取绑定到已知初始字节，仓库有“写后读到新值被拒”的明确回归，不能把任意自修改页表列入已支持范围。[samples.rs:392](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/isla-lib/src/executor/samples.rs:392) · [对应回归:1361](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/isla-lib/src/executor/samples.rs:1361) |
| 巨页、权限和扩展位 | 由 Sail 决定叶级别、巨页对齐、权限、SUM/MXR、A/D、PBMT、NAPOT 和异常优先级。对同一守卫类重新取点时保留这些条件。 | 原样保存整个 PTE。普通巨页按叶级别拼接低位 VPN；NAPOT 需按其编码还原范围。现有构造器会判部分保留位、非法指针及 NAPOT 形状，但没有实现任意扩展组合的翻译证明。冻结配置为 `menvcfg=0`、PBMTE 关闭、Svade 开、Svadu 关。不能把这批结果外推到 PBMT 生效或硬件自动写回 A/D 的配置。[testcase/sample.rs:388](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:388) · [冻结平台](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/ablation/raw/v3/frozen-assets/platform.json) |
| 根、ASID、特权和取指 | 保留实际激活的模式、ASID、有效特权及影响数据访问的状态。若要求真 S 态，取指映射和样本映射也必须相容。 | 当前 MPRV 可免建取指映射。真 S 入口会复用或分配高层表，并为 `0x80000000` 添加取指映射；冲突会报错。写入完整 `satp` 能证明软件请求的 ASID，尚不能据此确认所有位均被具体硬件实现或所有 ASID 行为均已覆盖。[testcase/sample.rs:430](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:430) |

**路线 A，求解时加可构造性约束。** 复用 `GenerationPool::with_domain` 和 `InputDomain::compile`。先保留全符号缓存和原类目录，在“原路径 ∧ 目标守卫类 ∧ 平台可执行条件”中取点。初始 corpus 中代表被 L1 拒绝的类，也走一次同类取点，分别记录“原代表失败、找到替代见证、已证空交集、预算内未解出”。守卫类身份沿用原定义。原始见证和替代见证分别留存。优势是最终只需对交给硬件的具体输入做正式认证；代价是额外约束可能增加求解时间，也可能压掉只在硬件域外成立的类。比较时应同时列出原类数、域内见证数和未决数。[ablation/input_domain.rs:37](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/input_domain.rs:37) · [已有共同输入域的有限探针记录](/data1/baiyifan/workplace/isla-runner/agents/findings.md:2774)

**路线 B，求解后重定位。** 最小可试范围是只移动有完整证据的中间表页。为每个原物理页建立唯一的新页映射，一起更新 `satp.PPN`、所有引用它的上级 PTE 的 PPN、前后态字节地址及别名引用。保留 ASID、MODE、全部非 PPN 位、页内偏移和叶数据地址。对于兼作数据的页、指针来源不完整、巨页或 NAPOT 范围会改变、依赖旧 PMA 故障的输入，首版应明确记为不可转换。尤其不能用 `RiscvPte::new(ppn, flags)` 重建任意旧项：该函数只从 `flags` 保留低 8 位，会丢掉其他有意义的位。[target.rs:797](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/target.rs:797)

重定位产物应取得新 ID 和来源记录，再走完整 DAG judge。检查唯一路径、原目标守卫向量、唯一后态，并核对地址映射下的内存效果、架构结果及异常地址。之后重新构造、编译并在香山和独立 NEMU 上重放。即使模型语义与原例对应，移页也可能改变缓存索引和 PERF，因此原样本的硬件反馈不能转给新样本。**推荐先做 A；只有实际拒绝统计显示“单纯放置冲突”损失了值得保留的类，再试 B。**

## 四、整条 loop 的实证和缺口

| 环节 | 已有实证 | 仍缺的证据或功能 |
|---|---|---|
| corpus 导出、重新认证 | Rust 从缓存导出代表，完整 judge 后按路径签名及守卫坐标重新确认。对抽样 corpus 使用 `reconfirm_sampled`，保留来源编号。 | r5 的 64 条不能说明所有可构造类均有代表。当前导出后过滤，某类的第一个代表失败时不会自动在类内补取可执行代表。[classifier.rs:138](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/classifier.rs:138) · [classifier.rs:357](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/classifier.rs:357) · [ablation.rs:674](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:674) |
| 变异、求解、认证 | 同类 A、同路径邻类 B 的代码均存在。mutant 先初筛，再用完整 DAG judge 确认 `guard_unique`、`post_unique` 和实际目标类，然后进入构造。r5 的 1,920 个有效 mutant 全是 A。 | 这批数据不能给出 B 的硬件覆盖结论。需选同一路径确实含两个已认证邻类的 corpus fixture，验证 B 命中目标并完成硬件观察。[ablation.rs:419](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:419) · [ablation.rs:464](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:464) |
| 构造、编译、香山、独立 NEMU | Rust 生成 `program.S` 和链接脚本，编译 ELF，检查出口布局，运行 emu。独立 NEMU 有从 payload PC 到登记出口的追踪。r5 的 4 组 B0 有效数为 LOAD `832/128`、STORE `836/124`，顺序均为 `314159/42`。 | ablation 当前实际硬件入口固定 MPRV。真 S 取指冲突、表页兼作数据、扩展组合和重定位均需各自的定向证据。`ablation-case filter` 可查构造，`run` 可查硬件，两者的输出都明确写有 `is_model_certification=false`。[testcase.rs:182](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase.rs:182) · [emu.rs:119](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/emu.rs:119) · [ablation.rs:40](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:40) |
| 反馈、加入 corpus、再次选父 | B0 固定轮转；B1 用模型字段新覆盖或新分歧；B2/T 用所选 PERF 的新签名或新分歧。PERF 取修复版三方一致的有效观察，各信号按 `0/1/≥2` 量化。新覆盖会提高父 entry 的分数并加入新 entry。前述 STORE／T 已有真实二代记录。 | `entries.push` 在进程内生效；`certified.jsonl` 保存每例及 `new_feedback`。`executable-corpus.jsonl` 在初始阶段写出。若要求重启后继续同一轮，还需恢复选择次数、奖励、连发队列、随机流和覆盖状态。只恢复样本列表无法精确续跑。[ablation.rs:518](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:518) · [ablation.rs:586](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:586) · [perf.rs:27](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/perf.rs:27) |

11 月 19 日已取回的 **314159 单臂批次**比 r5 多回答了一个问题：真实硬件反馈是否改变后续父输入。以下以各任务实际落盘的 `initial-observation.json` 和 `certified.jsonl` 为准。

| 子句 | B0 | B1 | B2 | T |
|---|---:|---:|---:|---:|
| LOAD 初始观察／64 | 56 | 56 | 57 | 56 |
| LOAD 有效 mutant | 0 | 0 | 0 | 0 |
| STORE 有效 mutant | 136 | 142 | 137 | 136 |
| STORE 最终 corpus | 64 | 161 | 64 | 75 |
| STORE 有效 mutant 中，以本轮新增 entry 为父的例数 | 0 | 0 | 0 | 10 |

B1 新增了 97 个 entry，在这段有效前缀内，记录到的父输入仍来自初始 corpus。T 新增了 11 个，其中已有 entry 被选回来。B2 在这段前缀中没有新增。各臂都只有一个随机初值列在此表，不能据此给反馈策略排名。r5 的 B0 本来就关闭反馈，其 corpus 保持 64 符合设计。[单臂归档目录](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/raw/scheduler/fetched) · [B0/B1 首批汇总](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/raw/analysis/window2-first4-0835/run-summary.csv) · [r5 历史复算](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)

统计继续采用三方 `agree`。历史复算发现 238 个 STORE 记录同时有 `bucket=agree` 和 `agree=false`；指定基版会更新 `agree`，但可能留下旧 bucket。11 月 19 日的独立修订同步更新了 bucket。旧平台口径 `isla_cause∈{5,7} 且 xs_cause=0` 继续单列，不混入新发现；超时或缺少完整观察不占有效 mutant 预算。[基版 observe.rs:267](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/observe.rs:267) · [历史复算口径](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md:35)

### 64 个初始重放如何处理

当前同一进程的各臂已经共享一次初始观察。拆成单臂进程后，每个进程都会重新认证、构造并重放初始 corpus。每条初始 entry 可能包括修复版、未修版及必要的确认重放。`execute_batches` 已按 `runtime.workers` 并发，但每一批都要等最慢任务结束。代码也已经逐 entry 写 `initial-observation.json`，可以直接在这里加恢复入口。[ablation.rs:315](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:315) · [ablation.rs:714](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:714) · [ablation/baseline.rs:23](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/baseline.rs:23)

1. **正式比较优先做一次共同初始观察。** 按子句和冻结输入准备完整的 64 条。同一配对节点、相同平台及观察协议下，让各单臂进程载入这份共同结果。保存四臂需要的计数器并集、三方结果、必要的确认重放和稳定顺序。初始 PERF、已知例和初始分歧都应落在曲线第 0 例。
2. **分批落盘，支持中断恢复。** 每条完整观察用临时文件加原子重命名提交。重启核对具体前态、指令、期望及观察条件，只重跑缺失、不完整或不适用的条目。`sample_id` 不能单独标识输入。平台、模拟器行为、骨架、观察器、预热窗口或信号需求变化时，对受影响的硬件观察重新取证；模型输入仍由 judge 确认，二进制哈希只作来源记录。
3. **短测允许共同子集。** 例如四臂固定同样的 8 个 corpus entry，明确记录抽样类和顺序。用这 8 条检查闭环和缓存恢复；64 条正式曲线另起。若一边补剩余 56 条一边累计正式反馈，旧覆盖会被误算成某个 mutant 新增。
4. **并行度单独测。** 以现有硬件并发 4 为基线，先计时区分 judge、编译、修复版、未修版、确认重放和批尾等待。再在同一节点固定 `-T 32`，比较 2/4 个 emu worker；出现明显批尾闲置时，试有界工作队列并按输入序归集。数据表明有余量后才试更高并发。求解线程数和 emu 实例数应分别设置。

## 五、可交给 gpt-6.2-sol 的实施分块

各块在独立实现工作树中进行。Rust fuzz 的修改限于 `src/isarch/fuzz/`，格式和平台描述使用配置或模型数据。现有 `isla-lib` 的通用求解、具体化和 judge 接口可直接调用。以下均为**后续验收命令和标准**。

| 块 | 文件、实现和边界 | 独立验收与主要风险 |
|---|---|---|
| 1. 原地址构造记录 | 在 `testcase/sample.rs::prepare`、`testcase.rs::Generated` 的现有遍历和写入清单上，记录每个实际槽的级别、地址、原值、停止原因，区分求解字节、未知旧值填充、槽内补零及诱饵。对普通成功叶核对最终数据 PA、宽度和样本字节。缺少可判定信息时单列原因；期望结果仍取 judge。 | `cargo test --release --lib fuzz::testcase`，再用既有 `ablation-case filter samples.jsonl runtime.json out-filter` 核对上述样例。要求 `3474` 的 3 个槽、`6186` 的 2 个槽及数据地址正确，`6206` 保留故障预期，`3479` 接受空表。风险是把“没发生数据事件”误当成“缺少数据”。 |
| 2. 配置驱动的共同输入域 | 在 `ablation/input_domain.rs::compile` 复用现有条件表达式和活动守卫；在 `sampling.rs`、`classifier.rs` 增加可选的同类替代见证入口，与 `generation.rs::with_domain` 使用同一份描述。用配置给出模式、字段引用、槽宽、级数、保留区和允许区间。原类目录保留，分别统计原代表、替代见证、无解和超时。 | `cargo test --release --lib fuzz::ablation::input_domain`。覆盖活动／非活动事件、整槽跨边界、地址回绕、同址同值、与保留区冲突，以及“首个代表失败、同类另一个代表可行”。用 `--fuzz-mode mutation-probe` 短测，进入正式 loop 再做全 DAG judge。风险是把故障路径或合法别名一并删掉。 |
| 3. 初始硬件观察复用 | 在 `ablation.rs::run` 的初始循环、`ablation/baseline.rs::Observation/State::new` 和现有 I/O 中增加读取、完整性校验与断点恢复。一个准备任务写，单臂任务只读。沿用 `all_selected` 的信号并集和原 entry 顺序。把“初始观察条数”与“完整且可复用条数”分开。 | `cargo test --release --lib fuzz::ablation`。同一小 fixture 做冷启动、热启动、故意留一条未完成三种情况。热启动应启动零个初始 emu，缺一条只补一条；三次的第 0 例覆盖、已知例、分歧集合和首请求一致。风险是复用残缺观察，或把另一套信号的空值当成零。 |
| 4. 固定闭环见证 | 在 `ablation.rs::campaign`、`ablation/observe.rs`、`ablation/perf.rs` 的现有日志和测试中串起父 ID、mutant ID、目标类、认证、硬件观察、入 corpus 原因和下一代父 ID。复用已存在的观察器修订。保留 B0 对照，以及一个有真实邻类的 B fixture。 | `cargo test --release --lib fuzz::ablation`，再用下述远端单臂入口。验收一条完整的“新 PERF → 入 corpus → 被选作父 → 子输入认证并重放”记录；B0 增量为 0，基础设施失败不加预算或反馈。已有 STORE/T `3474 → 3565` 可作对照。风险是只看到 corpus 数变大，遗漏实际再选父。 |
| 5. 可选重定位试验 | 待决后在 `testcase/` 内实现独立转换入口，与原地址生成器并存。输入是不可变的原样本和配置，输出为带新 ID 的候选及旧页到新页映射。只接纳引用完整的中间表页；复用现有 classifier 做全 DAG 认证。 | `cargo test --release --lib fuzz::testcase` 增加共享下级表、多引用、ASID 和所有非 PPN 位保持、与数据重叠、跨保留区、异常变成功必须拒绝等用例。硬件验收要求新旧样本各自有认证和重放。风险是静默改变异常优先级或硬件反馈。 |

**通用性边界。** 当前代码已有具体架构知识散在多个位置：`testcase/sample.rs:84` 写有 LOAD/STORE 的模型构造子字段，`:215`、`:366` 写有 MODE、层数、索引和标志位；`ablation/input_domain.rs:67` 写有 `cur_privilege`、寄存器命名和宽度规则；`value_features.rs:78` 又走了一遍页表并硬编码字段桶和物理区间；`testcase.rs:136` 固定链接地址；`testcase/program.S` 则是香山实际执行的目标汇编。新增通用 Rust 逻辑只接收字段引用、位片、活动条件、级别、区间和原始字节。目标汇编留在目标模板，Sv39/Sv48、PTE 格式、扩展支持、平台范围和保留区放入选定配置或模型数据。构造与反馈复用一份页表遍历记录，可避免两个模块对“在哪一级停止”各有一套解释。适合在上述各块触及相应代码时迁移，第一轮无需重写整个 target。[testcase/sample.rs:84](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/testcase/sample.rs:84) · [input_domain.rs:67](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation/input_domain.rs:67) · [value_features.rs:78](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/value_features.rs:78)

### 远端短测

复用现有单臂任务的 loader、工具链、冻结模型、缓存和 runtime 配置。下面是任务工作目录内的 isarch 参数示例。按档位同步设置 `runtime.json` 的 `budget`、`arms` 和 `workers`；消融实际停止条件读的是 `runtime.budget`。输出目录每次独立。[现有任务模板](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fuzz-loop/raw/scheduler/fuzz-loop-store-314159-b1-600s-20261119-024339-333719/task.json) · [停止条件](/data1/baiyifan/workplace/isla-runner/.worktree/isla-ablation-judge/src/isarch/fuzz/ablation.rs:408)

```sh
./isarch -A rv64d.ir -C scenario.toml -T 32 --tastic default \
  --path-cache-read cache/STORE --path-cache-encoding bin \
  --fuzz-mode ablation --fuzz-scenario fullsym-store \
  --fuzz-feedback none --fuzz-control-percent 0 \
  --fuzz-budget 16 --fuzz-batch-size 32 \
  --fuzz-corpus "$PWD/corpus.jsonl" --fuzz-inputs "$PWD/runtime.json" \
  --fuzz-output "$PWD/run-store-t-smoke" --fuzz-seed 314159 \
  fuzz --clause=STORE
```

节点只用 `public-4090server` 和 `preston`，优先 4090；每节点同时一项 T32。基线与候选固定在同一节点，先用相同的 `workers=4`，不拿跨节点墙钟作加速比。

| 程序限时／外限 | 输入和目的 | 升档条件 |
|---|---|---|
| 30 秒／45 秒 | 三个 r5 样例和空表对照，做构造检查，记录槽、PA、退出原因。 | 能逐项解释已有样本。 |
| 120 秒／150 秒 | 共同 4–8 个初始 entry，测初始观察的冷、热启动与单条补跑。 | 第 0 例一致，能区分 judge 时间和 emu 时间。 |
| 300 秒／345 秒 | 优先 STORE/T，配 B0。用共同小基线查完整认证、PERF 和再选父。 | 取得有效 mutant，并能从日志追到下一代；若只卡在准备阶段，回到对应分块。 |
| 600 秒／660 秒 | LOAD 和 STORE 分别使用已完成的共同 64 条基线。四臂分进程、同子句同初值同节点。 | 比较共同有效 mutant 前缀、三方一致数、PERF 可用数和新增 entry。 |
| 1,200 秒／1,260 秒 | 仅给已经出现有效 mutant、但共同前缀不足的配对。 | 数据足以回答当轮问题即提前结束。 |

## 六、留给用户或 Claude 定夺

| 决策 | 选项 | 推荐与理由 |
|---|---|---|
| 第一轮支持的页表构造 | 原地址重放并同类重求；同时开发重定位 | **先原地址重放并同类重求。** 已有真实三级页表和巨页成功例，可直接度量新增约束救回了哪些类。重定位待取得明确的放置失败分布后再立项。 |
| 硬件入口 | MPRV 的 U/S 有效数据访问；另加真 S 态取指 | **首轮沿用 MPRV。** 这能直接复用 r5 和新单臂结果。真 S 态单列验收，必须覆盖取指映射与样本页表冲突。 |
| 初始 64 条与时间预算 | 四臂分别重放；一次准备、各臂共享；短测缩小初始集合 | **正式比较共享同一份完整 64 条观察，工程短测使用固定小集合。** 这既保留第 0 例基线，也能把单臂的十分钟花在 mutant 上。 |
| 旧平台差异 | 保留历史输入并单列；限定共同 DRAM 另起新批次 | **本轮按已定口径保留并单列。** 若要度量路线 A 对接纳率的影响，可另做共同 DRAM 批次，分别报告失去的故障类和救回的可执行类。 |
| corpus 回写的完成标准 | 当前进程内可再次选父；跨进程精确续跑 | **本轮采用进程内再次选父，初始硬件基线支持跨进程复用。** STORE/T 已有前者的实证。跨进程恢复整个 campaign 涉及调度和随机流，适合独立决定。 |
