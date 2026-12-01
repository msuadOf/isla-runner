# 循环入口有限域

向量路径有两类有限域缺口。部分循环已取得完整候选，但外层区域延后查询时，循环入口放弃了候选。其余入口需要从路径上的整数范围、带守卫的等式或位向量定义补足候选。修复在 Isla 私有提交 `532fa71d`，已重放到 isarch `281b06ac`。冻结和 clause 复跑使用 `30ed3e98`，其基点为 `f2716604`。首轮实测基点为 `d77c384c`。120 秒补跑后完成项从 1 增至 2。原 30 个站点中记录到 8 个实际执行过拆片，仍未达到“大部分”的验收门槛。

## Sail 上界与失败位置

| 代表 | 上界来源 | 运行时证据 |
| --- | --- | --- |
| `read_vreg_seg:591/596`、`process_vsseg:213` | `nf` 的类型范围为 1…8，循环终点为 `nf - 1`。 | 失败路径将 `nf` 声明成自由 64 位整数，前缀有 `nf >s 0`、`nf <=s 8`，另有条件化的 `assert_nfields` 正常返回守卫。终点经符号扩展到 128 位、减 1 再截成 64 位。原循环投影仅从无符号上限起步。 |
| `read_vreg_seg:594`、`init_masked_source:434`、`process_vsseg:210` | `get_num_elem` 用 `2^max(0, EMUL_pow) × VLEN / SEW`，VLEN 为 128。掩码初始化还会按 LMUL 调整。 | 探针看到来自 vtype 字段的切片、扩展、移位、乘除和终点减 1。部分路径没有直接元素数等式。 |
| `process_vlre:533/545/546`、`process_vsre:594/609` | `elem_per_reg = VLEN / EEW`，EEW 最小为 8。前置循环起点为 `vstart % elem_per_reg`，外层起点为 `vstart / elem_per_reg` 或该值加 1，外层终点为 `nf - 1`。 | 具体除数的一部分路径已有候选但因延后查询被挡。除数也符号化时，余数和商仍可能投影失败。 |
| `VCPOP_V:343`、`VMVRTYPE:1495`、`process_vm:658` | SEW 为 8、16、32、64。寄存器搬移使用 `get_num_elem`。掩码访存用 `VLEN / 8`，起点来自 `vstart`。 | 三者均观测到候选已得到，首个未决守卫触发原 `domain` 的提前退出。 |
| `vmem_read_addr:198`、`vmem_write_addr:272` | `split_misaligned` 返回 `width = n × bytes`，成功访问的 `bytes > 0`。`misaligned_order` 的两个方向都遍历 n 段。 | 冻结 SD／LOAD 的总宽为 8 字节。独立区域入口能在减步方向确定前取到 `{1,2,4,8}`，从段数切片。向量访存一部分入口仍带地址加法、地址选择和尾零数后的除法，一部分入口已有候选但处于延后查询的父区域。 |

