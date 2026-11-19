# 全符号 LOAD/STORE 用 T1 的香山全符号基础配置跑一遍（平台对齐 XiangShan），超过 2 小时就逐项归因

先读：`.claude/skills/use-codex/SKILL.md`、`AGENTS.md`、`agents/findings.md`（Sail 差异处理原则）、`agents/pathmerge_remote_20261110/fullsym-base-config.md`（基础配置、旧值→新值→依据、includes/override 写法）、`prestate-concretization-audit.md`、`xiangshan-platform-params.md`、`fullsym-rerun33-results.md`、`isla/configs/riscv64_xiangshan_fullsym.toml`（及 scalar_int/scalar_fd 局部示例）、`exp/fullsym-diag/impl-3d-result.md`、`impl-4-result.md`。中文，先结论后细节，白话。

## 背景
主 agent（T1）已提交"香山全符号基础配置"（isla 提交 78a2f132，父仓库 b68ca2ce）：前态保持全符号（misa/mstatus 只用位域声明启停扩展位及合法域，satp、menvcfg/senvcfg/mseccfg/stateen、PMP 寄存器等全部符号），平台层已决定对齐 XiangShan：PMP 开（sys_pmp_count=64、usable_count=32、grain=10，用 const_primops 覆盖）、非对齐开、九段 PMA 写成 pma_regions、CLINT base=0x38000000 size=0x10000（Sail 的 CLINT 保留；clint_enabled=false 只去掉 Isla 默认零区域，不是关 CLINT）、复位 PC 0x10000000、mvendorid/marchid、writable_misa/fiom=false、不设 H；dirty_update=false 与香山一致。配置文件支持 `includes`（需含 78a2f132 的 isarch；4c3557c4 的稳定二进制不认）。
此前我们的 LOAD/STORE 全符号场景（`exp/fullsym-diag/inputs/fullsym.toml`）用的是旧平台简化（非对齐关、PMP 关），3c 上 LOAD 46 分钟、STORE 17 分钟完整跑完。T1 的 33 条整体重跑几乎都因 120m 预算或单次 SMT 60s 超时没通过，但没有访存 clause 的动态验证，PMP/PMA/CLINT/页表的开销未知——本任务就是给出 LOAD/STORE 的真实数据。

## 步骤
1. **构建**：用 isla 主线（含 3c、计时诊断和 includes，HEAD 即 78a2f132）构建 isarch，独立 `CARGO_TARGET_DIR`（如 `.tmp/fullsym-plat/target`），不覆盖他人二进制，不改源码、不提交。
2. **主运行**：LOAD、STORE 各一次，直接用 `isla/configs/riscv64_xiangshan_fullsym.toml` 的取值（可借 `fullsym_load-task.json` 的运行形态，但配置换成基础配置，保留 PMA 九段、CLINT 等全部项；不加任何 override、前态约束、寄存器钉值；instruction 全符号；不用 workaround 文件、ordered_symbolic_retries、`--fuzz-avoid-known-ppn-overflow`、固定 x1）。参数同 3d：T32、default、path merging、DAG-only、双格式缓存、`--merge-diagnostics summary`、程序 120m、外限 122m。
3. **若主运行 2 小时内没完成（超时/RSS 保护）**：逐项归因，从简化配置起每次只加一项，找出把时间/内存推高的那一项：旧 fullsym → +非对齐 → +PMP(64/32/10) → +PMA 九段 → +CLINT 区域，每步 LOAD/STORE 各一次（可并行，≤4 个）。用 `--merge-diagnostics summary` 里的拒绝类别和耗时分布说明成本落在哪里。若主运行完成，则只补跑 +非对齐 / +PMP 两个对照以便归因，不必全部阶梯。
4. 每项记录：2 小时内是否完整（manifest complete）、运行秒数、退出码、峰值 RSS 采样、终态数（正常/模型异常）、区域尝试/成功/拒绝及各类拒绝、直接槽根因 top；与 3d 基线对比。模型内部错误终态只记数量，不分析。
5. 完整跑完的项做有限语义抽查：导出新代表 ≥6 份 → 新 DAG judge（`--check-samples`），不靠哈希，写明范围限制。

## 运行方式
计算在**本机直接跑**（用户指示，连接不稳）：一次一个 -T 32，同时最多 4 个；用 `systemd-run --user --scope -p MemoryMax=24G -p MemorySwapMax=0` 保护（RSS 实际更大则调到 34G）；不留脱离进程，回合内等结果；墙钟总时长与任务实际运行时间分开写。

## 边界
不改 Sail 模型、IR、isla 源码；不动 T1 目录与其他工作树；不提交。需要改模型/Isla 才能做的事只列出；对齐 XiangShan 与现有 Sail 标准行为冲突时列选项与推荐，不擅自改。失败、未测如实标注；不过度测试。

## 交付
`exp/fullsym-plat/result.md`：顶部白话结论（LOAD/STORE 在基础配置下能否 2 小时内完成、各花多久；若不能，最大的新增成本是哪一项），数据表；证据放 `raw/`；在 `agents/fuzz_strategy_20261112/status.md` 局部追加摘要；并把 LOAD/STORE 数据写成一段 T1 可引用的摘要放在 result.md 末尾（T1 会引用）。

## 用户补充（2026-11-15，Claude 转述）
1) CLINT 暂不考虑，之后再做设备专项；对本任务：在主运行结束后，补一个"CLINT 去掉"变体（plat_clint_size=0，其余同基础配置，LOAD/STORE 各一次）看 DAG/耗时差异，物理地址落在 CLINT 范围 [0x38000000,0x38010000) 的样本在 corpus 导出时作为"禁区"排除（既不当空洞也不当设备区域）。
2) 内存属性（R/W/X、cacheable/uncache、atomic、非对齐）要全面考虑，其配置属于 RISC-V 专属，之后会抽到 riscv target（另有 exp/pma-target 设计任务，不影响你当前运行，别改 isla 源码）。
