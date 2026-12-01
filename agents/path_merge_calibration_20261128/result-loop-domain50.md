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

## 第二轮 · 变基与回退分账

已把第一轮提交重放到 `084beb2f`，生成 `e021d865`。两边只在循环单测的尾部冲突，分别保留同轮数片的公共高位测试和延后区域保留候选测试。入口先交付每个控制量的完整候选与守卫，再用组合守卫按轮数分组。收窄公共高位只在组守卫生效后执行，组守卫仍由原出口认证。 [循环组合入口](../../.worktree/isla-loop-domain50-20261201/isla-lib/src/executor/region_merge/loop_control.rs#L740)

第一轮 `VMVRTYPE` 的 20.38 → 65.88 秒同时包含两类变化。探索 6.13 → 7.51 秒，DAG 写入 3.00 → 20.24 秒。两侧均得到 19 条路径、84 个缓存段、20 次普通分叉，二进制缓存大小只差 2 字节。`execute@19535` 的拆片请求从 4 次增至 7 次，多出的 3 次随后在 `read_vreg_extra@158` 因另一个宽度值未能具体化而回退，并产生 3 次合计 0.35 秒的前缀认证查询。同一站点最终按普通前缀恢复的 4 次请求仍然存在。安排 `084beb2f` 与 `e021d865` 共用 4090、`-T 32`、程序／调度限时 120／150 秒，补记进程 CPU 时间和输入输出计数。 [旧基线压缩日志](../../output/loop-domain50-20261201/baseline/baseline-baseline-VMVRTYPE/evidence/raw.log.gz) · [旧候选压缩日志](../../.worktree/isla-loop-domain50-20261201/output/loop-validation/final/candidate-candidate-VMVRTYPE/evidence/raw.log.gz)

### 同机对照与站点到达

`VMVRTYPE` 的 4090 配对复跑两侧均完整完成，`084beb2f` 为 20.90 秒，变基候选为 20.39 秒。探索 13.48 → 13.40 秒，DAG 写入 0.178 → 0.166 秒。进程用户态加内核态 CPU 时间为 37.64 → 37.90 秒，原生查询均为 790 次。候选仍多发 3 次提前拆片请求、6 次片执行，以及 3 次合计 0.55 秒的切点认证查询。认证约束已在例中实际执行。直接跳过认证会改变交付前提，因此保留原认证路径。20 → 66 秒的墙钟差异在同场配对中未复现。 [基线](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/vm-pair-base-head-VMVRTYPE.json) · [候选](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/vm-pair-candidate-VMVRTYPE.json)

补采 12 个 clause 的 120／150 秒入口日志。在第一轮缺少结论的 15 个站点中，9 个到达且观测到唯一值或具体值，5 个未见到达，另有 `process_vsseg:210` 在部分前缀得到唯一值、在另一些前缀仍未证成。5 个未见到达的位置为 `process_vlseg:77`、`process_vlsegff:156`、`process_vlsseg:284`、`process_vlxseg:415`、`process_vsre:609`。站点探针使用临时诊断副本。 [30 站日志分类](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/station-probe-stations.tsv)

变基版本矩阵 1,872 格通过。第一次库构建发现 7 处旧单测调用仍使用旧参数个数，已调整并保留两项冲突测试。随后库测有 1,632 项通过，浮点除法分类单测收到 Z3 的 `Unknown`，该次库验证保留为失败记录。 [矩阵](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/rebase-matrix/results.json) · [库日志](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/rebase-lib-retry.log)

### 多输入投影

原循环投影一次只固定一个来源值。整寄存器访存的 `vstart` 和 `elem_per_reg` 都带符号时，即使各自有限，只替换其中一个仍得不到具体的商或余数。向量分段的段数同样可能经地址运算、尾零数和除法得到。新增循环专用上界投影复用原选择图，在小区间、窄字段和 ITE 值臂上联合枚举，支持有符号余数和算术右移。图构建和候选遍历沿用现有证明预算。只有走完所有组合才交付候选上界，分片仍用原条件守卫。精确枚举使用原路径。 [投影入口](../../.worktree/isla-loop-domain50-20261201/isla-lib/src/smt/finite_domain.rs#L769) · [联合构图](../../.worktree/isla-loop-domain50-20261201/isla-lib/src/smt/finite_domain/arithmetic.rs#L793)

定向库测用符号被除数和选择式除数复现失败，再核对商、余数、负数与除零原位模式。修复前无法得到余数候选，修复后全过。提交 `b656c6d0` 在 `084beb2f` 上用冻结输入启动 600／630 秒 SD／LOAD 同机配对，以及 12 项各侧 120／150 秒验收，均为 `-T 32`。 [红测](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/joint-domain-red.log) · [绿测](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/joint-domain-green-retry.log) · [批次](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/accept-batch.json)

### 主线矩阵与调度恢复

分支无冲突地重放到 `isarch 93ea3c22`，两个私有提交为 `b8239a79`、`1e31e8d7`。主线对应的 effects51 私有头 `56b6f7fd` 与 `93ea3c22` 的源码树一致，使用该头的逐格结果作基线。候选矩阵 2,244 格，2,068 PASS、148 XFAIL、28 FAIL。共享的 2,232 格状态一致，原有失败的场景、宽度、配置、合并模式及报错一致，符号循环判定次数也逐格一致。新增的 `unsigned-field-endpoint` 12 格全过，每格符号循环判定为 0。矩阵进程按已知 FAIL 返回非零。12 格断言、12 格字符串谓词、4 格组合用例沿用主线的归属。 [逐格结果](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/isarch-latest-matrix/results.json) · [对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/isarch-latest-matrix/comparison.json)

旧调度 driver 退出后，本机 owner 失效，4090 的在途任务仍继续。先暂停旧队列，等原在途任务结束，再转移 17 个从未派发的项目。11 个已结束项目保留原证据。恢复批次使用锁定的 `084beb2f` 与 `b656c6d0` 二进制，对照按 clause 分配到同一节点。旧轮次的队列终态作为补充证据，因为 driver 已来不及把部分结果抄到 `results.jsonl`。 [旧终态](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/accept-terminal-before-recovery.json) · [恢复批次](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/accept-recovery-batch.json)

这批四个冻结进程均正常到达 600 秒程序限时，缓存已认证，错误路径为 0。4090 的 SD 两侧都进入 3 个片，第三片入口为 453.42 → 426.44 秒。本机 LOAD 两侧都进入 4 个片，第四片入口为 389.54 → 258.16 秒。片入口时间取自该事件前最近一条带墙钟的日志。LOAD 前两片各晚 3.28、1.08 秒，后两片各早 12.91、131.38 秒。共享机负载可能影响墙钟。 [冻结逐片数据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/accept-comparison.tsv)

`1e31e8d7` 的库测试按默认并发运行，1,638 项单测、54 项集成测试及 3 项文档测试通过。28 项按仓库配置忽略，3 项由 `--skip i128_to_i64` 筛出。 [库日志](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/isarch-latest-lib.log)

`084beb2f` 与 `b656c6d0` 的 12 项短档最终共 24 个正常终态。完成数由 1 到 2，原有 `VMVRTYPE` 仍完成，`VCPOP_V` 由程序到限转为 80.73 秒完成。其余 10 个候选到限，五项各 24 条原模型错误与基线相同。原 30 站中，候选 9 个实际执行片，入口未证成由同批基线的 9 站／15 个去重的站点与 clause 组合降到 2 站／4 个组合。余下报告都在向量读写的分段入口。分段入口也已有成功拆片的路径。 [逐 clause](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/accept-comparison.tsv) · [逐站](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/accept-stations-final.tsv)

### 深层地址选择

向量分段的候选仍在 `VLSSEGTYPE`、`VLXSEGTYPE`、`VSSSEGTYPE` 和 `VSXSEGTYPE` 记录未证成。定向测试复现一个具体原因。地址由深层选择与加法产生，尾零数的 ITE 守卫依赖完整地址。原深度检查沿守卫追入这些地址定义而放弃，虽然对两条值臂取并足以覆盖段数。循环上界现在先用原深度检查。若深度超出预算，只在值臂深度受限时把复杂守卫作为布尔输入，完整遍历后仍以原等式守卫认证候选。定向测试使用 64 位符号地址与地址偏移、128 位移位和除法，修复前未证成，修复后段数候选为 `{0,1,2,4,8}`。零是忽略守卫后的候选，真实路径仍按原断言和切片守卫约束。 [红测](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/address-red.log) · [绿测](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/address-green-final.log)

针对四个剩余 clause 的 120／150 秒配对中，深层地址版本在 `VLXSEGTYPE` 和 `VSSSEGTYPE` 未再报告分段入口未证成，`VSXSEGTYPE` 仍有报告。中间版本的 `VLXSEGTYPE` 一次程序到限信号与布尔证明查询重叠，查询以 `ProgramStopped` 返回，现有求值入口随后 panic。原始日志保留。深层地址候选在同一配对正常到限，缓存已认证。 [分段对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/address-probe-stations-final.tsv) · [中间版本退出证据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/address-probe/address-probe-joint-VLXSEGTYPE/evidence/result.json)

深层地址修复提交 `2a89f27f`。重跑矩阵仍为 2,244 格，2,068 PASS、148 XFAIL、28 个与主线逐格相同的 FAIL。新增循环场景 12 格通过。主线的 `bounded-loop-writes-ram-prefix`、`shifted-bounds-share-iterations`、`loop-first-set-return` 也各 12 格通过。库单测 1,639 项、集成测试 54 项、文档测试 3 项通过。 [最终逐格对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/address-matrix/comparison.json) · [库日志](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/address-lib.log)

最新主线 `93ea3c22` 与候选 `2a89f27f` 的 `VMVRTYPE` 同在 4090 完成。墙钟 21.15 → 20.65 秒，探索 13.64 → 13.44 秒，DAG 写入 0.166 → 0.193 秒，CPU 时间 38.75 → 37.84 秒，原生查询 788 → 787 次。两侧各交付 19 条路径。候选在 `execute@19535` 仍有 3 次提前请求、6 次片执行，3 次切点认证合计 0.46 秒。中间版本的一次同机对照是 20.15 → 22.16 秒，其原生查询多出的 3 次都是同类认证。原 3 倍墙钟回退未重现。 [最终 VM 对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-accept/final-accept-opaque-VMVRTYPE/evidence/result.json) · [中间版对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/latest-vm-comparison.tsv)

配额窗口的始末证据汇集了第一次退出 101、09:19 重试退出 0、09:49 完整构建退出 0，以及红测和首次矩阵日志。正式结果使用重试成功后的产物。 [配额复核证据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/quota-audit.tar.gz)

### 最新主线的短档验收

`93ea3c22` 和 `2a89f27f` 各跑完 12 个 clause 的 120／150 秒档，统一使用 `-T 32`，每个 clause 的两侧放在同一节点。基线 1 项完成、11 项程序到限，候选 2 项完成、10 项程序到限。新增完成为 `VCPOP_V`，56.28 秒，DAG 认证通过，错误路径为 0。原来能完成的 `VMVRTYPE` 仍完成。两侧五项保留各 24 条原模型错误，逐项错误数一致。短档各项均保留正常终态和已认证的缓存记录。 [逐 clause](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-clause-summary.tsv) · [调度时间 UTC／北京时间](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-accept-scheduler-times.tsv)

原 30 站中，未证成从基线 22 站／35 个去重的站点与 clause 组合降至候选 2 站／3 个组合。候选 9 站实际执行片。未证成报告集中于 `vmem_read_addr:198` 的 `VLSEGTYPE`、`VLXSEGTYPE`，以及 `vmem_write_addr:272` 的 `VSSSEGTYPE`。探针复跑也见到部分前缀拆片、部分前缀仍未证成的情况。 [逐站及组合记录](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-accept-stations-by-clause.tsv)

本轮专用调度配置启用 `skip_blocked_head`，避免 4090 的长档队首占满时阻塞本机的待派发项。队列后续将五项未派发的入口诊断允许派到本机；4090 仍优先。已运行任务及性能对照的节点、程序限时、调度外限均沿用原设置。

### 最终入口分类

在最终候选上另用临时诊断版覆盖 12 个 clause，程序／调度限时仍为 120／150 秒，所有探针已收尾。按同一站点的全部运行记录，原 30 站中有 **9 站执行过片，16 站观察到唯一值或具体值，5 站未见到达**。两个仍有未证成报告的分段站点也各有执行片的路径。按“实际拆片覆盖多数站点”的验收，当前 9／30，尚未达到。5 个未到达位置没有本窗口的入口证据。要单独验收它们，可以用能抵达对应循环的定向输入，保持原模型和执行配置。诊断代码已恢复，普通 release 产物已重建。 [30 站逐项分类](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-entry-classification.tsv) · [诊断调度时间](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-stations-scheduler-times.tsv)

### 最新冻结对照

第一组最新主线配对同样使用冻结 IR、TOML 与指令编码，每个进程 `-T 32`，程序／调度限时 600／630 秒。四场均在程序到限后留下已认证的部分缓存，错误路径为 0，两侧都进入四个片。SD 在 4090 的第四片入口为 381.36 → 411.22 秒，两侧各有 9 次原生查询，第四片前最近成功片的解释器步数相同。LOAD 在本机的第四片入口为 242.51 → 244.37 秒。基线这次先带调试信息构建后去除调试段，候选构建时关闭调试信息。为消除这个配置差异，复测两侧统一用 `CARGO_PROFILE_RELEASE_DEBUG=0` 和 `CARGO_INCREMENTAL=0`，候选先启动，限时及输入不变。 [首次冻结对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/final-accept-comparison.tsv) · [统一设置的复测批次](../../.worktree/isla-loop-domain50-20261201/output/loop-round-two/frozen-repeat-batch.json)

## 第三轮

### 变基与续接判据

接手时私有树在 `2a89f27f`，三个提交均已落地，工作树干净。已重放到 `isarch 6bd6abcb`，保留两侧的循环单测。冲突处沿用主线的有符号区间接口、位向量容量证明和独立选择图，保留循环专用的联合上界与复杂守卫处理。延后区域依旧给每个入口值保留原等式守卫。随后按轮数分组，在组守卫下固定公共高位，最终由出口认证覆盖和到达性。给新增的无符号字段场景补了循环出口 `join_probes` 和 8 个输入的寄存器终态。 [场景](../../.worktree/isla-loop-domain50-20261201/test/path-merge/scenarios/loops/unsigned-field-endpoint.sail)

候选 `6879fbd0` 的 release 和两种 property 二进制构建成功。新版无符号字段场景 12 格通过，off 为 8 条路径，recursive／flat 各 1 条，并逐输入核对了出口分组和终态。首次 release 编译发现原守卫事实接口已被缩到测试范围，变基时恢复该接口供循环投影使用。第一批远端配对因 Python 模块路径退出；本机的两项较大 clause 触及单任务 16 GiB 的合计上限。配对工具显式使用任务目录加载模块，调度上限按两侧合计 32 GiB，单进程仍按原 16 GiB。 [构建及调度记录](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/)

### 路径合并矩阵与库测试

主线同源码树和候选在本机同时跑 8 片，各侧复用一次构建的 B64、B129 property 程序。主线 2,340 格为 2,292 PASS、48 XFAIL。候选 2,352 格为 2,304 PASS、48 XFAIL，原格的判定与路径数逐格相同。48 个精确分组期望沿用主线。新增 12 格全过。库测试命令为 `cargo test --locked --offline -j12 -p isla-lib --no-fail-fast`，结果为 1,644 项库单测、54 项集成测试、3 项文档测试通过，另有 28 项按测试自身设置忽略。库测试未额外过滤。 [矩阵对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/matrix-comparison.json) · [库测试](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/lib.log)

### VMVRTYPE 的额外工作

4090 的 120／150 秒配对起动间隔约 1.4 毫秒。主线和候选均程序到限，墙钟 120.938 → 121.187 秒，CPU 449.30 → 450.00 秒，峰值 RSS 958 → 908 MiB，原生查询 103 → 88 次，交付路径 7 → 4 条，均保留 4 条未完成路径。前两轮的 20 → 66 秒是能完成的旧版本测量，本轮两侧都只交付部分结果。 [逐侧指标](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/pair-summary.tsv)

`execute@19535` 两侧各发 4 次拆片请求，执行的片为 9 → 10。相关的 `execute@19524` 中，4、8、16 轮的三个匹配组均成功，组内轮次累计墙钟 0.19 → 0.25 秒。另三个主线尝试分别记录 56、112、224 轮后以 `UnknownFiniteDomain` 回退。候选保留了对应整数候选，三个尝试各记录 499 个回边事件，总计 1,497 次，相比主线多 1,105 次。三组累计记录的轮次墙钟为 10.84 → 14.75 秒。候选到限快照仍在 `execute@19604` 的 `finish_arrivals`，三组各存活 1,432–1,760 个分叉，快照年龄约 100 秒。守卫认证仍是正确交付的前提。现有证据无法证明额外的回边和汇合开销都是语义所需，也无法给出完整同工作量的不回退结论。考虑到公共出口正在独立改动，本轮保留通用有限域规则，避免用针对某条指令的禁用或改变认证范围来缩短墙钟。 [回边分账](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/vm-round-attribution.json)

### 向量分段入口

变基候选的 120 秒诊断在 `VLSEGTYPE` 读侧发出 12 次拆片请求，在 `VSSSEGTYPE` 写侧发出 11 次。两者未再报告这两个分段入口未证成。相同诊断在 `VLXSEGTYPE` 读侧记录 15 次请求、15 次执行片和 1 次未证成，失败控制量是符号访问宽度除以 `1 << ctz(地址)`，外层还包含对齐时走一片的分支。符号宽度来自三位字段，有 8 个候选。64 位地址的尾零数有 65 个候选。联合值域尚未走完时已达到原 512 组预算。

最小库测试复现该形状，预算为 512 时无法给出完整上界。循环专用联合遍历的预算增至 1,024 后，测试通过，得到 `{0,1,2,4,8,16,32,64,128}`。实际路径仍由原等式守卫筛掉不可达候选。选用独立预算是为了覆盖宽度和尾零数的完整组合，普通标量上界预算、精确枚举条件和出口认证沿用原规则。 [现场定义](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/remaining-order-domain.jsonl) · [红测](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/order-red.log) · [绿测](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/order-green.log)

### 最终候选复验

`90558e42` 的库测试按完整命令重跑，1,645 项库单测、54 项集成测试、3 项文档测试通过，28 项按测试自身设置忽略。最终矩阵重新构建候选 property 程序一次后分八片，主线两种位宽程序沿用同一源码树的构建。 [最终库测试](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/final-lib.log)

最终候选的 `VLXSEGTYPE` 同机配对中，主线读分段入口有 11 次未证成，候选为 0。候选发出 17 次拆片请求并进入 17 个首片，首片控制值均为上界中的 0。该窗口验证了已到达入口的有限域，正数片交付仍待确认。4090 上 `VMVRTYPE` 的最终复验再次得到 103 → 88 次原生查询和 7 → 4 条已交付路径。两侧均程序到限，墙钟 122.12 → 121.79 秒。此结果保留为性能未通过同工作量验收的记录。 [读入口证据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/final/VLXSEGTYPE/) · [VMVRTYPE 最终配对](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/final/VMVRTYPE/)

最终矩阵 2,352 格为 2,304 PASS、48 XFAIL、0 FAIL。主线的 2,340 格在判定、路径数、形状差异及精确分组豁免方面逐格一致。最终 `VSSSEGTYPE` 写侧从 12 次未证成变为 12 次拆片请求，到限前该站点尚未进入片。两侧均留下 24 条原模型错误。 [最终矩阵](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/delivery-matrix-comparison.json) · [写入口证据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/final/VSSSEGTYPE/)

### 跟进内层汇合主线

收到主线前进通知后，四个私有提交无冲突重放到 `960d5d7a`，新候选为 `b2551924`。现有配对用冻结的二进制继续完成。复核后，入口仍保存完整候选守卫，组内公共高位仍只在对应守卫下固定。主线根据共同正常后继暂停各片、清理已失活局部槽、汇合状态并认证出口的代码完整保留。新版对照复用 `8df2f834` 的 release 和 property 产物，该提交的源码树与 `960d5d7a` 一致。程序限时仍为 120／600 秒，调度外限分别为 165／645 秒，给已观测到的到限收尾保留 45 秒。每案两侧在同一 scheduler 任务内同时启动，均为 `-T 32`。 [主线产物构建](../../output/inner-join62/build-forward/)

新主线上的 `VMVRTYPE` 继续两侧程序到限。进程墙钟 120.868 → 120.862 秒，峰值 RSS 984 → 897 MiB，原生查询 103 → 88 次，已交付路径仍为 7 → 4 条。按函数、IR 位置、解释器步数和区域结果配对，共找到 3 个相同进度点。最大的一项是 `execute@19524` 成功执行 3,314 步，首次记录为 9.25 → 8.54 秒，两侧各 2 次查询。最终交付路径仍不同，同工作量验收保持未通过。 [进度配对](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-common-regions.tsv) · [该案逐侧数据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward/VMVRTYPE/)

`960d5d7a` 的八片矩阵共 2,340 PASS，`b2551924` 共 2,352 PASS，原有格的判定、路径数、诊断差异和精确分组登记逐格一致。新场景 12 格全部通过。候选整库通过 1,645 项单测、54 项集成测试和 3 项文档测试，另有 28 项按测试自身设置忽略。 [新主线矩阵对照](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-matrix-comparison.json) · [整库日志](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-lib.log)

新主线的冻结两案均在 600 秒到限并留下已认证的部分 DAG，错误路径为 0。两侧均进入 `n = 1, 2, 4, 8` 四个片，各完成 9 次原生查询。SD 在 4090 的 1,005,510 步同一访存区域首次完成时刻为 389.43 → 398.18 秒，晚 8.75 秒。LOAD 在本机的 1,002,634 步访存区域为 438.28 → 389.19 秒，早 49.09 秒。候选 SD 前两片进入较早，后两片较晚。600 秒内的片数一致，共享节点负载会影响墙钟。严格按同点墙钟，SD 的“不变慢”一项仍欠验。 [冻结逐案与 RSS](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-clause-summary.tsv) · [同进度点](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-common-regions.tsv)

新主线的 12 个短档均完成调度收尾。两侧各 0 项完整、12 项程序到限，均写出已认证的部分 DAG。五项原模型错误数各为 24，逐项一致。原生查询合计 23,872 → 22,360 次。短档的峰值 RSS 增幅最大处是 `VCPOP_V` 的 1,086 → 1,507 MiB 和 `VMTYPE` 的 955 → 1,112 MiB。两侧所有配对启动差均不超过 3.1 毫秒。共同进度按函数、IR 位置、解释器步数和区域结果配对，首次到达时间取前一条带时间戳的探针事件。八个短档有共同点，另外四个保留完成数、CPU、RSS 和查询记录。 [12 项逐侧指标](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-clause-summary.tsv) · [共同进度点](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-common-regions.tsv)

两个分段入口在八个相关 clause 中共记录 141 → 32 次未证成，候选新增 123 次拆片请求。在 `VLRETYPE`、`VLXSEGTYPE`、`VSXSEGTYPE` 进入了 44 个首片，控制值均为上界中的 0。候选的 32 次未证成均集中在程序到限前后的收尾。增加停止状态记录后，`VLXSEGTYPE` 重现 5 次，`VSSSEGTYPE` 重现 3 次，8 次进入诊断前均已收到 ProgramStop。读侧重现了正式配对中的 4078、4430、4566 三个依赖符号，写侧重现了 1533。首次仅记录深度的诊断把停止分支也归为深度失败，补采已区分这两类情况。因此保留已验证的 1,024 组预算。超出窗口的前缀和正数片的交付尚未验证。 [拆片数据](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-segment-sites.tsv) · [正式端到限时刻](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/forward-segment-report-times.json) · [读侧停止记录](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/stoporder-VLXSEGTYPE.jsonl) · [写侧停止记录](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/stoporder-VSSSEGTYPE.jsonl)

交付分支 `perf/loop-domain50-20261201` 的头为 `b2551924`。核对时当前 isarch 为 `960d5d7a`，可快进四个提交。矩阵、库测试和有限域红绿测试已通过。性能门槛仍有两项缺口。VMVRTYPE 须减少 `execute@19604` 等待汇合的分叉并完成同路径量对照，SD 需解释同进度点晚 8.75 秒的原因。保留独立分支供审查。所有本轮 scheduler 项已收尾。 [调度终态](../../.worktree/isla-loop-domain50-20261201/output/loop-round-three/scheduler-final-status.json)

收到交付方式更正时，上述重放和复验已经完成，按更正保留现有四个功能提交。它们分别覆盖带守卫的入口拆片、多个输入的联合投影、复杂守卫的上界和宽度／尾零数的遍历预算。各提交已包含相应测试。诊断改动保存在工作树的实验产物中。