Sail 位置沿用 [筛查表](result-clause-screen3.md#符号循环控制量)。30 秒代表探针和补充 120 秒探针分别用 60 秒、150 秒调度外限，全部使用 `-T 32`。补充探针记录原定义及前缀断言，诊断代码未进入提交。 [30 秒探针](../../output/loop-domain50-20261201/pilot-scheduler/results.jsonl) · [前缀探针](../../output/loop-domain50-20261201/facts-wide-scheduler/results.jsonl)

## 实现与验证

- 原有精确求值入口仍先运行。整数循环控制量在结果未证成时，复用结构无符号上界。循环入口还可以从当前前缀取小型有符号区间，或从等式和无符号比较取上界。位扩展只添加高位，故宽值的小无符号上界也覆盖原位模式。带守卫断言只在前缀证明前件时使用。投影继续按原位向量语义计算终点，保留负数及回绕所得位模式。新增结构候选只作上界。 [有限域入口](../../.worktree/isla-loop-domain50-20261201/isla-lib/src/smt/finite_domain.rs#L763) · [前缀范围](../../.worktree/isla-loop-domain50-20261201/isla-lib/src/smt/finite_domain/scalar.rs#L696)
- 已有完整候选的延后区域保留各值守卫。结构证明为假的候选仍剔除，剩余片交给原区域出口认证。切一次仍覆盖完整的余集。复用原来的递归位向量拆片入口。 [候选过滤和交付](../../.worktree/isla-loop-domain50-20261201/isla-lib/src/executor/region_merge/loop_control.rs#L95)
- Rust 红绿测试分别覆盖窄字段扩展、有符号闭区间投影产生负终点、守卫下的等式及回滚、延后区域对未决候选的处理。最小 Sail 场景从三位字段计算循环终点，检查 8 种输入的结果和符号循环判定。最终检查同时覆盖 8 位输入的负数截断。该用例首次执行时 Rust 编译正等 I/O，实际读到修正后的源码，因而只将此轮记为绿测。基线 8 个合并格每格出现 7 次判定。第一版候选只给 `Entry` 加结构上界，Sail 场景查到 `CallResult` 同样需要该规则，补齐后 12 个格通过。 [首轮矩阵](../../output/loop-domain50-20261201/matrix-first/results.json) · [定向 Sail](../../output/loop-domain50-20261201/final-sail.log)

## 第一版候选实测

用 screen3 的新 RV64D IR、统一全符号 TOML、Rust 1.93.1、Z3 5.4.0 `d6c9b4fbb` 完成 12 个 clause 的 120／150 秒对照。候选为最终修复前的中间版本，已包含结构上界及延后区域带守卫拆片。基线和候选各 1 项完成、11 项到限。完成项为 `VMVRTYPE`，20.38 → 58.86 秒。五项有 24 条在程序到限前登记的原有模型错误，两边相同。原 30 个站点中，8 个看到实际片执行，其中 5 个在该轮各已观测 clause 中没有再报未证成。站点未到达或只记录分区请求的情形仍待核实。 [逐 clause](../../output/loop-domain50-20261201/clause-comparison.tsv) · [逐站](../../output/loop-domain50-20261201/loop-sites.tsv)

冻结 SD／LOAD 使用各自原 IR、TOML、指令编码和 `-T 32`。程序／调度外限为 600／630 秒。SD 两侧同在 4090，LOAD 两侧同在本机。两组均在 600 秒内到达相同的片，SD 第三片入口 187.92 → 182.00 秒，LOAD 第四片入口 363.49 → 361.42 秒。四场均到限且错误为 0，窗口内未见进度退化。 [冻结对照](../../output/loop-domain50-20261201/frozen-comparison.tsv)

该版本全矩阵 1,848 格通过。有限递归在通用配置出现 6 → 8 次原生查询，因此后续把新结构上界限定为整数控制值，沿用递归位向量的旧入口。 [全矩阵](../../output/loop-domain50-20261201/matrix/results.json)

## 最终复验

- `30ed3e98` 的 120 秒档在原 30 个站点中看到 8 个实际执行拆片，其中 7 个未在同批基线看到拆片。站点未证成数从基线 26 个降至 10 个，按 clause 分开计则从 46 降至 15。还有 15 个站点只有此前筛查记录，本轮既没有记录拆片，也没有再报未证成。循环可能未到达，或在入口直接得到一个值。**大部分站点转为可拆片仍未验收。** [逐站证据](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/loop-sites.tsv)
- `VMVRTYPE` 继续完成，20.38 → 65.88 秒，同在本机。首次候选运行另有 9 项程序到限、2 项外限。两项外限补跑使用原 120／150 秒档，固定 4090，保持同一候选与输入。`VCPOP_V` 107.36 秒完成，DAG 已认证，错误和未完成路径均为 0。`VLRETYPE` 121.51 秒程序到限。合计 2 项完成、10 项到限。五项原有 Sail 断言错误数与重跑基线相同。 [逐 clause](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/clause-comparison.tsv) · [两项补跑](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/retry-outer-results.json)
- 冻结对照四场都是程序到限，均进入 `n = 1, 2, 4, 8` 四个片，错误为 0。4090 上 SD 的第四片入口由 549.39 到 556.14 秒，本机 LOAD 由 370.20 到 381.32 秒。两对运行的最后一片分别晚 6.75 秒及 11.12 秒，早期片有快有慢。共享节点负载会影响计时。这一档只比较已到达的进度。 [冻结逐片对照](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/frozen-comparison.tsv)
- `30ed3e98` 的全矩阵 1,860 格通过，原 1,836 格的结果、路径数、诊断与形状一致，比较时仅规范化工作树路径。同一版本 1,631 项库单测、54 项集成测试和 3 项文档测试通过。 `532fa71d` 重放后全矩阵 1,872 格、1,632 项库单测、54 项集成测试和 3 项文档测试通过。库测试用缺省并发，跳过 `i128_to_i64`。格式与差异检查通过。重放后与原矩阵的两处诊断差异均在 `shifted-bounds-share-iterations` 长跑递归格，只有后两次调用的符号编号平移，查询次数、符号循环判定及形状相同。 [实测版矩阵](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/final-matrix/results.json) · [实测版库测试](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/final-lib.log) · [交付版矩阵](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/delivery-matrix/results.json) · [交付版库测试](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/delivery-lib.log)

## 磁盘配额与产物

北京时间 09:00–09:20 内，首次 release 构建因 Cargo 写入 fingerprint 时收到 `EDQUOT` 而退出。重试的编译和调度退出码均为 0。该窗口内的 Rust 红测给出的是预期断言失败，矩阵工具编译成功，Sail 的 8 格失败有完整判定计数和返回码，已在补齐入口后重跑。120 秒与 600 秒实测的结果均取自成功构建后的批次。探针原始日志已在提取后压缩。工作树只用一份 Cargo `target`，先前两份本任务的内存盘矩阵临时目录已清理。

连带故障复核时，`/data1` I/O 等待再次升高，调度器本机启动一次退出 125。一次旧提交的 LOAD 对照两侧都触发调度外限。已用成功轮次替代性能结论。最终矩阵的临时产物写到本机另一数据盘并随成功收尾清理，代码与 Cargo 产物仍在工作树。

剩余验证需要确认站点实际到达。可独立记录入口已证明且只有一个值、真正拆片以及无值域三种情况，然后复查 `num_elem` 的联合字段投影和符号除数的余数边界。现有日志只能确认实际发出的片与报告过的未证成记录。
