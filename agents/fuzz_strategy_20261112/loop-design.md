# LOAD/STORE 新 fuzz loop 讨论稿（2026-11-12，待用户定方向，未实施）

依据：现行 Rust 代码（`isla/src/isarch/fuzz/{campaign,feedback,mutator}.rs`、`isla-lib/.../sample_mutation.rs`）、campaign 报告、E1 结果、carbon 通用版/访存版两份报告（[out-carbon-fb-general.md](ideas/out-carbon-fb-general.md)、[out-carbon-fb-mem.md](ideas/out-carbon-fb-mem.md)，其中的源码行号来自 agy，未全部复核）。

## 一、现行 loop 的实际样子（读代码确认）
1. 调度（2026-11-12 复核代码后修订）：初始 corpus 已含全部守卫类各一个 entry（class_cap=1），所以"类覆盖"一开始就是满的，新增 corpus entry 只能来自类内新的字段取值桶或新的 mismatch 签名。每个 mutant 先由调度器选一个父类（无反馈：按次数轮转；有反馈：按 `(次数+1)/评分` 选，评分范围 1～5），再在该类里选一个 corpus entry，然后 50% 形态 A（同类）、50% 形态 B（同路径、汉明距离最近的邻类）。评分上限 5 倍，类有上千个时多数预算仍是"每类一次"（未实测占比，carbon 的 60%～100% 是估算）。
2. 取点（修订）：形态 A 不是对整个类的解空间直接取点，而是"局部变异"：固定父 entry 的全部活动字段，只放开一个字段的一个 8 位切片（要求与父值不同），其余位按 8 位一组、随机极性偏好逐组尝试。设计依据见 `isla/agents/path_merge_call_support/fuzz-step3.md` 第 22 行、`fuzz-architecture.md` 第 21 行（"其余输入尽量保持父 corpus entry 的值"）。一个 mutant 因此只改一个字节；页内偏移 x1[11:0] 跨两个切片，要两步连续变异才能同时动到，且取值靠随机运气，不是瞄准边界。
3. 反馈：只有（a）Sail 侧 PTE 字段取值桶（由 Rust 拉起 `tools/fuzz/value_features.py` 解码，这违背"主线全在 Rust"的约定，改反馈时顺手迁到 Rust），（b）mismatch 签名。没有任何 DUT 侧信号。
4. 输入域：campaign 里 x1 固定、satp/环境 CSR 固定、PMP 全开、MMIO 排除、Sail 不开非对齐（待核）；因此跨页/跨行/非对齐为 0，正常退休仅 14.5%（LOAD）/ 7.2%（STORE）（carbon 查得，未独立核）。

## 二、LOAD/STORE 里"对硬件有意义的维度"
| 维度 | 对应解空间字段 | 触及的硬件部件 | 现状 |
| --- | --- | --- | --- |
| 页内偏移 + 访问宽度 | x1[11:0]、指令宽度 | LSU 跨 16B/64B/4KB 拆分、双页翻译、tval 选择 | 被钉死 |
| 叶 PTE 形态 | 叶级别、PPN、A/D/R/W/X/U、N/PBMT | PTW、PageCache、L2TLB、PMA/PMP 检查 | 部分随机，PPN 大半溢出 |
| 同一 64B 行里的兄弟 PTE | 页表内存中相邻 7 项 | L2TLB 8 项合并 | 无人动 |
| 特权/状态位 | U/S/M、MPRV/MPP、SUM、MXR、PMP | 权限检查、异常优先级 | 部分，PMP 固定 |
| 物理地址落点 | PPN 区间：DRAM/Flash/MMIO/空洞/超 48 位 | Uncache、MMIO、总线错误 | MMIO 排除 |
| 存储数据 | STORE 的 rs2 | Sbuffer 合并、掩码 | 偏零 |

## 三、好 loop 应该长什么样（三条原则）
1. **先弄清哪个维度动哪个硬件信号，再决定变异算子**：先做"逐维度扰动"小实验（固定一个 corpus entry，一次只改一个维度，看白名单 `[PERF ]`/Difftest 探针哪些变），得出"算子—信号敏感度表"，再据此写算子；这是 E2 的推广，结果直接决定算子库。
2. **反馈只用纯事件脉冲，剔除电平/延迟/占用累计**（E1 中 `dcache_req_valid`、`L1DMLP` 的波动就是电平噪声），按 0/1/≥2 量化成签名；用"异源留出信号 + 已知问题检出"评估，不拿反馈自己的桶增长自证。
3. **预算别花在类轮询上**：分数挂在 corpus entry 上；按"功能族"（如页表标志位逻辑、物理范围检查、权限检查）共享饱和度；新硬件签名出现就对该 corpus entry 连发 k 个 mutant（A/B 各半）。

## 四、消融臂（沿用 carbon，统一固定缓存、初始 corpus、随机流）
B0 无反馈轮询；B1 现行字段桶；B2 等维度随机 `[PERF ]` 子集（防"桶多"假象）；T 实验臂（通用 G1/G2/G3 或访存 F1～F6 的信号）。每组 2000 例；评估指标：留出信号覆盖数、已知问题（`511ca530d` 未修版 emu 的 R-XS-001）首次检出例数、独立新分歧数。

## 五、前置条件
- 缓存 v2（无 `--prestate`）就绪；x1 随缓存符号化。
- Sail 平台是否开非对齐：按"能配置就对齐 XiangShan"，XiangShan 硬件支持 DRAM 内非对齐拆分，应开 `plat_enable_misaligned_access`（需核实 Sail 配置项与 NEMU 一致性）。
- PMP、MMIO：先放开 PMP 符号；MMIO/Flash 落点作为第二阶段。
- emu 侧：可选在 `emu.cpp` 加按被测 PC 清零/dump 的小钩子（重链约 5 秒），否则用 `-W N`。
- 反馈解码迁到 Rust（去掉对 `value_features.py` 的依赖）。

## 六、待用户定
见对话。
