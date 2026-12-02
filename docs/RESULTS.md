# RESULTS — 验证与历史证据索引

## 2026-12-02 原子合入后 SD／LOAD 两小时正式验收（isarch `9749c271`，新冻结输入）

- **结论**：通过，作为 frozen-v3 输入的新基线。
  - 冻结 SD（4090）2,350.54 秒、LOAD（本机）1,130.05 秒写出 `completeness=complete` 的 DAG；
  - 各 1 条正常路径、3 段，错误、panic、未完成路径均为 0；
  - 峰值 RSS 10.82／10.79 GiB。
- **输入**：`output/frozen-v3-atomic-20261202/`，与旧基线不同：
  - 新 IR 带 `ISLA_RESERVATION`；PMA 改为 11 字段；
  - reservation 粒度 64 字节；`satp.MODE` 限 0/8/9。
- **对照**：上一行 `e91f33ee` 用的是旧输入（SD 2,625.87、LOAD 1,776.47 秒），输入不同，只作参考。
- **注意**：
  - SD 日志 `filtered_model_exception_arms=177`，summary 的过滤路径为 0；
  - 当时 manifest 还不记录臂级过滤（`filtered-arms77` 尚未合入）。
- 报告：`output/sdload-2h81-20261202/result-sdload-2h81.md`。

## 2026-12-02 最新主线 SD／LOAD 两小时正式复验（isarch `e91f33ee`）

- **结论**：通过。冻结 SD（STORE `0x0020b023`，4090）2,625.87 秒、LOAD（`0x0000b103`，本机）1,776.47 秒写出 `completeness=complete` 的 DAG；各 1 条正常路径、3 段，错误、panic、未完成路径均为 0；峰值 RSS 14.38／14.33 GiB。
- **配置**：冻结 IR 与 TOML 同 formal-2h35；`-T 32 --path-merging --merge-diagnostics detail --path-cache-only`，程序限时 7,200 秒、外限 7,260 秒。
- **对照**：相对 `d77c384c` 分别提前 1,002、190 秒；出口义务认证项数（SD 1,585、LOAD 1,554）三轮相同。共享节点负载可能带来波动。
- 报告：`output/sdload-2h65-20261202/result-sdload-2h65.md`。

## 2026-12-01 向量密码在循环入口有限域主线上的复验

`e91f33ee`、组合 `e666e196` 的全矩阵分别为 2,352、2,364 格，全数通过。六侧同机 T32 对照中，五个现代版本的五项密码负载在 120 和 300 秒档均以栈溢出退出；`d995a40c` 在 300 秒档完成五项。独立守卫修复 `26383fd9` 的 2,352 格全过，五项均能正常运行到 300 秒，仍为 0/5 完整。 [原始结果与单独修复](../agents/path_merge_calibration_20261128/result-crypto-regress50.md#合并-e91f33ee-后的复验)

## 2026-12-01 向量寄存器分层读取

主线 `960d5d7a` 的 2,340 格和私有候选 `73f409f6` 的 2,352 格全部 PASS。六版 T32 同机对照中，两条 AES 的相同 64 轮墙钟分别从 95.13／120.53 秒减至 58.83／73.06 秒；五项 clause 的 300 秒完整数仍为 0，VAESEM 的整窗内存上升。 [逐项验收](../agents/path_merge_calibration_20261128/result-crypto-regress50.md#第三轮)

## 2026-12-01 循环入口有限域复验

私有 Isla `b2551924` 对照 `960d5d7a`。原 2,340 格逐格一致，新增 12 格和整库通过。12 个 clause 两侧均到达 120 秒程序限时，原生查询合计 23,872 → 22,360 次。冻结 SD／LOAD 在 600 秒内均进入四片。VMVRTYPE 交付 7 → 4 条路径，冻结 SD 的共同访存点晚 8.75 秒。 [逐项证据](../agents/path_merge_calibration_20261128/result-loop-domain50.md#第三轮)

## 2026-12-01 循环、普通返回和变宽操作的内层汇合

以 `6bd6abcb` 为基点，私有候选 `8df2f834` 的八片全矩阵 2,340 PASS。与基准逐格对齐，48 XFAIL 转 PASS，其余 2,292 格保持 PASS。库测试 1,637 通过、28 ignored。 冻结 SD／LOAD 的最大共同访存区域分别提前 8.81／64.37 秒。 [分组证据、冻结对照与短例指标](../agents/path_merge_calibration_20261128/result-inner-join62.md)

## 2026-12-01 汇合点探针与逐输入回归审查

基于 isarch `7a2b79ab` 的私有分支 `b4b2358c` 通过运行器单测 64/64；八片矩阵 2,292 PASS、48 个精确登记的探针分组 XFAIL、0 FAIL、0 XPASS。三个新场景 36 格全过。 [逐格数据与复现](../agents/path_merge_calibration_20261128/result-tests-review61.md)

## 2026-12-01 增量选择图和约束依赖切片

以 isarch `82823b60` 为基点，四组同机 T32 完成冻结 SD／LOAD 600 秒和五条 clause 120 秒对照。私有交付 `671a4dcb` 的 2,280 格与全关基点逐格一致，2,104 PASS、148 XFAIL、28 个既有 FAIL。isla-lib 单测 1,630 通过，54 个集成测试和 3 个文档测试通过，旧 TOML 字段和 CLI 已验证拒绝。 [提交、时刻、RSS 和验证](../agents/path_merge_calibration_20261128/result-switch-eval57.md)

## 2026-12-01 AMO 前缀组和译址标签查询

isarch `d77c384c` 及私有候选 `60a0edd1`、`943c7e74` 在 4090 使用 T32 和同一 RV64D IR／全符号 TOML，均在 1,200 秒到限并写出部分 DAG，0 条执行错误、164 条未完成路径。补采的 30 次 MMIO 前缀组查询均为 Sat。冻结 SD／LOAD 的 600 秒窗口内分段进度相近。重放后的交付候选 `49bff35c` 整库和 1,860 格矩阵通过。 [报告](../agents/path_merge_calibration_20261128/result-amo-witness52.md)

## 2026-12-01 浮点向量有限域上界复用

私有候选 `c49aff90` 对 `d77c384c`，冻结 IR、配置、节点和 `-T 32` 的 600 秒对照中，12 条 clause 有 4 条从到限转为已认证完整 DAG。冻结 SD／LOAD 的访存回边进度持平，LOAD 首段单次变慢在并跑中未稳定复现。矩阵 1,848 格、完整库测试通过。 [逐项结果和复现](../agents/path_merge_calibration_20261128/result-vec-fp54.md)

## 2026-12-01 公共续接路径合并矩阵

Isla 执行器 `d77c384c`、测试分支 `d0ce68b2`，两位宽、两配置、三模式共 2,172 格。1,944 PASS、188 待实现、40 FAIL，原有 1,836 格的程序行为一致。三种逐输入错误和一次组合场景的执行器崩溃已定位，运行器 46 项单测通过。 [复现、逐场景表与证据](../agents/path_merge_calibration_20261128/result-merge-tests53.md)

## 2026-12-01 T1 冻结 SD／LOAD 两小时验收通过

- **受测版本**：Isla `55e23ac1`，即合入 isarch 后的 `d77c384c`。冻结 IR、TOML 和指令编码沿用 formal-2h35：SD 为 `0x0020b023`，LOAD 为 `0x0000b103`。参数为 `-T 32 --path-merging --path-cache-only`，程序限时 7,200 秒。
- **完成情况**：冻结 SD 在 3,628 秒（4090）、LOAD 在 1,967 秒（本机）写出 `completeness=complete` 的 DAG。两者都只有 1 条正常路径和 3 个 DAG 段，错误、panic、未完成路径均为 0，峰值 RSS 14.5 GiB。
- **对照**：同一冻结输入在 `7c61e199` 上，LOAD 用 5,559 秒完成，SD 到限未交付。修复后，`vmem_pte.sail:143` 的 21 条失败叶全部局部判死，原生查询为 0 次；修复前同一处 9 次原生查询共 3,620 秒。
- [验收报告](../agents/path_merge_calibration_20261128/result-arm-error-fix48.md) · [上一轮](../agents/path_merge_calibration_20261128/result-formal-2h35.md)

## 2026-12-01 零字节数据读写

私有 Isla `a35ca6b1` 对照 `e2362199`，`zero-byte-store` 的 12 格从 FAIL 转为 PASS，其余 1,800 格在归一化静态诊断的工作树路径后逐格一致。库测试通过 1,609 项单测、54 项集成测试和 3 项文档测试。 [验收报告](../agents/path_merge_calibration_20261128/result-zero-byte49.md)

## 2026-12-01 主线修复后的 clause 复测

isarch `7c61e199`＋新 IR，`-T 32`。完成：RIVVTYPE 342.51 秒、MVVMATYPE 445.92 秒、`F_MADD_TYPE_D` 54.79 秒（`accrue_fflags` 原生查询 0），错误与未完成路径均 0。未完成：VAESDM 1,824 片后 RSS 保护终止（≥43.55 GiB）；AMO 1,200 秒到限，RSS 26.69 GiB、未完成 164；FVFMATYPE、FVFMTYPE 外限强杀。 [报告](../agents/path_merge_calibration_20261128/result-retest42.md)

## 2026-12-01 续接分支复用出口片模型

isarch `7c61e199`。交付后 `base_insts.sail:292` 的 `Ok(data)` 分支：已验真出口模型只能回答"标签不同"一侧，`Ok` 侧条件为含合取的析取，原试值无法命中。修复按出口片选择与相容取值找见证并整式验真。半字 LOAD 片内查询 33,138→7,412 节点、293.57→2.38 秒。冻结 SD／LOAD 正式运行：四片约 1,530 秒到齐、认证约 400 秒、首片 Sat 后完成交付；交付前 8 次 `vmem_pte.sail:143` 错误路径检查约 645 秒；监督器漏计进展提前停机，未写出 DAG。矩阵 1,332 格逐格一致，库单测 1,593 项。 [报告](../agents/path_merge_calibration_20261128/result-ok-branch34.md)

## 2026-11-30 回归场景按功能命名与计划编号清理

isarch `5b72b16a`。111 个场景及形状文件去掉编号前缀、按功能分入 8 个子目录，运行器按目录分组；测试名、注释与诊断中的计划编号改为功能描述。改名前后全矩阵各 1,332 PASS，按对照表统一名称后逐格相同；库单测 1,594 项通过。旧编号对照表见议题报告。 [报告](../agents/path_merge_calibration_20261128/result-label-cleanup26.md)

## 2026-11-30 按片检查整组出口可行性：LOAD 首次在 2 小时内交付整组出口

候选 `0c221597`（基于 `3c8a80b2`；冻结实测用同功能的 `c1700d69`），冻结 LOAD 本机 `-T 32`：四片 2,043.63 秒到 `vmem_read_addr@277`，义务 1,449 条 504.21 秒 `Unsat`，`n=1` 片 3,974 条前提 145.21 秒 `Sat`、模型对完整前提验真，3,990.33 秒 `ls_region_delivery`。随后 `base_insts.sail:292`（`Ok(data)` 匹配）分支可行性查询 1,785.42 秒 `unknown`，5,806 秒被停止，未写出 DAG。SD 2,368.22 秒四片到达 `@298` 后被调度取消。矩阵 1,332 格逐格一致，库单测 1,591 项通过。 [报告](../agents/path_merge_calibration_20261128/result-exit-feas30.md)

## 2026-11-30 事件载荷共享与比较延后认证

isarch `27af384b`（嵌套区域交付共享事务事件载荷）：120 秒 `-T 32` 事件缓冲 AMO −23.7%、冻结 SD −11.1%、LOAD −10.5%，SD／LOAD RSS 降到 0.85 GiB；矩阵 1,320 格逐格一致。isarch `3c8a80b2`（仅供分支使用的符号位向量比较延后到区域认证）：`F_MADD_TYPE_D` 的 `accrue_fflags` 站点原生查询 15→0，60 秒探索 54.78→2.54 秒；矩阵 1,332 格（新增 12 格）全部通过，原 1,320 格逐格一致。两者合并后的整体复验见下次记录。 [事件共享](../agents/path_merge_calibration_20261128/result-pt-events32.md) · [比较延后](../agents/path_merge_calibration_20261128/result-fflags-merge32.md)

## 2026-11-30 回归判据写死合入主线

isarch `918de317`（4 个功能提交）：运行器写死划分与逐输入观测，场景期望与各模式对照共用一套比较规则（寄存器读写缺省按多重集合、访存按 `ordered_memory_events`），循环出口跳过失活局部槽，循环控制量来自调用返回值字段／解构／寄存器读时也按值拆片（含向量元素循环）。全矩阵 110 场景 1,320 PASS，无 TODO、FAIL、XFAIL；Python 单测 33 项；合入前经独立复核与修正。 [集成](../agents/path_merge_calibration_20261128/result-pin-merge24.md) · [复核](../agents/path_merge_calibration_20261128/result-order-review31.md) · [修正](../agents/path_merge_calibration_20261128/result-runner-fix33.md)

## 2026-11-30 布尔反证先查活动守卫

isarch `465e5a93`。冻结 SD／LOAD（本机 `-T 32`，1200 秒，同基线 `07910acd`）四段片第四段：旧缓冲断言访问 136,347→53,185、137,616→53,680（−61%），完整残余合取 109→55 次，原生重算 −27.6%／−27.3%；整窗墙钟 59.02→61.62、56.91→58.69 秒（负载波动内），为首段 2.49／2.34 倍。12,112 个候选结论逐项一致。矩阵 1,308 格逐格一致，库单测 1,585 项通过。 [报告](../agents/path_merge_calibration_20261128/result-guard-first29.md)

## 2026-11-30 延迟布尔证明复用活动惰性作用域守卫

isarch `07910acd`。目标的原生否定与活动惰性作用域守卫 AST 相同即判 Unsat。全符号 LOADRES：`split_misaligned` 直接返回段数 1，`clint_load@38` 前 8 次尝试 51.55→1.42 秒（整条仍到限）。库单测 1,582 项通过（新测试在子进程中分别开关惰性作用域）；矩阵 1,308 格逐格一致。合入前经独立架构与风格评审。 [报告](../agents/path_merge_calibration_20261128/result-loadres-merge28.md)

## 2026-11-30 整组出口义务认证整批化简

isarch `89b0135e`。冻结 SD／LOAD（`-T 32`，7200 秒限时）：出口义务 2,482→1,480、2,523→1,449（登记前由冻结守卫证掉约 41%）；取根与顶层化简 1.69／1.37 秒（旧逐项首次取值 984.14／689.07 秒）；整组义务认证 487.68／613.02 秒（旧 1,134.97／1,026.44），均 `Unsat`。候选出口可行性检查：4 个旧模型 8 次未命中，一次原生查询（3,861／3,901 条假设）1,800 秒未返回，停测；未观测到整组交付，SD DAG `partial`。矩阵 1,308 格逐格一致，库单测 1,581 项通过。 [报告](../agents/path_merge_calibration_20261128/result-exit-fix23.md)

## 2026-11-29 回边局部反证与 PMP 上界索引

候选基于集成分支 `b5f437cf`；冻结 SD／LOAD 本机 `-T 32`、1200 秒。第四段 PMP 普通断言访问 23,749,881／23,640,863→38,800；联合投影访问 1.117／1.116 倍、原生重算 1.020／1.017 倍（局部反证每窗结清 35 次、幸存 60 次、无法构图 13,214 次）；第四段墙钟 94.60→85.66（SD）、93.67→83.70（LOAD），为首段 2.93／2.90 倍。矩阵共有 1,296 格逐格一致，L18 12 格通过。PMP 索引合入 isarch `75fdeb2e`；局部反证与 L18 暂不合入。 [报告](../agents/path_merge_calibration_20261128/result-seg-scope20.md)

## 2026-11-29 向量热点三项

isarch `f676ccf8`（`c1e042ae`、`c622a7df`、`f676ccf8`）。30 秒对照：MVVMATYPE `mult_to_bits_half` Low 范围证明 884 次／124.4 秒→0；RIVVTYPE `init_masked_source` 逐位掩码合并 555 次／105.4 秒→0、循环头查询 599→0；VAESDM `set_V_bits` 写回拒绝 33→0（循环汇合仍到限）。F_MADD_TYPE_D `accrue_fflags` 试改未减慢查询，撤回。矩阵 1,308 格逐格一致，库单测 1,576 项通过。 [报告](../agents/path_merge_calibration_20261128/result-vec-fp-fix22.md)

## 2026-11-29 路径合并完备化首批移植

isarch `bf1a85fa`（`6dc9ab4d`…`bf1a85fa` 共 7 项）。全矩阵 1,296 格状态、终态与原生查询计数逐格一致，新增 I7 字符串 12 格通过；库单测 1,573 项、Python 22 项通过。冻结 SD／LOAD 本机 `-T 32`、600 秒均到限无错误：SD 候选完成 `n=8` 第 3 段（基线到该段译址侧 PMP），LOAD 候选多完成第 3 段译址；峰值 RSS 降 36.4%／32.9%。 [报告](../agents/path_merge_calibration_20261128/result-merge-recheck17.md)

## 2026-11-29 正式 2 小时：首次走到整组出口

isarch `f41ed31b`＋计时探针，冻结 SD `0x0020b023`／LOAD `0x0000b103`，本机 `-T 32`，程序限时 7200 秒、外限 7260 秒。单片出口 `n=1/2/4/8`：SD 61.1／233.1／579.9／4154.8 秒，LOAD 54.9／221.8／554.7／4141.0 秒，四片均到 `vmem_write_addr@298`／`vmem_read_addr@277`。出口义务认证 SD 2,482 条 `Unsat` 1,134.97 秒（原生 521.06 秒）、LOAD 2,523 条 `Unsat` 1,026.44 秒；随后候选出口可行性检查到限（SD `vmem_write_addr@49`、LOAD `vmem_read_addr@94`）。`partial / program-timeout`，错误 0、panic 0、未完成路径 1，峰值 RSS 16.76／16.67 GiB。`n=8` 第 6／7／8 段译址 SD 128.7／365.4／730.9 秒。 [报告](../agents/path_merge_calibration_20261128/result-join-2h13.md)

## 2026-11-29 其余 clause 120 秒筛查

345 项中 335 项有结果：206 完成、98 到限、10 出错、21 当前配置无编码，10 项未启动。到限按在途函数归类：主题 A 7、PMP／PMA 13、译址 5、CLINT 1、浮点 18、向量整数 27、向量密码／位操作 16、CSR 4（旧批次，已由 `cbceeaab` 修）、其他 1、待定位 5。出错含 VLSEGTYPE 5 项（`vext_mem_insts.sail:96`）、VSXSEGTYPE、VVTYPE、VFWMACCBF16_VF 及旧批次的 BITYPE、C_BEQZ。600 秒补测：C_LBU 401.5 秒、MVVMATYPE 134.1 秒、VAESDM 180.7 秒完成；C_FLD 停在 `clint_load`、C_FSD 停在 `clint_store`、FVFMATYPE 停在 `riscv_f16MulAdd`、FVFMTYPE 停在 `fp_ge`；AMO 204.5 秒触发 RSS 保护。 [报告](../agents/path_merge_calibration_20261128/result-clause-screen2.md)

## 2026-11-29 后续段译址再分账（f41ed31b）

冻结 SD／LOAD 本机 `-T 32`、1200 秒：共享首段 29.74／29.75 秒，`n=4` 第 2／3／4 段 SD 60.63／85.10／94.60、LOAD 60.10／78.98／93.67 秒（第四段约 3.2 倍）。候选赋值 1,208→1,212、断言循环组合 324→325 基本不变；断言根每段约 +276（SD 665→941→1,217）。联合投影占增量约 66%，其中原生子图投影第四段 +16 秒、未命中重算节点约 18 万→1,100 万；PMP `pmpRangeMatch` 构图每窗 6,144 次，1.24→7.95 秒。原生 Z3 check 均为 0。 [报告](../agents/path_merge_calibration_20261128/result-seg-account14.md)

## 2026-11-29 联合投影按候选依赖剪枝、无替换不重建

isarch `f41ed31b`（`41a8e46a`、`f41ed31b`）。冻结 SD／LOAD 本机 `-T 32`、600 秒，三窗（共享首段／`n=2` 第二段／`n=4` 第二段）译址墙钟：SD 41.25／97.64／131.07→30.29／49.07／60.16 秒，LOAD 67.38／104.65／98.52→30.75／61.11／67.67 秒（同节点 `6f3df128` 基线）；后续段／首段 SD 1.62／1.99、LOAD 1.99／2.20 倍，仍高于 1.5。定义重建每窗约 1,100 万根→849 根，普通断言源式代入 4.3 万→0；原生查询、化简调用数、证明纳入断言数逐窗一致。矩阵 1,284 PASS、12 TODO 逐格一致（A23 首跑外限，定向复验通过）；库单测 1,568 项通过。 [报告](../agents/path_merge_calibration_20261128/result-coi-prune11.md)

## 2026-11-29 六个确定场景判据写死

isarch `30ef4849`。C17、I1、I2、I5、I6、L6 从 Sail 语义推出精确期望（恰好的汇合记录数、目标拒绝站点、固化条数、出口切片删留断言、读值 ITE 形状），替换原"至少一个""> 0"判据；定向 72 格一次 PASS，生产执行逻辑无需修复，只在详细诊断里补导出切片断言正文与读值 ITE。反向检查（篡改删项、ITE 选择位）均被拒绝。全矩阵 1,284 PASS、12 TODO，其余 1,224 格逐格一致；库单测 1,565 项、Python 22 项通过。 [报告](../agents/path_merge_calibration_20261128/result-pin-exact12.md)

## 2026-11-29 整组汇合出口复验（未到出口）

isarch `a491b13c`＋计时探针，冻结 SD `0x0020b023`／LOAD `0x0000b103`，本机 `-T 32`，程序限时 SD 1800 秒、LOAD 1200 秒，均 `partial / program-timeout`，错误 0、未完成路径 1（到限在途），峰值 RSS 5.73／4.70 GiB。`n=1/2/4` 单片出口 SD 48.2／143.3／634.5 秒、LOAD 46.9／130.5／690.4 秒（`seg-width7` 时 SD `n=4` 末段写入 1,100.6 秒）。到限：SD 写完 `n=8` 前 5 段，第 6 段停在 `effectivePrivilege@17`；LOAD 读完前 3 段，第 4 段停在第二笔 PTE 的 `pmpCheck@80`。整组出口 `@298`／`@277` 未到达。同片后续段译址逐段增长（SD `n=8` 第 2–5 段 115／164／382／241 秒，首段 28 秒）；单次 PMP 长窗口 SD 63.7／57.1 秒、LOAD 129.7／111.4 秒。 [报告](../agents/path_merge_calibration_20261128/result-join-check10.md)

## 2026-11-29 L7 逐轮精确守卫与顺序 RAM 确定读值

isarch `6f3df128`。L7 改为逐轮核对守卫原子多重集合并用 Z3 证与期望等价；修前长跑入口守卫节点 1／13／53／91，修后 1／4／7／10，与 `true`／`cfg[0]`／`cfg[0]∧cfg[1]`／`cfg[0]∧cfg[1]∧cfg[2]` 逐轮等价；缺省配置每格原生检查 43→31。全矩阵 1,296 格：L7 8 格 XFAIL→PASS，其余逐格一致，合计 1,284 PASS、12 TODO。库单测 1,565 项通过。 [报告](../agents/path_merge_calibration_20261128/result-l7-exact.md)

## 2026-11-29 拆片段宽具体化与 SymBits 取位

isarch `a491b13c`。全符号 STORE 本机 `-T 32`、120 秒：SD／SW 首片段宽 8／4 字节，`clint_store@454` 标量重试 3→0，`@38` 独占平均 5.806→0.089 秒（`465f3313` 上）。冻结 SD 1200 秒（`fd0a2cf2` 构建）：四片段宽 8／4／2／1，`n=1/2/4` 到单片 `@298`，`n=8` 首段 1180.55 秒写入，整组缺测。全矩阵 1,296 格逐格一致（含原生查询计数），库单测 1,564 项通过。 [报告](../agents/path_merge_calibration_20261128/result-seg-width7.md)

## 2026-11-29 义务前缀共享与进度诊断增量计数

isarch `465f3313`。本机 `-T 32`、600 秒，译址墙钟（共享首段／`n=2` 第二段／`n=4` 第二段）：SD 46.76／134.91／204.94 → 37.66／81.42／89.40 秒，LOAD 47.59／135.19／186.91 → 35.49／81.56／90.64 秒；`pmaCheck@9` 原生化简 4,742→0，PMP 回边快照 32.43 秒→约 1 毫秒；单次化简为首段 1.26–1.34 倍。全矩阵 1,296 格逐格一致，库单测 1,560 项通过。 [报告](../agents/path_merge_calibration_20261128/result-prefix-share8.md)

## 2026-11-29 区域外构造子分支析取改写

isarch `811d3cff`。A25 小复现：调用方匹配合并返回值的原生检查 1→0，判定 6.8→0.23 毫秒；新断言使旧见证失效时仍发原生查询并返回 `unsat`。全矩阵原 1,284 格逐格一致（含原生检查计数），新增 A25 12 格 PASS；库单测 1,558 项通过。长跑中 5,071 秒查询是否归零待实测。 [报告](../agents/path_merge_calibration_20261128/result-result-branch6.md)

## 2026-11-29 后续段译址分账

isarch `734a5699` 冻结 SD 本机 `-T 32`：译址墙钟共享首段／`n=2` 第二段／`n=4` 第二段为 44.75／121.07／175.20 秒，Z3 check 均为 0，原生化简次数 +2.2%／+6.6%，单次 2.45／4.07 倍。前五名增量覆盖 `n=2`／`n=4` 总增量的 52%／62%。 [报告](../agents/path_merge_calibration_20261128/result-translate-growth7.md)

## 2026-11-29 STORE CLINT 停顿诊断

2 小时 STORE 的 SD、SW 停在 `clint_store` MSIP 真臂 `@454` 的 `data[0]` 唯一位宽证明，单次至少 974.40 秒、0 次 SAT。`734a5699` 本机 110 秒短测在 `n=1`、`offset=0` 复现标量重试。 [报告](../agents/path_merge_calibration_20261128/result-clint-admit6.md)

## 2026-11-29 同片后续段历史定义缩写

isarch `734a5699`（`d3207f79`、`734a5699` rebase 到 `f8838649`）。冻结 SD 本机 `-T 32`、1200 秒：后续段写侧 PMP 单次原生化简为共享首段的 1.05／1.09／1.20／1.23 倍（修前 6.35 倍），墙钟比值 1.52／2.26／1.23／1.30；`n=4` 四段写入，`n=8` 未写，整组 `@298` 缺测。冻结 LOAD 4090 `-T 32`、600 秒：单次 0.91／1.04 倍，`n=2` 第二段唯一读 4 字节，整组 `@277` 缺测。全矩阵 1,284 格与 `f8838649` 逐格一致，库单测 1,557 项通过。 [报告](../agents/path_merge_calibration_20261128/result-seg-defs5.md)

## 2026-11-29 循环拆片共享首段译址

isarch `f8838649`。冻结 SD 本机 `-T 32`、1200 秒：公共前缀 46.15 秒（含 5 笔 PTE），`n=1/2/4` 首段 RAM 写入 64.74／77.20／281.59 秒，`n=4` 第四段 PMP 到限。LOAD 120 秒短档公共前缀 46.21 秒，前两片分别读 8／4 字节。4090 同节点长档对照未取得资源。全矩阵 1,284 格：原 1,260 格逐格一致，新增 L16、L17 共 24 格 PASS；rebase 到 `cbceeaab` 后库单测 1,565 项通过。 [报告](../agents/path_merge_calibration_20261128/result-shared-prefix5.md)

## 2026-11-29 CSR 回调常量替换

isarch `cbceeaab`。本机 `-T 32`、120 秒：CSRImm／CSRReg 由到限变为 82.77／82.17 秒完整且已认证，CSRW 纯写分支 20.43 秒；MRET、SRET、ECALL 完整，总墙钟比对照多 2–16 秒，增加在缓存写入阶段，两版分时运行，负载可能影响。全矩阵 1,260 格逐格一致，库单测 1,555 项通过。 [报告](../agents/path_merge_calibration_20261128/result-csr-callback6.md)

## 2026-11-29 STORE、LOAD 2 小时（isarch `d995a40c`）

两场跑满 7200 秒，`partial / program-timeout`，`checked`，无错误、panic、OOM、逐路径超时丢弃，读回 `dto_equal=true`。LOAD（4090 `-T 64`）正常路径 6 → 12（新增 task 275），RSS 17.74 GiB；STORE（本机 `-T 64`）只发布 SB、SH 两条（基线 23 条含 SD、SW），RSS 13.88 GiB。区域外 `Ok` 分支查询单次 5,071.4 秒（STORE SH）／2,469.7 秒（LOAD）。 [报告](../agents/path_merge_calibration_20261128/result-c-2h-now.md)

## 2026-11-29 其余 clause 120 秒筛查（第一批）

isarch `d995a40c`，`-T 32`、120／150 秒，本机。实跑 40／345：28 完整（7.63–23.32 秒），3 到限（AMO、CSRImm、CSRReg），4 出错（BITYPE 配置缺项；BTYPE、C_BEQZ、C_BNEZ 跳转对齐断言），5 无编码（AES32*、C_FLW 需 XLEN 32）。其余 305 项因 scheduler 无槽位取消，续跑中。配置补丁 `edc514af` 后本机复测 BTYPE、C_BEQZ 约 8 秒完整，BITYPE 无编码。 [报告](../agents/path_merge_calibration_20261128/result-clause-screen.md)

## 2026-11-29 循环拆片挂起修复的首段译址对照

冻结 SD 在 4090 上以 T32 同时对照 `5a800d56` 与 `130832f3`。首笔 PTE 从首段入口用时 68.23／62.30 秒，各自前 20 次分支查询的位置和顺序一致。两项到达 300 秒程序限时，均未到写侧 PMP。 [命令与结果](../agents/path_merge_calibration_20261128/result-loop-split-slowdown.md)

## 2026-11-29 T3 随机填值移植

私有候选 `d094a531` 基于 `be425348`。定向 2 项、fuzz 47 项和 release 构建通过。Sv39 STORE 样本 1/1 通过 judge，同种子重复仅 `ret_val` 诊断符号编号变化。沿用同一 IR 和场景配置时，候选与基点的 MRET 冒烟均在旧 IR 的 Hypervisor 扩展检查处报 Poison。 [命令与证据](../agents/rust_testcase_20261112/result-randfill-split.md)

## 2026-11-28 T3 Rust testcase 与差分执行移植

Isla `3d40c6e6` 基于 `9b21fb84`，47 项定向测试与 release 构建通过。20 份 testcase、256 份历史执行和 8 份取消夹具一致。XiangShan `3f20ac89e` 本机和 4090 各实测 5 份 MPRV 输入，三方结果 10/10 与原工作树一致，scheduler 全部确认退出、预约归零。 [命令、逐例结果与退出证据](../agents/rust_testcase_20261112/report-review-port.md)

## 2026-11-28 区域出口义务重放

Isla 候选 `22d12efe` 的冻结 SD (2,4) 重放用 5.93 秒，两组候选义务均返回 `Unsat`。SD (4,2) 根在 656.54 秒交付，SD (2,4) 在提交阶段到限。库测试跳过基点已知失败的一项后通过，1,056 格路径合并矩阵与 `6bcca963` 一致。 [测量、命令与结果](../agents/path_merge_calibration_20261128/result-obligation-replay.md)

2026-11-28 循环与跨段状态回归。Isla `cb566775` 对比 `9b21fb84`，原有 88 场景的 1,056 格一致；新增 L 组 100 PASS、64 XFAIL、4 FAIL，失败均为有限递归 L14 的长跑合并格。 [逐格结果与版本](../agents/path_merge_calibration_20261128/result-loop-capability.md)

## 2026-11-28 路径合并配置单份定义

私有候选 `106d9380` 对照 `isarch@9b21fb84`。Sail 全矩阵 1,056 格的状态、路径数和诊断完全一致，共 1,020 PASS、24 XFAIL、12 TODO。Cargo 两包测试通过，按简报跳过 `i128_to_i64` 的一项既有失败。MRET 产出 2 条用例，错误和未完成路径均为 0。 [字段盘点、命令和结果](../agents/path_merge_calibration_20261128/result-config-single-def.md)

## 2026-11-28 S1 与合并条件选边的合入准备

私有候选 `381ea4c4` 对照 isarch 基点 `9b21fb84`。全矩阵 1,056 格中，C15 八格由 XFAIL 转为 PASS，其余状态一致，含 H5 的四个长跑 PASS。格式检查、isla-lib 测试（按简报跳过一项已知失败）、release 构建和 MRET 冒烟均通过。 [逐格对照与日志](../agents/path_merge_calibration_20261128/result-s1-merge-prep.md)

2026-11-26 PM 第二轮最终提交 `96c9722a`，本机 T64。STORE 1800 秒完成 81／32 个独立根，双方只发布 partial；LOAD 600 秒完成 33／33 个，基线发布 partial，候选超出收尾外限。63 对共有成功根均为 1／1 叶，另有两个共有 LOAD 前缀均为 2／2 叶。冻结 STORE 样本基线接纳 3 份，候选接纳 1 份，双方共同接纳样本后态一致。Rust 全库 1,517 通过，Sail 486 格与基线一致。 [逐根耗时、叶数及语义](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete.md#2026-11-26-非写根第二轮)

2026-11-26 旧 PM 的 81 个基线成功根已逐根对账；四项优化后，本机 T64 STORE 1800 秒基线／候选为 82／32 个成功根、16／1 条正常终态。LOAD 600 秒为 33／33 个根、6／3 条终态，候选触及收尾外限。 [逐根定位与验收](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete.md#2026-11-26-store-变慢的逐根定位与修复验收)

2026-11-25 Isla `a73e2dcb` 在本机 T64／600 秒 STORE 上将第 243 行查询耗时从 1140.64 降至 129.31 线程秒。原场 7/7 个分叉前缀命中，双方保留相同的 5 条正常终态。 [验证报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unwrap-reuse.md)

## 2026-11-25 首次读绑定化简

基于 Isla `4a98d3ce` 的三层候选在 T32 同窗记录 739,003 次原生化简，本轮参照为 955,733 次，目标上限为 203,938 次。T64／600 秒两场均有 47 个成功根。Rust、区域臂、Sail I1–I6 和 MRET 通过。 [验证与逐站点数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-first-read-simplify.md)

## 2026-11-25 合入版全符号 LOAD 与 STORE 两小时长测

Isla `4a98d3ce`。本机 T64 STORE 用时 7230.03 秒，发布 partial，13 条正常终态、0 个错误叶、5 项未完成。3 份样本接纳且后态一致，静态事实重算在 5400 秒后回收。4090 T48 LOAD 首场租约过期，重跑用时 7816.32 秒，记录 6 条正常终态、0 个错误叶、5 个在途读根，无缓存。调度均确认结束。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125b.md)

## 2026-11-25 全符号 LOAD 与 STORE 两小时长跑

Isla `f0a1a6e8`。4090／T48 LOAD 与本机／T64 STORE 重跑均跑满 7200 秒，无 manifest。LOAD 有 6 条已检查正常终态、5 个访存根在途，STORE 有 8 条正常终态、1 个翻译根在途。STORE 四窗 89.61% 样本经过 `Z3_solver_check_assumptions`。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125.md)

## 2026-11-25 LOAD 双胞胎与 LD / SD 入口分片

Isla `e900dacf`，冻结 RV64D，本机 T64。Sv39 对齐 LH/LHU 的合计 CPU 从 12.05 降到 6.48 秒；页故障场景的 corpus entry 从两份降到一份。原两份样本均能被合并缓存接纳。Bare 单页 LD 整根 68.33 秒，最慢片 2.19 秒；Sv39 的奇地址片到 600 秒仍在途。 [实验与覆盖反例](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-entry-split.md)

第二轮独立工作树候选（`e900dacf` 加未提交修改）在页故障和成功写回夹具中恢复了两个原签名。单进程 T64 的 Bare LD、SD 各完成 11 片，12 个新 corpus entry 命中全部 5 个旧类；同配置 600 秒全符号 LOAD、STORE 都未完成。 [产品实现与逐场测量](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-entry-split.md#产品实现)

第三轮移除地址分片。自由编码的 LOAD 为 5 个入口（2 对共享），STORE 为 4 个。五组功能夹具的 9 个 corpus entry 与基线逐类相同，Rust 全库、Sail I1–I6 和 MRET 回归通过。 [第三轮结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-entry-split.md#最终保留共享访存入口)

## 2026-11-25 LOAD 增量重写原生化与化简调用点

Isla `ee7db87e` 加独立候选。六个旧字段由未知字段检查拒绝。本机 T64／600 秒原生化候选成功结束 37 个根。逐点 T32／420–1420 秒，`Z3_simplify` 2,039,386 → 1,138,594（第二轮）→ 1,246,174（第三轮），总量目标未达。最终 Rust、Sail I1–I6、MRET 冒烟通过。 [完整记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-incremental-rewrite.md#z3_simplify-剩余调用点)

## 2026-11-25 原生增量重写合入 isarch

本地 `isarch` 为 `4a98d3ce`，源码树与受测 `e7911c00` 一致。核心库 release 1,440 项通过，`isla` 库 303 项、`isarch` 26 项、Sail I1–I6 18 项通过，MRET 产出 2 条用例。简报指定合并版 `82557629` 的本机 T64／600 秒 LOAD 结束 49 个根，化简 1,192,539 次、代入 4,557 次。标量夹具的第二轮联合枚举维持 1→0，可达 PMP 错误叶回归通过。 [合并报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-incremental-rewrite.md#合入-isarch)

## 2026-11-25 solve-state 整场停止与缓存发布

Isla `f0a1a6e8` 加独立工作树修改。最终本机 T64／300 秒 LOAD 到限后 52.30 秒发布 partial，73 项未完成，退出 124。此前一次为 6.23 秒，两次到 340 秒外限仍未发布。非空 LOAD 已重算静态事实，1 个样本被 1 条路径接纳且后态一致。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-graceful-stop.md)

## 2026-11-25 顶层区域入口免查触发外部契约停止条件

Isla `e900dacf` 与独立候选对照。两臂可达时入口原生查询 2→0，普通回退补查 2 次；单臂可达时寄存器读迹 0→1，强制合并在零步预算下从返回变为退出 86。候选已撤回，未做性能验收。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-skip-entry-check.md)

## 2026-11-25 顶层分支复用 SAT 见证

同一 Sv39 STORE 入口双侧从 76.892 秒降至至多 0.551 秒。Sail 的 18 份路径 JSON 全等，MRET 的 2 条路径、5 个缓存段内容相同。完整 LOAD／STORE 短测结束根数减少，未发布 DAG。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-skip-entry-check.md#保持契约的提速)

## 2026-11-25 跨内层合并复用读长候选上界

Isla `32028a56` 加独立候选，移除公开开关后两轮内部参照和区域臂复验通过。Sv39／PMP 0／T64 两分钟对照，五个第二轮读点的联合枚举每根 1→0 次，求域中位 11.98→5.28 秒，整场 CPU 577.26→600.71 秒。整配置 T32／2400 秒两场均结束 49 个根，五个第二轮读点均到限未返回。暂缓合入。 [逐根数据和退出记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-scalar-domain-persist.md)

## 2026-11-24 LOAD 五个在途根的末段

离线复核 4090／T48、Isla `f3f3da2e` 的两小时 LOAD，五次元数据汇合各用 69–102 毫秒，均已成功。五根到限仍在第二轮 `checked_mem_read@13`。另用合入版 release 在本机 T32 验证显式加载 PIE 符号可以从 Z3 展开到 Rust 调用方，13.60 秒收尾。 [逐根计时与栈](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-late-roots-diagnosis.md)

## 2026-11-24 LOAD 稀疏代入候选

Isla `ee7db87e` 加未提交候选，本机 LOAD／T32／1500 秒。约 420–1420 秒 CPU 5,581.0 → 3,112.1 秒，`Z3_substitute` 240,299 → 6,310 次，采样峰值 RSS 9.26 → 10.03 GiB。两侧各结束 2 个目标长根和 6 条正常终态，完整 LOAD DAG 未产出。MRET 的 5 个 DAG 片段、2 条路径开关逐项一致。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-incremental-rewrite.md)

## 2026-11-25 SymBits 原生候选

Isla `452be3f3` 加工作树修改。A23 的抽象事件和缓存段保留四种定长实参，定长与动态异宽夹具给出同一 Type 错误。Sail I1–I6 通过 18 项，MRET 产出 2 条用例。LOAD 本机 T64／600 秒成功根 47，CPU 4197.79 秒，峰值 RSS 10.75 GiB。 [受测版本、命令与输出](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits-native.md#修补与原生化)

## 2026-11-24 SymBits 输出契约

以 Isla `41fc84c5` 审查源码。原型 B64 单线程 A23 小夹具在抽象事件及 bincode 往返后的缓存段中保留 data、len、cap。异宽 `and_bits` 反例从关闭时 4 条完成路径变为开启时 Type 错误、0 条。 [受测版本、命令与输出](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits-native.md)

## 2026-11-24 SymBits 原型

Isla `f3f3da2e` 加独立候选。Rust 整库除已知 `i128_to_i64` 外通过，Sail I1–I6 开关两组各通过 18 项。`levelMask` 开启后 4 → 1 条。LOAD 本机串行 T64／600 秒成功根 45 → 46，两侧各汇合两个 `vmem_read_addr@149` 根，峰值 RSS 8.88 → 9.57 GiB。 [报告和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits.md)

## 2026-11-24 LOAD 化简与代入增量调查

Isla `f3f3da2e` 加临时计数，Z3 `d6c9b4fbb`，本机 LOAD／T32，冻结 RV64D 与 B-retry。45 秒窗记录 474,387 次原生调用。长窗在 950.13 秒取够样本退出，七个目标根录得 602,872 次调用。联合候选代入同根重复 90.25%，完整键在有界窗口内重复 0 次。 [运行参数、退出与逐点计数](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-simplify-incremental.md)

## 2026-11-24 P-G 线程名额与 A 自取 B

Isla `9f4a4c88`，本机 T64／300 秒。关闭、强制 A 自取、原版名额 64 的合并尝试依次为 53,535、53,531、13,701。原版名额 64 用了关闭组 1.995 倍 CPU，七个翻译根均未跑完正文。 [分档对照和取证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-expected-model-review.md)

## 2026-11-24 纯包装调用后的定长汇合

Isla `d861e248` 加独立候选。两组织者的定向等价测试通过，Sail I1–I5 共 15 项通过，Rust 整库排除已知的 `i128_to_i64` 失败后通过。4090／T32 的最终关闭和开启各跑 600 秒、退出 124。各汇合 33 个根，其中 2 个为翻译根。开启后记录 21 次定长汇合，创建守卫值 9,779 → 9,730，消费者区域 5,817 → 5,782。两次均未到达 RAM 读取。 [验证与逐根证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage2-consumer-continuation.md)

## 2026-11-24 有限域候选直接求值的 4090 复测

Isla `d861e248` 加同一冻结候选，4090／T64 八场均到限退出 124。LOAD 四场各结束 33 个根，两个可配对翻译根的中位数由 571.12 秒增至 579.41 秒（+1.45%），关闭组两次相差 1.94%。STORE 四场各结束 22 个根，翻译根均到限在途。 [逐根结果和退出凭据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-eval-remeasure.md)

## 2026-11-24 增量选择图与根出口约束切片

Isla `d861e248` 加独立候选。Rust 两库 301／1387 项通过，已知 `i128_to_i64` 失败单列。Sail I1–I5 共 15 项通过，I6 在两种合并策略下实际省略独立断言。4090／T32 四场到限退出 124。STORE 完成根 22 → 22，原生分支检查 37／0.924 秒 → 33／2.285 秒。LOAD 完成根 33 → 34，原生分支检查 52／2.618 秒 → 41／6.843 秒。 [逐根结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage3-choicedag-coi.md)

## 2026-11-24 有状态内存读回调的合并准入

Isla `d861e248` 加独立候选。计数夹具先红后绿，递归和平铺组织者各保留两个正确结果，带远程标记的臂在读取前返回相同原因。Rust release 两库只有已知 `i128_to_i64` 失败，Sail I1–I5 的 15 项通过。4090／T32 LOAD 两项各在 600 秒内完成 33 个根，其中各有 2 个翻译根，均到限退出 124。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-memory-callback-state.md)

## 2026-11-24 有限域候选直接求值

Isla `d861e248` 加独立候选。4,096 个差分样本和 Sail I1–I5 通过。本机 T64 的 LOAD 600 秒结束根数 47 → 40，翻译根耗时中位数增加 45.3%。STORE 400 秒两组均结束 28 个根，翻译根耗时中位数下降 5.4%。 四场均到限退出 124，无 panic 或栈溢出。 [逐根结果和调用点耗时](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-ground-eval.md)

## 2026-11-24 P-G 合并 isarch 功能回归

候选 `00d88aa6` 合并 `f3f3da2e` 的内容，解冲突结果留在候选分支暂存区。P-G 与阶段 3 同时开启的兄弟臂重放通过。区域臂 29 项，isla-lib 1,403 项（跳过已知旧失败），isla 302 项，Sail I1–I6 两组各 18 项通过。MRET 产出 2 条用例。 [冲突处理与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-merge.md)

## 2026-11-24 P-G 根错误叶缺省串行认证

Isla `231c36c3` 加未提交候选。`min_error_leaves` 缺省升至 `isize::MAX`，可显式设小阈值启用原有认证分批。区域臂 28 项通过，isla-lib release 排除已知 `i128_to_i64` 后 1,389 项通过，MRET 产出 2 条用例。 [收尾与验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-finish.md)

## 2026-11-24 P-G 自适应派发与缓存回收

Isla `231c36c3` 加独立候选。区域臂 27 项通过，整库唯一失败为已知 `i128_to_i64`。本机 LOAD T64／600 秒，关闭成功 47 根，开启首轮与复跑成功 45／43 根，CPU 比值 1.242／1.200，根数验收未过。两次开启均认领 47 个 B 臂，峰值 RSS 18.90／18.77 GiB。 [复测与内存分账](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-fix.md)

## 2026-11-24 P-G 线程复用与入口增量重放

Isla `d861e248` 加独立候选。本机 LOAD T64／120 秒重放事件中位数 8,054 → 31，入口 CPU 中位数 144.85 → 13.78 ms。600 秒开启／关闭成功根为 31／46，翻译根为 0／7，CPU 秒为 6,578.43／4,246.96。总性能未达标。Sail I1–I5 常规与强制并行各 15 项通过，MRET 产出 2 条用例。 [对照、语义回归与原始记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-fix.md)

## 2026-11-24 P-G 入口重放步骤 1

Isla `d861e248` 加独立候选。长定义链的四条断言逐项等价，化简调用 196 → 4。本机 LOAD T64／120 秒，候选重放 CPU 中位数 144.85 ms，跳过旧断言化简的诊断版 121.22 ms，同版旧绑定化简对照 257.10 ms。性能未达 ≤30 ms，缺省关闭。 [命令、负载与验收边界](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-fix.md)

## 2026-11-24 P-G 嵌套 B 的入口重放

Isla `33d18fcc`，本机 T64、全符号 LOAD、B-retry。冻结版长窗的 7,050／8,514 条 CPU 栈在 B 重放，独立短窗为 11,667／12,024。120 秒诊断版的 6,360 次完整 B 执行中，重放／正文 CPU 中位数分别为 196.44／2.90 毫秒。 [运行、退出与修法](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-overhead-review.md)

## 2026-11-24 LOAD 化简与代入调用方离线复算

Isla `33d18fcc` 本机 T64／3300 秒的既有四窗，逐条核对 19,606 条有效 CPU 样本，17,832 条化简或代入栈全部归因。联合候选改写占四窗合计 34.10%，分支候选排除占 26.42%。优化收益待测。 [复算命令与逐窗结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-z3-simplify-callers.md)

## 2026-11-24 符号标量统一入口与 P-F 缺省开启

Isla `3db6b6bf` 加独立候选。Rust 整库仅复现已知的 `i128_to_i64` 断言失败，Sail I1–I5 共 15 项通过。本机 T64 的 STORE／LOAD 分别在 400／600 秒到限退出 124，峰值 RSS 4.68／8.23 GiB，各汇合 4／7 个翻译根。LOAD 根数与同机两次基线一致。 [逐根结果与运行口径](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on-1124.md)

## 2026-11-24 LOAD 长根 RAM 读长 CPU 采样

Isla `33d18fcc`、冻结 RV64D IR、B-retry、本机 T64、程序／外限 3300／3400 秒。复跑到限退出 124，四个计划窗共 19,606 条有效调用栈，最热叶函数为 19.19%。五个长根均记录首轮范围检查，末窗仍在地址翻译，历史后段第二次检查未采到。 [窗口、函数占比与退出凭据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-read-length-profile.md)

## 2026-11-24 T1 LOAD bincode 的 fuzz/main 读回探针

指定 `fuzz/main` 二进制在 `public-4090server` T32、程序／外限 120／150 秒下，无法解析 T1 同目录的 `scenario-B-retry.toml`：第 77 行 `senvcfg = "symbolic"` 报 `Invalid token`。`domain_witness` 开关两侧均在缓存读取前退出，未产生守卫类、corpus 或替代见证计数；因此不能把该缓存用于四臂实验。首批还含该二进制不支持的 `--symbolic-scalar-resolver`，移除后仍为同一 TOML 解析错误。 [报告与原始 stderr](../agents/fuzz_strategy_20261112/exp/pagetable-loop/result-probe-load2h.md)

## 2026-11-24 STORE 600 秒同等配置重比

同一 4090、冻结 RV64D IR、T64、600／660 秒限时、64 GiB RSS 上限。Isla `42ded6f1` 的 `dead`／`panic` 两项到限退出 124，`33d18fcc` 两项分别在 280.008／275.566 秒由线程栈溢出中止，退出 134。四场均完成 0／4 个翻译长根，无 OOM 或完整 DAG。 [计数、区域计时与退出凭据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-same-config.md)

## 2026-11-24 阶段 4 嵌套并行与根认证

Isla `8523b83e` 加独立候选。定向测试 30 项通过，Sail I1–I5 常规与强制并行各 15 项通过，`isla` 300 项通过，`isla-lib` 唯一失败为已知的 `i128_to_i64` 断言。小夹具并行开启的墙钟中位数变化为 +0.87%／−3.03%。本机 T64／600 秒关闭并行、原版 P-G、阶段 4 分别完成 44／31／31 个根，无 panic。阶段 4 LOAD 性能验收未通过。 [报告与逐根证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage4-nested-parallel.md)

## 2026-11-24 磁盘清理与 scheduler 主守护恢复

父仓 `814e40e1` 盘点、`229051e1` 恢复主守护。清理 7 个已并入工作树的 Cargo 构建目录，占用 21.54 GiB，清理窗口内 `df` 可用空间净增 12.60 GiB。正规入口启动后，`sched_ctl.py status` 确认 PID `2354647` 运行、无最近错误，旧结果归档，6 项已取消条目保留，两个前台批次继续运行。 [清单、命令与日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-infra-cleanup-sched.md)

## 2026-11-24 LOAD 600 秒 P-F／P-G 对照

Isla `33d18fcc`、冻结 RV64D IR 与 B-retry、T64，程序／调度外限 600／660 秒。Super-Server／4090 两次基线均各完成 7／2 个翻译根，仅 P-F 完成 1 个，P-G 单开和双开均为 0。仅 P-F 将 4090 的 `pmpCheck@80` 日志中返回／继续记录峰值从约 202,230／164,180 降至 648／648。七场确认退出 124，未见 panic 或栈溢出，无完整 DAG。 [结果及证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-pfpg-600.md)

## 2026-11-24 拒绝原因六类统计

Isla `33d18fcc` 加未提交候选。穷举及统计定向 15 项通过，`isla-lib` 1,379 项通过、24 项忽略、唯一失败为已知的 `i128_to_i64` 有限域断言。另有 `isla` 300 项、Sail B64 I1–I5 15 项通过。MRET 本机 T32 退出 0，生产日志含六项开关及 `StateIncompatible: 1`。 [归类、命令与日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-reason-category.md)

## 2026-11-24 合入 A、B 后的 STORE 600 秒复测

Isla `0d6431cc`，同两小时 LOAD 的 RV64D IR 与 B-retry，`public-4090server` T64，程序／外限 600／660 秒。scheduler 确认 124。四个翻译长根完成 1 个，3 个到限时仍在提交。区域拒绝 0，未见线程栈溢出，无完整 DAG。498–558 秒中 3,344／4,064 条 CPU 栈经过错误叶认证。 [计数、耗时与基线对比](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-retest.md)

## 2026-11-24 两小时 LOAD 的 64 MiB 进程栈复跑

复用 Isla `0d6431cc`、同一 IR、配置与 argv，`public-Super-Server` T64，程序／外限 7200／7500 秒、RSS 96 GiB。`/proc` 确认 64 MiB 栈软限和 core 限额为 0。1,957.984 秒再次发生执行线程栈溢出，scheduler 确认退出 134。末次诊断仍对应 `add_to_TLB@54` 附近的标量范围检查，保留 6 条已检查正常终态、0 条错误叶的日志。无 manifest 或 bincode，未读回或进行 judge。 [复跑证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md#第二次)

## 2026-11-24 合入后两小时 LOAD bincode

Isla `0d6431cc`，冻结 RV64D IR、B-retry（标量解析器及全部局部化开关开启），`public-Super-Server` T64，程序／外限 7200／7500 秒、RSS 96 GiB。1,981.984 秒发生执行线程栈溢出，Isla 收到 SIGABRT，scheduler 确认退出 134。日志保留 6 条已检查正常终态、0 条错误叶，无 manifest 或 bincode，读回及语义 judge 未执行。 [结果、命令和日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md)

## 2026-11-24 阶段 1 统一标量入口

Isla `perf/stage1-resolver-20261123` 基于 `e7c88a40`，默认关闭。开启后，独立 T64／600 秒 LOAD 的有限域活跃栈为 76／133，上轮基线为 112／133。最终候选的 T64／1800 秒 LOAD 首段有限域活跃栈为 81／133，保留 11 条已认证正常终态。五个真实读长均从 65 收到 4 个，独立回放排除了全部越界值；读点有限域拒绝、操作数回退为零，五个后继根仍未完成出口认证，未生成完整 DAG。 [候选版本、测试与采样](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1.md)

## 2026-11-24 阶段 1 与 1b 合并验收

Isla `03614770` 合并 `7167dd05` 的暂存版本完成两库验收。`isla-lib` 有 1,373 项通过、24 项忽略和一项已知旧失败，`isla` 的 300 项全部通过。release `isarch` 构建及 Sail I 组 15 项通过。I5 同时开启两个阶段的开关后，四种输入仍与普通执行等价。 [结果与日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1b.md#合入阶段-1-后)

## 2026-11-24 阶段 1b 合入 isarch 后的整库验证

基于 Isla 分支合并提交 `4300e48f` 的工作树修复通过原四项用例。`isla-lib` 共 1,362 项通过、24 项忽略，唯一失败是对照版本也复现的已知有限域断言。`isla` 共 300 项全部通过。B64 Sail H1–H2、I1–I5 的三种模式全部通过。 [逐项判定与命令](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1b.md#合并-isarch-后的整库测试)

## 2026-11-24 阶段 1b 任意层前缀固化与 Poison 载荷

基于 Isla `e7c88a40` 的候选在 600 秒 LOAD 的五处共 147 次区域执行中，将载荷拆片从 126 次降至 0 次。切点关、开两组均为 0 次整根回滚、0 次固化，峰值 RSS 分别为 9.30、9.29 GiB。三层失败注入把重复执行的前缀由 4 次降为 1 次，保留可观察等价性。修复后的定向 Rust 测试 310 项通过、21 项忽略，Sail I1–I5 共 15 项通过，release 构建通过。 [报告和逐位置计数](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1b.md)

## 2026-11-24 外层汇合最少组数候选

Isla `perf/min-paths-20261124` 基于 `e7c88a40`。结构体反例由 2 条合成 1 条，与普通分叉语义等价。45 个集合、4,003 个划分的组数对照全部一致。I3 为 4／2／2，I4 为 4／3／3。同配置 T64／600 秒 LOAD 仍有 126 次局部拆分，区域拒绝原因未增，完整路径总数尚未知。候选未提交。 [报告及耗时](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-min-paths.md)

## 2026-11-24 任意层局部化与最少路径数核查

Isla `e7c88a40` 的静态核查确认，父层可重新合并内层留下的片段，但只覆盖部分拒绝原因。外层贪心分组在结构体字段依次为 3、7、符号整数的反例中会留下两组，存在合成一组的折叠顺序。核查报告由父仓 `56560e9b` 收录，Rust 和 Sail 场景草稿见父仓 `23361109`。此次核查只有源码与测试阅读，B、C 分支的实现和运行验收仍在排期中。 [核查报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nested-localization-review.md) · [Rust 草稿](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/draft-region_any_depth_tests.rs) · [Sail 草稿](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/draft-scenarios/)

## 2026-11-23 Isla JSON 拒绝原因名

基于 Isla `e7c88a40` 的候选通过 109 项 Rust 定向测试和四个 release 目标构建。覆盖逐变体序列化、首次未判定汇总及历史缓存原键读回。scheduler 17 项策略测试通过，本机队列用例复测达到外限。 [命令与日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-json-reason-names.md)

上述结果对应短变体名。2026-11-24 的完整形式候选通过 110 项 Rust 定向测试、17 项 scheduler 策略测试和四个 release 构建。本机队列在数据盘上因 SQLite 磁盘同步超过外限，基线与候选在 tmpfs 对照中均通过。Isla 与 scheduler 候选待一并切换。 [对照与日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-json-reason-names.md)

## 2026-11-23 codex-companion 状态索引与归档

父仓 `39804eca` 合入状态索引目录锁、原子写和按任务文件补全，`1fb8df24` 将索引保留量由 50 提至 300，`99d98607` 将已结束任务转入 `archive.jsonl`，同时为续接任务补记 `turnId`。此条记录合入范围。回合仍在运行时被推断为完成的问题待调查。 [索引与归档](../tools/codex-companion/scripts/lib/state.mjs) · [完成推断](../tools/codex-companion/scripts/lib/codex.mjs#L383)

## 2026-11-23 P-F 循环折叠与历史释放

基于 Isla `8893fa65` 的候选用 N=4、N=16 小夹具验证了反向退出、嵌套分叉、写寄存器及版本化 RAM 写。N=16 嵌套扫描在第 15 次折叠后将存活记录槽从 641 降至 3，事务事件仍为 246。T64／600 秒 LOAD 的候选和历史同版窗口均完成 31 个根，七个长根仍在途，采样峰值 RSS 分别为 8.76／7.20 GiB，未见内存收益。父仓 `fa45863f` 固定 Isla `a2f3ab37`，`loop_fold_shapes` 和 `prefix_compact` 默认关闭。 [配置、逐轮计数与对照](../.worktree/isla-loop-shapes-20261123/result-loop-shapes.md)

## 2026-11-23 P-G 嵌套臂递归并行

基于 Isla `8893fa65` 的候选通过两层、三层跨线程汇合及错误叶等价对照。T4 各做 9 对计时，两层中位墙钟由 4.800 增至 6.040 毫秒（25.8%），三层由 5.283 增至 6.710 毫秒（27.0%）。长根 LOAD 探针未跑，收益待测。父仓 `8756340a` 固定 Isla `5dfc6f17`，`arms_as_tasks` 默认关闭。 [测试、配对计时与回退范围](../.worktree/isla-nested-parallel-20261123/result-nested-parallel.md)

## 2026-11-23 Isla Z3 失败原因细分

基于 Isla `28682378` 的独立候选通过 30 项默认特性测试、4 项线程中断特性测试和四个 release 构建目标。真实 `rlimit=1` 查询和线程中断分别归入 `z3_resource_exhausted` 和 `z3_timeout`，Z3 未判定为 `unknown_z3`。三类分别启用部分提交，默认关闭，旧组合开关报错。父仓 `830d71ed` 固定 Isla `9510818f`。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-split.md)

## 2026-11-23 LOAD RAM 读取字节数 1800 秒

基于 Isla `28682378` 的 T64 候选在 97.18–110.93 秒完成四个复杂请求的首次宽度推导。七个原始长根在 782.4 秒内汇合，保留 11 条已认证正常终态，峰值 RSS 11.47 GiB，未发布完整 DAG。三个后继在 `sail_mem_read@78` 以 `unknown_finite_domain` 拒绝，65 个上界候选中有 36 个越界值。另两个后继根在 `set_X@31` 因 `unknown_deferred_mode` 整根回滚。1650–1770 秒末窗以有限域推导为主，两场调度都已回收。父仓 `762c83ff` 固定 Isla `e7c88a40`。 [测试、采样与拒绝记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md) · [根诊断](../.worktree/isla-read-mem-bytes-20261123/artifacts/load/final.json)

## 2026-11-23 STORE 600 秒与 LOAD 宽度转换 1800 秒

Isla `42ded6f1` 的 T64 STORE 四个长根均在 550 秒内汇合。450–570 秒有 17／21 条活跃栈位于原生 Z3 检查。基于同版的 LOAD 宽度转换候选通过五个后继的 CLINT 检查，保留 11 条已认证正常终态，末窗 25 条栈全部指向 RAM 读取字节数。两项均无完整 DAG，峰值 RSS 分别为 5.66、11.95 GiB。父仓 `9d7f34e3` 固定 Isla `28682378`。 [逐根时刻与采样](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md)

## 2026-11-23 LOAD 错误叶增量回放

基于 Isla `8893fa65` 的 T64 候选七根各认证 427 叶并成功汇合，SMT 回放事件减少 98.31%。根提交各耗 94.78–133.19 秒，最后一根在 738.34–738.84 秒汇合。750 秒后 219 条活跃栈中，108 条位于原生分支查询、28 条位于终态认证。1800 秒保留 11 条已认证正常终态，峰值 RSS 10.56 GiB，完整 DAG 待验，三场调度均已回收。父仓 `f4eab5a8` 固定 Isla `42ded6f1`。 [完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-replay.md)

## 2026-11-23 Isla 未判定原因分类

基于 Isla `8893fa65` 的独立候选通过 39 项定向测试和四个 release 二进制构建。零原生查询夹具区分 `unknown_finite_domain` 和 `unknown_deferred_mode`，嵌套恢复夹具保留三个原分支的结果。出口已证不可满足的回滚记作 `exit_unsat`。父仓 `a5919a5c` 固定 Isla `402bf6ca`，该版的 `unknown_solver` 随后由 `830d71ed` 拆成三类。 [分类与验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unknown-taxonomy.md)

## 2026-11-23 LOAD 1800 秒

Isla `8893fa65`、T64、1800／1860 秒、64 GiB。七个原始根各通过 163 项义务的验证，结束和拒绝均为 0，未出现第六次 PMP 扫描或完整 DAG。600 秒后错误叶认证的检查点回放占 266／280 条活跃栈。峰值 RSS 9.35 GiB，调度作业与进程组均已收尾。 [完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-1800.md)

## 2026-11-23 TLB 掩码的零扩展

基于 Isla `89cc7ce8` 的独立候选，LOAD、T64、600／720 秒、64 GiB。七个原始长根先后在 339.37–415.82 秒返回 `add_to_TLB@61`。两根通过出口义务验证。整场结束其他根尝试 31 个。七个原始根结束 0，未生成完整 DAG，峰值 RSS 7.46 GiB。父仓 `f885c787` 固定 Isla `8893fa65`。 [红绿测试、逐根墙钟和调度终态](../.worktree/isla-zero-extend-20261123/result-zero-extend.md)

## 2026-11-23 TLB 掩码的符号长度

Isla `456d6dcd` 上的独立候选，LOAD、T64、600／720 秒、64 GiB。七个原始长根各实际执行 0、9、18、27、36 五种掩码长度，全部越过调用，随后在 `zero_extend@0` 被拒绝。原始长根成功汇合 0，峰值 RSS 13.79 GiB，未发布完整 DAG。父仓 `a6d26f64` 固定 Isla `89cc7ce8`。 [逐根时刻、红绿测试及调度证据](../.worktree/isla-ones-shift-20261123/result-ones-shift.md)

## 2026-11-23 有限域缓存与超级页切片

Isla `ec45fa52` 上的独立候选，T64 LOAD 600／720 秒。七个原始长根各完成 66 次 `pt_walk@516`，462 次合计中位 0.297 秒、最大 1.950 秒，计数基线完成的 80 次中位 7.306 秒。七根均在 `sail_ones@1` 被拒绝。全程结束根尝试 124 个，最后快照结束区域 125,341 个，峰值 RSS 14.35 GiB，完整 DAG 待验。父仓 `ddc95c13` 固定 Isla `456d6dcd`。 [逐根墙钟与采样栈](../.worktree/isla-fd-project2-20261123/result-fd-project2.md)

## 2026-11-23 随臂守卫收紧 `zeros` 长度

父仓 `f4a09606` 固定 Isla `ec45fa52`。T64 LOAD 400／480 秒对照中，七个原始长根在旧版均因 `zeros@0` 拒绝，在最终候选均越过原拒绝点并留在 `pt_walk`，到限时未汇合。候选用活动臂守卫排除不可行长度，对剩余合法宽度作带守卫枚举。两项定向用例和五组回归通过，最终窗口峰值 RSS 55.43 GiB，未生成完整 DAG。 [逐根宽度与对照](../.worktree/isla-zeros-unknown-20261123/result-zeros-unknown.md)

## 2026-11-23 第五次 PMP 后的 LOAD 栈采样

Isla `ec45fa52` release，冻结 B-retry，`public-Super-Server`、T64、520／600 秒、64 GiB。31 次 GDB 均 detach，取得 217 条活跃栈，93 条在候选断言化简、55 条在联合切片边界。历史 LOAD／STORE 后段原生 check 和 SMT 时间增量均为 0。scheduler 确认退出，进程组为空，完整 DAG 待验。 [逐根分账与栈](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stall2-sample.md)

## 2026-11-23 合入后全符号 LOAD／STORE 综合探针

主 Isla `ec45fa52` release，冻结 B-retry，`public-Super-Server` 串行 T64，各 600／720 秒、64 GiB。LOAD／STORE 结束区域 52,926／30,248，完成根 31／22，均为成功，原始长根仍有 7／4 个在途。第五次 PMP 首条折叠 106.60／101.98 秒，峰值 RSS 3.88／2.17 GiB。无新的首个未判定位置或最终到限路径，两场均未发布完整 DAG。已确认退出，未升档。 [报告与原始行号](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-combined-probe.md)

## 2026-11-23 错误叶事务内分段共享

Isla `8f8a4371` 与同版候选，LOAD、T64、600／720 秒、96 GiB。两场各结束 52,429 个区域时，错误叶事件向量 19.76 → 0.227 GiB，存活堆 55.77 → 3.55 GiB。整场 RSS 峰值 56.62 → 10.59 GiB，最后完整快照的已结束区域 150,390 → 164,010。两场均在程序时限退出。 [工作树报告](../.worktree/isla-errleaf-mem2-20261123/result-errleaf-mem2.md)

父仓 `6adbc39b` 固定合入版本 Isla `51c8aff0`。

## 2026-11-23 STORE 600 秒复测与 LOAD 堆归因

Isla `9d19f35c`，冻结 B-retry，`public-Super-Server` 串行 T64，程序／调度 600／720 秒。STORE 完成根 22、长根 4、已结束区域 29,964、RSS 峰值 31.01 GiB。LOAD 于 580 秒测得 52.49 GiB RSS、52.37 GiB glibc 在用量和 0.34 GiB 空闲块。jemalloc 450 秒堆采样估计 55.33 GiB 存活内存，其中至少 37.39 GiB 的分配栈经过错误叶快照。两场 LOAD 各结束 52,429 个区域时，峰值 RSS 为 54.36／55.09 GiB（glibc／jemalloc 加堆采样）。四项均确认退出，完整 DAG 待验。 [报告与行号](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-rss.md)

## 2026-11-23 相关断言稀疏代入与化简调用者

Isla `9d19f35c` 工作树候选，LOAD T64，预算 600／720 秒。第四、五次 PMP 首折叠约 85.37／170.15 秒，原始七个长根均在第五次后被拒绝。298.37 秒实测 64.25 GiB 触发保护，完成根 75（成功 62），未发布完整 DAG。250–295 秒的 118 条栈中，31 条在原生 Z3 可满足性检查。五组限定回归和 release 通过。 [第三轮报告](../.worktree/isla-fd-project-20261123/result-fd-project.md#fd-related)

父仓 `189e935a` 固定合入版本 Isla `8f8a4371`。

## 2026-11-23 分支有限域的断言筛选

Isla `4880c857` 工作树候选，T64 LOAD、程序／外限 600／720 秒。第四、五次 PMP 扫描首条分别为 240.38 和 535.52 秒，600 秒快照仍有七个长根，峰值 RSS 47.27 GiB。490 条活跃线程栈中，单锚点投影 160 条，上界搜索与定义解析 49 条，联合有限域 28 条。限定回归、release 通过，scheduler 确认退出。 [第二轮报告](../.worktree/isla-fd-project-20261123/result-fd-project.md#fd-branch)

父仓 `b8db9b8d` 固定合入版本 Isla `9d19f35c`。

## 2026-11-23 有限域投影的断言复用

Isla `610f50f1` 候选，冻结 B-retry、T64 LOAD、程序／调度 400／480 秒。第四次 PMP 扫描首条折叠由 550.95 秒提前到 272.23 秒，已结束区域 31,394 → 41,488，完成根均为 31，峰值 RSS 17.82 → 32.73 GiB。限定回归和 release 通过，scheduler 已确认退出。 [数据与栈分账](../.worktree/isla-fd-project-20261123/result-fd-project.md)

父仓 `2274b761` 固定合入版本 Isla `4880c857`。

## 2026-11-23 循环入口记录共享与退出索引

父仓 `c9752a57` 固定 Isla `610f50f1`，合入 `prefix_compact` 的共享循环入口记录与退出索引修正，开关默认关闭。基于 Isla `880a12f5` 的候选在 4 轮和 16 轮夹具中均只保活 33 段、23 个槽，返回关系等价。定向测试、三组回归与 release 构建通过，实际 LOAD／STORE 的载荷和 RSS 待测。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-compact-fix.md)

## 2026-11-23 全符号 LOAD 长根栈采样

Isla `ebd92a44`，冻结 B-retry，`public-Super-Server`、T64、程序／调度 400／480 秒、RSS 上限 64 GiB。30 次 GDB 附加取得 210 条活跃线程栈，189 条（90.0%）指向 `project_finite_values` 的代入、化简或 AST 释放，联合有限域 8 条。原生 Z3 check 保持 180 次已完成、0 次在途。scheduler 确认采样任务退出，完整 LOAD DAG 未验。 [命令、采样与行号](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stall-sample.md)

## 2026-11-23 `pt_walk` 上界修复后 LOAD／STORE 分级探针

Isla `ebd92a44` 发布二进制在 `public-Super-Server` 串行执行 LOAD／STORE，均为 T64、程序／调度 600／720 秒、RSS 限额 64 GiB。完成根 31／22，长根 7／4，各自最长约 597 秒，父链 `@535` 最大组数均为 1。两项按程序限时收尾并确认退出，未发布完整 DAG。LOAD 后段区域完成速率下降，未升级到 30 分钟。 [结果与基线](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ptwalk-probe.md)

父仓 `083b4b55` 固定合入版本 Isla `880a12f5`。上界修复的最小夹具保留合法的最后一次读取和错误叶，结构区间推理可排除第六次读取。 [修复与旧版对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ptwalk-bound.md)

## 2026-11-23 全符号 LOAD／STORE 当前边界

父仓 `f95a4cbc` 指向 Isla `41adcf45`。该版本已合入 NA4 前态约束、有限域 `%i→%i64` 精确跳过、保守端点与 `get_X` 的出口义务、样本缺前态字段修复、嵌套 `solver_unknown` 局部化，以及三个缺省关闭的开关：`prefix_compact`、`root_cert_split`、`arms_as_tasks`。这些改动都未证明两小时完整 DAG；下列逐项报告是适用版本、命令和限制的唯一证据。

## 2026-11-23 两臂任务化支持嵌套区域与撤回根认证拆分

父仓 `cc94d846` 固定 Isla `dd8c2538`，合入嵌套区域与循环的跨线程交付，`arms_as_tasks` 默认关闭。基于 Isla `41adcf45` 的候选在 T1、T2、T4 夹具中保持规范化 DAG、事件及可达返回值一致。T64 LOAD 180／220 秒探针的七个分页长根均获 worker 领取，到限仍在途，整程收益未证。同一合入版本通过 Isla `c5fcb93a` 撤回 `root_cert_split`，因为出口义务为 Sat 或 Unknown 时继续执行可能漏掉错误域。 [嵌套交付验证](../.worktree/isla-arms-nested-20261123/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-arms-nested.md) · [原根认证候选](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-root-cert.md) · [撤回依据](../agents/findings.md)

## 2026-11-23 long11 `mip` 配对回放与范围义务测试

`fbc2250a`（含 `3280f39d`）从 long11 B-retry LOAD 缓存导出一份样本，复制后仅删除 `pre_registers.mip`。本机 T32、程序／调度 900／960 秒、每项 RSS 128 GiB。将主线程栈上限提高至 256 MiB 后，两项均退出 0，均接纳同一路径并给出相同守卫。保留侧一致 1，省略侧不一致 1。差异为前后态 `mip` 的 `0x8` 与 `0x0`。缓存为 `partial`，两份报告均记录 `completed=false`。独立工作树在 Isla `41adcf45` 上复现范围义务旧断言失败，修正两个测试断言后定向筛选 1 项通过。 [结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md)

范围义务测试修正为 Isla `5fa4bf65`，父仓 `261af378` 固定含修正的 Isla `7a3acf61`。

## 2026-11-23 long11、长根与两小时窗口取证

`isarch@21a8ae9` 的 long11 B-retry 有 82 条最终逐路径到限。按最慢单次 check 分类，页表切片为 51 条、PMP/PMA 重复查询为 20 条、其它为 11 条；NA4 不再是最大 check。另一次 `isarch@75390184` 的 T64 两小时窗口显示，LOAD 的 7 个和 STORE 的 4 个长根均是 `translateAddrWithPBMT@13`；分页侧在 `pt_walk` 与 `pmpCheck` 的嵌套区域中持续保留记录。STORE 约 3,717 秒因 48 GiB RSS 限制结束；LOAD 读取证据时仍在运行。两项均未产生完整 DAG。 [long11 归因](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-attr-long11.md) · [长根取证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-roots.md)

## 2026-11-23 嵌套 Unknown、根认证和两臂任务化

Isla `69fda57d` 的 `partial_commit_solver_unknown` 将嵌套 `solver_unknown` 降级为外层可继续合并的普通片段，缺省关闭。T64／300 秒 LOAD 对照没有命中嵌套 Unknown，故没有性能结论。Isla `fe906fbd` 的 `root_cert_split` 在根出口认证失败时按到达守卫重新认证，失败时保守地 `Separate`，缺省关闭；定向测试和 release 构建通过，但 `region` 集有一项既有范围义务失败，真实 clause 与 judge 未验证。Isla `41adcf45` 的 `arms_as_tasks` 固定 A 为唯一汇合者，B 可由 worker 执行、经重命名后缀与延后义务导入；180 秒 T64 LOAD 只证明 7 次领取均成功导入，未证明整程加速，嵌套区域仍未支持。 [嵌套局部化](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-partial-commit-impl.md) · [根认证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-root-cert.md) · [任务化实现](../.worktree/isla-arms-tasks-20261123/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-arms-tasks-impl.md)

## 2026-11-23 有限域、样本前态与翻译归因

Isla `584bc535` 将保守切片端点的越界检查登记为出口义务；T32／600 秒 LOAD 的根／全层 `solver_unknown` 从 65／311 降至 7／7。随后 `7c608bf7` 将 `get_X@16` 范围检查也延后，另一 600 秒 T32 探针的 7 个对应根均成功，根级 `solver_unknown=0`；两项都没有已检查正常终态。`3280f39d` 使缺失前态字段由路径约束具体化，样本相关测试 31 通过、release 构建通过；long11 的实际回放在缓存校验后受 32 GiB RSS 限制终止，未产出 judge 结论。翻译归因 v2 的 T64／180 秒探针正常结束，`other` 占互斥时间 99.8445%，其中 `split_misaligned@pc=11` 占 12.332 秒；没有结构相等命中证据，未实现新缓存。 [有限域与端点](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-slice-enum.md) · [get_X](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-getx-defer.md) · [样本回放](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md) · [翻译归因 v2](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)

## 2026-11-22 `pmpCheck` 循环记录收束候选

独立工作树 `perf/pmp-loop-20261122` 增加默认关闭的 `execution_limits.path_merge.prefix_compact`：仅对无寄存器写入、无内存写事务的已完成循环迭代汇总运行时合并记录。T64 同节点对照中，LOAD 600 秒最后 records 127,832／122,697 → 511／511、峰值 RSS 21.13 → 19.03 GiB；STORE 300 秒 120,832／82,781 → 384／384、RSS 10.18 → 10.10 GiB。区域／事务最大深度未变化，未完成 DAG，未做样本 judge；候选保持关闭且未合入。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pmp-loop.md)

## 2026-11-22 全符号 STORE Unknown／拒绝短探针

`isarch@75390184` 在固定 `public-Super-Server` 的 T64 全符号 STORE 中，程序 300 秒／外限 420 秒正常收尾（scheduler 303.834 秒、`execution_confirmed=true`）。根 22、全层 17,968 个合并结果均为 success；`solver_unknown`、区域拒绝和最终逐路径超时均为 0，峰值 RSS 10.17 GiB。没有嵌套 Unknown，故不运行 `partial_commit_solver_unknown` 对照，不升 600 秒；完整 DAG 未生成。[命令、证据和限制](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-probe.md)

## 2026-11-22 get_X 符号寄存器号范围义务

独立 `perf/getx-defer-20261122` 将 `read_register_from_vector` 在延后区域的原始位宽范围检查改为出口义务，非延后路径不变。两条新增回归、`read_register` 4 项、`finite_domain` 24 项、`merge_diagnostics` 8 项及 release 构建通过。固定 `public-Super-Server` 的 T32 LOAD 600 秒探针中，历史 7 个 `get_X@16` `general` 未判定根变为 7 个成功区域，根级 `solver_unknown=0`；窗口无已检查正常终态，故不签完整 LOAD。 [命令、证据与限制](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-getx-defer.md)

## 2026-11-21 long10 路径探索与缓存发布

Isla `5a008335` 在本机 T32 的带 SMT 全符号 LOAD 中用 43 分 16 秒结束路径探索，收集 242 个已检查正常终态和 6,338 个已检查错误叶，另有 102 条最终逐路径到限。发布阶段的采样峰值 RSS 为 44.24 GiB。7,200 秒程序到限时仍在写段文件，保留 82.17 GB JSON 和 2.10 GB bincode。日志未见 panic，未发布 manifest，缓存读回和抽样 judge 待验。 复用 long9 的 A、冻结 IR 和官方 Z3 5.4.0，单项 RSS 190 GiB，外限 7,320 秒。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long10)

## 2026-11-21 NA4 前态合法性

Isla `ffbca73c` 的 G=10 小场景无 NA4 错误叶，G=0 保留 NA4。原生 Z3 5.4.0 冷重放历史断言位置的 9 份查询，加入约束后均为 UNSAT，中位数 1.68 毫秒。执行器库 1,237 项、集成 54 项、Isla 根库 296 项通过，双位宽场景 414 PASS、6 TODO。PMP=2 的当前基线及候选均重放 92 条路径，两输入接纳 0／1 次，守卫和后态一致。 [命令和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#na4-前态合法性)

## 2026-11-21 缓存发布集成测试修复

Isla `5a008335` 的三个缓存集成测试目标编译失败。独立分支 `fix/publish-tests-20261121@d6102065` 通过 `isla-lib` 全部 54 个集成测试、1,237 个单元测试（22 个既有忽略）及 Isla 根库 13 个缓存测试。测试目标构建通过，简报所列三处 `unused_unsafe` 已消除。 [命令和日志](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#集成测试修复)

## 2026-11-21 缓存发布流式化

Isla `5a008335` 在独立分支通过 13 项定向测试。根库 295 通过，执行器库 1,237 通过、22 忽略，均为 0 失败。B64／B129 场景 414 PASS、6 TODO、0 FAIL／XPASS。两条错误叶的 schema 6／7 双格式金样逐字段一致，抽样 judge 一致。真实 LOAD 的峰值、耗时和文件大小待复测。 [验证与复测方案](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#缓存发布流式化)

## 2026-11-21 long9 路径探索与缓存发布

Isla `71626c6a` 的带 SMT 全符号 LOAD 在 31 分 32 秒结束路径探索，记录 190 个已检查正常终态、5,015 个已检查错误叶和 84 条最终逐路径到限。缓存发布准备阶段触及 16 GiB 主机可用内存保护线，进程峰值 RSS 180.21 GiB。无 panic、无缓存文件或 manifest，抽样 judge 条件未满足。 T32、冻结还原版 IR、官方 Z3 5.4.0，程序限时 7,200 秒、外限 7,320 秒，单项 RSS 上限 190 GiB。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long9)

## 2026-11-21 long8 路径探索与缓存发布

Isla `71626c6a` 的带 SMT 全符号 LOAD 在 30 分 21 秒结束路径探索，记录 151 个已检查正常终态、4,511 个已检查错误叶和 73 条最终逐路径到限。缓存发布准备阶段触发 96 GiB RSS 上限，采样峰值 98.04 GiB，无 panic、无 manifest，缓存发布待验。 T32、冻结还原版 IR、官方 Z3 5.4.0、程序 7,200 秒、外限 7,320 秒。30 分钟时标签解包原生 check 从 18 次、1,802.15 线程秒降至 8 次、163.77 线程秒。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long8)

## 2026-11-21 long7 长尾首项优化

候选 `perf/long7-tail-20261121@71626c6a` 已交付。T32 十分钟 LOAD 在 `checked_mem_read` 的目标解包处将出口义务登记从 52 次降至 0 次，记录到至少 53 次守卫复用。已检查正常终态 35 → 58，峰值 RSS 35.72 → 36.65 GiB。长尾原生 check 的净收益和完整 DAG 待验。 根库 293 通过，执行器库 1,236 通过、22 忽略，均为 0 失败。场景两种位向量 414 PASS、6 TODO，0 FAIL／XPASS。四次短窗均按限时退出。 [验证与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#首项优化)

## 2026-11-20 合入与 long4／P2／bvand 小结

合入 isarch：计数回绕、范围义务延后、错误叶共享前缀、逐路径超时记账、缓存发布断言修复、区域臂内位宽不一致改 `ExecError::Type`、插件保留 `nf` 上下界（单测另有记录，长跑实跑待验）。long4 A 因发布断言 panic 退出（60 个已检查正常终态、2,432 个已检查错误叶，发布约 28 分钟、38 GB JSON、峰值 RSS 60.63 GiB），long4 B 因 14 条最终到限退出。Sail P2 还原合入 sail-riscv isarch（`5c9ac9ac`），固定输入 12 次 `--check-samples` 全过，新插件生成的 IR 上的完整探索待验。`fe5cb74c` 加位宽诊断 panic，随后 `1eb35b9c` 改为类型错误，成因待证实。long7（带 SMT LOAD，2 小时）进行中，结果待出。 [long4](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#load-两小时长跑带-smt-与不带-smt新头) · [P2](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-p2-还原) · [bvand](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#bvand-sort位宽一致性检查long5-的-bvand-36-位对-27-位)

## 2026-11-20 long6 路径探索与缓存发布

`isarch@fe5cb74c`、官方 Z3 5.4.0、long4 A 的冻结 IR 与场景，本机 scheduler T32。逐路径／程序／外限 1,200／7,200／7,800 秒。1,010.218 秒时 `sys/vmem_tlb.sail:144:12` 的 `and_bits` 触发 36／27 位检查并以 SIGABRT 退出。77 个已检查正常终态、2,558 个已检查错误叶，峰值 RSS 42.60 GiB。未进入缓存发布，无 manifest，未触发抽样 judge。 [报告和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long6)

## 2026-11-20 long5 路径探索与缓存发布

`isarch@fc908dfb`、官方 Z3 5.4.0、冻结还原版 IR，本机 scheduler T32。逐路径／程序／外限 1,200／7,200／7,800 秒。996.53 秒时，Z3 报告 `bvand` 的 27／36 位操作数不匹配，Isla 退出 1。记录 76 个已检查正常终态、2,560 个已检查错误叶，峰值 RSS 40.44 GiB。未到缓存发布，无 manifest，未触发抽样 judge。退出已确认。 [报告和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long5)

## 2026-11-20 smt-long3 SATP 查因

原轮 `5af7617e`、当前基线 `78278ac6`，本机 T32、冻结还原版 IR、官方 Z3 5.4.0。原 `translationMode@56` 的 39／53 次拒绝均为零原生 check，离线反例 UNSAT。无 SMT 30／120／300 秒对照中 7 个翻译根均在途，`f4bd2b42` 推进一步页表递归，有限域回归 25 项通过。带 SMT 候选 `eeec6c6d` 的切片回归 9 项通过，原 14 次切片回退消失，五分钟退出 137 且末次快照截尾。各项无完整 DAG，运行全部退出。 [报告与原始数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-satp)

同版复查在无 SMT 五分钟基线与 `f4bd2b42` 的末段线程栈中确认递归切片仍做端点投影及联合边界推导。两边完成的局部页表区域数相同，首轮的推进差异不足以确认稳定提速。短窗单开关复现位宽拒绝与 `translationMode@58` 标签回退，函数探针记录到 `Ok` 和页故障返回。 [复查](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-satp-recheck)

## 2026-11-20 错误叶内存

Isla `perf/errorleaf-memory-20261121@6eeb54ea` 共用错误叶前缀并分批释放认证求解器。T32 300 秒 LOAD／STORE 的 head 堆下降 32.2%／29.6%，缺省 64 叶峰值 RSS 下降 2.7%／7.8%。库测试、场景回归和 PMP=2 judge 签收通过。 最终库 1,227 通过、22 忽略。场景全量 414 PASS、6 TODO，最终 B11 六格全过。PMP=2 重放 2,174 条路径，签收与参照一致。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶内存)

## 2026-11-20 范围义务的延后证明

Isla `d8deb5c3`、官方 Z3 5.4.0，1,226 项库测试通过，B64／B129 全量场景 414 PASS、6 TODO。本机 T32、还原版 IR 的 120 秒 LOAD 窗口中，`get_X@16` 窄化位置的回退 7 → 0，总臂内回退 7 → 7。115 秒 RSS 为 12.17 → 6.80 GiB，正常终态 3 → 2。PMP=2 的 92 条路径全部回放，样例接纳 0／1，唯一接纳样例的前后态和结果与参照一致。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#范围义务的延后证明)

## 2026-11-20 smt-long3 查因 A2

Isla `f3f349ec`、还原版 IR、官方 Z3 5.4.0、本机 LOAD／STORE 各 T32。原逐路径预算 1,200 秒，程序／外限 1,500／1,515 秒。最终到限 14／10 条，活动墙钟的 SMT 占比中位数 79.40%／83.29%，被回滚的原生 check 为 0。2,400／3,600 秒两档同配方五分钟对照均 0 条逐路径到限、2／0 个已检查正常终态。三项新测试和八项相关回归通过，八个执行进程全部退出。 [逐条数据和估计口径](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-查因-a2)

## 2026-11-20 smt-long3 查因 A

Isla `5af7617e`、官方 Z3 5.4.0、原还原版 IR 和场景。本机 STORE T32 从 30 秒升到 300 秒，导出五份同位置代表公式，冷启动全部 SAT，check 13.38–55.98 秒。五份同站点重采的分派公式覆盖 64 项 PMP，冷重放主要花在 Z3 搜索。原长跑 179／202 条到限诊断的路径 SMT 占比中位数为 26.5%／25.4%，回滚后的完整成本待分账。三处区域 `solver_unknown` 来自延迟区域内的符号构造子解包，计时快照内部 check 为 0。 [报告与原始数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-查因-a)

## 2026-11-20 smt-long3 查因 B

本机冻结 `f61bd2dc`／`5af7617e`、还原版 IR、同配置各 T32，120／300 秒共六项到窗口退出。LOAD 的 jemalloc 堆归属确认约两千份每叶复制的执行迹折合约 7 GiB，新版共用认证批在结束前额外持有完整约束及查询状态。120 秒复现零义务退出和枚举回绕。独立分支 `da2fbccc` 的回滚红绿测、29 项相关库测试和 2 项范围义务测试通过。 [报告及原始数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-longcause-b)

## 2026-11-20 带 SMT 长跑第三轮

Isla `5af7617e`、还原版 IR、官方 Z3 5.4.0、全符号 PMP 64／可写 32，本机 LOAD／STORE 各 T32。两项在 7,212.05／7,215.07 秒以程序限时 SIGTERM 收尾，无 manifest。保留 445／547 个已检查正常终态和 6,211／8,787 个已检查 NA4 错误叶。较第二轮 NA4 累计 Z3 时间下降 82.88%／87.77%，PMP／PMA 结果分派占累计时间 32.61%／33.37%。有 154／173 条逐路径到限执行错误，原生 Z3 超时、求解丢路径、panic 均为 0。 [报告与完整对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-5af7617e)

## 2026-11-20 错误叶认证开销

Isla 候选 `perf/errorleaf-cost-20261120@5af7617e` 复用同一根区域内错误叶的 Z3 上下文。本机 T32 十分钟 LOAD／STORE 的 NA4 累计 check 时间下降 78.8%／82.8%，正常终态由 22／0 增至 88／88，峰值 RSS 由 13.10／11.05 增至 15.91／15.39 GiB。四项均到限，完整 DAG 待验。 库测试 1,223 通过、0 失败，嵌套 property 54 项通过，场景 414 PASS、6 TODO。PMP=2 签收重放 2,174 条路径，接纳 0／1，守卫和前后态一致。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶认证开销)

## 2026-11-20 全汇合能力带 SMT 长跑

Isla `f61bd2dc`、还原版 IR、官方 Z3 5.4.0、PMP 64／可写 32、各 T32，显式开启独立错误叶。LOAD／STORE 在 7,207.09／7,205.06 秒由程序限时以 SIGTERM 收尾，记录 88／15 个已检查正常终态和 5,024／7,102 个已检查 PMP NA4 断言错误叶。该断言占累计 Z3 check 时间 91.70%／98.64%。两项均无 manifest 或完整 DAG，原生 Z3 超时和 panic 均为零。 [报告与同刻对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long2-f61bd2dc)

## 2026-11-20 带 SMT 的还原版 IR 复跑

Isla `49f6ba7b`、还原版 RV64D IR、官方 Z3 5.4.0、PMP 64／可写 32，全符号，本机同批各 T32。LOAD／STORE 均到两小时后 SIGTERM 退出，记录 476／484 个已检查正常终态，169／173 条逐路径超时错误，无完整 DAG 或 manifest。最慢 Z3 check 为 701.40／776.53 秒。两项末次 Z3 分配估计为 16.50／19.02 GiB，枚举及候选重试查询去重耗时占 0.90%／2.70%。 [复跑报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#带-smt-长跑复跑49f6ba7b还原版-ir)

## 2026-11-20 loops-calls 与 isarch 合并

已将 Isla `isarch@49f6ba7b` 合入 `perf/loops-calls-20261119`，合并提交为 `f61bd2dc`，待快进至主线。库测试 1,222 通过、0 失败，嵌套 property 54 项通过。全量场景 414 PASS、6 TODO，仅 B8、B10、B12 的合并格从两条变为一条。B11 保留独立错误叶。PMP=2 判完 2,174 条路径，样例接纳 0／1，唯一后态和 101 位守卫一致。 [命令与对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#loops-calls-与-isarch-合并)

## 2026-11-20 循环、调用与独立错误叶

Isla `perf/loops-calls-20261119@8b948e3a` 已交付。B8、B10、B12 各合为一条，B11 显式开启后保留一个正常出口与一个独立错误叶。区域串行 247 项、有限域 23 项、嵌套 property 54 项通过，全量场景无新增失败。PMP=2 正常接纳 0／1，样例 1 的守卫与后态唯一并符合既有签收，样例 0 的错误另有记录。原 IR LOAD 两档到限，关闭错误叶的五分钟峰值为 6.94 GiB，开启为 32.50 GiB，因此保留显式开启。完整 DAG 和并行候选集成待验。 [验证和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#循环调用与独立错误叶)

## 2026-11-19 确定性汇合计划与页表汇合分账

Isla `perf/joinplan-20261119@9e848aff` 已交付确定性汇合计划与分账。串行区域 246 项、有限域 23 项、嵌套 property 54 项通过，全量场景无新增失败。PMP=2 两输入语义签收通过。120 秒对照汇合 CPU 47.79 → 30.42 秒，五分钟根成功均为 141，汇合 CPU 接近，RSS 1.48 → 1.62 GiB。完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#确定性汇合计划与页表汇合分账)

## 2026-11-19 带 SMT 的还原版 IR 长跑

Isla `92945c96`、还原版 RV64D IR、官方 Z3 5.4.0、全符号前态、PMP 64／可写 32，本机同批各 T32。LOAD 在 7,213.99 秒退出，记录 326 个已检查正常终态、157 条逐路径到限错误。STORE 在 7,214.31 秒退出，记录 394 个、162 条。两项均由程序限时发 SIGTERM，完整 DAG 未达，无缓存 manifest。原生 Z3 check 最慢分别为 1,143.76／909.43 秒，均未记录原生 Z3 超时。 [命令、同刻对照和拒绝站点](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#带-smt-长跑最新-isarch还原版-ir)

## 2026-11-19 访存请求长度的有限域枚举

Isla `perf/read-size-20261119@3a0837a7` 已交付。读长度接受安全的穷尽上界，切片计算补齐位向量左移。区域、有限域、B64／B129 property、全量场景和 PMP=2 两输入签收通过。原 IR 本机 T32 的 STORE 120 秒、LOAD 120／300 秒均观察到零枚举终止、零执行错误叶，各窗口均到限。完整 DAG 待验，下一处采样热点为 `pt_walk@61` 的到达片段汇合。 [命令、位置计数和语义签收](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#访存请求长度的有限域枚举)

## 2026-11-19 无 SMT 长跑第三轮

Isla `4e0ad168`、官方 Z3 5.4.0、原 RV64D IR、全符号前态、PMP 64／可写 32，本机同批启动各 T32，程序 7200 秒／外限 7800 秒。LOAD 在 7203.01 秒退出，518 个未认证正常终态，无 manifest。STORE 在 105.42 秒退出码 1，发布 `partial` manifest，140 个未认证正常终态、332 条执行错误。两项零 SMT 查询、零 `retry_operand`，完整 DAG 均未达。旧头 `eb34aa2a` 按版本切换指令于 1986.08 秒中止，全部进程已退出。 [命令、同刻对照及拒绝站点](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-长跑最新缺省)

## 2026-11-19 全符号 LOAD 地址翻译统计

Isla `exp/translate-stats-20261119@abfc6bdf` 基于 `963cf729`，仅增诊断。原 IR、本机 T32、无 SMT、官方 Z3 5.4，两档程序／外限 120／130、300／310 秒，均退出 124，零实际 SMT 查询。五分钟 50 次 PMP 检查各交付一帧，`translateAddr@13` 成功 12 次，`@102` 无结束且 16 次在途。Release 构建和诊断定向 2 项通过，完整 DAG 未生成。 [版本、命令与计数](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/translate-stats.md)

## 2026-11-19 Path merge 场景期望收紧

Isla `16d8c047`，基于 `isarch@963cf729`。本机 debug、官方 Z3 5.4、T2，63 个场景在 B64/B129 上运行 off、recursive、flat，共 262 PASS、68 XFAIL、48 TODO，退出 0。两种位宽的逐项结果相同。D4/D9 均为一条、守卫覆盖相同四个输入，D3 仍留三条。[现行矩阵、补测和复现](../agents/path_merge_scenarios_20261119/review.md)

## 2026-11-19 具体值合并缺省开启

Isla `perf/concrete-default-on-20261119@203da29d` 缺省开启具体值合并。区域 269 项、B64／B129 property 54 项、场景 42 项通过。PMP=2 两输入有限签收通过。原 IR 本机 T32 两分钟，`satp_mode_width_forwards` 状态不兼容 45→0，切片枚举拒绝改由有限域重试。完整 LOAD DAG 待验。 [记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/concrete-default-on-20261119/result.md)

## 2026-11-19 全符号 LOAD 的有限域前缀复用

Isla `138b8650`，官方 Z3 5.4。区域和有限域测试串行运行，282 项通过、20 项原有忽略。PMP=2 同配置基线和候选各判完 2,174 条路径，两份输入的接纳结果、唯一接纳路径签名、101 位守卫向量及全部样例字段一致。原 IR 无 SMT／本机 T32 的 120／300／600 秒窗口，`translateAddr@13` 结束数均为 0。600 秒候选在途 187、峰值 RSS 4.55 GiB。 [执行记录与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#全符号-load-的有限域前缀复用)

## 2026-11-19 Path merge 场景填充

Isla 基线 `adfd96bc`，场景提交 `d6ab4ee9`。本机官方 Z3 5.4、debug、T2，57 项在 B64/B129 均跑三种配置，共 250 PASS、44 XFAIL、48 TODO，退出 0。D4/D9 同样的输入映射在两棵分支树中均得到两组，Q 分属不同组。条件读另做双位宽实跑，现有 JSON 缺每笔读的守卫。[逐项数据与复现](../agents/path_merge_scenarios_20261119/review.md)。

## 2026-11-19 Path merge 场景测试

Isla `3a021f9a` 基于 `4bb6a77b`，Sail 0.20.1 和官方 Z3 5.4，debug、T2。B64、B129 八项样例共 38 PASS、4 XFAIL、6 TODO。旧 S1 六项通过。XPASS 和语义负向检查均检出预期结果。[命令、实测表和证据](../agents/path_merge_scenarios_20261119/result.md)。

## 2026-11-19 全符号 LOAD 的在途区域

全符号 LOAD 的 `translateAddr@13` 已定位到外层区域里的重复 PMP 检查。守卫复用将五分钟峰值 RSS 从 10.03 降至 3.48 GiB，增量撤销将同档结束的区域尝试从 35,556 增至 61,821。候选 `9582d6c9` 的 PMP=2 两输入签收通过。十分钟仍有 245 个区域在途，`translateAddr@13` 结束数为 0，全符号 DAG 待验。下一处采样热点为有限域反复扫描前缀。 两次区域串行均 172 项通过，18 项原有忽略。PMP=2 的完整固定指令配方判完 4,859 条，592.40 秒退出 0。 [结果与范围](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#全符号-load-的在途区域与循环守卫)

## 2026-11-19 四臂反馈消融观察器

Isla `7cc31eb8` 加观察器未提交增量，官方 Z3。`cargo fmt --check`、`git diff --check` 和 `cargo test --release --lib fuzz::ablation --jobs 12` 通过，14 项单测全过。独立 release 构建未完成。scheduler 于本轮截止后恢复，16 项远端实验未派发。历史 r5 的 1920 个 B0 mutant 已按 `agree` 和平台排除口径复算。[验证、数据与边界](../agents/fuzz_strategy_20261112/exp/fuzz-loop/result.md)。

## 2026-11-18：变异字段权重与均匀子集

受测：独立isla-ablation-judge，Isla基点96c41a82＋继承dirty＋本轮候选，原3c缓存／输入域，官方Z3；未提交／合并。配置／mutator 6项、通用mutation 14项、fmt／release PASS（限定范围），默认三份真实运行各6份输入一致，97个同随机流默认请求重复一致。六组T32、程序1200秒／外限1260秒，894个有效mutant；配置模式697份实际变化集合与选中字段相等。初始PERF同子句三份逐项一致。

共同97例的新留出签名率：LOAD default／uniform／privilege-heavy=13.40%／7.22%／5.15%，STORE=11.34%／3.09%／7.22%。不支持替换默认；三项满200、三项限时截断，63个截止基础设施失败排除。单随机初值、抽样corpus，不作全域或硬件全agree PASS。全部任务与controller退出，无未确认执行／剩余进程组。[实现、全部计数、曲线和命令](../agents/fuzz_strategy_20261112/exp/ablation/result-mutweights.md)。
- 2026-11-19 调度器会话节点分配：父仓基线 `f192839d`，Isla 夹具 `c652949e`，Python 3.13.9。本机临时目录执行 `python3 -m pytest scheduler/tests -q`，332 项及 198 个子测试通过（558.45 秒）。交付在 `feat/scheduler-sessions-20261119`。 [命令和范围](../agents/scheduler_sessions_20261119/result.md)

- 2026-11-16 scheduler 节点白名单：基线 `8d56be9d`、功能提交 `a14ed548`、Python 3.13.9；先验证旧实现失败，最终13项新增及相关回归共74项通过（9.729秒），仅本地临时夹具、未执行真实SSH／isarch。只审本次diff，无未关闭问题；已合入master并删除临时树／分支。共享daemon未重启，功能下次重启生效。[命令、范围与证据](../agents/fuzz_strategy_20261112/exp/sched-nodepin/result.md)。

**新版33项复跑（2026-11-14起，被其他会话取消／验收未完成）**：4c3557c4／各线原IR；0通过、17失败、0超时、0未知；7中断、9未运行，0待终态。默认32GiB、内外120m；fflags仅移除新版拒绝的旧lazy_region_conditions，以r2补排。[逐项结果与证据](../agents/pathmerge_remote_20261110/newbin-4c3557c4-report.md)；剩余16项于22:31被其他会话reload CLI取消，是否恢复须澄清。


## 2026-11-14：通用合并合流与第3d结果同步

Isla `isarch@4c3557c4`，候选58ba6f97合入原主线c3e5ab71后逐块解决10件文件冲突，保留主线原语优化。独立target中 `cargo fmt --all --check`、测试程序编译、111项不同定向测试及 `cargo build --release --features smt-thread-interrupt -j 8` 通过，测试原有5项忽略；23项global_state_tests包含在94项区域测试内。测试编译98.685秒，区域组106.983秒，release234.431秒，没有重跑长实验。范围、命令、处理方式见[合并报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-3-result.md)。

另同步合流前冻结候选的第3d历史实测：3c LOAD2759.081秒（45.98分钟，4090）／STORE1028.869秒（17.15分钟，preston）均complete，错误／超时／未完成0，各3/3新代表judge通过；3a LOAD本机5822.697秒触发32GiB RSS保护、143退出、无DAG，STORE本机5024.726秒complete。不同节点不算纯版本加速比；3a STORE交叉judge1503.198秒外限未完成，不能签跨版本全域等价。本轮没有把该历史实验转署为合流后性能PASS。原工作树与3e使用的二进制保留，未push。

## 2026-11-14：fflags R7收尾／R10手工续验（进行中）

冻结R7/原IR、T32/default/path-merging、SMT60/外限7200。主协调67队列已含相同R7六回归714旧样本和五目标；本线独立b在WAITING8、实际0项时受控退出（controller0、预约0），避免重复。共享18浮点为当前基线binary/IR，不能冒签R7；观察器只读inotify完成事件。当前基线为原语＋整数向量源码，16文件三方准备无冲突，兼容独审无致命；真实基线/CURRENT未改。首项VCPOP本机1208.694秒/采样6.006GiB完整34条/34路径，34旧样本全过；合并16407/16403、fork137与R9结构一致；累计34/714，其余及五目标待验。资源采用新RSS/scope及10GiB，旧40/20GiB门废止。[报告](../agents/pathmerge_remote_20261110/fflags-isla-report.md)。

用户切换手工占位运行后，R10旧等待项取消、实际启动0。R10本地28定向／940库／原缺IR七／fmt／release／限定独审已过；4090唯一实跑VCPOP、本机另跑VMTYPE，重验714，尚无R10整项结果。用户最新内存停止线为available<2GiB；不再使用旧80%或32GiB门，不改共享任务。

R10本轮六回归全部完整，714/714旧输入全接纳且后态一致。VCPOP/4090 1896.997秒/34条，VMT/本机630.428秒/645条，F_BIN/4090 134.687秒/24条，F_UN117.297秒/18条，FLI75.559秒/16条，VSET70.572秒/3条；完整summary无错误/超时/未完成/遗漏。按用户最新规则五目标append现有daemon，尚未取得其实际运行结果；原IR/default/SMT60/T32/120m与atomic不变，不改CURRENT。

R10本轮收尾：daemon实际仅派RFW/4090，末次约695秒、RSS观测至少40.902GiB、error_count0，随后SSH banner超时；单job取消后返回UNKNOWN125/退出未确认。daemon按基础设施策略自行结束，另四目标实际0项；五目标验收仍0/5，不能据714回归通过并入。未确认监督3786614/isarch3786618是否退出，不重放；完整证据及资源底线执行缺口见原报告。

## 2026-11-13—14：seg／整寄存器修复验证（实测结束，未达标）

**最终结论：R15九项均完整给满2h后外限未完成，0/9 PASS；error_count均0但无完整summary。** 最后一项VLSSEGTYPE7200.576秒。R16单VSRE也7200.205秒未完成，默认值已恢复R15／8192，产物保留。PMA打印、通用幂除法、标签域及共享End死亡槽等改动通过919库及实际IR检查；真实VLX的union_payload拒绝已消失，整体性能仍未解决。两主控／等待器／观察器全部退出，预约0、无剩余进程组、无owner_release_pending。未提交／推送／改gitlink。[最终逐项表、补丁和退出证据](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

以下保留各阶段原记录；其中“在途”“当前”仅对应当时状态，完整阶段报告已归档至[历史记录](../agents/pathmerge_remote_20261110/seg-fix-history.md)。


独立Isla31a36d2f＋round9继承状态，模型cbb4766f＋round2冻结源码及两处等价改写；未合入。R2四项各满2h未完成；R7九项T16及五项T4均RSS32GiB终止。R8 VSRETYPE在preston／T16完整5108.277秒／3194条，全部错误、超时及未完成0，只签旧R8。R9 VLXSEGTYPE满7200.939秒未完成／error_count0。R11和R12 VSRE分别在2216.922和1372.306秒出现实际60秒CheckSatAssuming超时，error_count1、无summary；其他store未派发。

R11库915通过／8忽略、实际数组35、终值过滤1、真实IR静态1及fmt／release／补丁检查通过；不能替代目标验收。R12严格IR生成502.677秒、nf对齐完整128组合等价；MRET 9.349秒完整2条，旧4输入全接纳且后态一致；VLRE在4090满7201.459秒外限未完成、error0／无summary。R13标签域等价区间编码已实现：917库／8忽略、数组35及终值1通过，fmt／自审／补丁检查通过，release通过（88.947秒），store首次提交owner竞争确认未执行后回到等待、load在4090实际完成MRET13.206秒／2条及旧4输入全过，VLX实际满7201.049秒未完成／error0／无summary，目标未达标；VLRE也满7201.458秒外限未完成／error0／无summary，R13 VSRE也满7200.566秒外限未完成／error0／无summary；R14出口死亡局部槽已由红灯转绿，919库／8忽略及附带通过，fmt／补丁检查／自审通过、release通过（62.606秒），R14在4090实际通过MRET11.192秒／2条及旧4输入全过，VLX在途、store在preston实际运行VSRE。原生scheduler热队列／T16／default／path-merging，内外120m、不限执行次数，无所有禁止绕过。[逐项结果与来源](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

R14实际修订：VLX满7201.283秒未完成／error0，仍888次union_payload拒绝；真实IR两臂共用End，R14只识别虚拟出口，不能宣称真实拒绝已消除。R15共用End小IR红灯已确认，补齐该边界的实现和验证进行中。R14 VLRE／VSRE原次继续，其余未派发已撤下。

R15共用End修订：919库／9忽略、全部附带／缓存／文档、冻结IR静态1、release67.263秒、fmt／自审及完整26文件补丁apply-check通过。正式IR确认147→254 End且zz419已判死；未执行clause，不签收性能。新九项closed热队列等节点，R14 VLRE／VSRE原次仍在途。

R14 VSRE实际也满7200.615秒未完成／error0／无summary；R15 VSRE在preston实际运行（remote-r15-store-available-1），R14 VLRE原次继续／R15 load等待。

R14 VLRE也满7201.459秒外限未完成／error0／无summary，R14三项真实执行均未达标，其余未派发；R15 load已提交4090（remote-r15-load-available-1）待启动确认，R15 VSRE原次继续。

R15实际：VSRE在preston满7200.376秒外限未完成／error0／无summary，末次3980次合并拒绝全部step_budget；未放大预算。其余store按原队列接续；load实际通过MRET8.535秒／2条、旧4输入全过，VLX在途。R15仍0/9。

R15 VLX也满7201.069秒未完成／error0／无summary；末次union_payload拒绝已消失，剩step_budget320／state_effect64／retry_operand64。只确认对应合并障碍已消除，整体未达标；其余目标按原队列继续。

R15 VSSEG满7200.253秒外限未完成／error0／无summary；已有三项实际结果均未达标，剩余六项目标按原队列继续。

R16准备独立放宽单次合并推演预算8192→65536，普通执行、输入和原R15队列不变。长直线纯IR回归旧版真实红灯，新版920库／9忽略及附带、缓存、文档、release71.364秒、fmt／补丁apply-check／自审通过；MRET旧4输入检查＋单VSRE已追加在所有R15 store之后，priority=-1、独立ID／binary／cwd，尚未实际运行，不改署R15结果。

2026-11-14续验：R15 VLRE满7200.714秒外限未完成／error0／无summary；当前实跑4/9均外限失败，0 PASS，余5项保持原队列。R16单代表仍在所有R15 store之后等待，未运行。

2026-11-14续验：R15 VSSSEG满7200.240秒外限未完成／error0／无summary；已有5项目标实际结束均未达标，余4项原队列继续。R16仍排在全部R15 store之后，尚未实际运行。

2026-11-14续验：R15 VLSEG满7200.571秒外限未完成／error0／无summary；当前6项结束均未达标，余VLSEGFF／VLSSEG／VSXSEG完整原次继续。R16仍排在最后R15 store之后。

2026-11-14续验：R15 VSXSEG满7200.565秒外限未完成／error0／无summary；四store全部结束，R15共7项均未达标，load余VLSEGFF／VLSSEG继续。原store队列接续R16 MRET旧4输入检查及单VSRE对照，尚未取得其结果。

2026-11-14 R16实际启动：同一preston队列在全部R15 store结束后，MRET2.713秒完整2条、旧4输入全部接纳且后态一致；VSRETYPE接续原次2h，尚未取得目标结果，不改署R15。

2026-11-14续验：R15 VLSEGFF满7200.744秒外限未完成／error0／无summary，8/9实际结束均未达标；最后VLSSEG原次接续，R16 VSRE仍在途。

2026-11-14 R16实际：VSRE满7200.205秒外限未完成／error0／无summary；末次544拒绝全step_budget、fork1054，仍未达标。工作源码已精确恢复R15默认8192，R16产物归档；fmt／R15补丁reverse check通过，冻结919库结果复用，未重复测试。store主控结束，R15最后VLSSEG继续原次2h。

## 2026-11-13：fflags 条件延迟候选 R3–R6收尾、R7接续（未并入）

独立R3修复安全区出口不可达Poison（完整前缀SAT），恢复lazy拒绝后的普通合并，按callee实际路径准入；再去除断言检查块编号向后Goto的循环误判，保留CFG回边门及共享推演预算。TDD真实red转green；fmt/release通过，库920通过/7忽略，顶层仍仅原缺IR七失败，限定独审未发现致命问题。

R9原IR、default/path-merging/T32、默认60秒SMT/7200秒外限，同一4090完成F_BIN 314.638秒/44条、F_UN 433.107秒/34条、FLI_S 85.109秒/31条，无执行错误，32旧样本全部接纳且后态一致。但真实快照证实523根区域仍被具体eq_string漏列挡住。R4已针对双具体字符串补通用准入，red真实4查询对1，库922通过/顶层仅原缺IR7，fmt/release及限定独审通过。

停止已知覆盖不足的R3剩余验证：VMTYPE 3205.868秒主动取消、RSS9.362GiB，非超时或PASS；余下样本和五目标未验。R3控制器/事件订阅退出、预约0。R4另完成F_BIN216.590秒44条、F_UN207.526秒33条、FLI87.218秒31条，32样本全过且FP快照中共同拒绝消失；VM2433.969秒主动取消、非超时。R5再省去具体条件无用CFG分析，TDD/库923/顶层原缺IR7/fmt/release/独审通过，4090无实际启动后改由preston唯一实测，最终五项完成680/714样本全过；VCPOP1785.504秒/RSS32.153GiB触既有保护，34样本未验、五目标未启动。R5收尾预约0，R6恢复普通位判断的R9流程，仅选择复杂条件，真实red/19定向及成本单测、库926/顶层原缺IR7/fmt/release/独审通过，preston已准入先VCPOP再完整714及五目标，尚未性能验收。R6仍有分叉膨胀，VCPOP2323.685秒因节点可用内存低于20GiB受控停止、峰值RSS16.631GiB，非2h/SMT超时，预约0；未验714或五目标。R7两条实际red转green，库928/7忽略、顶层原缺IR七/fmt/release/限定独审通过；仅依赖FP时延迟、Candidate与Active隔离，remote01/02/03均预检owner冲突、实际attempt不存在；第三入口原生等待7200秒仍125，R7零实际isarch，714及五目标均未验，不能签PASS/建议并入。两节点最后仍有其他owner；自有入口/观察器退出、预约0、未确认attempt为空，按持续资源阻塞收尾。SMT60秒/单项外限7200秒/资源门均不改。未改集成R9、冻结run、模型或主队列。[逐轮数据与证据](../agents/pathmerge_remote_20261110/fflags-isla-report.md)。


## 2026-11-12：第78轮用户授权2h批量提前停止

冻结round9＋atomic／原IR及vstart配置／default／T32／外部7200秒，62项初始范围在实际收取16项后全停：VFUNARY1本机288.065秒后在fdext_regs.sail523:6–523:23报CheckSatAssuming内部60秒超时（operation wall60.809秒），error_count1，143为错误后监督取消。其余15取消（12未启动、3无独立错误），46未派发，新增确认0，仍284/347。没有clause跑满7200秒，不是“2h仍超时”的验证结论。

开跑前7项数量／状态及53旧行为回归通过。两周期常驻terra只读检查随本轮停止收尾；采样RSS最高11.46GiB、资源未触线，冻结输入及调度规则保持。当前63未确认：36历史timeout＋25取消＋2error；known-slow一致，STOP保留，修复与接续交Claude。[错误、适用版本、名单与证据](../agents/pathmerge_remote_20261110/round78-monitor-results.md)。


## 2026-11-12：第78轮2h批量开跑前语义回归与启动

冻结round9＋atomic／同IR与vstart配置／default／T32，ADDIW、C_LD、JALR、FLI_S、VSETVLI、F_BIN_RM_TYPE_S、CSRReg的数量／状态与第77轮一致，53旧具体行为全接纳且后态一致；入口和controller均exit0。本轮只读监控30分钟门槛／CPU差分／RSS及身份保护五项测试真实red后green通过，无Rust源码变更。

用户明确授权当前47超时＋15取消共62项各7200秒，排除RFWVVTYPE，不重跑284确认；原1699秒依据已备份。本机2＋4090为1＋preston1已开跑，driver PPID1、独立SID及三节点atomic maps通过；主会话常驻，不在启动后退出。整批结果尚未完成。[范围、授权、排序、证书和监控](../agents/pathmerge_remote_20261110/round78-deployment.md)。


## 2026-11-12：第77轮常驻监控收尾（未通过全量目标）

round9＋atomic／default／T32／原IR及vstart配置／1699秒外限：VCPOP_V在preston finished/34、520.583秒，NVTYPE在preston finished/40、647.610秒，MVXTYPE在本机finished/476、1477.794秒，确认281→284/347。RFWVVTYPE本机91.520秒后在fdext_regs.sail523:2–527:3报CheckSatAssuming内部60秒超时（operation wall62.667秒），触发全停；143为监督取消码。本轮另2纯墙钟超时、15取消，45未派发，不能算全量PASS。

4周期只读terra检查完成，driver已退出、三节点isarch0；未改运行输入、未重跑。采样RSS最高10.15GiB，无资源触线记录。剩余63项，known-slow的deferred一致；保留STOP交Claude。两个本轮纯超时的拒绝合计retry_operand27、state_effect24、step_budget18，has_back_edge和incompatible_state均0；不把45项旧版超时证据当作round9结论。[错误、分组、逐周期日志与适用版本](../agents/pathmerge_remote_20261110/round77-monitor-results.md)。


## 2026-11-12：round9＋atomic七项回归与第77轮启动验收

round9（round7源码＋通用除法降宽，不含第八轮General入口）／原IR与vstart配置／冻结atomic／default／T32：本轮7项用例数及状态与round7一致，53个旧具体行为全接纳且后态一致（CSR代表8、F32全24），scheduler与controller均exit0。本轮不改Rust，完整源码测试及独审由循环专题交付。专题同节点T32 MVXTYPE在1132.582269秒完整476条，按授权仅作外限校准，derive得1699秒；不增加主确认数，MVXTYPE仍重跑。

第76轮新增NITYPE后281/347，其余50超时、15取消、1已修错误；第77轮66项已在本机2＋4090为1＋preston1启动。三节点maps均加载候选atomic，driver PPID1、独立SID及调度进程脱离通过，目前无新problem／STOP。32GiB每任务RSS及磁盘保护保持，General候选因约208.2GiB峰值不采用。整批结果尚未收尾。[采用、清单、证书和重启](../agents/pathmerge_remote_20261110/round77-deployment.md)。


## 2026-11-12：round7＋atomic七项回归与第76轮启动验收

采用独审isarch-integration-round7，原round2 IR、vstart修正配置和冻结atomic库不变。ADDIW、C_LD、JALR、FLI_S、VSETVLI、F_BIN_RM_TYPE_S、CSRReg的用例数／状态与第74轮一致，53旧行为全接纳且后态一致（CSR代表8、F32全24），入口及controller退出0。本机T32、无额外样本检查的VCTZ_V完整finished/34、399.115445秒；既有derive按同节点历史最长保留762.883646秒，外限重算仍1145秒。

第75轮仅F_MADD_TYPE_D新增确认到280/347，67项纯超时；第76轮已采用round7重跑这67项。三节点2＋1＋1、实际maps均加载候选库；driver PPID1及三层独立SID通过，未见problem／STOP。仅开跑前与启动验收通过，整批结果待收尾。本轮未改Rust／IR／配置，不重复编译或完整测试。[采用、证书与启动证据](../agents/pathmerge_remote_20261110/round76-deployment.md)。


## 2026-11-11：atomic Z3 隔离部署与七项语义回归

冻结isarch-vstart-domain／round2 IR／vstart域修正配置／default／T32，仅换已独审的z3-lock-20261111候选库。第74轮ADDIW、C_LD、JALR、FLI_S、VSETVLI、F_BIN_RM_TYPE_S、CSRReg用例数和状态与官方库一致，53个旧具体行为均接纳且后态一致（CSR代表8项）；调度器和主控均退出0。驱动显式重跑待修项TDD真实失败后14项测试通过，无Rust源码变更。

第73轮45项全部收尾，279/347；剩余53超时待修＋15原已知慢，第75轮已全部入队。三节点2＋1＋1实际maps确认候选库，主控与调度独立会话；外限以本机T32最长762.883646秒×1.5重算1145秒。仅启动验收通过，未宣称68项整批通过。[证书与运行记录](../agents/pathmerge_remote_20261110/status.md)。


## 2026-11-10：三节点直接求解与工具路径惰性解析

独立集成树31a36d2f加未提交修复，官方Z3 5.4.0 d6c9b4fbb，IR为pathmerge-ir-20261110-round2（Sail 0.20.1、模型cbb4766f加来源快照）。新isarch-lazy-tools在4090系统PATH无汇编器、仅缓存二进制／loader／Z3／IR／配置时，C_ADD退出0、finished/1。三节点7项代表回归状态和用例数一致，29旧样本全接纳且后态一致；AMO另18旧合法样本全接纳。未回传大产物。

scheduler97项通过；cargo fmt、isla-lib854单元／集成／3文档、axiomatic14项及sandbox编译通过；顶层233通过／仍仅原7个缺IR失败，无新增失败。全347项未通过：共享实测当前94项确认，FCVT_S_BF16数量变化待语义复验，STOP保留。命令、版本边界和证据见[专题状态](../agents/pathmerge_remote_20261110/status.md)、[调用点](../agents/pathmerge_remote_20261110/tool-paths.md)及[scheduler结果](../scheduler/RESULTS.md)。


## 2026-11-10 第二轮补跑规则验证（准备验证）

按用户追加授权，主轮保持运行，新增独立等待脚本。环境错误按原 tactic 补跑一次，主轮 error 且含 `zext_decode 译码回环返回非具体值: Poison` 改 default 补跑一次，其他错误、partial、两小时超时不补跑。`/usr/bin/python3 -B -m unittest -v test_second_round.py` 在实验目录运行，5/5 通过，验证名单选择、双原因时 default 优先、第二轮结果优先、待补跑标注及主轮收尾门槛。没有额外启动 isarch，未获得第二轮功能或性能结论。

冻结二进制源码与提交 daf61c04 一致的补记由 Claude 提供，README 已引用 binary-commit-note.json，不重编。第二轮运行状态和名单见 [专题状态](../agents/pathmerge_cache_all_clauses_20261110/status.md)。

## 2026-11-10 路径合并与双格式缓存实测（冒烟有结论，全量运行中）

冻结缓存工作树现有 release：feat/isarch-path-cache@a38c5e02 加未提交实现，原样复制到实验目录 bin/isarch；只读使用旧全量 rv64d.ir 和冻结的三份 ISA 配置。新范围严格限于用户提供的 221 项。实际参数为 `--path-merging -T 32 --timeout 120m --smt-timeout 1m --path-cache-write <dir> --path-cache-format both solve-state --clause=<name>`，外层 `timeout --signal=TERM --kill-after=10s 120m`，两路并发。命令、环境、配置和默认加载行为四项均核实无 execution limit 预算。

ORCB：41.43s，1 条缓存路径，JSON 数据 577585 字节、bin 37715 字节，峰值 442052 KiB。RORI：5.04s，1 条缓存路径，JSON 数据 385227 字节、bin 30660 字节，峰值 324640 KiB。两项双格式文件、manifest、批次号和 JSON 实际条目数核对通过，sampled-paths=0。两项求解均因译码回环 Poison 退出错误，manifest 标 partial，正式 outcome 为 error；只有缓存写出检查通过，不是完整探索 PASS。无缓存读回认证结论。

首次全量启动命令结束时隔离会话退出，FWVFTYPE、FWVTYPE 只有约 4 秒末次心跳，锁已释放。两项记为运行环境 error，退出码、峰值内存未知，不重试。随后保留持续工具会话承载 setsid nohup driver，继续其余项；已核实跨调用心跳更新和锁存活。全量结果待运行结束。无 Git 写操作，旧 126 项不重跑。

[专题状态](../agents/pathmerge_cache_all_clauses_20261110/status.md)、[命令及记录口径](../.worktree/pathmerge-cache-all-20261110/README.md)、[冒烟数据](../.worktree/pathmerge-cache-all-20261110/smoke.json)、[逐项结果](../.worktree/pathmerge-cache-all-20261110/results.jsonl)、[实时进度](../.worktree/pathmerge-cache-all-20261110/progress.json)。

## 2026-11-03 Sv39 局部线性化与笛卡尔积后处理 A/B 对照实测（限定验证）

在 `.worktree/mmu-symbolic-experiment/` 下建立三组端到端对照实验（执行器 `isla/.worktrees/memory-consistency/target/release/isarch`，单线程 `-T 1`，60秒硬时限，指令 `0x0000b103` `ld x2, 0(x1)`，全符号页表与 SMT Array 内存）。结果存入 `exp-ab-comparison/comparison_report.json`。
- **Group A (基线: 原生直接分叉)**：探索 179 条路径（123 废弃 Fault，56 冗余 Success，浅层 L2 偏斜）；Z3 检查 89,017 次（耗时 46.33s）；首条命中 9.14s；60.07s 超时终止 (exit=124)。
- **Group B (局部线性化: zpte_is_non_leaf / zpte_is_invalid 数据流压平)**：探索路径 105 条（下降 41.3%）；Z3 检查 36,314 次（下降 59.2%，耗时 23.67s）；成功遍历至 Level 1 (2MiB) 与 Level 0 (4KiB) 全部 3 级结构模板；因剩余权限和更新分支存在，60.07s 依然超时；首条命中 16.96s（AST 深度微增）。
- **Group C (线性化 + 笛卡尔积后处理)**：在 Group B 吐出的 3 级结构模板上，后端对 3 权限 × 2 特权 × 2 状态展开 36 种微架构用例。Z3 批量求解 36 个用例耗时 **70.36 毫秒（平均 0.452 毫秒/例）**，36/36 **100% 通过 Sv39 架构合法性独立验证**。
- **边界结论**：方案证实了“前端压平对称微观分支降低 59% 算力开销 + 后端毫秒级笛卡尔积批量产出高精纯微架构黄金用例”的有效性；但线性化无法单靠两个函数消灭超时，且笛卡尔积仅能扩增数据流，不能替代未走到的控制流异常分支探索。


## 2026-10-22 语义约束变异 E1 生成侧 pilot（限定观察）

干净 witness-pure@2fefa72，自带IR6fc39efd、FD配置01229f5f、既有二进制0baf7eb0；未重编，不新增二进制来源证明。执行 `python agents/semantic_mutation_fuzzing/pilot.py --output .tmp/semantic-mutation-pilot-20261022-r2`，两个目标／开关各三次、单worker，共12次退出0、168条记录，约34.76秒；开启seed1234/4321/20261022。VFMVFS的vl并集5→13、仅Retire1→5，中位命令耗时3.971→4.373秒；VSETIVLI的vl并集1→8，1.567→1.668秒。全部重复中各目标verdict直方图保持。仅证明输出共同字段值域扩大：旧off省略大量寄存器字段、on增加导出，完整JSON去重不可直接比较；VSETIVLI覆盖旧vl，旧值变化不证明有效硬件探索。日志旧兼容警告仍在，无DUT／分支覆盖／检错PASS。首次分析器假定源寄存器字段存在而失败，保留失败目录，修正后重跑12次。原始JSON／日志／命令与哈希、独立复算脚本见 [结果](../agents/semantic_mutation_fuzzing/pilot-results.md)；后续 [E0–E7矩阵](../agents/semantic_mutation_fuzzing/experiments.md)。

## 2026-10-22 Sail-RISC-V内存／通用浮点分支重组（限定验证）

以4f2ac293为共同基线，新内存分支1fa93117共2提交，通用＋浮点分支18389a89共4通用＋10浮点提交，通用末端0de6edd1；每个精确中间暂存tree分别执行普通／SYMBOLIC全模型严格检查，最终32次退出0，工具为已记录补丁版Sail0.20.1。后者完整tree6fafcbc4逐字等于原3ea3cbaf，151路径及配套测试保留；内存只改变4个V模型文件。初次通用链遗漏两份VPR测试被最终树核对检出，补入第02通用提交后重新做14层28次检查，初次提交和日志保留、不作为完成交付。两新worktree干净，原索引字节／两层补丁／旧分支／工作树及父gitlink和根仓版本指针保持，未push；来源空白问题、补丁工具链和旧fixture限制保留，未生成IR或新增数值／C++／全指令／硬件PASS。[交付](../agents/sail_riscv_commit_review/topics-20261022.md)、[命令/tree/日志](../agents/sail_riscv_commit_review/topics-20261022/commits.json)、[最终核账](../agents/sail_riscv_commit_review/topics-20261022/final-audit.json)。

## 2026-10-21 Sail-RISC-V独立代码审阅与定向复核

受审4f2ac293至3ea3cbaf，独立subagent直接复核源码并新增证据：标准Sail0.20.1的最小C++探针退出1（缺float_rounding_mode lowering），补丁版同输入退出0；合法性fixture、旧比较还原及向量helper类型检查分别失败，旧问题仍在。候选1011路径与既有final-source逐字相等，复用其普通C++库新编调用器，18算术包装×5RM的180000随机及524880边界调用（含重复）结果位／SoftFloat flags全部相等。仅列定普通C++包装，不证明独立数值算法、其余49包装、SYMBOLIC／向量／硬件；本轮未重新生成或完整编译模型。未发现新确证数值／最终状态回归，生产源码保留；报告与小型证据随根仓float@3bb9e8d提交。[报告、命令、哈希与失败日志](../agents/sail_riscv_commit_review/independent-review-20261021.md)。

## 2026-10-21 根仓float／memory版本核查

根仓float@754ca8e与memory@8b24dc8均从a85d6df建立，组件映射见 [版本说明](../specs/topic-versions.md)。在 `.worktree/runner-float`、`.worktree/runner-memory` 分别执行 `./init.sh --submodules-only`，均退出0；两套manifest／gitlink／实际子仓HEAD／origin／默认IR哈希一致，根工作树均干净。原master与两原子仓HEAD、索引条目、暂存补丁及子仓未暂存补丁保持。仅版本核查通过，无构建／联合求解／硬件PASS；float源码／IR尚待精确重生验证。HTTPS远端查询仍TLS EOF退出128，未push、未验线上可获取。[完整命令与哈希](../agents/branch_merge_review/root-sync-validation.json)。

## 2026-10-19 Sail-RISC-V 按model功能重组（限定验证）

从4f2ac293新建 `feat/sail-riscv-by-category-20261019@3ea3cbaf`，23原提交重组为11个模型功能提交＋1个忽略规则提交。11个精确模型中间tree各做普通/SYMBOLIC严格类型检查，共22次退出0；初次冷缓存两检查主动中断-15后用同工具链缓存重跑，未记旧尝试PASS。最终完整tree `6fafcbc406156ee275bcf301e6db1743eb417a0f` 与755fea6e相等，151路径完整保留。两旧工作树的HEAD/分支/索引字节/两层补丁/文件、全部旧分支及父gitlink保持，新worktree干净。原有空白问题保留；本轮未生成IR或执行数值/C++/全指令/硬件测试，历史证据不外推到新中间tree。[完整交付](../agents/sail_riscv_commit_review/commits-by-category-20261019.md)、[每层命令和tree](../agents/sail_riscv_commit_review/regroup-20261019/commits.json)、[最终核对](../agents/sail_riscv_commit_review/regroup-20261019/final-audit.json)。

## 2026-10-18 FLI/BF16 上游修复PR（限定PASS／已发布）

官方e5acebb0上修复提交 `fbacdfff8257346b144b54b4fa2a6d45a97d2eef` 已发布 [#2030](https://github.com/riscv/sail-riscv/pull/2030)。独立官方Sail0.20.3全模型严格类型检查退出0（标准库unused request警告）；实际映射和两个原生测试函数在定向C/C++运行通过，104条文本和LLVM22.1.8编码匹配、32常量往返通过；GNU2.45.50四种hex float在H/S/D共12条保留索引；恢复旧FLI/BF16映射的两个对照均触发断言。格式/拼写通过，DCO线上SUCCESS。旧编译器及初版测试依赖失败经更换工具链/补齐依赖后复验；完整CMake/CTest、架构执行/IR/硬件及其他CI未验，原子仓/索引/gitlink保持。[完整范围](../agents/sail_riscv_commit_review/pr-1a135b24-20261018.md)、[精确源码/命令/提交/线上记录](../agents/sail_riscv_commit_review/pr-1a135b24-20261018.json)。

## 2026-10-18 1a135b24 最新上游汇编对照（限定PASS／上游缺陷复现）

联网获取官方 `master@e5acebb04ff573e93203596486b831a5974117c3`，从实际源码抽取FLI.H/S/D各32项及四条BF16指令各两种mask。Sail0.20.1严格小模型成功打印104条，上游文本匹配0/104且LLVM22.1.8全部拒绝；仅在临时clone应用1a135b24的三模型补丁后，104文本/编码及32常量映射往返通过。GNU as2.45.50另对实际 `fli.s f16, 0x10` 生成f01c8853（16.0），修复文本1.0生成f0180853。临时clone已恢复干净，原子仓源码/索引/HEAD及gitlink保留。未验完整模型、IR、数值执行或硬件，未发布issue。[复现报告](../agents/sail_riscv_commit_review/upstream-1a135b24-20261018.md)、[版本/命令/摘要/哈希](../agents/sail_riscv_commit_review/upstream-1a135b24-20261018.json)。

## 2026-10-18 FLI 四个二次幂常量文本（限定PASS）

四个常量的普通十进制/科学计数文本用Fraction精确核对，对每项三种写法（另含 `0x1p-16`/`0x1p-15`/`0x1p-8`/`0x1p-7`）分别运行GNU as2.45.50.20251209与LLVM MC22.1.8，共24次FLI.S汇编全部成功且机器码保留索引2/3/4/5。完整命令/输出/编码见 [机器记录](../agents/sail_riscv_commit_review/fli-literals-20261018.json)。未验FLI.H/D、数值执行或硬件，未修改生产映射；解释见 [补充复核](../agents/sail_riscv_commit_review/fli-syntax-20261017.md#2026-10-18-四个小常量的可读写法)。

## 2026-10-17 FLI GNU / LLVM 独立汇编复核（限定PASS）

GCC14.2、GNU as2.45.50.20251209及2.46、LLVM MC/Clang22.1.8各测试 `fli.s f0, 0x10`、`1.0`、`16.0`，共15次。GNU接受0x10但生成 `f01c8053`（索引25/16.0）；LLVM拒绝0x10且退出1。1.0全部生成 `f0180053`（索引16），16.0全部生成 `f01c8053`。所有返回值/诊断/编码符合工具差异预期，官方GNU手册和LLVM22解析器已核。没有执行Sail/IR/硬件，不改模型/索引/gitlink；历史104项LLVM回归不外推GNU语法。详见 [复核](../agents/sail_riscv_commit_review/fli-syntax-20261017.md)和 [15次完整命令/输出](../agents/sail_riscv_commit_review/fli-syntax-20261017.json)。

## 2026-10-16 Sail-RISC-V 实际提交整理（限定验证）

受测23层源码各绑定实际Git tree，分支 `feat/sail-riscv-review-20261016@cfde70ec`。21个模型层各做普通/SYMBOLIC严格类型检查，共42次通过；新增测试入口语法检查通过。精确C02汇编104文本/LLVM编码及32FLI往返通过，C05八组RV32/RV64 F/Zfinx flags状态方程通过。最终独立源码快照逐文件等于commit tree，使用既有补丁版Sail 0.20.1、离线核验依赖、Ninja Release并行4完整构建模拟器通过（587.89秒）；新编译RV64 BF16 nan_boxing/wma_flags两项CTest通过。最终新生成共享类型IR的32个flags位序及三格式分类、E/non-E AMO布局证明、move/merge14项探针通过；四项lane源码结构检查通过。

vector helper新旧探针退出1：旧对照生成器将当前min/max包装内调用替换为不存在的 `old_fp_min_pure`，属于保留的fixture结构失配，未记生产语义FAIL/PASS。原合法性fixture、纯比较恢复、minmax双体及旧cpp符号期待仍有历史版本限制，本轮未全部重跑。完整IR/全指令/数值/硬件与逐层C++构建未验；空白检查保留EOF及冻结patch原字节。最终tree `6fafcbc406156ee275bcf301e6db1743eb417a0f`与原索引排除12pyc后一致，原工作区/索引字节/补丁/文件不变，新worktree干净。完整命令、版本、源码/产物/日志hash见 [交付](../agents/sail_riscv_commit_review/commits-20261016.md)及 [validation.json](../agents/sail_riscv_commit_review/split-20261016/validation.json)。

## 2026-10-14 Sail-RISC-V 提交审阅有限复验

受测 `sail-riscv@4f2ac293` 加完整原暂存内容（binary diff SHA-256 `47ce7fb311f727f6ff976a40206b7eeb448ca8876f8e700a98eb52a67fc86b69`）。当前源码汇编检查104文本/LLVM编码和32FLI往返PASS；vector lane/unary/move及BF16四项源码结构检查退出0。合法性fixture与纯比较旧快照恢复退出1；minmax校验在HEAD控制快照下因当前无旧双体结构退出1（不作历史语义对照）。workaround坐标检查退出1，另有非严格IR基准哈希warning；暂存diff空白检查退出2。命令、输出摘要与源哈希见[检查证据](../agents/sail_riscv_commit_review/checks.json)，范围与解释见[报告](../agents/sail_riscv_commit_review/report.md)。无精确中间候选构建、全模型类型/数值/求解或硬件验收；未改变子仓原索引或源码。

## 2026-10-08 两分支试合并核对（意图一致／候选限定 PASS）

以`7b7337b`为共同基线，`09fe582`＋`be1296b`在`.worktree/isla-merge-check-20261008`试合并，float.rs／exec.rs两处冲突按新浮点原语及编码可行checkpoint内偏好解决。候选tree=`54fb4e8e26bcf654dc182a470f604439a1380028`；与原最终工作区986同／15异／新增14／无缺失，包含实际通用与IR修复，文件树及部分实际行为不同。用户随后澄清“等价”指代码意图及预期效果、允许bug fix；按此口径一致。前轮“不等价”结论采用文件树／精确行为标准，与用户本意不同，保留此说明以区分结论口径。

候选93库＋25bin、浮点原语10、MixedBits／模型物化集成8＋2＋2＋3、默认编译及fmt通过；offline、j8、feature itrace/smt-thread-interrupt、测试单线程，命令见[核对记录](../agents/float_support_review/merge-check-20261008.md)。原HEAD／分支引用／索引条目／两层binary patch／1001源码哈希保留。未提交合并、未移动生产分支、未make solve／全量／硬件。

## 2026-10-08 仅浮点修复提交（限定PASS）

`feat/float-only-20261008@be1296b`，`5ceb3ad`＋`be1296b`均按fix(scope)格式；补齐4旧IR缺体helper并恢复5IR快速FPR getter/setter副作用，RV32 SD31。最终1615个独立SoftFloat向量、180状态＋20隔离guard、BF16六例、legacy35、原语10、isla68＋bin25（跳1个既有失败）、默认编译/fmt与2装配负例通过。四份RV64同60/50/20秒T1 make均退出0、MRET4／FLEQ.S16gen，默认另BF1639／FLI.S32；旧V256 FLEQ.S0→16，全部有编码。普通helper和状态组件逐字可重装配，独审通过。

原d012已由aea104c8默认IR替代；165件冻结源严格生成FD提供方退出0／516.72s，再组件装配，未将当前Sail工作树冒充源链。原isla HEAD／索引／两层补丁未变、受审分支干净；未push、全77、公共RV32入口或硬件。其他旧IR的BF16历史execute与v512实际256仍保留。[交付与版本／命令／证据](../agents/float_only_review/fix.md)。


## 2026-10-08 通用复审第二轮修复（限定 PASS）

精确`09fe582`（4b141eb＋三个fix）：库89＋bin25、组合93＋25、集成8＋2＋2＋3、executor88、默认编译和fmt通过。有效红灯后修复拼接访存／具化、断言转换后压缩编码接续、编码可行替代前态及错误退出；独审补充的assembly拒绝仅跳过当前编码亦有红绿回归。精确和组合的V128/V256实际make solve各退出0，MRET4、ITYPE32、SRET6、VSETIVLI12，全部VSETIVLI前态VS非零及vr0前后位宽核对通过；C_ADDI1 ExecuteAs单列，不当退休或完整重放证明。不同V128 IR各自验收，不作跨IR等价宣称。目标分支已接入，原工作树与浮点剩余保留；未push／全量／硬件，无整体性能结论。[版本、命令和证据](../agents/general_support_review/fix2-20261008.md)。

## 2026-10-08 仅浮点分支独立复审（FAIL／限定数值通过）

受审`d04883b`相对`7b7337b`。主审与独立gpt-6-astra high确认全局退役SoftFloat分派但4份自带IR未迁移：同一f32Add包装器基线4/4通过，分支4/4 NoFunction；公共`IR_FILE=ir/rv64d_v256_e64.ir` FLEQ.S退出0但0gen。默认d012的FADD.S和直接FPR写回Dirty状态，两版均6/12失败，是继承缺陷。

原语10、legacy35、isla68＋bin25（明确跳1个既有失败）、fmt/default check通过；新增独立SoftFloat327例覆盖67helper，完整结果/五flags差异UNSAT。BF16 VF scalar sNaN六例基线4败2过，分支6过，证明无活动元素修复。最终make 60/50/20秒、T1、ITRACE、qfaufbv退出0，MRET4／FCVT.S.BF1639／FLI.S32／FLEQ.S16gen。Debug实际Z3 4.13.3，release 4.16.0；d012IR／20851fdb FD配置，未跑完整77项、全库、全状态或硬件，无生产修改。此前分支整理的限定PASS不覆盖本次发现。[报告、命令及哈希](../agents/float_only_review/report.md)。


## 2026-10-08 通用支持最新提交复审（FAIL／限定定向通过）

`4b141eb` 相对 `7b7337b`，独立 gpt-6-astra high 与主审一致确认三组 P1、一组 P2。相同新增消费者测试（具化、索引、访存）基线5/5、当前0/5；assert 转换后压缩编码接续基线1/1、当前0/1。同 IR、同配置的 V128/V256 五 clause 对照：MRET 4/4、ITYPE 32/32、SRET 6/6、C_ADDI 0/0（既有缺口）、VSETIVLI 基线12／当前0；四组make皆退出0。当前仅隔离加入 VS 非零约束恢复12，恢复精确源码后再次0，证明合法替代解被选模后拒绝丢失。

精确当前定向81＋25、持久集成8＋2＋3、executor85、primop67、fmtval2、缓存3、默认编译和fmt通过；只限定上述范围，不能计整体PASS。Rust/Cargo1.93.1，单测Z3 4.13.3、Make Z3 4.16.0；离线构建-j8、单测单线程，make-j4且每clause单worker。未修改生产源码／分支，未全量或硬件。命令、哈希、诊断补丁和有效失败日志见[复审报告](../agents/general_support_review/rereview-20261008.md)及[provenance](../agents/general_support_review/rereview-evidence/provenance.json)。准备阶段的探针编译／汇总错误只记harness，不记生产FAIL。

**2026-10-08 仅浮点分支（限定PASS）**：28f626a至d04883b直接基于7b7337b，不含通用8提交。浮点10、legacy35、Target23、库68＋bin25、fmt/默认编译通过；明确跳过已在基线复现的x0测试。MRET 4 gen、BF16 39 gen均有编码。原工作区保持，新工作树干净。[边界和命令](../agents/float_support_review/float-only-20261008.md)。

## 2026-10-08 通用审查修复（限定 PASS）

`isla@4b141eb`（2792afd＋三个 fix 提交）：精确库81＋bin25、组合库85＋bin25、持久集成8＋2＋3、旧helper组合1、既有primop67/位向量47/executor85/fmtval2/cache3、默认编译/fmt通过；精确与组合的 V128/V256 MRET 四组各退出0、4 gen＝3 Retire＋1 Illegal，宽值完整前后态保留。MPP 无 S 排除1、保留当前 Sail 无 U reset 的0并标注manifest，独审通过。已接回目标分支，原工作树/index/dirty文件核验不变，通用浮点剩余保留；未push，本轮未重跑全库/整组/硬件。历史失败按旧2792afd保留。[完整命令、版本及范围](../agents/general_support_review/fix.md)、[四组输出](../agents/general_support_review/fix-evidence/smoke-summary.json)。

**2026-10-07 浮点提交整理（限定PASS）**：bc7bc59至2d46ce7在新工作树按六类提交。浮点primop10/10、SoftFloat legacy35/35、Target35、库83＋bin25、默认编译/fmt通过；d012 IR的MRET 4 gen、FCVT_S_BF16 39 gen均有编码。首例runner MixedBits不兼容已最小修正，未改生产代码；已知通用回归未修、未测全77项。[完整命令和边界](../agents/float_support_review/float-split-20261007.md)。

## 2026-10-07 通用分支独立审查（发现回归）

受审 `isla@2792afd`、基线 `7b7337b`，仅已提交生产代码。主审与独立 gpt-6-astra high 共同确认两个 P1：拼接后整数算术 8 例及 FP 转换 1 例基线通过、分支 Type；同一 VLEN256 IR 的 MRET 基线 4 gen→分支 0 gen，两边 make 均退出 0。V128 两版各 4 gen、返回类别与编码相同；MPP 无 S 能力 fixture 仍允许 Supervisor，属新域覆盖不足。定向 79＋25、85＋67＋2＋3、默认编译/fmt及转换后 assert 两臂探针通过；全 isla-lib 分支 354／基线 344 均被旧 Z3 enum sort 重名中断，不算全量 PASS。Model 缓存 20,000 次同符号查询的 Z3 调用 20,000→1，约 2.119→0.0058 秒，限局部收益，未证端到端提速。没有生产修改、提交或硬件验证。[完整报告、命令与适用范围](../agents/general_support_review/report.md)、[哈希与工具版本](../agents/general_support_review/evidence/provenance.json)、[四组 smoke](../agents/general_support_review/evidence/smoke-summary.json)。旧归并/重做的限定 PASS 保留为历史，不能据此越过新发现的验收失败。

**2026-10-07 通用提交按类型重做（限定PASS）**：416b94f至2792afd八层定向分别67/2/3/85/4/25/73＋25/79＋25项通过；fmt及最终tree一致性通过。原工作区和浮点补丁未变，同tree沿用此前MRET证据，本轮未重复solve。[范围与逐层命令](../agents/float_support_review/general-split-20261007.md#按改动类型重做已完成)。


## 2026-10-07 通用修改独立工作树归并（限定PASS）

`4089545`精确候选：79库＋25bin、85执行器、67位向量、2格式化、3模型缓存测试、默认编译及fmt通过；MRET退出0、4 gen。新工作树完整组合83库＋25bin、fmt及MRET（4 gen）通过。不同IR各自验证，不宣称跨版本等价；首次smoke路径错误已修复并重跑。24文件哈希及原索引/HEAD核验保持，浮点17路径未提交。[范围、命令和哈希](../agents/float_support_review/general-split-20261007.md)。

## 2026-10-07 局部结构修整（限定PASS）

7b7337b加当前浮点工作区：测试先迁真实collector/mapping入口，基线82项通过；内联及对象归属调整后82库＋25bin＋10浮点primop通过，默认编译/fmt和MRET（4 gen）通过。过滤既有x0测试，未全量或硬件，未提交；原索引保持。[命令与版本哈希](../agents/float_support_review/local-structure-20261007.md)。

**2026-10-06 worker panic（限定PASS）**：`7b7337b`精确候选编译/fmt、有界collector panic及executor定向回归通过；本轮未重复solve，工作区源码哈希不变，既有MRET结果见同一报告前节。[命令和证据](../agents/float_support_review/solve-process-commit-20261006.md#接续worker-panic-记账独立提交)。

**2026-10-06 smtperf测试（限定PASS）**：`d9f0fe0`精确候选在smtperf与smtperf,smt-thread-interrupt下各4/4通过，fmt通过；本轮仅测试修正，未跑solve。[命令与证据](../agents/float_support_review/solve-process-commit-20261006.md#接续通用-smtperf-测试修正独立提交)。

## 2026-10-06 solve进程管理独立提交（限定PASS）

`1eddd68`精确脚本候选执行test_solve_cleanup.py，12项通过；完整工作区make solve MRET退出0、4 gen，监督器报告退出0。索引条目/工作区源码/未暂存补丁保留，浮点入口未纳入。未全量或硬件验证。[命令、哈希与证据](../agents/float_support_review/solve-process-commit-20261006.md)。


## 2026-10-06 itrace 数据归属（限定 PASS）

`69cf43a` tracetool61项，`a9884b2` 62项，fmt、ITRACE/FTRACE/BTRACE全开的隔离MRET退出0。原staged/unstaged binary diff逐字一致，28文件SHA一致；未重跑全量或全部CLI组合。[命令与证据](../agents/float_support_review/trace-composition-20261006.md#itrace-数据归属修正并重做两提交2026-10-06完成)。

## 2026-10-06 提交重做核验（PASS）

`9da2eaa`＋`48619f2` 最终tree与4a84366一致；主分支迁移前后index条目和28个未提交文件SHA一致。第一提交tracetool定向61项及fmt通过；此前最终源码三层/MRET验证继续适用，本轮未重跑全量。[证据](../agents/float_support_review/trace-composition-20261006.md#按原提交重做2026-10-06完成)。

## 2026-10-06 tracetool 平级结构（限定 PASS）

`4a84366`：精确tracetool62/executor84/isla64＋25，暂存82＋25/executor84，完整83＋25/executor85，CLI默认及ftrace,btrace编译/fmt通过；跳过既有x0失败。精确和完整MRET及i/f/b/fb/ifb对同层旧版静态清单、动态边、函数事件、签名和生成指令一致。暂存两层归一化增删行核对及迁移快照核验通过。未做全量/硬件回归。[命令与证据](../agents/float_support_review/trace-composition-20261006.md#tracetool-平级归属修正2026-10-06完成)。

## 2026-10-06 组合轨迹与独立 writer（限定 PASS）

`9d8b915`主轨迹＋`c1d6bc6`writer已迁回；精确主候选itrace60/executor84、isla64＋25，writer后itrace61；暂存82＋25/executor84，完整83＋25/executor85，默认CLI/ftrace+btrace编译/fmt通过（过滤既有x0失败）。精确与完整两层MRET分别对同层旧版核验：静态清单、实际分支、签名、统计、生成结果一致；均4 gen。精确5条签名trace、完整4条，不跨层宣称等价。原暂存和未暂存差异保留，未跑全量或硬件。[命令、失败修正、哈希与证据](../agents/float_support_review/trace-composition-20261006.md)。


## 2026-10-05 catalog CLI 开关（限定 PASS）

`d21ad62` 精确候选与完整工作区的MRET CLI开/关对照通过：catalog段有无正确，轨迹、边与签名保留，指令/编码/执行结果一致。具体寄存器见证值在相同配置重复运行中也变化，未记逐字一致。定向测试、默认编译、fmt及工作区make solve MRET通过；未跑全量/硬件。[命令、红绿回归和哈希](../agents/float_support_review/catalog-boundary-20261005.md#cli-实施和验证完成)。


## 2026-10-05 itrace 容量比较（限定 PASS）

`isla@5c376fb` 默认Unlimited；旧256分块的独占序列回归红，修改后无限与有限256配置各60项itrace通过，executor83、isla64＋24（过滤既有x0）、编译/fmt通过。精确候选使用工作区d012 IR的MRET退出0、4 gen、5条签名trace；未跑全量或硬件。[命令与证据](../agents/float_support_review/catalog-boundary-20261005.md#容量类型与比较运算符-amend2026-10-05完成)。


## 2026-10-05 itrace 独立提交（限定 PASS）

`isla@64f74f3` 精确候选 itrace58、executor83、isla64库＋24bin通过（过滤既有x0测试），默认编译/fmt通过；完整工作区 MRET退出0、4 gen、4条签名trace，使用d012 IR，不能当成精确提交的solve验证。未跑全量或硬件。共享存储与writer现已提交，其他改动保留。[命令、哈希和证据](../agents/float_support_review/catalog-boundary-20261005.md#后续两项-itrace-改动独立提交2026-10-05)。


## 2026-10-05 catalog 边界收缩（限定 PASS）

`isla@ef4ea1d`（父b18d6b7）恢复Vec/切片、解耦catalog与紧凑输出。旧实现完整trace回归按预期红；精确候选64库＋24bin、暂存82＋24、完整组合83＋24通过（过滤既有x0失败）；executor82/84、itrace53/58、默认定向/编译与三层fmt通过。`make solve ALL=MRET THREADS=1 ITRACE=1`退出0，4 gen与旧8545e7c的JSON相同，实际边/签名/紧凑统计一致。命令、版本哈希及证据见[详细记录](../agents/float_support_review/catalog-boundary-20261005.md)。未跑全量solve、全isla-lib或硬件；共享存储、浮点接口与原挂起修复仍在未提交层。

## 2026-10-03 catalog 局部修补（限定 PASS）

受测候选即 `isla@8545e7c`；恢复 exec.rs 原流程，撤销终态账本，保留 catalog 与路径签名。旧实现新断言红例1过2失败；精确候选64库＋24bin、暂存组合82＋24、完整工作区83＋24通过（过滤既有x0失败）；候选/工作区executor83/84、itrace各57、默认定向/编译/格式通过。`make solve ALL=MRET THREADS=1 ITRACE=1` 退出0，4 gen、5 trace路径，catalog及签名关联检查通过。命令、三层版本、IR/配置/运行器哈希、首次漏参编译失败与证据见[完整记录](../agents/float_support_review/catalog-local-patch-20261003.md)。未跑全量solve、全isla-lib或硬件；原浮点及挂起修复未混入提交。

## 2026-09-30 挂起测试修复（当前未提交工作区）

TERM PID1363231后确认其及父1362027退出。修复 `executor.rs` worker unwind完成记账并继续传播panic，`itrace.rs` 空队列条件变量等待。新增 `multi_runtime_propagates_collector_panic` 先编译后测试，修前 `timeout -k 1s 10s cargo test --offline -q -p isla-lib --features itrace,smt-thread-interrupt --lib multi_runtime_propagates_collector_panic` 返回124，修后返回0（1项，0.01秒）。同样外限下，lib筛选 `executor::` 84项/0.58秒、`itrace` 72项/0.06秒通过；`-p isla --lib`筛选原挂起测试1项/0.21秒通过，过滤 `isarch::target::tests::rv64_target_trait` 的库83项/0.37秒通过。全isla-lib返回1，Z3报 `enumeration sort name is already declared`，未归因，不记全量PASS。cargo fmt和git diff --check通过；未执行make solve或提交。日志位于 `isla/target/hang-{regression-red,regression-green,executor-green,itrace-green,collector-green,isarch-full,lib-full}.log`，构建先用--no-run完成，测试每条命令10秒外限。旧候选原panic未恢复，不能用当前回归通过覆写旧候选挂起记录。

本文件汇总已有的逐次验证记录，保留其当时的版本与限制。**当前任务状态以 [specs/TODOs.md](../specs/TODOs.md) 为准。**详细命令、逐条结果和原始分析继续保存在原位 `agents/` 专题文件或 `archives/`；这里不把历史结果重写成当前工作树的 PASS。

| 日期 / 范围 | 原记录的结果 | 证据入口与限制 |
| --- | --- | --- |
| 2026-09-30，T3b XiangShan issue 发布 | 用户审核后发布 [#6655](https://github.com/OpenXiangShan/XiangShan/issues/6655)，线上 OPEN；标题和 UTF-8 9,106 字节正文与本地发布稿逐字一致，无附件。当前账号无 `AddLabelsToLabelable` 权限，模板标签未能保留／补加。 | [发布核账](../agents/memsolve_branch_coverage/vsse32_issue/publication.md)、[实际正文](../agents/memsolve_branch_coverage/vsse32_issue/issue-body.md)。这是外部发布核对，未增加新的 RTL 验证或根因证据。 |
| 2026-09-30，T3b 无附件上游稿／最新 v3-v2 独立复验 | 两名独立 agent 只按 issue 正文 clone、`make init`、构建 `DefaultConfig` 和编译 ELF。官方最新 v3 `09453ff8` 对齐 `vsse32.v` 在目标 `0x80000034` 前冻结，DiffTest 15,000 周期无提交后 ABORT（19/23,331）；同 ELF `--no-diff -C30000` 19 次提交、无 GOOD TRAP；错位版同样 ABORT，对齐 unit GOOD TRAP。最新 v2 `e7bab53` 对齐／错位 strided、对齐 unit、对齐 no-diff 四项均 GOOD TRAP。证明旧 `case-007` 的错位不是必要触发条件。 | [交审稿](../agents/memsolve_branch_coverage/vsse32_issue/draft.md)、[现行发现](../agents/findings.md)、本机 gitignored 独立报告 `difftest-xiangshan/work/vsse32-issue-verification/{v3,v2}/report.md`（各含完整命令、SHA、日志索引）。构建先经 quota/Mill 目录、`NOOP_HOME`、GCC flag 修订，最终以 make 命令行 `CC=clang CXX=clang++ -j24` 通过；没有 RTL 根因波形，未向 GitHub 提交。 |
| 2026-09-30，T3b 原载体 DiffTest 与上游去重 | `a13efc8775` 原 ELF 复跑：`case-007` commit trace 最后提交 PC `0x80000214`，下一条 `vsse32.v` 未退休；`--no-diff -C 30000` 冻结于 140 次提交。`case-004` 的 `vse32.v` 已提交，随后首字节 `lbu` 读出 `0xa5`、REF 为 0。GitHub #5279 先前报告同类错位 `vse32.v` 零写掩码，第二例不计原创；第一例仍是新症状候选 | [核账与限制](../agents/findings.md)、[议题状态](../agents/memsolve_branch_coverage/status.md)。命令：`./build/emu -i <原 ELF> --diff ./ready-to-run/riscv64-nemu-interpreter-so -C 5000 --dump-commit-trace`（case-007 加 `-b 2000 -e 5000`，case-004 加 `-b 0 -e 5000`）；第一例另跑 `--no-diff -C 30000`。同条件 issue 搜索未找到不等于证明不同 RTL 根因；对齐对照、最小化、写转发区分和波形均未做。 |
| 2026-09-30，73df 标量 `execute` 源码 arm 只读核账 | 51 个冻结 JSON/ITRACE 对同批 Sail 模型：非 BF16 的 49 clause 有 238 个 `execute` 词法 arm，观察 224；BF16 两 clause 另有 4/4；总计 228/242。其余 14 个为 RV64/FLEN64 固定值下 `assert` 失败臂，当前配置不可达 | [具体分母与版本限制](../agents/findings.md)、[冻结批次退出账](../isla/target/float-solve-evidence/direct-entry-73df-batch-20260928/evidence/batch-v3-scalar-audit.json)。只签 `execute` 本体显式 arm，非共享 helper、译码或数值域的完整源码 branch PASS；无新求解／硬件运行。 |
| 2026-09-29，bughunt F 线验收战役 | 四签名：#6475 自动级 155 例（片内含 vsseg3e32+自由批 43）、#6486 自动级 295 例含 41 例 data/mask/addr 级真分歧（错元素 mask 0x10↔0x01、错地址±0x10；vsseg2e16×24/vse32×27）、T3b 未复现（nf=2 错位 PASS/nf=3 转触 #6475，疑依赖定向载体）、#6605 出新候选；三族新 DUT bug 候选自动发现：NC-1 vstart 保留区 vsseg DUT 死锁 15000 周期（5 例）、NC-2 vstart≥vl 仍访存 mcause7@垃圾地址（3+ 例，P2 mstatus/mepc/mcause 同根）、NC-3 locked-PMP 段 store mtval+0x10（2 例）；P3 收口：zAMO 88 reject、AMO 过滤后全量重放 0 失败、preclass 可见化 144 例；VSSEG 自由批 0 命中→分片每片必出、zSTORE 错位 0→256+。结论：P1-P3 改造达标 | [findings](../agents/findings.md)、[议题状态](../agents/memsolve_branch_coverage/status.md)、产物根仓 `.tmp/accept1-20260929-124451/`（gitignored）。受限：a1 盒杀于 nf=6、a2 用 P1 冻结 JSON 代用、P1 hint 批前置待办（VSSEGTYPE 自由批税 4×1800s）、T3b 待原载体复验、A4 需 PMP 前导可配置化；上游上报包 7 项（E 线四草稿+NC-1/2/3）。 |
| 2026-09-29，catalog观测范围收缩 | `323021b`：先确认旧错误升级/完整性门槛红例；最终精确64库＋24bin、暂存组合82＋24、未暂存组合83＋24、默认3项定向/编译/fmt PASS | [版本、命令与证据](../agents/float_support_review/catalog-commit-review-20260929.md#catalog限于观测信息2026-09-29)。原错误退出策略恢复，complete仅报告；原27文件暂存和exec.rs未暂存浮点层保持。过滤已知x0旧失败，未跑全量solve/完整Sail/硬件重放。 |
| 2026-09-29，XiangShan GitHub 浮点 issue 逐条索引 | GitHub Search 取得 898/898 条公开 issue；每条标题／正文／公开时间线全读，37 条首屏不全者补第二页，最终 898/898 时间线完整。五批逐条记录 180/180/180/180/178，编号无重漏。表格含 27 条直接相关 XiangShan 浮点报告（12 open／15 closed）、17 条参考模型／重复／被否定等报告、7 条性能／FP 代码配置／构建交集；新补 #2890 `vfmacc.vf` 工作负载、#3735 FP 调度参数笔误、#4980 MMIO `fld` DiffTest 同步，#6410 FP 影响仍只是推论。 | [表格](../agents/float_support_review/xiangshan-github-float-issues.md)、[总审计](../agents/float_support_review/github-issue-audit/summary.json) SHA `491c2e30…af5cbb`、[全量快照](../agents/float_support_review/github-issues-all-20260929.json) SHA `b6af07e4…0c15e`、[完整公开时间线](../agents/float_support_review/github-issue-details-20260929.json) SHA `af17f7dc…990e29`。只做 GitHub 身份、评论和上游状态调查，无求解／emu 新验证；截图／附件中独有信息未逐个下载。 |
| 2026-09-29，`e893` 直接入口浮点 77 项完整 trace 基线 | 无抽样、300/270/30 秒、`-j4`/T2：77 启动退出，55 正常／22 外限；55 JSON 的 1432 `gen` 与终态、trace 核账错误0；51 标量全完成、26 向量仅4完成。局部 `FVFTYPE`／`VFUNARY1` 限制及隔离 `FVVTYPE` lane 延迟计算试验均未收束；整组 FAIL | [本轮逐项记录](../agents/float_support_review/vector-sampling-20260929.md#直接入口完整-trace-批次与卡点2026-09-29)、[机器账本](../agents/float_support_review/evidence/float-full-trace-20260929/final-audit.json) `59cd1509…3690`。22 项超时无最终 JSON，trace 为残缺前缀；没有静态源码语义分支闭合证据。 |
| 2026-09-29，bughunt 第一波 P1/P2/P3 | P1 `[[value_hints]]`：错位 0→192（#1574 类捕获材料，语义勘误"错位成功形态需平台位"）、非零 vr 可见、T2 完整形态 45/45、回归逐项一致；P2 `[[encoding_slices]]`+panic 修复：--instruction-bits 向量译码 panic 根因（独立 solver 传符号寄存器/向量守卫读符号 mstatus.VS，向量任意组合均触发）修复后 E 线 T1 命令 0.9s 复现，VSSEG 28/28 组合（vsseg3e32 基线 0→有）、vsseg3e32 重放自动命中 #6475（ROB assert ABORT，无定向参数）、VLX 缩域 32 条破超时、140 绿；P3 译码回环过滤：物化环境缺陷（model.get_val %i64 字段 64 位 Bits 垃圾值致 when 守卫放行，ldu 16 条三层收敛）修复后 ldu 16→0、其余零差异、148 绿；pipeline preclass 可见化 80 绿 | [findings](../agents/findings.md)（P2 专条含根因/验收/zSTORE 128 vs 2579 口径注记与 --timeout 单路径语义）、[议题状态](../agents/memsolve_branch_coverage/status.md)；worktree 60ca0e0/58c9766/47ac90c、根仓 488803f。受限：zAMO 全量 JSON（>30min，以 37 回环 13 REJECT+单测替代）、VSSEG 全量扫描不完整（转 F 线验收战役）、Bits 形态 i64 放行守卫机制未定论。 |
| 2026-09-29，73df 标量浮点运行结果本地备份 | 51标量目标／1344 gen 的求解JSON、日志、trace及冻结IR/配置/isarch，连同本工作区XiangShan DiffTest输入、ELF、结果、重试诊断、emu/NEMU已压缩保存。归档约80MiB，SHA-256 `c0111394…09815`；`zstd -t`、`tar -I zstd -df`、原件5639/5639哈希复核PASS。 | [备份范围与命令](../archives/float-scalar-2026-09-29/README.md)、[逐文件身份](../archives/float-scalar-2026-09-29/manifest.json)；`archives/_raw/`本机Git忽略，不是远端备份。原始文件仍保留。 |
| 2026-09-29，FLOAT-01 历史完整批次卡点只读复核 | d012、1dcc 均有77项完整退出账本，分别40成功/36外限/1 SMT失败及50成功/27外限；56cc跨stage57自然完成、20剩余。73df旧FullEncoded32入口的剩20目标19×30分钟＋FVFTYPE两小时均外限无JSON。19份原日志流扫58,845个fork，四个反向译码位点12,866、浮点变量宽度guard两位点9,542、LMUL正负判断3,917、vstart上界2,334；FVFTYPE两小时95,679次SAT检查累计14,094.107秒双worker FFI。 | [版本与聚合方法](../agents/float_support_review/vector-sampling-20260929.md#已有完整批次与长时卡点复核2026-09-29只读)、工作区 `.tmp/float-vector-sampling/full19-hotspots.json`。这是历史残缺前缀的定位，不代表77项完成，也不能外推到当前直接`zexecute`入口。 |
| 2026-09-29，GitHub 内存 issue 分阶段对照／本工作区定向重放 | 当前 XiangShan `a13efc8`、MinimalConfig emu `87141692…a85ee`、NEMU `9188e7dd…ef43`、pipeline `3b31333c…a0ace`。手工构造 `vsseg3e32.v` 触发 #6475 同名 ROB 断言、仅改 nf=2 对照 GOODTRAP；#6486 上游原 ELF 用本地 emu 复现同 PC 数据分歧，合成单指令非零源值版通过。源码正则及 `sc.w`／VSSSEG 小探针表明 #6296/#6316 不能笼统归因于标量低地址 preclass 过滤。 | [专题报告](../agents/memory_github_xref/report.md)、[定向机器核账](../difftest-xiangshan/work/github-memory-review/evidence.json) SHA `55c8474a…f45521`、[预分类探针](../difftest-xiangshan/work/github-memory-review/preclass-probe.json) SHA `07a583b9…b3307`。全部定向输入另记，不是 W19/W24 官方求解；历史 E 线“#6316 修复未生效或回归”未比对其 MMIO/NC 条件，不可直接迁作此结论。GitHub 维护者称 v3 所测 segment 功能 WIP。 |
| 2026-09-29，已修复 GitHub bug 的触发条件补账 | 旧 Vext `rv64_zVMVXS.json` `gen[2]` 已含 #5809 的 `vmv.x.s`＋`vill=1`／Illegal；本轮同原 JSON 行在当前 pipeline `3b31333c…a0ace`、XiangShan `a13efc8`、MinimalConfig emu `87141692…a85ee`／NEMU `9188e7dd…ef43` 重编并运行，ELF payload `0x42202557` 报 cause 2、GOODTRAP／退出 0。修复提交 `fdd634f` 为当前 HEAD 祖先；**计历史求解触发条件覆盖与修复后验证**。旧 2026-09-18 trap 补跑基线 `case-4815` 也曾记 success，初始 Retire-only 过滤并非全部历史。 | [逐项归因](../agents/memory_github_xref/report.md#已修复-bug-的触发条件覆盖另列的向量非访存例)、[机器核账](../difftest-xiangshan/work/github-memory-review/fixed-coverage-evidence.json) SHA `4af0be30…33f615`、[旧 trap 补跑](../isla/agents/validation/Vext-test-9-16-difftest-xiangshan/trap-entries-结果.md)。#5739 缺 `csrr vl` 观察序列，#6316 缺 MMIO／NC 触发谓词证明；二者不计覆盖。旧 Vext IR／配置未重绑，非当前 d012／73df 官方结果。 |
| 2026-09-29，内存 E 线已知 XiangShan bug 定向复现 | 4/4 靶标全部触发（单指令确定性）：T1 #6475 ROB assert `robEntries 18 uopNum is overflow!`（instrCnt=214，vsseg5e32/masked 同 abort、m2 形态 pass）；T2 #6486 精化为"错选源寄存器"——DUT 把字段 1 源选成 v8 而非 v10（origin 128bit 直证，比原报告"写 0"更精确）；T3a #6288/#6316 类同址错位 sw=7 vs amoswap.w=6 且 v2/v3 emu 均现（修复未生效或回归）；T3b #6296 族新变体：vsse32 RAM 错位 DUT 死锁、vse32 错位静默丢字节（疑似可报新 issue）；T4 #6605 strided/indexed 入 locked PMP 不 trap 且核心停摆 15000+ 周期（比原报告恶化；Sail=AccessFault/NEMU=trap7/unit 对照正确） | [README 与四份 upstream_reply 草稿](/data1/baiyifan/tmp/xs-known-bugs-repro-20260929-034817/README.md)、[findings](../agents/findings.md)。emu 谱系：根仓 `difftest-xiangshan/xiangshan`@a13efc8775=kunminghu-v3（四 bug 全活）、`isla-xiangshanv2`@f86f50b83=kunminghu-v2（T1 不触发原因）；生成用 worktree 9f82a87。未改仓库无提交。 |
| 2026-09-29，FLOAT-01 向量抽样与编码域预检 | Sail 双后端严格型检、实验 V128 IR `e893e127…4d9` 生成、Isla exec 23/23 与 FS/VS collector 通过。同 IR 独立具体编码/状态八包894/894通过。当前运行器 `196809a4…a81c8` 的 26 项60秒预检：`VFMVFS`、`VFMVSF` 退出0且完整JSON共24个可编码gen；24项外限124且无最终JSON。两项成功目标的 ITRACE/JSON 终态守恒；BF16和widening的SEW断言修复候选在受限试验中无执行错误但无Retire。 | [本轮报告](../agents/float_support_review/vector-sampling-20260929.md)、工作区 `.tmp/float-vector-sampling/matrix/summary.json` 与 `.tmp/float-vector-sampling/e-runner/summary.json`。60秒为诊断预算，不替代正式60分钟；实验IR未切主、79配置未重绑、C++/Isla全量回放与源码分支闭合未完成，整组仍0/77正式签收。 |
| 2026-09-29，内存六线并行轮（A/B1/B2/B3/C/D） | B1：F1=PR#1752（0.13 已修，与 XiangShan 公式逐字等价）、F2=PR#1744（0.12 配置化，whole-reg 形态已修）、基线 efdfe9b 不含三修复、spec 四 anchor 摘录；B2：#1574 判 Z3 未覆盖（45 条 ok 全对齐）、新发现 ldu 非法变体（枚举越过 encdec 守卫）与 LOAD 汇总丢失（F8 实为 28 abort），cherry-pick #1603/#1625/#1900 可消 38 例；B3：F5=difftest#969 框架 bug、F8=裁定实现自由（NEMU #990 open）、F6b 非 bug、未命中归因表与定向五条、CBO 缺失=EnableCHI 门控；A（model-fix-vd-nf@46f8273a 不合回）：移植 #1752+Vstart_Ignore，修复 IR 984d9f4a，探针 F1 翻 6/F2 翻 2/守卫 12 不变，重放 4/4 GOODTRAP；D（9f82a87）：csr_sym_vs 四 clause 3-9 倍恢复超旧 survey、F6a 阴性对照消失、FS 组必须保留；C（0d70b06+根仓 419dafb）：F3 根因（write_ram Ok(_)=>true）修复、F4 f/v 初值输出+装载、顺带修 F6(a)(b)，isla 127 绿/pipeline 77 绿，复验 F3 7→0、F4 30→0、合计 517 pass | [六线分节](../agents/memsolve_branch_coverage/status.md)、[findings](../agents/findings.md)、B 笔记 `/data1/baiyifan/tmp/github-xref-b{1,2,3}/NOTES.md`、A/C/D `/data1/baiyifan/tmp/{model-fix-20260929,isarch-fix-f3f4-20260929-005822,vs-explore-20260929-004109}/`。A 分支不合回、模型修复转正待决策；#1698 不移植（证据口径）；#1800/F5 为可上报素材。 |
| 2026-09-29，catalog 回调原结构恢复 | `31523ab`（amend替代`6fefb6b`）：精确候选64库＋24bin、主工作区82库＋24bin、默认两项collector/编译/fmt PASS；原callback及生产区注释无缺失 | [版本、命令与证据](../agents/float_support_review/catalog-commit-review-20260929.md#恢复回调原结构和注释2026-09-29)。恢复原嵌套分支、日志、早退，原闭包追加终态；仍过滤已知x0旧失败，未跑全量solve/完整Sail/硬件重放。原27文件暂存保留。 |
| 2026-09-29，当前工作区 XiangShan 标量浮点 DiffTest | 冻结 IR `73dfb2e1…671d2a`／Isla `4e315e9a…59ae0`／FD 配置 `20851fdb…723d0`；本仓 XiangShan `a13efc8`、MinimalConfig `emu` SHA `8714169…a85ee`、配套 NEMU SO `9188e7d…ef43`、pipeline `8099715d…22390c`。51 JSON／1344 输入；本地支持分区 1322/1322 GOODTRAP＋退出0（1145 Retire、177 Illegal），32 FPR 原始位＋fcsr post 检查通过。22 BF16 Retire 于 payload cause 2，负对照 f0 检查失败；管线测试 77/77。 | [逐例本地核账](../difftest-xiangshan/work/float-v3-20260929/current-workspace-audit.json) SHA `97b8dfe3…cb610bf`、[运行详情](../agents/difftest_xiangshan_v/status.md)。核账逐条比对51份冻结 JSON；首轮短超时与第二轮5条超时均单独封存，只按最终成功重试计通过；另一工作区的旧结果不计本轮。BF16 不支持、其它数值域未覆盖，C++/Isla 双后端重放与源码 branch 未闭合，77 项正式验收不变。 |
| 2026-09-29，catalog 单调用封装整理 | `6fefb6b`（amend替代`f5aa97d`）：FS/VS16组合迁到真实collector前后均通过；最终隔离64库＋24bin、主工作区82库＋24bin、默认两项collector测试/编译/fmt PASS | [版本、命令及测试迁移记录](../agents/float_support_review/catalog-commit-review-20260929.md#撤销单调用封装2026-09-29)。两项直接封装测试由真实collector验证替代；库过滤已知x0失败。未跑完整Sail指令、全量solve或硬件重放；原27文件继续暂存。 |
| 2026-09-29，catalog 最小修正 | `f5aa97d`（amend替代`d740e02`）：真实collector红例确认Memory_Exception被拒绝；修复后八场景、隔离66库＋24bin、主工作区84库＋24bin、默认定向测试/编译/fmt PASS | [版本、命令、测试准备失败及证据](../agents/float_support_review/catalog-commit-review-20260929.md#最小修正与-amend2026-09-29)。库回归过滤已知x0失败；未跑完整Sail指令、全量solve或硬件重放。原27文件继续暂存，另外index条目和工作区文件保持。 |
| 2026-09-29，catalog 单提交收拢 | Isla `d740e02`（amend替代`1b7276b`）精确候选72项trace、83项executor、65库及24bin通过，默认编译/fmt/diff检查通过 | [版本、命令及日志](../agents/float_support_review/status.md#catalog-单提交收拢2026-09-29)。库测试另有x0列表断言失败，已在`1b7276b`复现同一失败，过滤后回归；未跑全量solve，原暂存树/工作区字节保持。 |
| 2026-09-29，catalog 独立提交 | Isla `1b7276b` 精确候选66项 itrace 测试通过，isarch 默认及 itrace,smt-thread-interrupt 编译、fmt/diff检查通过；原暂存树及31个工作区文件哈希保持 | [提交、命令和证据](../agents/float_support_review/status.md#catalog-独立提交2026-09-29)。首轮残留元数据测试断言导致1失败，拆分修正后通过；未跑全量solve/重放。 |
| 2026-09-28，Execute 入口编码残留清理 | 旧代码真实物化FS=VS=0回归失败（NoModel），删除编码模式/钉值后16组合通过且编码字段保持；itrace,smt-thread-interrupt下84库＋24bin及fmt/diff检查 PASS | [实施接续与日志](../agents/float_support_review/scope-review-20260928.md#用户明确边界后的实施接续)。只改工作区exec.rs，未迁全量solve或历史重放结果，未更新暂存区。 |
| 2026-09-28，Isla 浮点改动范围 review | `b18d6b7`＋暂存 diff `02bf5c1c…fa011`、d012 IR；默认 features FP 10/10、isarch bin 24/24、isla lib 84/84 PASS；系统 Python 环境清理兼容测试 1 项 FAIL（第223行） | [命令与审查记录](../agents/float_support_review/scope-review-20260928.md)。未修改生产代码，未重跑官方 solve/完整 IR 等价；静态问题与动态结果分列。 |
| 2026-09-28，内存一致性 W24 最新生成+24 路并行 DiffTest campaign | WT e4410fe/isarch md5 bd945aa4…/`_csr_sym` 配置/pipeline 41ff806（仓库零改动）；阶段 A：41/44 clause 共 1990 路径——恢复类 AMO 0→552（W20）、C_F* 0→70、STORE_FP 0→80（LOAD_FP 仍 0），向量收缩 −75~−90%（mstatus VS=Off 分支消耗预算，只记现象）；重放 37 clause、1683 实跑、1307 pass（77.7%，剔 ext-missing 213+已知错位 13 后 89.8%），LOADRES/STORE/压缩标量/FENCE/SINVAL 满分；候选发现分诊 8 条：F1 模型 bug 坐实（`vext_utils_insts.sail:202` illegal_load 缺 vd+nf×EMUL≤32 组界检查，emu 权威 `VecExceptionGen.scala` lsSegIllegal，12 探针吻合）、F2 vstart 保留区过严 80 例、F3 isarch AMO 非 aqrl post-memory 漏物化 7 例、F4 FPR/VPR 初值缺失 30 例、F5 VLSEGFF case-038 唯一真 ABORT（NEMU/emu v0 复位差 1 字节）、F6 管线 VS=Off×向量前导+MPRV×PMP 先序、F7 SC 无前置 LR 15 例、F8 错位真分歧 13 例 | [SUMMARY](/data1/baiyifan/tmp/campaign24-20260928-193712/SUMMARY.md)、[议题状态](../agents/memsolve_branch_coverage/status.md)、[findings](../agents/findings.md)。受限：VLX/VSX 无重放面、VS=Off 剥离为明示偏差、向量产率降至旧 1/8~1/10、/tmp 配额事件致伪挂死已改 /data1、F3/F4/F7 待修复后复验。 |
| 2026-09-28，workaround 唯一配置归属 | Sail-RISC-V 中 79 份 `strict=false` 配置带已提交 V128 IR `6fc39efd…` 基准哈希，Isla 79 份副本已删除；Make 77 个绑定目标直接引用 Sail-RISC-V。Isla 非严格哈希失配告警/继续与严格拒绝两项 Rust 单测通过，Make/TOML 三项测试通过；f8ce849 模型树 132 region/22 锚点 PASS，当前暂存模型源码检查 FAIL（旧坐标漂移）。未跑全量 solve。 | [现行状态](../agents/workaround_ownership/status.md)；旧生成器已删除，当前暂存源码坐标仍需重绑。 |
| 2026-09-28，直接 `zexecute` 入口 v3 的 51 标量 | Isla `fc9ba690`＋未提交直接入口/终态见证修复，二进制 `4e315e9a…59ae0`，IR `73dfb2e1…671d2a`，FD 配置 `20851fdb…723d0`。`make -o build-isarch -k -j48`，51 项，T1，1800/1740/30 秒，qfaufbv，ITRACE，完整符号输入；51/51 退出 0、JSON complete，1344 gen（1167 Retire＋177 Illegal），51 份日志及 trace 的 case-id/status/signature 全等；输出见证 FS/VS 均为 3。仅证明直接 execute 求解及日志守恒；同版本物理译码、C++/Isla 全量重放、源码 branch 未完成，不能迁记旧 56cc 的 PASS。 | [命令与身份](../isla/target/float-solve-evidence/direct-entry-73df-batch-20260928/evidence/batch-v3-scalar-launch.json) SHA `2528f5b9…04ef0`，[逐项哈希与核账](../isla/target/float-solve-evidence/direct-entry-73df-batch-20260928/evidence/batch-v3-scalar-audit.json) SHA `91a0a3a1…c7b5fa2`；正式主 IR 仍 d012。 |
| 2026-09-28，直接入口向量预检 | v2 `-j16` 向量批因失败主动中止；宿主复查并终止遗留进程后，最终 23/26 启动，7 项 `complete=false` JSON，16 项无最终 JSON，3 项未启动，0 项完成。v3 `VFMVFS` 定向 120/90/30 秒真实退出 1，9 终态＝3 Retire＋3 Illegal＋2 具体编码无返回＋1 Sail Assertion；case 2/6 的 execute 已返回 Illegal，仅编码无返回；case 9 的合法 vtype、SEW=8 越过该指令译码守卫，在 `vext_fp_insts.sail:1848` 断言失败。当前直接执行配置域不能签 26 向量。同版本 replay runner 因当前 `isla-lib` 六处 API 不匹配未建成，故无重放 PASS。 | [专题状态](../agents/float_support_review/status.md)、[最终停止账本](../isla/target/float-solve-evidence/direct-entry-73df-batch-20260928/evidence/batch-v2-vector-stop.json) SHA `cb432bbd…f131ed9`、[v3 预检产物](../isla/target/float-solve-evidence/direct-entry-73df-batch-20260928/evidence/v3-preflight.tar) SHA `75a2e86f…b011a8bfe9c06`；不得将无最终 JSON 计入完成。 |
| 2026-09-28，73df FVFTYPE 两小时与路径爆炸诊断 | 隔离 IR `73dfb2e1…d2a`、e7ba 诊断运行器、77活跃strict、完整符号域/ITRACE、j1×T2、7200/7140/30秒；child7201.319秒外限124、make2、无最终JSON。残缺日志2212终态（33 Retire/2176 Illegal/3 nonenc）、trace 2,687,990,476字节只封哈希。790352已完成Z3操作中，SAT检查95679次；CheckSat/Assuming p99为1.236/1.001秒，最大4.398/3.057秒，≥5秒零次；实际双可满足fork6828，其中反向译码2544次来自运行器对77目标启用的`FullEncoded32`符号wrapper，并非Sail `execute`自身；另有向量组判断1449、FVFTYPE复合guard1305。当前证据支持路径增长及累计短查询，不支持单次SMT失控 | [诊断与源码/IR对照](../agents/float_support_review/path-explosion-diagnosis-20260928.md)、[退出账本](../isla/target/float-solve-evidence/num-elem-order-rm-eq-2h-20260928/evidence/exit-audit.json) `78a07ed4…ee72e`、[Z3耗时](../isla/target/float-solve-evidence/num-elem-order-rm-eq-2h-20260928/evidence/z3-duration-audit.json) `63ea5bcd…e49e`、[fork账本](../isla/target/float-solve-evidence/num-elem-order-rm-eq-2h-20260928/evidence/fork-audit.json) `a8dda7ff…13bb62`；不签完整trace守恒或回放。73df 的20未完目标均超时，旧56cc库存57/77不变。 |
| 2026-09-28，73df 剩余11项 30分钟诊断与19项目标汇总 | 新增 VFNUNARY0、FWVTYPE、FWVFMATYPE、FWVVMATYPE、FWVVTYPE、RFVVTYPE、RFWVVTYPE、VFUNARY1、VFWMACCBF16_VF/VV、VFWUNARY0 各独立 stage 均按 b42/73df、77活跃strict、完整符号域/ITRACE、j1×T2、1800/1740/30秒运行；逐项 child124、make2、无最终 JSON。连同前8项，19项局部日志合计32522终态、残缺trace合计42,018,002,096字节，只封存逐项哈希 | [19项逐目标退出汇总](../isla/target/float-solve-evidence/num-elem-order-rm-eq-candidate-20260928/target19-exit-summary.json) `34c03da3…00b7`绑定每项原账本/manifest；全19仍OPEN，不签完整trace守恒或C++/Isla回放。FVFTYPE两小时另待退出，旧56cc库存57/77。 |
| 2026-09-28，73df FVVTYPE/FWVFTYPE 全域诊断 | 73df IR、冻结 b42 运行器、77 活跃 strict、完整符号域/ITRACE、j1×T2、1800/1740/30 秒；分别 1801.373／1801.252 秒 child124、make2、无最终 JSON；局部日志 1591／3356 终态、残缺 trace 1,878,152,835／4,531,340,390 字节仅封哈希。无资源止损或 signal | [VV 退出账本](../isla/target/float-solve-evidence/fvvtype-73df-diagnostic-20260928/evidence/exit-audit.json) `9e041ce8…2acd`、[WVF 退出账本](../isla/target/float-solve-evidence/fwvftype-73df-diagnostic-20260928/evidence/exit-audit.json) `f8e34828…72a7`；无完整 trace 守恒或双后端回放，两目标仍 OPEN，旧57/77不变。 |
| 2026-09-28，73df FVFMATYPE/FVVMATYPE 全域诊断 | 73df IR `73dfb2e1…d2a`、冻结 b42 运行器、77 活跃 strict、完整符号域/ITRACE、j1×T2、1800/1740/30 秒；分别 1801.720／1801.335 秒 child124、make2、无最终 JSON；局部日志 2356／1813 终态、残缺 trace 2,729,862,142／2,183,077,089 字节仅封哈希。无资源止损或 supervisor signal | [VFMA 退出账本](../isla/target/float-solve-evidence/fvfmatype-73df-diagnostic-20260928/evidence/exit-audit.json) `97ee1203…0423`、[VVMA 退出账本](../isla/target/float-solve-evidence/fvvmatype-73df-diagnostic-20260928/evidence/exit-audit.json) `2fef431e…380e`。两项仍 OPEN，不签完整 trace 守恒或双后端回放，57/77 旧库存不变。 |
| 2026-09-28，73df FWFTYPE/VFUNARY0新IR全域诊断 | b42冻结运行器、73df IR、完整符号域/ITRACE、j1×T2/1800-1740-30秒；两项分别1800.551／1800.698秒child124、make2，均无最终JSON，残缺日志2932/1451终态；trace约3.91/1.75GB仅封哈希，不签完整守恒 | [FW退出账本](../isla/target/float-solve-evidence/fwftype-73df-diagnostic-20260928/evidence/exit-audit.json) `c850f84c…7fe8d`、[unary退出账本](../isla/target/float-solve-evidence/vfunary0-73df-diagnostic-20260928/evidence/exit-audit.json) `554269ed…95e4`；两目标仍OPEN，后续FVVTYPE/FWVFTYPE另stage诊断中。 |
| 2026-09-28，73df FADD.S保留rm=110定向复验 | 物理word `0x0020e1d3`、FS使能，使用新IR `73dfb2e1…d2a`与实际重物化的初始化侧车；Isla双阶段实际执行PASS、CPP AST/ret/102字段匹配，异常槽沿途写0。89条新回放已有同clause rm=101原输入，两个保留位值分别记账 | [新IR限定见证](../isla/target/float-solve-evidence/num-elem-order-rm-eq-rm6-directed-20260928/summary.json) `ce61b42a…388d`；此为定向译码负例，不改56cc官方零覆盖或77完成库存。 |
| 2026-09-28，73df FVVMTYPE/FVFMTYPE新IR全域诊断 | 517冻结runtime/b42运行器、IR`73dfb2e1…d2a`、77活跃strict重绑、完整符号域/ITRACE、j1×T2/1800-1740-30秒；两项分别1800.722／1800.945秒child124、make2，均无最终JSON。局部日志1199/1572终态，残缺trace约1.46/1.98GB已封哈希但未签完整守恒；旧56cc库存57/77不变 | [VV退出账本](../isla/target/float-solve-evidence/fvvmtype-73df-diagnostic-20260928/evidence/exit-audit.json) `a0389388…30cf`、[VF退出账本](../isla/target/float-solve-evidence/fvfmtype-73df-diagnostic-20260928/evidence/exit-audit.json) `d7b2720c…fa30`；无JSON不计目标完成，之后空槽转入FVFMATYPE/FVVMATYPE独立诊断。 |
| 2026-09-28，73df隔离候选89整指令双后端重放 | 新IR重导schema仅IR哈希变、五配置CPP回放器均重建；原89条输入重新物化与生成新初始化侧车，13组89/89实际Isla/CPP的完整AST、返回值、102字段匹配，178阶段/2533781条指令/沿途异常写0。首次尝试因旧侧车版本拒绝留存；旧新输入顶层字段相同，`zpma_regions`侧车序列化顺序不同，不声明全局初始化等价 | [配对结果](../isla/target/float-solve-evidence/num-elem-order-rm-eq-replay89-20260928/summary-v2.json) `0aff37a3…1e31`、[复核](../isla/target/float-solve-evidence/num-elem-order-rm-eq-replay89-20260928/independent-scope-review.json) `10e77958…dd71`；限新IR `73dfb2e1…d2a`/五配置/列定89输入，不计77官方完成或源码闭合。 |
| 2026-09-28，RM转换纯比较双后端隔离候选 | 在match顺序候选上只改`riscv_valid_rm_to_ieee`四个3-bit相等；完整CPP/IR构建退出0，IR `73dfb2e1…d2a`较前版2049函数仅此函数变动。新CPP、新Isla与独立native对67 helper的83 smoke＋17,586 full输入均逐例PASS；五分钟FVFTYPE诊断外限124/无最终JSON，两版前缀均未调用该RM函数，不能从短对照推收益。30分钟同runtime完整域诊断也外限124、无最终JSON；RM转换位点448次／228.735秒→0，总完成Z3调用245494→261566、局部终态684→732，不计官方完成 | [完整构建](../isla/target/float-solve-evidence/num-elem-order-rm-eq-build-20260928/model-build.json) `06b84fdd…1f3c`、[函数IR差异](../isla/target/float-solve-evidence/num-elem-order-rm-eq-candidate-20260928/ir-delta.json) `1933456f…d5c8`、[三方限定结果](../isla/target/float-solve-evidence/num-elem-order-rm-eq-crosscheck-20260928/overall-summary.json) `3c36b568…7d01d`、[长预算诊断](../isla/target/float-solve-evidence/num-elem-order-rm-eq-candidate-20260928/long-comparison.json) `3c1b584a…c6bb`；生产Sail/正式主IR未切换，完整ISA及源码17门待验。 |
| 2026-09-28，fc4 FADD.S原始rm=110定向拒译 | 从原89条中rm=101完整初态派生新run-id，物理word `0x0020e1d3`（rm=110、FS使能、fcsr=0）；fc4 Isla实际解码`ILLEGAL`、两阶段重放PASS，C++ AST/ret/102字段配对通过，8let/15aux读回一致。旧run-id首试产物留存，最终只计v2 1例 | [限定双后端见证](../isla/target/float-solve-evidence/fc4ce-rm6-directed-20260928/final-summary.json) `36aa0dad…2509`；与原89条rm=101见证并列，仅定向输入，不转记56cc官方57目标/77完成数，也不签17源码门。 |
| 2026-09-28，fc4官方目标隔离续跑与下一性能候选 | 旧FVVMTYPE/FVFMTYPE stage被人工中断、无最终JSON；新stage复用同IR `fc4ce909…86415`、517源码/b42二进制与完整符号域，以1800/1740/30秒、j1×T2、完整ITRACE运行；两项分别1800.64/1801.05秒外限124、make2、无最终JSON，残缺日志局部终态1145/1435，库存57/77不变。`assert_vector_num_elem_upto_128`仅在隔离副本重排`<=16`的互斥match；整数集合差异SMT为UNSAT、完整CPP/IR构建退出0。五分钟同二进制对照两侧均外限124/无求解JSON，五处Eq查询162→30、FFI 64.787→16.006秒；只签局部热点下降；同e7ba的新IR 30分钟诊断也child124/无最终JSON，Eq调用相对旧fc4 30分钟1612→384、FFI642.207→144.109秒，局部终态606→684，仍不计官方完成 | [新FVVMTYPE manifest](../isla/target/float-solve-evidence/fvvmtype-fc4ce-resume-20260928/evidence/manifest.json) `8dd4643a…f2af0`、[新FVFMTYPE manifest](../isla/target/float-solve-evidence/fvfmtype-fc4ce-resume-20260928/evidence/manifest.json) `65cbaeac…dac7a`、各目录`resume-provenance.json`；[官方双目标退出账本](../isla/target/float-solve-evidence/fc4ce-resumed-two-targets-20260928-summary.json) `b954049d…04d3`、[隔离候选清单](../isla/target/float-solve-evidence/num-elem-order-candidate-20260928/source-manifest.json) `10649f20…c8b2`、[完整构建](../isla/target/float-solve-evidence/num-elem-order-build-20260928/model-build.json) `303507a1…2121`、[短诊断对照](../isla/target/float-solve-evidence/num-elem-order-candidate-20260928/short-comparison.json) `d77a2b78…0669`、[30分钟对照](../isla/target/float-solve-evidence/num-elem-order-candidate-20260928/long-comparison.json) `ed51cb64…9a95`。生产模型与正式主IR未切换。 |
| 2026-09-28，内存一致性 W21 CSR 符号化与 FD 恢复 | `[symbolic_registers]` 机制（pin_mask/pin_value+nonzero_groups、冲突硬失败、物化门读按路径具象化 CSR 克隆、符号后 Assert、未声明零开销）；mstatus 钉死定稿（SD/MBE/SBE=0、FS≠Off 域、MPP/MPRV/MXR/SUM/TVM/VS/UXL 全符号）；FD 恢复验收：Zcd 四 clause gen 与 G8 已执行基线逐项一致（32/32/24/24）、mstatus 模型值全量输出违例 0、zSTORE 对照零影响（128/514/6s 一致）；CSR 全量审计（satp/PMP 两难与分阶段建议、6 个 CSR 保持钉死、fcsr 挂议题） | [议题状态](../agents/memory_support_review/status.md)、[CSR 审计](../agents/memory_support_review/csr-audit.md)、[findings](../agents/findings.md)、证据 `/data1/baiyifan/tmp/isla-memimpl-w21-20260928-030550/`；worktree 898e267。遗留：STORE_FP/LOAD_FP（width 守卫+符号长度 zeros）、C_FLW/C_FSW RV64 死、PMA 符号 size 与 CSR 符号化共存未端到端。 |
| 2026-09-28，内存一致性 W20 AMO panic 根治 | IR 加载期 8 个比较算子改写位向量原生 Bvult/Bvslt（n<128 逐例等价、n≥128 唯一正确语义）；TDD 10+1 绿、isla 119/119、isla-lib 263 过；端到端 zAMO：rc=0、23s、670 gen（原 rc=134 零产物）=258 成功+408 AF+4 Addr_Align，五宽度与 aq/rl 变体齐全，amominu.q.aq 复现 Retire_Success+16B 独占事件；G3 出口基线 #1-6/#10-11 达成 | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/data1/baiyifan/tmp/isla-memimpl-w20-20260928/`；worktree 0c4fd52。遗留：AMOCAS 两臂（#7/#8）需定向约束、写阶段 fault（#9）形态难现。附带发现：/tmp 配额满致 println panic→SIGABRT 空 stderr 酷似引擎缺陷，产物已迁 /data1/baiyifan/tmp。 |
| 2026-09-28，56cc BF16局部symbolic RM独审收尾 | 既有19 PC、六成员、三配置的正常未截断helper路径证按1501依赖重hash零漂移；34封包文件`sha256sum -c`全部通过。本次仅封存历史执行，新动态运行0 | [局部证书](../isla/target/float-support-review/final-coverage/integration/p1-56cc69/bf16/independent-three-config-symbolic-rounding-enum-contract-review-v1/certificate.json) `ceb6750e…3a80c`、[BF后继导航](../isla/target/float-support-review/final-coverage/integration/p1-56cc69/bf16/resume-navigation-20260928/index.json) `c2c42e05…08ceb`；17全局/8 BF义务仍OPEN，不迁fc4或完整encoder。 |
| 2026-09-28，fc4 FVVMTYPE/FVFMTYPE首次官方stage | 两份独立stage绑定IR `fc4ce909…86415`、517源码/b42二进制；79配置预检问题0、无执行限制dry-run通过。两路`single.started`和5秒监控实际记录正确目标、1800/1740/30秒、j1×T2、完整符号域与ITRACE；约7分钟后按指示人工终止，均无最终JSON，不计自然完成 | [FVVMTYPE准备](../isla/target/float-solve-evidence/fvvmtype-fc4ce-prepared-20260928/evidence/manifest.json) `0ccc34ac…1996`、[FVFMTYPE准备](../isla/target/float-solve-evidence/fvfmtype-fc4ce-prepared-20260928/evidence/manifest.json) `d84707d7…4f81`；残缺日志/trace保留，结果以新stage另计。 |
| 2026-09-28，fc4 FVFTYPE独立诊断 | 1800.655874秒子进程124、无最终JSON；173591569字节完整Z3 JSONL有219605完成调用/2未完/0残行，FFI占匹配worker窗口97.636480%。局部601 Illegal/2 Retire/3 nonenc；完整trace正文未签，不计官方完成 | [分析汇总](../isla/target/float-solve-evidence/z3-diagnostic-fc4ce-fvftype-analysis-20260927/final-030m/summary.json) `97ebd663…9466`、[分析报告](../isla/target/float-solve-evidence/z3-diagnostic-fc4ce-fvftype-analysis-20260927/final-030m/report.md)。同e7ba二进制/518诊断runtime与a040匹配；模型仅V utils源一处变化。旧batch退出sidecar缺失，未补造；整数相等五处1612次/642.207秒为下一隔离候选，不签全域加速。 |
| 2026-09-28，fc4统一浮点67 helper与89整指令独审 | 新83＋17586 helper三方比较、独审18,240绑定零漂移；五配置原89输入的新C++/Isla完整AST/ret/102字段、8let/15aux一致，178阶段/2535845指令/异常槽沿途写0；8实际负控拒绝，native22,640绑定零漂移 | [helper独证](../isla/target/float-solve-evidence/unified-backend-build/model-valid-reg-group-eq-build-20260927/helper-crosscheck-valid-reg-group-20260927/independent-review/certificate.json) `f5313cf0…3291`、[89 native终证](../isla/target/float-solve-evidence/unified-backend-cpp-replay/sharedtrace-valid-reg-group-source-bridge-20260927/independent-cpp-initialization-review/certificate.json) `8e774fd9…02b2a`及[交付汇总](../isla/target/float-solve-evidence/unified-backend-cpp-replay/sharedtrace-valid-reg-group-replay-20260927/final-directed89/summary.json) `40296a3d…e499`。限该IR/列定输入，非官方全77或源码branch闭合。 |
| 2026-09-27，a040 RFVVTYPE两小时全域求解 | 7201.04秒timeout child124、无外信号/最终JSON/资源stop；局部1389 Retire/2782 Illegal/3不可编码，残缺trace5600260763字节、峰RSS6872184 kB；a040两归约均未自然完成，库存57/77保持 | [退出账本](../isla/target/float-solve-evidence/rfvvtype-nan-reduction-a040-2h-prepared-20260927/evidence/RFVVTYPE-timeout-audit.json) `7bfa96ef…62e3`；两官方空位待fc4新67/89独审齐后接FVVMTYPE/FVFMTYPE，独立FVFTYPE诊断另列。 |
| 2026-09-27，a040 RFWVVTYPE两小时全域求解 | 7200.76秒timeout child124、无外信号/最终JSON/资源stop；局部745 Retire/1210 Illegal/3不可编码，残缺trace2709679027字节、峰RSS3607544 kB；仍未自然完成，库存57/77不变 | [退出账本](../isla/target/float-solve-evidence/rfwvvtype-nan-reduction-a040-2h-20260927-c/evidence/RFWVVTYPE-timeout-audit.json) `5ea8a749…2066`；未把残缺trace当完整核账，下一fc4 FVVMTYPE待新版回归门齐后接续。 |
| 2026-09-27，fc4完整IR/CPP与strict/source双独审 | 完整IR仅valid_reg_group语义体变化，C++其余对象/8827884 tokens对应保持；fullIR14227依赖及负控通过。strict/source7517绑定零漂移，129region/422实际选择保持，20region/4锚点位移验证通过 | [完整结构证](../isla/target/float-solve-evidence/unified-backend-build/model-valid-reg-group-eq-build-20260927/independent-full-ir-review/certificate.json) `b2fcac07…9be6f`、[strict/source证](../isla/target/float-solve-evidence/unified-backend-build/model-valid-reg-group-eq-build-20260927/independent-strict-source-review/certificate.json) `618b90ef…8f888`；2历史空region/2归档保留，旧坐标真实负控暴露7区域错误。新67/89回归及求解收益另验。 |
| 2026-09-27，a040最终30m Z3统计/位置独审 | 155837644字节一次流读，199004完成/2未完成/544 worker（541 closed）；140分组/114 site核等。完成FFI3516.985722783秒÷匹配窗口3593.730093966秒＝97.864493%；valid_reg_group PC29为1789次/875.449186734秒，完整IR与文件位置表独核 | [最终独证](../isla/target/float-solve-evidence/z3-diagnostic-a040-fvftype-analysis-independent-review-20260927/final-030m/review.json) `8e213656…99c6c`；child124/无JSON，仅核账/查询位置，不签CPU/FP因果、优化收益或官方完成。 |
| 2026-09-27，valid_reg_group新版完整CPP/IR构建 | 新IR `fc4ce909…686415` 与同源C++构建PASS，7产物完整、79历史接口＋3状态接口保持 | [构建报告](../isla/target/float-solve-evidence/unified-backend-build/model-valid-reg-group-eq-build-20260927/model-build.json) `6a7b98c2…c675f`；完整IR/strict-source独审、20region/4锚点迁移及新67/89实际回归继续，不迁a040动态结果。 |
| 2026-09-27，a040匹配基线Z3诊断退出 | 同e7ba诊断二进制/1800-1740-30秒/两线程/全输入域；1800.60秒child124，无signal/资源stop/最终JSON，局部2 Retire/536 Illegal/3不可编码；查询日志已冻结待最终统计独审 | [退出账本](../isla/target/float-solve-evidence/z3-diagnostic-a040-fvftype-20260927/evidence/diagnostic-exit-audit.json) `cdfbd2b8…5b53d5`，JSONL `347f964a…acf8`；独立诊断不计官方完成，后续validreg须使用相同二进制与预算对照。 |
| 2026-09-27，valid_reg_group生产应用与双strict | 单点应用e140后像，仅目标文件729→730行；931源逐项符合expected、其余930不变。普通179.08秒/SYMBOLIC185.84秒完整strict均exit0，全程无漂移 | [生产交接](../isla/target/float-solve-evidence/valid-reg-group-production-20260927/handoff.json) `cec4a3be…f4fe0`；完整CPP/IR及20region/4锚点实际迁移待构建，旧a040回归不迁记。 |
| 2026-09-27，nan86f最终30m Z3统计独审 | 157818104字节一次流读，199501完成调用/545 worker（542 closed）、2未完成/0 partial；146分组/114 site及top表全核。完成FFI3519.092413404秒÷匹配worker窗口3593.033153190秒＝97.942108%，closed97.904266%；valid_reg_group PC29为1789次/843.498757342秒 | [最终独证](../isla/target/float-solve-evidence/z3-diagnostic-nan86f-fvftype-analysis-independent-review-20260927/final-030m/review.json) `9a9ea14e…8427c`；child124/无JSON，有限PASS只签核账和调用位置，不代表CPU/FP成本、性能收益或官方完成。 |
| 2026-09-27，a040统一公共接口身份核定 | 190 typed声明＝186 C++ native＋4 Sail工具，对应82个不同FP原语名；当前模型调用97 FP实例/45名。a040/live/P1七adapter同字节，工具链及实际TLS/FAST/WIDE/EXTRA构建链、三个环境TLS符号核对通过 | [核定简报](../isla/target/float-solve-evidence/unified-backend-current-interface-audit-20260927/brief.md) `34044196…c2bd3`、checks `d5430336…e2eb`。可复用73ac完整190声明/251生成方法fixture证；本轮为身份核对，非重新执行全矩阵或任意值域证明。完整模型仍按进程隔离。 |
| 2026-09-27，valid_reg_group末尾相等隔离组件独审 | 共用无约束bv5/int128的两条完整符号路径差异UNSAT；768具体输入对、3904次CPP helper执行、8项strict/生成命令通过，错误IR被真实SAT拒绝；2293依赖零漂移 | [组件独证](../isla/target/float-solve-evidence/valid-reg-group-final-equality-design-20260927/independent-review/certificate.json) `1e7763cf…efa99`；仅末尾相等换用既有option(int)/eq_anything，guard/pow/mod/转换顺序保持。组件PASS，生产完整构建/严格区域迁移及实际求解收益另验。 |
| 2026-09-27，86f独立Z3诊断最终退出 | 1800.55秒外限child124、无信号/最终JSON/资源stop；局部2 Retire/537 Illegal/3不可编码，峰RSS3663104 kB；完整查询日志157818104字节已冻结，最终查询统计待独审 | [退出账本](../isla/target/float-solve-evidence/z3-diagnostic-nan86f-fvftype-20260927/evidence/diagnostic-exit-audit.json) `9cbd316d…246c`，JSONL `43b87f55…e07e3`；仅独立诊断，不计官方完成或语义PASS。 |
| 2026-09-27，86f FVFTYPE两小时全域求解 | 7200.89秒监督器child124、无信号/JSON/资源stop，整项仍未完成；官方唯一自然完成库存57/77保持 | [官方记录](../agents/float_support_review/solve-fix-official.md)，a040 RFVVTYPE于10:58 UTC以完整域7200/7140/30秒接续，与RFW并行；独立Z3诊断另列。 |
| 2026-09-27，Z3诊断固定首前缀独审 | 实际362.365秒捕获，47258完成调用/131worker/2未完成；完成FFI701.210秒÷匹配worker窗口718.657秒＝97.5723%，closed子集97.5654%；精确查询位置聚合与输入哈希独立复核一致 | [前缀独审](../isla/target/float-solve-evidence/z3-diagnostic-nan86f-fvftype-analysis-independent-review-20260927/prefix-005m/review.json) `2e6de8ee…53613`；仅有限观测wall比例，不推CPU/FP因果；open窗不延长到capture，incomplete不补FFI下界。 |
| 2026-09-27，a040官方入口精确装配独审 | 旧snapshot因报告schema/多前像拒绝、两次no-spawn失败保留；新stage517项恰1IR＋77活跃配置变化，79配置含2归档、b42构建复用链与d103/517双证全核，1210绑定及6负控通过 | [入口独审](../isla/target/float-solve-evidence/entry-adaptation-independent-review-20260927/review.json) `f43ad333…beef1`。RFWVVTYPE于10:42 UTC实际启动7200/7140/30秒全域运行，尚无完成结论；独立诊断不混入official。 |
| 2026-09-27，a040组合新版89整指令最终双独审 | 五配置/13初始化/原89输入完整物化并配对，178阶段/2535669指令/异常槽写0，8let15aux与AST/返回值/102字段全匹配；13组observer独立复跑与8实际数值负控通过 | [重放记录](../agents/float_support_review/solve-fix-replay.md)，summary `3df8df58…a22dc`，native `04a03b0d…9f609`（16248绑定）、witness `63bb5c1c…84b9d`（16149绑定）、联链 `fa31bc4c…ff7c3`。只签实际raw a040＋冻结runtime/新CPP，不冒充尚未启动的officialstage或全77/source闭合。 |
| 2026-09-27，a040 nan＋归约新版67 helper三方独审 | 83＋17586新CPP/native独立复跑、17669新IR精确tuple核对、15测试/控制全部通过；11737依赖零漂移并联完整模型/严格配置证 | [数值报告](../agents/float_support_review/unified-backend-crosscheck.md)，独证 `902c1d60…83332`，fullIR `d1031e6a…9e5f8`、strict `517a7cad…ba7ae`；仅67 helper列定输入，不签官方全域/全77/全部typed接口。 |
| 2026-09-27，Z3最小诊断v2限定独审 | 默认关闭、phase=null、独立JSONL；677封包/518源核验，24消费端控制与9默认＋9interrupt＋真实timeout1＋旧契约2通过，4180实际begin/end及旧off/v2off/v2on完整结果一致 | [诊断独审](../isla/target/float-solve-evidence/z3-call-diagnostics-independent-review-20260927/v2/report.md)，证 `10115c84…4a056`、binary `e7ba503a…10f81`；v1 phase/分析器缺陷保留为NEEDS_REVISION。可用于独立全域诊断，非FP/CPU主导或官方PASS结论。 |
| 2026-09-27，86f nan新版89整指令完整双独审 | 全63＋26/五配置/13初始化侧车，AST/返回值/102prepost及实际8let15aux一致；178阶段/2535669指令/沿途异常槽写0，13组observer独立复跑通过 | [重放记录](../agents/float_support_review/solve-fix-replay.md)，summary `668b4509…933da`、witness `c899afe3…a37d1`（13280绑定）、native `a49d144e…feb24`（15105绑定）、联链 `8414ffaf…fe4d8`；仅该版本列定输入，非官方全域/全77/source闭合。 |
| 2026-09-27，441c VFUNARY1两小时全域求解 | 7200.64秒监督器child124、无信号，make/monitor2、无最终JSON，未自然完成 | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `vfunary1-lmul-unary-441c-prepared-20260927/`；nan86f FVFMTYPE于09:44 UTC接续1800/1740/30秒全域运行，不提前使用未全审的归约候选。 |
| 2026-09-27，86f nan新版67 helper三方独审 | 新CPP/IR及native的83＋17586完整比较通过；17669新IR精确tuple检查与CPP/native独立复跑通过，19测试控制、11070依赖核验 | [数值报告](../agents/float_support_review/unified-backend-crosscheck.md)，独证 `fe432ce3…5bc06`。后续归约live V变化一项显式映射到同原hash冻结源，历史drift=1保留；仅67helper列定输入，不签全77/源码分母。 |
| 2026-09-27，完整回放trace receipt限定独审 | 21原测试＋7独立负控通过；独立7输入/3片真实回放exit0，14阶段/130683指令/异常槽写0，完整数值对象一致。六调用实际3完整读取＋3复用，9.6MB trace共读28844370B | [独审记录](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，独证 `9984f6c0…4b51c`，1810绑定；只同父进程/同epoch/原trace许可范围，保final fresh，旧工具不改，不外推大包墙钟。 |
| 2026-09-27，内存 clause 分支覆盖对照（W19+G1-G8） | 48 clause 跑批（worktree d643e0e isarch、`riscv64_difftest_mem_excluded_pma.toml`、fork 1/12、smt-timeout 1m、600/1800/3600s 三档）：45 有 JSON、4124 gen（1251 成功/1135 Load_AF/1012 Illg/712 SAMO_AF/10 VirI/4 Addr_Align）、降级 0；zSTORE 24/104 与 W15 基线逐数一致。八组五分类对照收敛：①覆盖良好（标量/压缩 B/H/LR/SC/向量段式含 first-fault 全分支/cbo-fence 全）；两次勘误（`plat_enable_misaligned_access` IR 固化 true 致普通访存 Addr_Align ②不可达仅 LR 可出；`sys_enable_fdext` 死键、FD 真实闸门 mstatus.FS，Zcf 四条 RV64 应剔除）；④缺陷 7 项（AMO min/max.q panic 全缺、LOAD_FP 符号 width zeros、终值物化脱钩、is_exclusive AK_arch、--instruction-bits panic、W/D store 零拆分写嫌疑、独占 Bool 偏置）；③集中在 VLX/VSX（5-12×）与 W/D 分块路径 | [议题状态](../agents/memsolve_branch_coverage/status.md)、[合并矩阵](../agents/memsolve_branch_coverage/coverage-matrix.md)、[SURVEY](/tmp/isla-memsolve-survey-20260927-125738/SURVEY.md)、[组报告](/tmp/isla-memsolve-survey-20260927-125738/coverage/)。AMO/VLXSEGTYPE/VSXSEGTYPE 无产物；对照为产物核对+源码归因非新动态验收；勘误一同时修订 W13 上报项⑤前提。 |
| 2026-09-27，nan＋归约组合生产严格检查 | 归约现行组件证 `c76e79d6…36e85` 与nan前件桥 `8c99975d…27b83` 通过后，仅两归约helper应用，保FDdc8b；931源精确对expected，V真实＋3行，普通181.54秒/SYMBOLIC188.28秒完整strict退出0 | [实施报告](../isla/target/float-solve-evidence/nan-reduction-production-20260927/report.md)，handoff `a79109b4…ff50c`，新完整CPP/IR构建PASS（561秒，报告 `9f47ff72…ac9ee`，IR `a0405074…dfa7d`），strict/source独审 `517a7cad…ba7ae` 与完整IR/C++ `d1031e6a…9e5f8` 均通过。归约v1异常行为差异与旧manifest漂移证均保留，不迁旧候选动态PASS。 |
| 2026-09-27，441c FVFTYPE两小时全域求解 | 7200.90秒监督器child124、无外信号，make/monitor2、无最终JSON；官方唯一自然完成仍57/77 | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `fvftype-lmul-unary-441c-prepared-20260927/`。nan86f FVFTYPE于08:56 UTC接续实际启动；不把较低RSS/少终态写成收敛改善。 |
| 2026-09-27，441c新89整指令完整配对及独审 | 五配置63＋26原输入重新物化/执行；完整AST/ret/102prepost、实际8let/15aux一致，178阶段/2529965指令/异常槽沿途写0；13组observer独立复跑退出0 | [重放记录](../agents/float_support_review/solve-fix-replay.md)，summary `aad0ffdf…413c5`、数值 `2ba4713c…4df16`、witness/source/phase `a48bdd53…b2878`、provider `b5758211…f887f`；native总证 `9fb13e89…394f6` 与联链 `e0635e97…d6b74` 已封存。限定新441c列定输入，非官方全域/全77，旧e6a证不迁记。 |
| 2026-09-27，56cc 57目标完整输出机器映射 | 57唯一自然完成目标，80416唯一回放身份＝80283gen＋91direct＋42derived；32runID、3源binary分列，各包完整source/numeric/phase证逐目标映射通过 | [机器汇总](../.tmp/unified-backend-cpp-replay-independent-57-target-scope-56cc69/summary.json) `2b858535…deefd`，target-map `52b0b27f…5f6d3`；215直接证据重hash，未重复全trace/全部传递依赖审计。排除历史18584及42encoder辅助输入，20未完、全77/source仍未通过。 |
| 2026-09-27，56cc VFMERGE完整输出双后端最终独审 | 新目录真实退出0、3524.787秒；120/120片、30603输入（30600gen＋3direct）全部完整AST/返回值/102字段一致，61206阶段/940516587指令/异常槽沿途写0；source215491497边与7615非法操作数组合逐例核验通过 | [独审报告](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，summary `119a6cfb…016fa`、数值 `39ec127c…89707`、phase `e925f35c…21b9e`、最终联证 `74eff86c…e5b5a`。首次prepare失败及旧30分钟超时保留；当前57个自然完成目标的完整输出闭环不代表全77或源码分支闭合。 |
| 2026-09-27，56cc RFWVVTYPE两小时全域诊断 | 7202.35秒外限124，监督器确认无外信号/资源止损，make/monitor2，无最终JSON | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `rfwvvtype-2h-56cc-prepared-20260927/`；唯一自然完成仍57/77，不从局部Retire数推断全域或数值收敛。 |
| 2026-09-27，nan_unbox单行ITE生产应用 | 组件独审 `55d32438…0b81c` 通过无界n切片关系、29形状和Isla/CPP各1580检查；生产仅内层选择一行改变，其余930源码相同，普通/SYMBOLIC完整strict分别186.82/194.33秒退出0 | [实施报告](../isla/target/float-solve-evidence/nan-unbox-production-20260927/report.md)，handoff `764baa22…2724`。新完整CPP/IR构建PASS（报告 `60af7f07…c9052`，IR `86f1121b…7e61f`），完整IR/C++独审 `4f0f7e08…31b26` 与strict/source `43e1e908…ba975` 均通过；新官方/helper/replay待验，不迁441c PASS。 |
| 2026-09-27，441c新版67 helper三方实际回归独审 | 新CPP/Isla/原生flags oracle的83 smoke＋17586完整语料均通过，14161全位＋1733规范NaN＋1692无效整数返回，五flags一致；独立增强Isla精确tuple类型门17669条通过，3815绑定无漂移 | [数值报告](../agents/float_support_review/unified-backend-crosscheck.md)，报告 `ae4a9a2f…7ef06`、独证 `3f197c8f…463e1`；仅列定67 helper，不签整指令、全77或源码分母闭合。 |
| 2026-09-27，56cc BF16 VV两小时全域诊断 | VFWMACCBF16_VV 7201.33秒外限124，监督器确认无外信号/资源止损，make/monitor2，无最终JSON | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `vfwmaccbf16-vv-2h-56cc-20260927/`。不计完成，唯一自然完成仍57/77；释放slot后441c FVFTYPE已按7200/7140/30秒完整域启动，结果待验。 |
| 2026-09-27，LMUL＋unary统一模型完整构建 | 普通/SYMBOLIC strict均0，931输入仅两源变化；同源C++模拟器/模型库及新IR `441c145b…5f47c` 完整构建PASS，79＋3接口齐 | [构建记录](../agents/float_support_review/unified-backend-build.md)，报告 `752f10c9…dd12`、输入manifest `a2eeba26…539ae`；strict/source独审 `2ba9c521…1313` 已通过（3735绑定、422实际选择不变），完整IR/C++独审 `37609239…e6612` 亦通过（2841输入＋36审查文件）。尚未官方运行，不迁旧语义PASS。 |
| 2026-09-27，e6a五配置89输入完整重放独审 | 63＋26唯一输入；完整AST/返回值/102字段、8let/15aux匹配；178阶段/2531598指令/异常槽沿途写0，原57 Retire/22 execute Illegal/10 Decode Illegal来源保持 | [独审报告](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，summary `1dba7eeb…e23c7`，最终证 `0d414d76…5f6ca`，身份桥v2/v3及5215依赖绑定。仅定向域，不代替官方全77及源码分支闭合。 |
| 2026-09-27，56cc VFMERGE长预算及三目标续队列 | VFMERGE 2359.20秒自然0、30603终态、215491497分支边守恒；完整回放首轮prepare于2443.29秒退出1、输入审计未通过、未分片；7615条vd=0拒绝后获实际Sail/IR guard逐case独审 `f900c97b…e8f9f`，新目录完整30603重跑已启动（工具门 `e80cc2f4…b6168`）；另RFVVTYPE/RFWVVTYPE/VFUNARY1三目标均1800秒外限124，无完整JSON | [77项执行表](../agents/float_support_review/solve-audit-batch.md)，同56cc唯一完成索引 `d0d0988a…8b05d` 为57/77，20未完；旧VFMERGE30分钟失败保留，三目标timeout不计通过。 |
| 2026-09-27，56cc续批六成功目标完整回放 | H/S FMA、H/S/D BIN_RM前五27320输入逐包独审通过；VFMV5475输入另独审通过，合计32795成功输入但七项目标中VFMERGE外限124无JSON。VFMV源trace38148123边、5472重汇编及10950阶段观察全部核过 | [逐包独审](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，前五快照 `12003f32…57d7`、VFMV `2d980eed…6f612`，失败/交接 `78332c86…9cc`。同56cc跨stage共56/77自然目标，预算/runtime分列；七总PASS不成立，VFMERGE另启2h完整域运行。 |
| 2026-09-27，内存一致性 W18（S4）pipeline 地图假设过滤 | pipeline 解析 pma_regions size 模型值并按假设无关口径过滤（成功<真实顶界/fault≥，不一致跳过 reason=map-hypothesis-mismatch 并计数）；--map-limit 可配（默认 0x80000000000）；修复无 vreg 条目 8 字节占位 .data 与低地址用例相撞误判 code-overlap；测试 61/61（基线 44+17）；端到端：W17 case0 真机 GOODTRAP（1.39s，pre 恢复+U 态 payload+post 校验全过）、case1 正确跳过（hypothesis_consistent=true）、W12 ok 131 条重建 built=104/overlap=27 逐数一致且抽检 3/3 GOODTRAP、fault32 30/2 与 W13/W14 预分类一致 | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w18-20260927-104711/`（含 RESULT.txt）；根仓库 5ba0cec→6c56001，worktree 至 d643e0e 不变。遗留：多符号 region 仅记录 sizes、zLOAD 符号条目不支持（出现即报错）、--map-limit 不影响 preclass 口径；mcause 断言与 ④⑤ 分歧维持上报不修。 |
| 2026-09-27，sharedtrace新增23官方目标全量闭环 | 9692/9692=9624 gen＋55直接负例＋13派生负例，19384主阶段/260610144指令/沿途异常写0；完整trace47438081边、9233重汇编及391实际Illegal guard逐条独审。原两BF16 prepare失败保留，补输入证据后新目录完整通过 | [最终独审](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，证书 `12a39845…aec39d`、phase `dc88188a…177b2`、guard `25d0d16a…215f`。仅新23目标列定完整输出，旧25910不迁记，完整闭包纯读仍FAIL、全77/source branch未闭合。 |
| 2026-09-27，e6a完整IR与严格配置实际行为迁移 | 组件364形状/1040路径证明通过；完整2057函数仅execute局部变化、全局22494 SSA一一映射与6负控通过。129保留配置的实际选择集合旧新相同，127非空＋2历史为空，422 actual/470 overlap，历史退役1、新增退役0 | [IR记录](../agents/float_support_review/solve-fix-ir-generation.md)，IR `e6a3232d…7d27e`，结构 `dcb524a9…dd179`、SSA `9590c217…63bf55`、strict `7681cf6b…5464e`。旧“129均实际命中”不成立；不改配置掩盖历史空限制，性能与完整回放另验。 |
| 2026-09-27，内存一致性 W17（S2）PMA 边界符号化 | Spike 三点全过（plausible 放行符号 List(Struct)、defaults 注入后执行链完整消费、zrange_subset 符号比较自然分叉 3 路径 Sat）；端到端钉址 sb@0x80001000 同址两类路径——Retire_Success+写事件（size=0x1002 界内）/AccessFault（size=0x1000 界外）3/3 稳定 ~1.0s；具体基线回归一致、超域对照 x31=2^45 单 fault 证域约束生效；回归 119/119、fmt 过（预存 enum sort 崩溃 stash 对照无关） | [议题状态](../agents/memory_support_review/status.md)、[计划](../agents/memory_support_review/plan-pma.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w17-091536/`；实现 6 文件 +735（PmaSize 双态、size_bounds 默认 [0x1000,2^43) 锚 emu 顶界、checkpoint 前注入、solve_pre_state 侧通道输出 size），worktree d643e0e、根仓库 8631735。遗留：首跑一次终值查询降级（高载偶发）、多 region 符号化未压测、属性符号化（S3）未做、符号边界用例重放需 pipeline 过滤（S4 职责）。 |
| 2026-09-27，三组实际异常状态observer全量补证 | D1096＋wave6230＋历史18584，共25910输入/51820实际ext_decode＋execute阶段/779354630指令，沿途隐式异常写0、typed初末相等；两后端完整结果与旧观察逐条匹配，4worker全exit0。最终独审2761文件绑定、全ID与canonical hash及48后端launch序列通过 | [完整独审](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，证书 `bb1a2459…b7fa`，总summary `f1805425…787c`。旧runtime＋唯一只读getter，完整闭包纯读仍FAIL；13 encoder专项和新同锁observer另列，不混计，仍非全77及源码闭合。 |
| 2026-09-27，trace共享版FVFTYPE完整30分钟对照 | 1805.04秒外层124、make2，无JSON；局部17 Retire/24990 Illegal/3 nonenc、无匹配执行/SMT异常。345条从spawn前开始的5秒资源采样：峰值RSS34.8GiB、最少可用105.7GiB，未触止损，trace28,924,314,971字节 | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `fvftype-sharedtrace-j1-56cc-20260927-080749`、binary `0c73a17e…`。旧j1约697秒RSS119.5GiB受控停止；本轮证明资源改善，目标仍未完成，残缺trace不冒充完整目标。 |
| 2026-09-27，内存一致性 W16 rv64_target_trait 清零 | 根因＝测试断言未跟上 fd92696 设计变更（x0/PC 排除从 setup_pre_state 上移到 reg_list，承重逻辑非环境依赖非回归）；按新语义改断言后 `cargo test -p isla --lib` 118/118 全绿、预置失败清零；顺带发现 RV32::reg_list 仍旧语义 (0..32)+PC 但 solve 路径 RV32 panic 不可达，记入遗留 | [findings](../agents/findings.md)、[议题状态](../agents/memory_support_review/status.md)、证据 `/tmp/isla-memimpl-w16-20260927-084122/`；worktree 21b4388（59e2b5d→f1fb43f→21b4388）、根仓库 b11a6f6→8cadc13→608f756。 |
| 2026-09-27，内存一致性 W15 非单调销案与 pma size 勘误 | 销案：W14"2^43 顶界非单调"为伪异常（探针实际钉 2^47，JSON x31 误读）；根因为 size=0x7FFF80000000 配置笔误（12 位十六进制多一个 F，base+size=2^47），W13 报告第 34 行推荐值算错作废，正确 0x7FF80000000；35 探针（W14 22+W15 13）按 Sail range_subset 环绕语义手算与实测 100% 吻合，非 Isla bug。修复复验（worktree commit f1fb43f）：钉址 13/13 全过、[2^31,2^43) 完全单调；green 全量 24 OK/104 FAULT 计数不变、24 写事件全部归入 8TB 内（修正前 20 条在外）；`cargo test -p isla --lib` 117 过/1 败（rv64_target_trait 为 HEAD 预置失败，stash 验证） | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w15-20260927-080623/`；fault32 9→0 零影响；green 24/104 成为修正后基线；W13"emu RAM=8TB"维持。W14 脚本 ISLA_RISCV_BUILTIN_* 在当前源码不存在（无效遗留，无害）。 |
| 2026-09-27，隐式异常let正常返回域补证 | 两IR/两root固定点独立复算一致，13负控通过，实际runtime初have_exception=false、无shadow与非Poison/Ctor或Bits/SAT门槛逐项匹配；指定正常返回域不写隐式异常lets，独审消费6401文件绑定 | [最终补证](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，架构 `7f606935…b648`、独审消费 `4cbc8ca9…e521`。恢复348147/56cc历史18584、新D1096、wave6230的列定成功输入双段语义签收；完整调用闭包纯读仍FAIL，异常路径不签，新observer回归另记。 |
| 2026-09-27，内存一致性 W14 PMA 8TB 对齐+PMP 钉死+预分类 | isla WT 配置 `riscv64_difftest_mem_excluded_pma.toml`（pma size→0x7FFF80000000；pmpcfg_n={bits=0x1f}/pmpaddr_n=全1 NAPOT-RWX，sys_pmp_count=16 为 IR let 故 const_primops 死配置）+ 根仓 pipeline.py 预分类（tests +9 共 44/44）；定向 c015/c030 假 fault 消失（92f+28o→1 成功带写事件）、5 条 @0x90000000 转成功、图外对照（0x6ffffffc/0x10000000/2^43 恰界/+0x100）全 AccessFault 边界精确；green 重跑 131 成功/2479 fault/107 图内假 fault → 128 gen=24 成功/104 fault/0（路径坍缩为 PMP 符号分支消除的预期）；fault32 复跑 9 失败→0（30/30：5 顶界+2 假 fault 转 GOODTRAP、2 低位错位预分类 skip），ok 回归 15/15 | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w14-20260927-065108/`；isla WT 收口 commit 59e2b5d（W2-W14，17 文件 +5682/−471）、根仓库 b11a6f6。④⑤ 真分歧上报不修；W15 候选：2^43 顶界以上放行非单调（2^43+1/2^44/2^47−ε 放行，2^43/2^43+0x100/2^47/2^63 fault），与 range_subset 环绕语义手算矛盾，需 IR 级定位，不影响 ≤2^43 与既有重放。（W15 勘误销案：探针误读，见下条。）
| 2026-09-27，56cc单目标FVFTYPE资源诊断 | j1×2worker、1800/1740/30，约697.15秒因资源策略终止：RSS/HWM125,275,944kB，supervisor记录外部TERM并收束顽固组、return143，make2；4801 Illegal＋3 nonenc局部终态、0 Retire，无JSON，5.43GB trace。52条资源采样覆盖23:41:01–23:45:16Z，起始约运行7分18秒，前段未采 | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `fvftype-j1-56cc-20260927-084800`。143为人为external_resource_stop，不当SMT错误或预算外限；全部PID已收束。手动PATH Python缺os.pidfd_open先安全拒绝，后核验supervisor身份再局部TERM；兼容修复与trace共享优化继续。 |
| 2026-09-27，solve退出清理修复 | 旧全局pkill改为当前timeout专属进程组收束；真实uutils顽固孙进程反例保留。10项真实进程测试通过，Astra独立复跑10/10（7.229秒）；508个原冻结文件含Rust同字节，两个既有脚本变化及新监督器/测试单列 | [清理证据](../isla/target/float-solve-evidence/solve-process-cleanup-20260927/README.md)，架构独审 `306ce57f…c849c`。只授权新j1运行入口，未改变IR/数值runtime；跨session逃逸不在合同内，旧j8信号原因不据此倒推。 |
| 2026-09-27，重放纯读证书漏项勘误 | 代码核实globals只收显式Register/Let，漏frame注入的current_exception/have_exception/throw_location；let赋值不产WriteReg，动态事件白名单也未补上。旧348147及新56cc decoder/encoder完整纯读判定不充分 | [独审修订](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)。原数值/AST/ret/102post与8let/15aux匹配事实保留；完整双后端等价待修复及新证据，旧冻结PASS不改hash，按本勘误缩限。 |
| 2026-09-27，56cc首轮j8全77长批资源中断 | 1800/1740/30秒、8目标×2worker、完整trace，06:46:37启动；多向量进程各17–28GiB，交换空间满。停止后26自然完成、6信号退出（1项137、5项15）、8人为中断，其余未启动；只按本stage验证PID树停止，make.rc=-9，证据保留 | [官方记录](../agents/float_support_review/solve-fix-official.md)，stage `official-56cc-long-20260927-064348`。cgroup OOM kill为0，尚不归因为内核OOM；26项另做完整重放。检查全局退出清理并改为j1带内存监控续跑，不缩输入域。 |
| 2026-09-27，56cc官方D FMA代表全输出闭环 | 自然exit0、86.50秒；1096终态=840 Retire＋252 Illegal＋4 nonenc，1092 gen无抑制。全部汇编/trace守恒，新Isla/CPP 1096/1096完整AST/ret/102post与初始化匹配；独审重跑全部重汇编及trace、核2245文件绑定PASS | [完整双后端独审](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)，证书 `db60facd…866b6`。仅该官方代表；同批V FMA外限124，全77与source branch未完成。 |
| 2026-09-27，56cc告警完整展开 | 普通/SYMBOLIC strict `--all-warnings --just-check`均exit0，无剩余suppression；普通24 Deprecated与v7日志相同，SYMBOLIC另有旧4 V部分匹配及新1 AMO value部分匹配 | [告警审计](../agents/float_support_review/tools/unified_backend_model/warning-audit.md)，证书 `e3f8db65…f33a5`。新AMO提示对应非法opcode保留MatchFailure，真实decoder matcher→value域已独审；不据编译检查声称无UB或官方运行全部通过。 |
| 2026-09-27，56cc定向与严格trace复验 | 9,583输入/27,455终态，87组严格PASS；scalar5413/15305、V3228/9396、BF942/2754；M9307/U138/S138分别记账。最小63、FD4/VPR48另通过，额外19输入及trace亦通过 | [覆盖集成索引](../isla/target/float-support-review/final-coverage/integration/p1-56cc69/strict-audit-index.json) `283b4acc…d5b52`，结果索引 `07f7e6ba…c790a`。绑定新56cc/各实际配置，新增见证的源码义务消费继续；不代表全部source branch闭合或官方77完成。 |
| 2026-09-27，内存一致性 W13 fault 分歧裁定（只读诊断） | 实测+源码（SoC.scala:335 memRange、Parameters.scala:568 SimMemSize=8190GB）证实 emu 有效 RAM=[0x80000000,0x80000000000) 8TB；探针 0x90000000..0x1000000000 放行、0x9/0x2ff/0x80000000000 fault。9 条 fault 失败裁定 5/2/2（修正 W12 报的 4/2/3）：5 条 @0x90000000=Isla 地图顶界与 emu 8TB 不对齐；2 条低地址=NEMU mcause6 vs emu mcause7 真分歧（difftest 内部不一致）；2 条图内=PMP 假 fault（符号 pmpcfg/pmpaddr 未关、sys_pmp_count=0 未折叠，--debug rf 证 119 fork 全在 pmp_control，green 全量 107/2479 同因，JSON 不输出 PMP 状态故重放不可复现） | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w13-20260927-053000/`；据此启动 W14（pma 对齐 8TB、PMP 钉死、pipeline 预分类）。真分歧上报不修：错位异常优先级 NEMU(6) vs emu(7)、Isla plat_enable_misaligned_access=false vs emu 支持错位。 |
| 2026-09-27，56cc的67 helper三方复验 | 83 smoke与17,586 full完整bits/五flags三方比较PASS；Astra重算全部结果并实际复跑CPP smoke/full、Isla smoke和native83，5负控检出；931构建源/166模型/125 Sail库/510 runtime来源绑定通过 | [三方报告](../agents/float_support_review/unified-backend-crosscheck.md)，独审 `7421e482…73ca6d`。CPP full 0.086秒，Isla含SAT/UNSAT证明61.939秒，不据此算速度倍率；仅67 helper与列定合同，不代表全typed接口或ISA77。 |
| 2026-09-27，56cc历史全量输入双后端回归 | 18,584/18,584 PASS（18,477 gen＋107负例），19片/4worker，204.427秒；完整AST/ret/102post、8let/15aux及逐例辅助态观察唯一性匹配；独审重核3,224文件绑定、两端全部ID，589文件最终索引零漂移 | [双后端独审](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md)；summary `cad2f88a…e7b0a`，独审 `0f2e324e…9d177`，IR `56cc69a4…9956ac`、FD `20851fdb…723d0`。历史50目标的全部seed新版本回归；不代表新官方77输出或源码分支闭合。 |
| 2026-09-27，56cc完整IR结构与精确region退役 | V完整IR结构PASS（`afa7d113…af687`），AMO完整IR结构PASS（`cd6090cf…d0d6`）：核同源931文件与7构建输出、真实guard闭包及四encdec入口；V消除纯判断分叉。单region退役授权PASS（`72e53ee2…c4fb`），旧d012→348147函数桥接成立，新valid_rd_mask为0 Jump | [架构记录](../agents/float_support_review/solve-fix-architecture.md)、[IR记录](../agents/float_support_review/solve-fix-ir-generation.md)。IR `56cc69a4…9956ac`；精确1条退役、余129项严格迁移及79配置最终独审通过（`0ab22029…72e8f`），新官方代表准备运行，不代表77完成或源码分支闭合。 |
| 2026-09-27，内存一致性 W12 pipeline.py 内存上下文重放 | `difftest-xiangshan/pipeline.py` +262/-34（`memory_plan()`/前导 sb store/0xA5 填充/post 逐字节检查+park/两遍 ELF 精确窗口/`--sample-mode`/build-summary），测试 +428（17 用例，修 4 个既有 mock subprocess.run vs Popen error），单测 34/34 绿（基线 10 过 4 error）；探针 0x8ffffff8 写读 GOODTRAP 2/2（256MB 上界成立；W13 修订：只证该地址可达，emu 实际有效 RAM 8TB）；端到端 green JSON 2610 条：成功路径 131 条→精确跳过 27 条 code-overlap（比静态 8KB 多保留 10 条）→104/104 GOODTRAP；fault 抽样 32 条 23 GOODTRAP、9 超时失败（Isla AccessFault vs emu 正常退休：4 条 ≥0x90000000、2 条低地址 0x9/0x2ff、3 条 DRAM 内；W13 修正分类为 5/2/2，见 W13 条目）；抽查 4 条汇编与 JSON 逐字节一致 | [议题状态](../agents/memory_support_review/status.md)、[计划](../agents/memory_support_review/plan-pipeline.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w12-20260927-050541/`；改动仅限 pipeline.py/tests/README 三文件。9 条 fault 分歧 W13 已裁定 5/2/2（非管线缺陷）；mcause 断言、按平台地图过滤、多指令序列、MMIO 未做。 |
| 2026-09-27，内存一致性 W10（S1）pma_regions 配置地图 | 单测 6/6 GREEN（config 4+target 2）、`cargo test -p isla --lib` 117 过+1 预存红、isla-lib 单线程跳 3 预存 enum 崩后 250 全过、fmt 过；shell `t_pma_regions_config_error_hard_fails` PASS（`t_pma_regions_store_writes_in_config_ram` 180s 盒 SKIP，600s 证据覆盖）；三件套 3/3；zSTORE 1/12 预算、600s 盒三组：RED（旧二进制配置被忽略）逐项复现 W9 基线 2579/2554/25/19，GREEN（RAM-only 地图 [0x80000000,0x90000000)）2610/2479/131——131 写事件全落配置地图内、地图外成功写 6→0 转为 fault、max addr=0x8fffffff 边界精确，UNCONF（新二进制未配置）与基线逐项一致 | [议题状态](../agents/memory_support_review/status.md)、[计划](../agents/memory_support_review/plan-pma.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w10-20260927-032747/`（RESULT.txt/judge.py/三组 JSON）；未配置不注入，IR 与模型零改动。success 25→131 归因（PMA 链 fork 减少 + MMIO 段转 PMA fault 路径）只记现象；S0 重放地图 DRAM [0x80000000,0x90000000) 与 difftest DEFAULT_EMU_RAM_SIZE=256MB 一致但为编译期宏，emu 构建覆盖未确认（W13 修订：该 emu 实际有效 RAM 8TB，256MB 宏不约束 emu）；跨层重叠组合未校验、rom 别名 write_idempotent=T 语义存疑。 |
| 2026-09-27，V4+AMO同源完整构建 | 全新离线构建PASS，931文件快照前后哈希一致；C++模拟器及IR `56cc69a4…9956ac` 生成，79历史接口和3个direct接口齐全 | [构建报告](../isla/target/float-solve-evidence/unified-backend-build/model-v4-amo-20260927/model-build.json) SHA `d6b825af…47259`；CPP `96d18cea…`、头 `f79d0009…`、模型库 `3dbc3b43…`、模拟器 `c2e3830d…`。只代表构建及接口检查；实际fullIR guard/异常接线与本版语义/求解门槛另验，旧348147证据不转记。 |
| 2026-09-27，V4纯判断与AMO格式组件独审 | 两组件限定PASS：V4旧60条SAT路径及新四SEW各一未知SAT、完整四Bool/状态差异UNSAT，错误返回负控拒绝；AMO非E/E完整bits32 441/721 SAT、7自由payload/raw i64正向结构关系、域扩张负控拒绝 | V4[独审](../isla/target/float-solve-evidence/fp-legality-20260927/independent-review/review.json) SHA `42f923e5…9c3fa`，AMO[独审](../isla/target/float-solve-evidence/amo-layout-20260927/independent-review/review.json) SHA `def63782…4ac63`。AMO简化sentinel只证明生成顺序，不冒充真实guard全部语义；条件放行合批生成，完整IR中真实guard/异常出口/正反向顺序仍待核，性能尚未通过。 |
| 2026-09-27，历史全部输入在统一双后端重新配对 | 18584/18584通过：18477 gen+83直接负例+24派生负例，19片、4个流水worker，端到端201.601秒；新Isla逐例观察唯一性及CPP完整AST/ret/102post匹配，8let+15aux实际核验 | [汇总](../isla/target/float-solve-evidence/unified-backend-cpp-replay/p1-348147-20260927/historical-full-paired/summary.json) SHA `4c5d1995…abcb5`；IR348147、FD20851、cpp-r03，初始化scoped证书 `e8ee1f7e…2bbbf`。历史1dcc输入逐项保留来源，非新官方77输出；whole77/source-branch仍false；[最终独审](../agents/float_support_review/unified-backend-cpp-replay-independent-audit.md) `7d84219a…d71ee` 通过，662文件[证据索引](../isla/target/float-solve-evidence/unified-backend-cpp-replay/p1-348147-20260927/evidence-index.json) SHA `679875a5…3bc42` 零漂移。 |
| 2026-09-27，统一IR348147定向与完整trace复验 | 9583/9583输入、27455终态通过；28个配置任务/87组，标量5413/15305、向量3228/9396、BF942/2754。三族每组按新25711 Jump目录核实际trace、初始化/R1、终态及来源桥接；最小63与FD4/VPR48另过 | [总严格索引](../isla/target/float-support-review/final-coverage/integration/p1-348147/strict-audit-index.json) SHA `92dfd023…2fffa`；[结果索引](../isla/target/float-support-review/final-coverage/integration/p1-348147/result-index.json) SHA `f10b7626…67587`；[direct](../isla/target/float-solve-evidence/direct-state-p1-348147/reports/summary.json) SHA `b0e9d977…f6d5`。三族源码arm/static证书未迁记，source_branch_closed=false；普通求解预算/全77另验。后续性能源码变化须另冻复验。 |
| 2026-09-27，统一模型完整Sail告警展开审计 | 冻结v7以补丁Sail运行普通/SYMBOLIC `--all-warnings --just-check`均exit0；普通24条均为既有显式effect注解弃用，SYMBOLIC另有4条已记录的V不完整match；未留suppressed项 | [告警审计](../agents/float_support_review/tools/unified_backend_model/warning-audit.md)、[展开证据](../isla/target/float-solve-evidence/unified-backend-model/20260927-warning-all/warning-expansion.json) SHA `66c50971…e304e2b1`。三份effect源与旧版本逐字相同；仅typecheck，未重复生成模型。C++现行编译旗标下无报告，其屏蔽诊断及未启用sanitizer边界另列，不推导无UB。 |
| 2026-09-27，统一模型67 helper三方独审 | 限定PASS：83 smoke与17,586完整语料的真实CPP/Isla结果位、五flags相同，独立native按NaN/ISA整数合同比较通过；独立CPP重跑逐字一致 | [完整报告](../agents/float_support_review/unified-backend-crosscheck.md)、[独审](../.tmp/unified-backend-crosscheck/independent-review/final-review.json) SHA `347cb58d…50f21`；[最终绑定](../.tmp/unified-backend-crosscheck/independent-review/manifest-binding-review.json) SHA `b006521d…14504`；核920模型源、166同源Sail、67真实Model方法、三静库及新IR348147。CPP执行0.064秒，Isla含SAT/差异UNSAT为47.140秒，不作速度比；首次CPP未加载JSON失败保留并已修。不代表全部输入、ISA或源码分支闭合。 |
| 2026-09-27，统一IR348147两个官方热点 | 两项均外限124，make2，全组未通过；同300/270/30秒、2目标×2线程、qfaufbv、全ITRACE，不采样或固定符号状态 | [代表批](../isla/target/float-solve-evidence/representatives-3481-20260927-041103/evidence/representatives-run.json)，目标FVVMATYPE/F_MADD_TYPE_D；严格79配置/130活跃region已迁移核对。继续分析真实trace，未启动新全77；1dcc的50完成/27超时保持历史。 |
| 2026-09-27，1dcc定向追加稳定索引v3 | 9583/9583结果、27455终态：标量5413/15305，向量3228/9396，BF16 942/2754；Machine9307、User138、Supervisor138；最小63与协议3另列 | [结果索引v3](../isla/target/float-support-review/final-coverage/integration/result-index-v3.json) SHA `cc93ea74…3bc89`，旧9152与9561索引保留。限定IR1dcc及列定配置/输入，`source_branch_closed=false`；不计新348147复验或全域77通过。 |
| 2026-09-27，统一C++完整模型恢复构建 | v7 920文件补全并逐项校验后，`cmake --build ... --target sail_riscv_sim --parallel 4` 自然exit0；生成CPP、共享模型/SoftFloat/runtime静库及完整模拟器均产出 | [构建记录](../agents/float_support_review/unified-backend-build.md)、[来源补件绑定](../isla/target/float-solve-evidence/unified-backend-build/model-p1-v6-20260927/cpp-source-v7-bind.json) SHA `d4a31e79…`；生成头 `45fd0f83…`、源 `3f2af389…`、模型库 `8cd6d91d…`、模拟器 `2251afe3…`。安装Sail未改，使用隔离补丁工具链；此为完整构建PASS，helper三方/初始化兼容/完整指令状态另验，原v6失败保留。 |
| 2026-09-27，统一IR348147共享helper完整数值语料 | Isla侧限定PASS：67 helper、17,586/17,586真实输出，普通体trace、SAT、单完成路径及结果位/五flags差异UNSAT；smoke83另过。完整执行47.140秒，runner构建18.725秒 | [工具/合同](../agents/float_support_review/tools/unified_backend_crosscheck/README.md)、[完整报告](../.tmp/unified-backend-crosscheck/isla-p1-v6-full/summary.json) SHA `ab021c7d…83f59c`；输入SHA `3a701790…912216`，冻结runtime与1dcc同版。独立SoftFloat oracle，NaN只屏蔽native payload，ISA无效整数饱和值完整比较；CPP尚待链接，状态为PASS_PROOF_ONLY，非三方或整指令PASS。 |
| 2026-09-27，统一完整模型IR生成及快照修复 | 新IR `348147f8…aac061` 实际生成exit0/388.687秒，79历史接口齐；两decoder的378 constructor顺序、四guard结构独审通过。C++首轮因快照遗漏SoftFloat平台源码FAIL，已修冻结规则并以v7补全，链接待验 | [生成记录](../isla/target/float-solve-evidence/unified-backend-build/model-p1-v6-20260927/ir-generation.json) SHA `46f9c877…`；[结构独审](../isla/target/float-solve-evidence/decoder-layout-negate/full-ir-348147-review/review.json) SHA `8d545f0d…c18ab`；[统一方案](../agents/float_support_review/unified-backend-plan.md)。v6 manifest `749c3c5b…` 保留，v7 `7e945fba…02093` 含920文件，两版Sail树相同。仅生成/结构门槛，不代表完整双后端数值或77项PASS。 |
| 2026-09-27，C++完整指令重放工具历史模型验证 | 历史concrete-match：102字段高半部样例、16项控制、选定50clause的72条实际gen通过；decoder架构写/隐藏CSR写/内存回调/Sail异常注入拒绝，5项协议故障检查通过 | [工具](../agents/float_support_review/tools/unified_backend_cpp_replay/README.md)、[证据索引](../.tmp/unified-backend-cpp-replay-20260927/evidence-index.json) SHA `7bc8f670…94c61e`；r04 runner `ef71b200…`，最终2进程2例和r03所选72例分版本记录。真实旧模型，非共享P1验证，非全量；同源模型/配置、aux证据与新IR绑定尚待完成，不计全77或完整CPP replay PASS。 |
| 2026-09-27，内存一致性 W9 excluded 判死区域 | 替换 W8 白名单后单测：RED 106 过/10 失败 → GREEN `cargo test -p isla --lib` 115 过 + 1 预存红、isla-lib 223 过（+预存 enum 崩）、fmt 过；1/12 预算、600s 盒两档：默认档复现 W8 基线逐项一致（2631 gen/2554 AccessFault/77 Retire/52 写事件落 MMIO），判死档（`region_type = "excluded"`）2579 gen（=2631−52 自洽）、写事件落 MMIO 52→0、写事件地址收缩进模型 RAM、2554 fault 不变（洞仍 trap）、成功+fault 仍并存；三件套 3/3 PASS | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w9-20260927-023425/`；`ISLA_RISCV_CONSTRAIN_ADDR_TO_REGIONS` 已被本轮删除。复跑命令所带 `ISLA_RISCV_BUILTIN_*/ASSUME_*` 为死配置（默认档与 W8 基线逐项一致佐证无效）。遗留：`# clint_enabled = true` 注释位于 `[[memory_regions]]` 之后（TOML 作用域陷阱）、判死使每次符号访存多一次 check_sat。 |
| 2026-09-27，共享浮点双后端P0隔离验证 | 限定P0 PASS：CPP31例、Isla26个Add完整bits/五flags、3非NaN f128完整位比较、NaN抽象相等及2未知入口单SAT路径；五native identity、C11及record37项ASan/UBSan检查通过 | [工具与完整命令](../agents/float_support_review/tools/unified_backend_p0/README.md)、[manifest](../isla/target/float-solve-evidence/unified-backend-p0/20260926T162859Z/manifest.json) SHA `d05ddcf5…f7b72`；Sail446fb477加patch`a19828d5…c4875`。真实共享Sail flags公式，独立SoftFloat原生flags；f64的f128链实际执行。原raw NaN→BV固定编码预期失败保留，Z3该域未指定，ISA canonical仍严格比较。未改安装工具链，不代表生产模型、完整190接口或77项通过。 |
| 2026-09-27，1dcc 全部完整目标输出重放 | 完成子集PASS：50目标18,477/18,477 gen的完整AST、返回值、102状态字段回放通过；107不可编码终态在原初态下译码拒绝且状态不变；Dead/sample/suppressed均0 | [汇总证据](../isla/target/float-solve-evidence/official-1dcc-20260927-002314/replay-aggregate-final.json) SHA `18fb2ee7…34795`，绑定本批manifest/strict audit与三波全部gen。18,076标准汇编重编码同word；401 LLVM拒绝逐case核为confirmed-illegal-operand，不计标准汇编通过。Python54/54、Rust10/10。`whole-run-complete=false`，其余27超时无JSON；不代表完整源码分支或独立CPP数值oracle通过。 |
| 2026-09-27，1dcc 全77官方求解及日志审计 | 全组未通过：50自然退出0、27外限124、0底层错误退出，make2；50项JSON/日志/完整trace终态守恒、branch edge对catalog全部有效，日志未匹配执行/SMT异常 | [新批记录](../agents/float_support_review/solve-fix-official.md)、[严格审计](../isla/target/float-solve-evidence/official-1dcc-20260927-002314/evidence/official-audit.json) SHA `ed4376e6…d99d1`；IR1dcc、manifest28fb、300/270/30秒、4目标×2线程、全trace。50项JSON共18584终态，其中12903退休；27超时均无最终JSON，不能合计为完成。全部输出重放及source branch闭合继续，不据运行器无异常认定语义PASS。 |
| 2026-09-27，c5→1dcc 实际 decoder 限定等价 | VFMACC VV、VFWMACC VF 两固定形状，四独立方向各120秒均自然退出0；完整typed AST/payload比较通过，VV正向315条外层路径/315对内层交集、反向270条外层路径/315对内层交集，VF双向各360条/360对 | [完整证据](../isla/target/float-solve-evidence/mapping-decoder-1dcc-20260927-lxm85ubv/final-proof.json) SHA `3fd93f28…d6b5e`；同Symtab克隆248函数闭包，使用实际R1/初始化/断言转换。计数按证据中的实际路径义务解释；仅两形状，不代表全decoder或全77。前次把两个方向合在各120秒内运行的timeout124原证据保留。 |
| 2026-09-27，1dcc 浮点定向与 helper/direct 回归 | 9152/9152 定向结果 PASS（标量5121、向量3105、BF16 926；26394台账终态）；277未知入口与列定数值helper组、FD direct 4/4、VPR 48调用 PASS | IR `1dcc8081…8180`、源码manifest `28fb65ee…a055e`；[定向结果索引](../isla/target/float-support-review/final-coverage/integration/result-index.json) SHA `f6e074b8…44878`、[helper](../isla/target/float-solve-evidence/helper-final-1dcc8081/reports/summary.json) SHA `8154da5f…d0e4`、[direct](../isla/target/float-solve-evidence/direct-state-final-1dcc8081/reports/summary.json) SHA `1f6124fd…d314`。定向900秒预算，默认/合法alternate域分列；source_branch_closed=false，77项官方完整求解与全部输出重放仍待完成。 |
| 2026-09-26，内存一致性 W8 区域约束语义分层 | 两档端到端（difftest_mem 配置、预算 1/12、600s、两档 RC=0）：默认档（无区域地址约束，地址全域自由）2631 gen、77 Retire（71 带写事件）、2554 AccessFault，写事件 MMIO 52 / sym_ram 内 15 / 模型 RAM 且 sym_ram 外 4，fault 路径无访存事件（trap 在访存前）；开关=开（`ISLA_RISCV_CONSTRAIN_ADDR_TO_REGIONS` 定向重放档）2579/25/2554/19 全 ∈ sym_ram，与 W7 基线逐项一致。单测：memory_model 31/31、`cargo test -p isla --lib` 114 过 + 1 预存红、isla-lib 230 过（未触碰）、fmt 过；3 个 RED→GREEN，W7 系列 10 个测试重排到开关=开档 | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w8-20260926-234713/`；isla-lib 零改动。受限：默认档 fault:success≈33:1（需更多成功路径可用定向档或采样偏置）；MMIO 符号写走成功路径（52 条 CLINT 区写事件，读写细化未做）；IR 固化 PMA 地图（[0x90000000,0x100000000) 按模型 PMA 是合法 RAM 不 trap）精确边界需重生成 IR。 |
| 2026-09-26，内存一致性 W7 显式区域联立 Unsat 修复 | 修复后单测：`cargo test -p isla --lib` 108 过 + 1 预存红、`-p isla-lib` 208 过 + 5 预存 enum 冲突、fmt 过；`configs/riscv64_difftest_mem.toml` 下 zSTORE 预算 1/12、500s rc=0 收敛：2579 路径、19 写事件全部 ∈ sym_ram（含边界）、data==post-memory 19/19 逐字节一致、pre=null（首触写）——定向模式闭环 PASS；zC_LD 预算 1/12、780s 内 3507 路径、108 事件（全部 ∈ sym_ram、pre=post=事件值、0 不一致）但 rc=124 不收敛，预算 1/9、330s 收敛 rc=0 但 0 事件，预算扫描 8→24 显示 fork 悬崖在 9↔10，"收敛且含事件"预算点 ≤780s 盒内不存在（受限如实） | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w7-1748/`（unsat_dump2..4 同构 600+ 份、user_output_backup）；根因为 PMA 首析取分支（ROM 钉死）与 sym_ram OR 链交集为空且矛盾路径死得太晚，修复语义见 findings。遗留：zC_LD 探索侧改进（读约束前移/采样偏向 sym_ram）、unsat dump Z3 命名与 isla `k!N` 撞名，均为后续议题。 |
| 2026-09-26，c5完整候选首轮77项诊断 | 77项均结束，41退出0、36外限124；41份JSON complete且suppressed=0，36项无最终JSON。日志终态40434 Retire/60961 Illegal/214不可编码，外限中的28854 Retire仍为局部结果 | [批次记录](../agents/float_support_review/solve-fix-official.md)，`official-c5cbb-20260926-204047`，300/270/30秒、4目标×2线程、全trace。该版本FmtVal有已确认的128位具体状态输出缺陷，全批仅诊断，不作语义PASS或与旧预算直接比较性能；修复后须新批。 |
| 2026-09-26，c5完整接口IR与MixedBits运行时局部复验 | 277未知、67helper、估算350+1618+420、旧12体39+24、legacy35全部通过；FD/VPR direct通过。MixedBits局部67测试与58对真实decoder结果差异UNSAT通过 | [helper证据](../agents/float_support_review/solve-fix-helpers.md)、[表示优化](../agents/float_support_review/solve-fix-mixed-bits.md)。IR c5cbb0bb… / primop6c6d5a42…；测试程序具体化兼容修复仅在外部副本。独审随后复现FmtVal的B129宽位输出错误，首轮77批降为诊断；这些helper/direct不经过FmtVal，不能据其通过推断输出序列化正确。 |
| 2026-09-26，P2冻结模型首轮真实回归 | IR d86655a4… strict生成退出0；FD完整状态/全符号flags、VPR48组direct、FADD.S/FLI.S红例转绿。相同165模型快照重建普通C++后端，V128两项SUCCESS、V256 CTest 2/2通过 | [FD状态](../agents/float_support_review/solve-fix-fd-state.md)、[VPR状态](../agents/float_support_review/solve-fix-vpr-state.md)、[C++证据](../agents/float_support_review/tools/bf16_lmul/README.md)。P2 source manifest128d59a…；完整277/helper/指令覆盖、77项、全量replay及source-arm仍待验收，尚未切主IR/config。 |
| 2026-09-26，P1新运行器三代表热点诊断 | F_UN_RM_FF_TYPE_S、VFUNARY1、FVVMATYPE均90秒外限124，无最终JSON；标量10条15秒SMT超时仍定位flags changed比较，两个向量项仅观察到Illegal/不可编码终态；全组未通过 | P1 IR f5141217…、当时新运行器、旧完整ITRACE渲染，90/80/15秒、2线程、3并发；[官方批实施记录](../agents/float_support_review/solve-fix-official.md)、[性能设计](../agents/float_support_review/solve-fix-performance.md)。P1尚未含后续纯lane/VPR修复；完整trace每项约38–723MB，不能与后续紧凑渲染直接比较性能。 |
| 2026-09-26，solve修复P1中间候选 | 严格生成IR f5141217…，79配置/132区域/22锚点通过；真实FD getter/setter、flags符号累计单路径及FADD.S旧红新绿通过。d012基线新增向量2526与三配置565条、BF16 898条定向结果通过 | [FD状态修复](../agents/float_support_review/solve-fix-fd-state.md)、[向量覆盖](../agents/float_support_review/solve-fix-vector-coverage.md)、[BF16覆盖](../agents/float_support_review/solve-fix-bf16-coverage.md)。P1未切正式IR；旧基线结果不转记后续lane优化，实际source-arm闭合与77项正式复跑待完成。 |
| 2026-09-26，内存一致性 W2-W6 实施（feat/memory-consistency） | worktree `isla/.worktrees/memory-consistency`（基于 f06371f，未提交）内：`cargo test -p isla --lib` 105 通过（仅预存失败为用户在途 `rv64_target_trait` 红测试）、`cargo test -p isla-lib` 241/241（跳过 5 个预存 Z3 全局 enum sort 冲突用例）、`cargo fmt --check` 通过；CLI 三件套（help/no_filter/c_mul）array/fresh 双档 PASS；零配置端到端闭环 PASS：默认 difftest 配置（零 memory_regions）+ 数组模型，zC_LD 300s 盒 149 条生成、14 条非空 memory-events，无预算 870s 799/799 物化、440 模型复用、435 读事件、0 超时，zLOAD 限流 1285 物化、504 读事件；JSON 判读 `c.ld x8,0xb0(x8)` 读地址/初值/终值吻合 | [议题状态](../agents/memory_support_review/status.md)、[findings](../agents/findings.md)、证据 `/tmp/isla-memimpl-w6-1532/`（zc_ld_tiny/zc_ld_zero/zload_limited）。受限如实：zC_LD/zC_SD 无预算在高载机器 600-1800s 不收敛（fork 爆炸，需预算落盘；超时路径 rc=1 但文件先写）；时间盒依赖 feature 构建；W7 显式 sym_ram 区域与模型 PMA/PMP 联立 Unsat 进行中（`/tmp/isla-memimpl-w6-1532/unsat_dump/`）；`ISLA_RISCV_BUILTIN_*`/`ISLA_RISCV_TEST_Z*_WIDTH` 为死配置。 |
| 2026-09-26，现d012非访存浮点官方与分支审计 | 77显式目标全部尝试：40退出0、36外限124、1 SMT退出1，全组未通过；新补/复跑433条定向状态记录全部PASS。11目标61条SMT超时，另1路径超时；41份JSON3474条均缺fcsr。确认96条FLI及四BF16向量clause的汇编文本问题 | [审计总表](../agents/float_support_review/solve-audit.md)、[77项执行表](../agents/float_support_review/solve-audit-batch.md)、[源码/日志合理性](../agents/float_support_review/solve-audit-log-semantics.md)。THREADS2、外限90s/路径80s/SMT15s，四隔离stage；版本/二进制/源码manifest独立复核。正常Illegal与超时分开；退出0和433定向PASS都不代表全部branch或全输入正确。 |
| 2026-09-26，最终C1类型复用与BF16修复 | V128最终IR d0123541生成退出0且与79配置同批切主；277未知SAT/单路径、67helper/估算/旧体/35legacy、24组1509状态样例覆盖77非访存clause、BF16 LMUL10及79/132/22配置检查全部PASS（列定范围），Astra独立复核 | [最终IR记录](../agents/float_support_review/ir-refresh.md)、[类型取舍](../agents/float_support_review/type-reuse-architecture.md)、[性能对照](../agents/float_support_review/type-reuse-performance.md)。A/B未交付；内部Bool/出口共享flags恢复未知门槛。完整make solve、全符号官方批次及10访存不宣称通过。同批切换后通用10/10、MRET与FCVT_S_BF16 smoke均退出0；参数见IR记录。 |
| 2026-09-26，类型复用首候选361980ea | strict生成退出0；类型32+36+3探针、BF16 LMUL10、77非访存clause的1509具体样例通过；未知f16门槛600秒退出124，仅17/90，f32/f64未跑，候选未获交付 | [实施记录](../agents/float_support_review/implementation.md#首个类型复用候选的未知输入性能门槛未通过暂停切换)、[类型架构](../agents/float_support_review/type-reuse-architecture.md)；正式IR仍c9e1bfe2，继续保持既有类型复用的flags表达式A/B。 |
| 2026-09-26，旧c9e1bfe2浮点官方77项续跑完成 | 39项底层退出0，37项外限124，F_UN_RM_FF_TYPE_S因5秒SMT查询超时底层退出1；全组未通过 | [续跑记录](../agents/float_support_review/official-continuation.md)、[77项摘要](../agents/float_support_review/tools/official_float/summary.md)；THREADS2、外限60s/路径50s/SMT5s。后半批共享主机CPU争用，不能直接比较性能；退出0不等于数值/flags语义PASS，也不转记后续类型复用新IR。 |
| 2026-09-26，浮点接续审查与 smtperf 修复 | BF16 VF e16,m8 真实编码在旧 c9e1bfe2 IR 触发断言，退出101（FAIL）；smtperf旧宏调用编译失败复现后修复，两种feature组合各4/4测试PASS；M09注释静态检查PASS | [接续实施记录](../agents/float_support_review/implementation.md#2026-09-26-接续实施与类型复用调整进行中)；BF16新源码尚待新IR动态绿灯；用户要求先审现有类型复用，不能宣布E完成。 |
| 2026-09-26，浮点 D 完整 V128 隔离候选 | Sail生成退出0，IR哈希`c9e1bfe2…`；删旧分发后67个helper、六估算体350+1618+420、旧12函数体39+24样例均先SAT后对完整结果位/五flags差异求UNSAT，277未知入口各一条路径；Astra独立复核，D固定候选门槛PASS | [完整D记录](../agents/float_support_review/d-run.md)、[实施记录](../agents/float_support_review/implementation.md)；早期仅抽样模型值及首次缓存路径错误生成退出2保留为历史；有限样例非全输入证明。正式IR及配置仍未切换，指令验收属E。 |
| 2026-09-26，浮点 E 正式源码/IR/配置同批切换 | 主Isla的旧分发已删，新V128 IR哈希`c9e1bfe2…`，79份严格配置通过官方脚本及全132region/22锚点检查；浮点通用单测10/10，旧20项迁移成35条独立SoftFloat样例35/35；主FCVT_S_BF16与MRET定向入口退出0 | [实施记录](../agents/float_support_review/implementation.md)、[旧测试迁移说明](../isla/test/softfloat_legacy/README.md)；主与外部候选91/91文件逐字节一致。普通make solve默认220项在60秒时间盒后退出137，只7项完成，不计全量PASS；全库Z3 enum单测在干净基线也FAIL。77非访存的部分子操作和RV32两Zfa已在隔离验证；10访存依赖独立内存分支，本任务未验收。 |
| 2026-09-26，浮点 E RV64 非访存首批全clause定向样例 | 三包clause集合47+20+10无重叠，恰覆盖77个RV64非访存clause；各至少一条真实编码→译码/反编码→成功退休，写回和状态差异UNSAT。标量50/50加FMINM/FMAXM18/18、其他向量22/22、BF16/ROD等34个去重样例通过 | [实施记录](../agents/float_support_review/implementation.md)、[标量证据](../agents/float_support_review/tools/e_scalar_cases/README.md)、[向量证据](../agents/float_support_review/tools/e_vector_cases/README.md)、[BF16/ROD证据](../agents/float_support_review/tools/e_nonmem/RESULTS.md)。限定具体子操作和配置，不能据clause名推全部enum/RM/SEW/VL；访存依赖独立内存分支，本任务未验收；全量make solve仍未通过。 |
| 2026-09-26，浮点官方非访存入口交接快照 | 独立副本与主浮点源码/IR/配置86文件逐字节一致；固定77项非访存名单前35项中，24项底层退出0，11项向量目标触发60秒外限（底层124、make2），后者无最终JSON；第36–44项运行中 | [逐项批次摘要](../agents/float_support_review/tools/official_float/summary.md)、[交接说明](../agents/float_support_review/handoff.md)；固定THREADS2、外限60s/求解50s/SMT5s、qfaufbv。退出0与Retire不能单独证明数值/flags正确；超时项不计PASS，其余未测。未触碰独立内存分支。 |
| 2026-09-26，RV32浮点非访存限定项隔离入口 | 完整RV32 IR中两项Zfa真实编码合法反译；FMVH_X_D、FMVP_D_X各两条可行路径的写回/五flags差异均UNSAT，隔离具体样例PASS | [实施记录](../agents/float_support_review/implementation.md)、[RV32测试入口](../sail-riscv/test/rv32_fp/run.sh)；四项Zcf为访存指令，本浮点任务不验收其内存执行；公共RV32 solve-state仍panic。 |
| 2026-09-26，当前联合Sail源码 BF16 真实指令复验 | 独立重建RV64 C++模拟器，BF16 WMA flags及NaN boxing在V256 CTest 2/2，显式V128配置两项均输出SUCCESS，退出0 | [实施记录](../agents/float_support_review/implementation.md)；Sail 0.20.1、Sail-RISC-V f8ce849加当前源码修改，外部构建留命令/日志/源码与产物哈希。仅两条C++指令测试通过，新Isla IR的BF16状态仍待E复验。 |
| 2026-09-26，浮点访存历史只读预检 | 当时快照确认10个访存clause含FLH/FSH、RV32公共入口panic，记录了当时内存分支的地址位宽疑点 | [历史审查](../agents/float_support_review/memory-integration.md)；该时点结论不描述内存分支现状。用户已将独立内存分支排除出本浮点任务，访存不计本任务PASS。 |
| 2026-09-26，浮点共享异常库隔离差分 | 算术/比较 3888/3888、转换/取整/BF16/ROD 4353/4353，SoftFloat预期下先SAT再差异UNSAT；受限符号 f32 Add/Sub/Div/FMA 各一条路径 | [实施记录](../agents/float_support_review/implementation.md)、[算术边界脚本](../agents/float_support_review/oracle/boundary_probe.py)、[转换边界脚本](../agents/float_support_review/oracle/conversion_boundary_probe.py)；固定快照、具体输入/RM为主，受限符号仅有限离散域，NaN原生payload和无效整数候选不比较；源码继续变化，当前联合构建待复验。 |
| 2026-09-26，f16 包装隔离 helper | 22/22原外部声明均有普通函数体；strict Sail、IR及C++绑定检查通过；SoftFloat完整结果位/五flags差分3042/3042，Astra独立重跑 | [实施记录](../agents/float_support_review/implementation.md)、[测试入口](../sail-riscv/test/symbolic_fp/check_f16_wrapper.sh)；839固定+2200 seeded random+3受限符号，一条完成路径且SAT→差异UNSAT。未知输入只测3个入口，正式67项、禁旧分发及指令状态仍待验。 |
| 2026-09-26，f32 包装隔离 helper | 23/23有普通函数体；算术/比较570、转换/取整/ROD/BF16 3734及Astra边界1178例完整位/五flags差异UNSAT，未知23入口单路径；Astra独立复核 | [实施记录](../agents/float_support_review/implementation.md)、[测试说明](../sail-riscv/test/symbolic_fp/f32_c_README.md)；ROD=6普通候选已先映RTZ，隔离IR哈希见记录；正式联合IR、禁旧分发和指令状态未测。 |
| 2026-09-26，f64 包装隔离 helper | 22/22有普通函数体；807个完整位/五flags样例及受限未知输入SAT→差异UNSAT、各一条路径，Astra独立重建复核 | [实施记录](../agents/float_support_review/implementation.md)、[测试说明](../sail-riscv/test/symbolic_fp/f64_README.md)；C++只查生成接线，未执行；正式IR、指令状态未测。 |
| 2026-09-26，浮点 B 最小调用链 | strict Sail/IR/C++ 结构检查与 Isla 实际执行通过；8组 f32 quiet Eq 对照 SoftFloat，受限未知输入 SAT→结果/flags 不同 UNSAT；未知 Eq/add 各一条路径；B 门槛 PASS | [实施记录及产物哈希](../agents/float_support_review/implementation.md)、[可重跑小模型](../sail-riscv/test/symbolic_fp/README.md)；Isla f4f8e45 加 A 修改，Sail-RISC-V f8ce849 加 B 修改，Sail 0.20.1。仅完整 Eq、独立 bits-only RNE 加法演示和 BF16 接口小式；正式加法 flags、其余 helper 和最终 IR 未通过。 |
| 2026-09-26，SoftFloat 独立参考工具 | 使用仓内 RISC-V specialization、after-rounding tininess 和 ROD 配置构建；7/7 组定向样例通过，涵盖算术、异常、ROD、BF16和边界 | [工具与复现命令](../agents/float_support_review/oracle/README.md)、[实施记录](../agents/float_support_review/implementation.md)；Sail-RISC-V/SoftFloat f8ce849，CMake 4.2.3、GCC 15.2.0，产物哈希见记录。仅证明 oracle 自检，不表示 Isla 或 Sail 新模型已差分通过。 |
| 2026-09-26，浮点 A 通用接口 | 先复现单独旧测试 SMT 未初始化失败，修后 `f32_add_basic` 1/1、通用测试 10/10、旧 softfloat 测试 21/21、浮点模块 31/31；Astra 复核旧 73 名保留、新 9 名及测试补项，A 门槛 PASS | [实施记录与命令](../agents/float_support_review/implementation.md)；Isla f4f8e45 加当前 float.rs/smt.rs 修改，具体文件哈希见记录。只覆盖通用原语，未生成新 IR，不代表旧专用 helper flags 或 B–E 通过。 |
| 2026-09-26，BF16 VF 活动元素累计 | 旧模型新增真实汇编测试 `vl=0` 失败 `FAILURE: 2`；修后新增 WMA flags 和既有 NaN boxing 两条 CTest 2/2 通过 | [实施记录](../agents/float_support_review/implementation.md)、[下方复现命令](#bf16-vf-定向测试命令)；Sail-RISC-V f8ce849 加 BF16 修复，Sail 0.20.1、Clang 22.1.8、RV64/VLEN256 C++ 模拟器。生成后共享异常源码又变化，当前联合源码和正式 V128 IR 待复验；不代表完整 BF16 数值或 Isla PASS。 |
| 2026-09-26，浮点计划与文档收尾核对 | 统一职责、参考来源、A–E 顺序、67/12/79/89 的范围及历史修订；名称集合、文档本地链接/锚点和空白检查无误。同日再复核D/E集成边界、RV32限定项、10个访存依赖、BF16早期接口门槛和agent写入边界 | [文档核对记录](../agents/float_support_review/documentation-review.md)、[现行计划](../agents/float_support_review/plan.md)；Isla f4f8e45、Sail-RISC-V f8ce849；仅改文档，未运行 Isla 功能测试，不新增浮点 PASS。 |
| 2026-09-26，浮点接口全量清单 | 73个通用primop、79个Sail/IR helper名称对照；ITE及支撑层静态核对；CLI Z3 4.16.0小式确认比较/min、打印与简单混合公式 | [参考总表](../agents/float_support_review/reference-list.md)、[原语检查命令](../agents/float_support_review/inventory-primops.md)、[支撑检查命令](../agents/float_support_review/inventory-support.md)；基线Isla f4f8e45/Sail-RISC-V f8ce849。新列ROD、BF16 flags及union ITE等问题，均未运行Isla动态复现，不作为完整浮点PASS。 |
| 2026-09-26，内存分支 f06371f 静态调查 | 确认初始内存接线、同址读写规则未接通、事件逆序及压缩访存未续执行 | [详细报告](../agents/memory_support_review/report.md)；远端版本已核实，未构建或运行该分支，不作为动态 PASS；0008fae 旧基线另行解释。 |
| 2026-09-26，浮点分层设计源码核对 | 确认已有通用ITE、具体FP输入缺口、Sail flags布局/类型别名差异及默认V256生成配置 | [细化方案](../agents/float_support_review/refactoring-plan.md)；仅静态核对，接口和算法示例未编译，不作为动态PASS。 |
| 2026-09-25，浮点ITE与边界审查 | 全量核对8文件diff，15处ITE调用均位于float.rs；区分原生FP、异常模型和ISA策略 | [全量清单](../agents/float_support_review/ite-boundary.md)；源码/标准文档审查，未动态验证或实施接口调整。 |
| 2026-09-25，浮点分支扩展复核 | 远端仍为1a1910e；补充Sub NX、NaN/invalid NX、整数转换结果与边界问题，核实RVV复用及测试缺口 | [详细报告](../agents/float_support_review/report.md)；只读源码推导，未构建或动态测试，不作为PASS。 |
| 2026-09-25，项目级文档重构 | 原 101 个 agent 文件留在原位；新规范链接与 Python 静态检查通过 | [实施与修正记录](../agents/agent_collaboration_rules/migration.md)；历史缺失目标和基准 binary 门槛单独记录。 |
| 2026-09-25，浮点分支静态审查 | 找到符号 rm、Eq/qNaN、FMA NV 三类问题 | [审查状态](../agents/float_support_review/status.md)；未在该分支重新构建或动态测试。 |
| 2026-09-25，V IR/workaround | 新 RV64 IR 哈希与 79 份严格配置绑定，67 个 region 坐标校验通过 | [验证状态](../agents/v_symbolic_ir_workarounds/status.md)；适用所记源码和 IR 哈希。 |
| 2026-09-23/25，V 去重性能 | 四类样本、三轮 A/B 与 helper 对照；未见明显性能退化 | [报告](../agents/v_symbolic_dedup_perf/report.md)、[原数据](../agents/v_symbolic_dedup_perf/results-final.json)；不能外推全量指令。 |
| 2026-09-23，依赖初始化 | `init.sh` 静态与隔离验证通过，脏子模块保留 | [提交批次状态](../agents/commit_workspace_audit/status.md)、[初始化状态](../agents/init_repositories/status.md)；现行行为仍需以脚本和工作树核对。 |
| 2026-09-19，XiangShan 草稿复现 | 三项 PoC 有历史运行；Issue 1 的限时超时不能证明永久挂死 | [冻结档案](../archives/xiangshan/2026-09-23-issue-reproduction/README.md)、[状态](../agents/vext_issue_draft_reproduction/status.md)。 |
| 2026-09-18，Isla→XiangShan 回放 | 历史差异测试及覆盖缺口已记录 | [专题验证记录](../isla/agents/validation/Vext-test-9-16-difftest-xiangshan/验证报告.md)；不代表新版本 DUT。 |
| 2026-09-17，Ara 合法配置复验 | 部分 bug 家族在合法配置复现，部分早期结论被修订 | [Ara 冻结档案](../archives/ara/2026-09-23-poc-batch/README.md)、[缺陷表](../agents/ara_poc_batch/bugs.md)；先看后续修订。 |
| 2026-07-30，VVTYPE 局部限制 | 当时 30 分钟目标内完成 21/21 mnemonic | [状态与运行参数](../agents/vvtype_balanced_local_limits/status.md)；绑定当时 IR 与限制配置。 |
| 2026-07-30，VVTYPE saturation | 定向语义与 qfaufbv 测试通过，性能差异仅为单轮信号 | [状态](../agents/vvtype_saturation_qfaufbv/status.md)。 |
| 2026-07-16，XiangShan VLEN128 smoke | 当时真实 NEMU DiffTest 小样本链路通过 | [专题状态](../agents/difftest_xiangshan_v/status.md)；reset-zero 模式不等同完整 Isla 状态重放。 |
| 2026-07-10，assembly-gen V 初始化 | 单测与集成、Spike 定向验证通过 | [状态](../agents/v-ext-init/status.md)；仅适用当时 assembly-gen 版本。 |
| 2026-04，zSTORE 路径爆炸 | PMA/PMP 原型、smoke 与语义核对分阶段进行 | [状态原文](../agents/zSTORE_path_explosion/status.md)、[审计](../agents/zSTORE_path_explosion/audit.md)；不同阶段的开关和配置不能混作一次验收。 |

其他议题的计划、状态和报告均保持在 [agents/](../agents/)；[代码发现](../agents/findings.md)保留全部发现与历史修订。新增结果应注明日期、源码/IR/配置版本、命令或产物、判定范围与限制，再更新 `specs/TODOs.md` 对应状态。

## BF16 VF 定向测试命令

构建目录在仓库外，以下用 `BF16_BUILD` 表示该目录；不依赖其本机绝对路径。CMake 配置使用 `-DCMAKE_BUILD_TYPE=Release -DENABLE_RISCV_TESTS=OFF -DFIRST_PARTY_TESTS=ON -DDOWNLOAD_GMP=OFF`。定向构建和运行命令：

```sh
cmake -S sail-riscv -B "$BF16_BUILD" -DCMAKE_BUILD_TYPE=Release -DENABLE_RISCV_TESTS=OFF -DFIRST_PARTY_TESTS=ON -DDOWNLOAD_GMP=OFF
cmake --build "$BF16_BUILD" --target build_rv64d_test_bf16_wma_flags.S sail_riscv_sim -j 8
ctest --test-dir "$BF16_BUILD" -R '^first_party_rv64d_test_bf16_(wma_flags|nan_boxing)\.S$' --output-on-failure
```

两条测试使用 `rv64d_v256_e64.json` 与 `test/first_party/src/no_override.json`；V256 配置、测试 ELF、模拟器的 SHA-256 依次为 `e28ac77273be6a31c544db6b196914dfb55b3b9fb72295ae7ef6cfc7b99dfc47`、`918863ec017c51732a294eddae17685929390d7f6af72f29dfcd054360ecedfa`、`aa493777b7c0362abc98f7a38d5008b0e3ff1970831e65eeaff9633b22182631`。修复前 CTest 退出 8 且新测试 `FAILURE: 2`；修复后 CTest 退出 0、2/2 通过。此结果只对应上述产物，后续源码和 V128 IR 需复验。

## 2026-10-29 初态 TOML 部分符号化（限定验证）

候选为 `feat/initial-state-toml-20261029` 的未提交补丁，基线09fe582；Isla89/isarch25通过，Brew Z3下isla-lib279通过、跳过三项enum checkpoint测试。未过滤全量受枚举sort重复声明错误阻塞，基线定向复现。make solve-MRET配置smoke退出0，4条初态满足mstatus[10:9]=3、x1=42、fcsr[7:5]=0；fmt与diff检查通过。无全指令/硬件验收。[状态、精确IR/配置/补丁哈希及日志](../agents/initial_state_config/status.md)。

2026-10-29初态配置8948cc4负面验证：x1="中"和pma_regions="?"均使release进程退出134；确证两项待修P2，不是功能PASS。[复现与日志](../agents/initial_state_config/review.md)。

2026-10-29复审修复ef882f0：isla串行90/90、Brew Z3核心279/279（跳三项enum）、isarch25/25；首次并行受既有SMT初始化时序失败，串行全过。两项release负例退出1带明确错误；make solve-MRET退出0、四条初态断言通过。已合入general；dirty组合未新增签收。[记录](../agents/initial_state_config/status.md)。

## 2026-10-29 ef882f0＋be1296b组合复审

基线7b7337b，隔离未提交候选解两冲突后：isla94、isarch25、核心267（明确跳三项enum）、集成20通过；默认七个make短入口和V256 MRET/VSETIVLI均退出0，显式FS1/VS0保持。float独立runner原构造器E0063构建失败，隔离补4行新配置字段后，五IR helper1615/state180/guard20通过。保留C_ADDI符号ret_val证据；不是完整重放或硬件PASS。[版本、命令、分层证据与报告](../agents/general_float_review_20261029/report.md)。未实际合入两分支。

### 2026-10-29 种子包有界抽检

候选目录 `.tmp/seed-handoff-20261029/`，`sha256sum -c SHA256SUMS` 退出 0。W19 调查 45 文件、35 非空、4124 条，详细生成状态及版本限制见包内 README 和 SURVEY。包内 pipeline、gcc 14.2.0、VLEN 128、XiangShan a13efc8775 的 emu 与匹配 NEMU 对 VSETIVLI smoke 和 STORE `sd x0, 0x640(x22)` 各 build 后 run，分别 1/1 success；二进制哈希及命令见包内 README。未验证整批及迁移，未做负对照；LOAD/STORE 抽查为指令与结果代理而非源码路径覆盖。

## 2026-10-29 实际合并最终31506ee

受测为general ef882f0＋float be1296b的最终隔离候选，正式feat/float-support经两个顺序merge与ret_val小修后1015文件逐字节一致。isla94/isarch25、fmt/diff通过；MRET4/C_ADDI1/VSETIVLI12/FLEQ_S16/FCVT_S_BF16 63五make入口均退出0，ret_val均无Sym，C_ADDI仍为具体ExecuteAs而非续执行完成。新增fixture先RED再GREEN。独立6.1-sol审阅无确证P1/P2。核心/数值runner复用此前同源码定向结果，全77/硬件/性能未测。[提交、备份与日志](../agents/general_float_merge_20261029/status.md)。

## 2026-10-29 分支术语统一验证

general cc7700b库90及model_concretization3通过；float-only99a28b0库65通过、明确跳过既有rv64_target_trait，独立runner cargo check通过；顺序合并目标75e7440库94及model_concretization3通过，fmt/diff通过。独立6.1-sol核对仅术语/测试名/文档变化，原修复保留；未重复数值/全指令/硬件验收。[版本、命令日志和工作树边界](../agents/terminology_concretization_20261029/status.md)。

## 2026-10-30 根float/memory版本更新

float bb9d271、memory1731207的gitlink/manifest/checkout/IR哈希逐项一致；在各自runner工作树运行init.sh --submodules-only退出0，提交后根/子模块干净。只作版本管理验证，未编译/重生IR/联合功能/硬件验收。[精确版本与原master检查边界](../agents/branch_merge_review/root-version-update-20261030.md)。

## 2026-10-30 float/memory根版本的JSON语义复审

float bb9d271、memory1731207及子模块独立构建后测试：五IR helper1615/state180/guard20通过；memory数组30通过，定向ld/sd/c.ld/AMO事件与内存自洽。新负例确认memory模型/IR两项语义错配（vd31/nf2误退休，vstart越界误Illegal）；float32条FLI文本GNU仅接受6且6条全部重汇编错码，LLVM拒绝。MRET两分支采样均4→1且退出0但JSON无partial；SC配置从具体true改符号恢复失败分支。FVFTYPE45秒外限124无JSON。未全指令/全源码控制流/硬件验收，不能签收目标全部达成。[命令、版本、报告与证据](../agents/json_semantic_review_20261030/status.md)。

## 2026-10-30 JSON语义复审修复与双工具链限定验收

根float90bb726、memory31ef3b9及精确子模块见[报告](../agents/json_semantic_fixes_20261030/report.md)。IR从对应干净模型完整重生；两memory负例转绿，FLI文本编码正确。GCC14.2/Clang22.1.8：132条浮点JSON共264比较与8条内存JSON共16比较全部通过；模型实际映射116条两套均通过。95/149项isarch、42项执行限制与浮点22步均通过。make-MRET两边退出0但summary如实partial，float-FLI_S退出0/32条finished。未强制触发终值查询超时，未验完整源码控制流/全77/全访存域/硬件；未push。旧报告的失败仅适用于旧版本，不覆盖这次结果。

## 2026-10-30 两subagent独立复审当前float/memory

根float90bb726：14个有界探针；新第一组112次双汇编通过，追加90次86通过／4次Clang非法BF16布局拒绝；默认算术40退休例全部未boxing→qNaN，定向boxed可达有限数。根memory31ef3b9：7个完整模型探针14条JSON／28次双汇编通过，但同址concrete快照与符号地址读值不一致，源x6漏导出导致pipeline前导修改payload数据；异常返回值仍Sym。未改实现／未验硬件；字段ModelEval超时仅静态缺口。[独立报告及证据](../agents/independent_topic_review_20261030/summary.md)。旧有限样本PASS保留适用范围，不外推全控制流。

## 2026-10-31 NaN-boxing显式分支恢复

根float1c7a354固定Isla80231ce9／模型9c339044。五IR全部保留等宽/boxing两Jump，普通严格检查退出0；浮点23步全部通过（1615helper/180state/20guard及结构检查）。同二进制/配置前后：FLEQ4→10条，四算术52→208条／退休40→160条，四种两源boxing组合各40退休例，有效boxing且有限数源0→40例。单次四算术耗时9.78→55.70秒，覆盖集合不同且无重复性能基准，不解释为纯性能比。GCC/Clang新见证416＋20项通过；根float make-FLEQ退出0/10条，两侧检查通过，初始化核对通过。memory未动；其他review问题保留。[证据与边界](../agents/nan_unbox_branch_restore_20261031/report.md)。

**浮点分支合并并行消融（2026-10-31，完成／限定域）**：五组逐项完整IR与AB/BA/AB三对。min/max 5.510→12.816秒、20→36见证；mask 7.65→11.17秒、27→54，归约4.17→5.21秒、12→24；显式分支补条件见证。flags算术ITE约52.288秒完成、if三次60秒超时；NaN规范化与饱和同样ITE完成/if超时，分类及宽域guard双臂超时。guard窄域小幅耗时/非法分区取舍，不算等覆盖加速。生产版本/干净状态保持、未实施回退；全格式/全部调用点未验。[汇总与建议](../agents/branch_ablation_20261031/report.md)。

**两小时消融核查更正（2026-11-01，续测中）**：分类769.93/1099.23秒、310/508条，两臂三次完整，if补齐十类；宽域guard132.69/133.68秒、81/108条均完整。发现未传SMT参数仍默认60秒，flags/NaN以partial退出而非外限；三项受影响实验现显式SMT7200秒重测，不沿用旧完成性建议。[核查](../agents/branch_ablation_20261031/budget-2h-audit-20261101.md)。

**浮点超时性能定位（2026-11-01，调查完成／未改生产）**：flags慢于包含f32/f64除法的changed可达性查询；NaN慢于isNaN(sqrt)查询。相同dump重放flags qfaufbv60秒unknown，qffp三次约3.71秒SAT；NaN37.74→约0.209秒。等价sqrt输入NaN/负非零条件在原query约0.108秒SAT，差异UNSAT。增量seed影响和完整Clause仍未验证，不以延长限时或合并分支替代性能处理。[报告](../agents/branch_ablation_20261031/solver-diagnosis/report.md)。

**Z3统一策略源码调查（2026-11-01，query验证完成／未接入）**：源码和probe确认Sail枚举阻断default的is-qffp分类；qffp直接调用提前浮点转换。统一simplify→dt2bv→fpa2bv→simplify→default通过25真实慢dump（flags9.3–16.8秒、NaN0.21–0.41秒）及10混合类型探针，2次C API带假设与模型原断言回读为true；完整Clause7200秒及seed接入未验证。[证据](../agents/branch_ablation_20261031/z3-strategy-source/report.md)。

**Z3上游贡献评估（2026-11-01，准备完成／未发布）**：六行独立例子仅增加无关枚举即可使default变慢；三次无枚举中位0.109秒，含枚举15.826秒（6.613–16.028），dt2bv后0.209秒。master相关浮点probe代码限制仍在，未编译master；建议提出受限混合类型分发性能议题和回归，而非正确性bug或无条件放宽datatype。未向社区发消息。[评估与草稿](../agents/branch_ablation_20261031/z3-upstream-assessment/report.md)。

**Z3 default浮点/枚举源码修复（2026-11-01，完成／限定验证）**：独立上游8fbb275分支fix/default-fp-enum-11500中新增受限mixed分发dt2bv→qffp，保留数组/ADT/proof等原路径。红例资源预算unknown→SAT；fpa及4组既有测试PASS、41query预期一致，2真实query假设双侧模型回读为true。未替换生产Z3/Isla、未PR；全Clause7200秒未验。[报告与补丁](../agents/branch_ablation_20261031/z3-upstream-fix/report.md)。

**Z3补丁独立审查完成（2026-11-01，修订后复验通过）**：两位独立reviewer发现大枚举性能/预算P2及域测试不足，已增加4096模型成本护栏并增强自由枚举域UNSAT回归；原反例关闭。56/110双侧功能执行、成本边界、假设/增量/资源恢复及原模型断言检查未发现正确性变化；最终源码hash冻结。不能保证所有输入都更快或同预算UNKNOWN不变，全Clause未验。[独审汇总](../agents/branch_ablation_20261031/z3-upstream-fix/independent-review/summary.md)。

**大枚举当前default/qffp对比（2026-11-01）**：同guarded二进制/输入/CPU五对交替70运行均SAT；成本超过4096的四大例default约44–58ms、qffp42–55ms，差2–3ms；护栏内轻量FP约20ms转换开销仍存在。非全Clause，不外推普遍速度比。[原始结果与规模](../agents/branch_ablation_20261031/z3-upstream-fix/large-enum-qffp/report.md)。

**Z3枚举策略恢复（2026-11-01，完成）**：按用户要求去掉4096模型成本护栏，恢复受限FP＋枚举dt2bv→qffp；保留增强域UNSAT测试。构建与五组回归通过；恢复后大例default约0.49/0.90秒、qffp约0.045秒，之前几毫秒差异仅适用护栏版。性能P2按用户选择保留开销，生产未改。[记录](../agents/branch_ablation_20261031/z3-upstream-fix/restored-no-cost-limit/report.md)。

## 2026-11-01：Z3两个最小替代修复的独审与发布

上游base8fbb275，自报5.3.4；A953e433（PR11505）修订版90/90独立query、18API/64模型原断言true及fpa通过，独审42次CLI/14模型回读通过，关闭初版lambda导致UNSAT→UNKNOWN类型回退。Bae64857（PR11506）独审27query与base/显式SMT对照、三API模式及fpa通过；作者18API/64模型回读通过，90query中88在60秒内符合预期，两个flags的UNKNOWN/canceled正按7200秒query预算续测，不宣称全通过或完整Clause通过。两PR及issue11500评论已回读，生产组件未改。[版本、报告、原始证据](../agents/branch_ablation_20261031/z3-alternative-prs/status.md)。

Z3 B续测更正：ae64857的flags-dump-7/11在显式7200000ms SMT、7210s外限下退出0且SAT，耗时395.04/436.12秒；结合此前88项，90项均取得预期答案（混合预算，非全项60秒PASS）。初期共享CPU107，约6分钟后分到106/107，时间不用于受控性能比较；完整Clause仍未验。[汇总](../agents/branch_ablation_20261031/z3-alternative-prs/B/combined-summary.json)。

## 五重复交叉实验完成（2026-11-01）

最终A953e433与Bae64857，8个相同workload，各版本5次，AB/BA/AB/BA/AB，固定每组CPU，80/80均SAT且退出0，输入和二进制哈希核对一致。无预热，SMT7200秒/外限7210秒；机器共享，独立query而非完整Clause。

墙钟中位秒A/B：NaN0.1456/0.2356、flags6.4469/15.4842、最小例0.3525/0.2135、枚举6×256为0.1636/0.1198、512×256为0.5946/0.0676、1024×256为1.2632/0.0552、flags-7为6.3014/41.4227、flags-11为1.8329/119.0785。四个真实query均A更快；最小及三枚举规模query均B更快。不能外推全workload；短例进程启动/共享负载影响明显，B慢例波动较大（flags-7为41.29–234.50秒、flags-11为85.70–241.24秒）。原计时pilot因wait(timeout)轮询尾延迟废弃，正式80次全部从头重跑，未复用pilot数据。

[全部五次数据与原始证据](../agents/branch_ablation_20261031/z3-alternative-prs/comparison-five/report.md)。

**六成员枚举变量规模复测完成（2026-11-01）**：A953e433/Bae64857，64/256/512/1024变量，AB/BA/AB/BA/AB各5次，共40/40均SAT、退出0。墙钟中位毫秒A/B：39.20/29.71、63.34/47.29、70.09/45.64、91.69/52.29，A额外9.49/16.05/24.45/39.40ms。256输入与旧测试字节一致；每变量仅约束不等于C0，另有独立fp.isNaN(x)，不含真实浮点运算耦合；短时进程墙钟含启动/解析，机器共享，不能从跨规格非单调耗时推导算法下降。未改生产/PR。[五次原始数据与来源](../agents/branch_ablation_20261031/z3-alternative-prs/enum-six-five/report.md)。

**Z3 fork主线选择A与数据共享（2026-11-01，完成）**：msuadOf/z3默认main已指向953e433；独立证据分支2dec1be8公开120次数据/12输入/哈希与便携复现脚本（40次smoke通过）。issue11500评论6553829092包含逐次结果、命令及内容，远端回读一致；未替换生产Z3。[交付记录](../agents/branch_ablation_20261031/z3-alternative-prs/status.md)。

**Z3 fork二进制Actions（2026-11-01，已启用／首次云端构建待完成）**：main32f4df28，五平台native构建/fpa/解压smoke及GitHub Release/SHA256，无外部secret；本机Linux打包与actionlint通过。首轮[Actions41279354596](https://github.com/msuadOf/z3/actions/runs/41279354596)由push触发，尚未宣称发布成功，未替换生产Z3。[状态与验证]( ../agents/branch_ablation_20261031/z3-alternative-prs/fork-actions/status.md )。

**Z3 fork Actions首轮修复（2026-11-01，修订后云端构建中）**：首轮Make目标z3不存在失败，5292580e5改用shell；全新Make目标核对及当前提交本地重编译/fpa/迁移打包通过。最新[运行41279556474](https://github.com/msuadOf/z3/actions/runs/41279556474)进行中，release仍待矩阵成功。[原失败与修订证据](../agents/branch_ablation_20261031/z3-alternative-prs/fork-actions/status.md)。

**Isla使用fork Z3 A（2026-11-01，隔离加载与限定验证通过）**：实际Release5292580e5校验和通过；float isarch副本显式换新libz3，ldd -r/版本验证通过，default种子能力校验未阻塞，FLEQ_S 4.08秒/10条/finished/无错误超时。MRET新旧均partial/unfinished=1，未作完整验收。使用A须新库＋--tastic default；尚未正式重链接/修改生产或分支。[证据]( ../agents/branch_ablation_20261031/z3-alternative-prs/isla-integration/status.md )。

**Isla CLI默认default、Make具体策略（2026-11-01，已修改／限定验证）**：float缺省Default并支持qffp；memory已有default不重复改；两条源码与runner快照Make的ALL显式qfaufbv、非访存浮点显式qffp，无新增报错、保留覆盖。TDD2/2、4×347目标dry-run及新Z3下CLI不传参数/Make qffp两次FLEQ_S均10条finished。未提交/推送/更新gitlink，未全Clause回归。[修改与证据](../agents/isla_tactic_defaults_20261101/status.md)。

**采用维护者Z3方案（2026-11-02，已切换fork main／新版CI待完成）**：maind5aa015a2正常合入PR11506 head6ef1c356（上游已MERGED），移除全局A，改为扩展原probe并在qffp内dt2bv；四solver/test文件与PR精确一致，保留发布CI。fpa/18API/64模型断言及Isla default/qffp两次FLEQ_S各10条finished通过；不外推旧性能数据，旧Release仍为A。[版本/验证/CI](../agents/z3_maintainer_route_20261102/status.md)。

**官方最新Z3编译（2026-11-02，完成／限定验证通过）**：干净官方master1fd1d3613（#11506），Release shell/libz3/test-z3构建安装至.tmp/z3-official-20261102/install；版本含官方SHA。fpa、两个default原查询（flags-11 8.33秒SAT）、18API/64原断言模型回读及Isla隔离default FLEQ_S10条finished通过；未全Clause或切换生产/系统库。[版本与使用目录](../agents/z3_official_build_20261102/status.md)。

**Isla正式切到官方Z3（2026-11-02，完成／限定验证）**：用户前缀~/.local/opt/z3-official-1fd1d3613，根/float/memory Make显式链接及RPATH、Release真实重编译，四处程序版本均官方1fd1d3613；根Debug亦切换。6次浮点/定向访存smoke全finished、无错误超时，SMT初始化2/2通过。保留旧系统库/在途源码/既有输出，未提交/推送/更新gitlink，未全Clause回归。[证据与边界](../agents/isla_official_z3_switch_20261102/status.md)。


**浮点 review 三项集成（2026-11-02，限定验证／覆盖仍部分）**：真实BF16两批与压缩例13条JSON、78项GCC/Clang检查符合预期，保留Illegal路径及三种表示；ExecuteAs红绿例x8由7修为1027。数据条件6次Clause/40条JSON均finished，补左源sNaN/qNaN及估算正常/次正规活动lane；右源独立及BF16/多lane等义务未闭合。统计尾段快照红绿回归通过，collector11/11＋三表示5/5＋API1/1＋统计1/1；根与runner-float源码同步、正式Release构建及真实make solve smoke通过。独立复审P2关闭。未提交/推送/gitlink更新。[状态与全部证据](../agents/float_review_completion_20261102/status.md)。


**显式语义分支恢复（2026-11-02，限定验证通过）**：模型7f3f50d/fd71c9a按FD/V分类恢复特殊值、十分类、两个mask循环及三guard；GPT-6.1 Sol独立源码与四配置IR签收无阻断。普通strict重跑、四完整SYMBOLIC、五IR24步回归、真实make-FMINM_S（12条）及GCC/Clang72项检查通过；Isla f152290固定IR与永久CFG回归。七Clause组合验证四项PASS、三项后台继续，flags/sat未结束不恢复；非全Clause/非全部同构条件验收。首轮ordinary包装缓存目录失败按版本保留。[证据](../agents/explicit_branch_restore_20261102/status.md)。


## 2026-11-02 最终后台验证结果

七项新组合Clause全部退出0、finished、无错误或超时。FVVTYPE 3121.758秒（329条），VFUNARY1 1880.107秒（520条），RFVVTYPE 290.252秒（184条），其余四项15.471–150.914秒；均低于完整Clause7200秒预算。以validation/report.md和summary.json的最终记录为准，旧“运行中”记录仅适用于提交时快照。

单变量消融84/84已结束。flags算术和转换饱和的显式分支B各三次均触及7200秒外限，故不符合本轮恢复条件，保留ITE；不能写成这些情况不需要控制流或覆盖已经完整。其他格式/循环、右源独立NaN、BF16融合及多lane异常等仍有覆盖验证义务。


**剩余特殊值控制流（2026-11-02，定向验收通过／最终同步中）**：模型四类提交350a072/f263774/eb17b05/a9fd947，四配置严格生成与普通检查通过，Sol源码/实际CFG/动态结果独审通过。56项定向完整Clause全部退出0、156条JSON、3518断言通过；固定域及vl≤2，不宣称全域完整覆盖。flags超时主要为SMT累计成本，旧sat另有不活动lane先计算造成额外分叉；新活动gate已纠正，overflow显式化须另行复测。详见[状态](../agents/special_control_restore_20261102/status.md)。


## 2026-11-02：独立源NaN与活动lane分支

模型四分类提交350a072/f263774/eb17b05/a9fd947，Isla对应IR提交99a83bb9；四配置严格生成、普通严格检查、五IR25步回归通过。独立GPT-6.1 Sol源码、实际CFG、56项定向结果复核通过。156条JSON、3518断言、正式make solve及GCC/Clang60项编码检查通过。固定域与vl≤2，不代表全域完整覆盖。

flags超时主要为昂贵浮点异常约束导致多次SMT求解变慢；旧饱和实验对不活动lane提前计算，导致额外分叉，新的活动gate已纠正。饱和overflow显式化仍需重新预算实验；flags changed及其余特殊异常分界未全部恢复。见[本轮状态](../agents/special_control_restore_20261102/status.md)和[超时定位](../agents/explicit_branch_timeout_diagnosis_20261102/report.md)。未推送。


## 2026-11-02：flags/sat超时完整归因确认

六臂冻结B的qffp/default/smt完整Clause对照均7200s外限exit124，无完整JSON；CPU约99.5–99.7%，更换这两策略未使本轮负载完成。插桩主路径2h账：flags结构上界332、创建256、执行返回150/收集返回149、排队106+collector中1；sat上界1033、创建435、执行返回199/收集返回198、排队236+collector中1。主树/编码辅助树/JSON分别计数。

flags已完成SMT查询约94.5%时间在collector，最长单次1038.658s SAT；sat最长4.819s、16951次已返回查询累积，兼旧8lane溢出组合。两项已返回check无UNKNOWN，外限截断时各一条刚开始的pending。旧源只加活动gate、保留overflow-if，同seed17三次57–64秒完整finished，确认不活动lane过早转换是重要原因。flags干净同具体FDIV_S编码诊断：原路径约束36.50秒，隔离后0.04–0.05秒，同机器码；不能据此直接删除生产约束。

独立review发现并修正计数混合、旧探针残留同核竞争、check边界误归属；先前240/455秒性能值撤回为受干扰诊断。未微观定位原17分钟query为何跨轮变动，不宣称tactic普遍无影响或会话历史bug。生产源码/模型/策略未改。完整证据见[确认报告](../agents/explicit_branch_timeout_diagnosis_20261102/confirmation-report.md)。


## 2026-11-02：编码候选约束分离与活动 lane 饱和分支（完成／限定验收）

Isla `cf1aa14`、模型 `6202e23`：辅助编码仅保留指令字段原断言，所有候选仍在完整执行约束下验证；恢复活动 lane 内 f16→i16 overflow 显式分支。独立 GPT-6.1 Sol 源码、四配置 IR、实际 JSON 和官方库 Rust 回归签收通过。

完整旧显式 flags B / 当前正式浮点算术 / 新 VFUNARY0 分别 2626.07 / 1127.51 / 22.33 秒 finished，均 T1/qffp/seed17、Clause 与单次 SMT 各 7200 秒，原配置未缩域；错误及 partial 均零。56 项定向、126 项双工具链、15 项官方库 Rust 回归及真实 Make 入口通过。两版各 1258 条实际见证的指令、编码、完整前后态、返回值多重集合相同；不推断全域覆盖或严格加速比。

五 IR/四配置严格生成和 25 步回归通过；flags changed 与其他未验窄转换仍维持现实现。既有枚举同 Context 重放单测失败单列，不计入通过数。旧 eager lane 饱和 B 初版诊断7200.20秒外限exit124、无完整JSON，不替代新模型验收。根 float 更新组件与证据，本轮未推送。详见[本轮状态](../agents/encoding_constraint_isolation_20261102/status.md)。

## 2026-11-02：Sail-RISC-V／Isla 内存协同接纳审阅

受审模型c70482a7／Islabdd047bc；使用已有Release及官方Z3 1fd1d3613，未重新构建。9主探针退出0、16JSON：8finished/1partial；concrete初态与数组分离、sd x6初值漏导出两个P1及异常返回值Sym已重现，不能记为整体验收PASS。segment越界、vstart最大/零、SC响应两路、压缩访存的限定行为符合预期；四配置各159模型文件、5IR路径和配置哈希匹配，79预算/130region/22锚点核对通过。自由地址store另行debug复跑确认vmem_utils.sail:224 SymbolicLength并正确标partial。三次初始VS=Off配置被译码拒绝的日志保留，显式VS使能后用新目录复验。未运行硬件、全量回归或更新IR；[命令、哈希、反例及接纳意见](../agents/coordinated_memory_review_20261102/report.md)。

本轮追加4次隔离IR后态断言：VLRETYPE/VSRETYPE固定vstart全1，原helper函数体逐字保留；两次最终等于0被断言过滤、两次最终仍全1通过且退休无访存。确认模型早退漏清零（P2）；不把退出0或summary.finished解释为零值性质PASS，生产IR未改。[插桩入口](../agents/coordinated_memory_review_20261102/probe_vstart_post.py)。


## 2026-11-02 浮点遗留项源码冻结与历史超时口径修订

新模型8ad5e8e与Isla42000be已完成独立Sol源码签收，枚举完整库280/280及独审SMT29/29；新IR/完整Clause/动态验收进行中，不计整组PASS。[本轮状态](../agents/float_review_closure_20261102/status.md)。

复核上一轮冻结程序abce451a的构建元数据、构建警告和动态符号，确认其未启用smt-thread-interrupt。旧实验的7200秒**整Clause外限有效**，但传入--smt-timeout 7200s在该默认feature程序中未执行单次SMT看门狗。因此旧结果不能支持“单次SMT限时已生效”的声明；原命令与实际输出保留，不静默改写。本轮正式程序明确启用该feature，并另核实际中断路径。[审计](../agents/float_review_closure_20261102/review/enum/old-binary-timeout-audit.json)。

## 2026-11-02：内存协同F1–F5修复及实施后Sol独审

受测模型c70482a7+dirty补丁27395dea，Islabdd047bc+本轮未提交修复；最终Release SHA ed4685e0、exec SHA2046fb3d，官方Z3链接与源码哈希见final-build-inputs.json。正式make build-isarch通过，最终Isla lib163/163、格式/diff核对通过。完整IR12组19JSON/65断言全部通过，11组finished、1组既存store SymbolicLength partial；vstart早退后态8/8通过。消费端Python80/80、文本GCC/Clang38/38（最终文本/编码多重集一致）；正式make C_MUL exit0且finished。MRET另4gen/1Poison未完成，正确partial，不作全路径PASS。

普通/SYMBOLIC严格模型检查、四配置生成及5IR安装通过，636条源文件哈希、配置、dirty源码补丁与IR哈希一致；79预算/130region/22锚点核对通过。独立Sol审阅未参与实现，关闭四个汇编/编码错误诊断出口并复审；用最终二进制及生产IR独立执行AMO concrete符号地址、sd x6重放两组探针均finished，无未关闭P1/P2。本轮范围限定接纳，未做完整指令覆盖或硬件验收、未提交/移动分支或gitlink。[完整命令、失败历史与验证](../agents/coordinated_memory_fixes_20261102/report.md)、[独审](../agents/coordinated_memory_fixes_20261102/independent-review/report.md)。


## 2026-11-03：0008fae共同参照与浮点纯数据分支精简（源码签收）

模型 `e9d69d2` 仅core异常文件+16/-74，恢复18处纯flags/ROD jam数据表达式，删除六处冗余mask调用及helper；数值公式、特殊值/非法原因/finite/valid/饱和/changed状态写回保留。两个GPT-6.1 Sol分别从214 Git对象重建和核查局部等价，源码签收通过。此结论不包括新IR、动态或性能；各项重新验证中。Isla以0008fae为共同参照，模型另记独立版本，避免跨仓对比SHA。见[候选独审](../agents/float_review_closure_20261102/baseline-0008fae/control-candidate-review.md)及[当前状态](../agents/float_review_closure_20261102/status.md)。

## 2026-11-03：Sv39 全符号页表预算实证

指定现成 memory-consistency isarch（精确SHA256见实验manifest）与 rv64d.ir（c0e4661a73888c56438a6f76059370667d141a026502d0511291586067bd31c0），LD 0x0000b103、VA=0x20000000、SUM=1。Bare/Identity单线程各1成功、finished，墙钟1.166/1.668秒；全符号60秒exit124，返回415条：76成功、291页故障、48访问故障；8564次已完成Z3检查累计26.629秒，最长0.01302秒。16线程补充3181条仍超时；两份实际原始数组模型逐字节和独立Sv39检查2/2 PASS。全符号总数/过滤数未知，未宣称全量或硬件PASS。完整报告、配置、命令和原始数据位于`.worktree/mmu-symbolic-experiment/`；[状态](../agents/mmu_symbolic_experiment/status.md)。


2026-11-03 e9d69d2新IR定向验收：flags五逻辑IR300/300、转换819helper+282scalar+183vector、异常/ROD/BF16315/315已新跑并获GPT-6.1 Sol限定签收。以actual机器字/初态分别用Fraction和SoftFloat独立重算；冻结inputs eb830e77、V128 IR661fd6e4、isarch acda0dce。direct helper/转换runner与正式isarch/qffp口径分开，定向输入不代完整Clause或全域覆盖。首次转换在fixture前因复制路径ROOT层数失败、未执行fixture；修正路径重新冻结并独审attempt2，原失败保留。[新批独审](../agents/float_review_closure_20261102/review/acceptance/modele9-results-review.md)。


2026-11-03 float最终收敛限定验收完成：模型0f7b8fbc/Isla591693d，77纯data选择回退、OPEN冻结延期memory。Sol已签新strict/IR/104错误变异/安装26步/300状态/819+282+183转换/315异常/双工具链与Make/两完整域入口，最终限定签收无阻断；不声称全77预算或全域覆盖。组件已安全推送回读一致，根float封存接续。见[交付报告](../agents/float_review_closure_20261102/final-report.md)。


2026-11-03 float最终交付发布完成：根float0665526d7e14a207eb9928e282e627584b5635fe固定模型0f7b8fbc/Isla591693d；三远程分支均已非强推并逐SHA回读一致，float与两子模块工作树clean。GPT-6.1 Sol已签实际源码/IR/限定回归及2173路径最终根提交（新生产改动只在子模块；根含审查证据），OPEN冻结延期memory，memory未改未合。最终后发布收据见agents/float_review_closure_20261102/publication/post-publication.json，本轮不为自引用另加root commit。


2026-11-03 float0665526d→memory31ef3b9隔离merge-tree预检：根9、Isla15、模型19配置冲突；memory原2888字节dirty补丁叠加后Isla新增README至16。独立Sol确认2处模型get_start_element返回nat但调用match Ok/Err，属于自动文本合并后的静态合同不兼容。原六仓HEAD和dirty哈希前后一致。本轮未构建/生成IR/跑语义验收，不记PASS；[证据与步骤](../agents/float_memory_merge_20261103/preflight-report.md)。


2026-11-04 float→memory限定合流发布完成：根memory `29aa4765`、Isla `4d085b14`、模型 `bf861b3e`，三正式远程逐SHA回读及原目标三仓clean均获Sol独立终核。Rust610/665、永久26/104负控、315/300、union9、nat8/helper4、ExecuteAs、定向Make和双工具链通过；原F1/原域访存partial/全域无退化未证与OPEN继续单列，未扩功能。完整索引见 `agents/float_memory_merge_20261103/status.md`。


2026-11-04 全量生成启动快照（非整组PASS）：memory29aa4765/Isla4d085/modelbf861，实际已审bin3e44，ALL347×三个RV64配置=1041任务，12×T1，Clause/路径/SMT各7200秒。79qffp/268qfaufbv按配置，默认128别名/RV32 solve不支持实证登记；资产冻结、FIFO压缩日志，输出`.worktree/runner-memory/output/full-generation-20261104/`。进度见`agents/full_generation_20261104/status.md`。


2026-11-04 用户要求全量生成仅v128并提并发：旧controller3047417和12个在途任务已定向优雅退出，原122项v128成果哈希不变；新controller367606仅重跑剩余225项，40并发×T2，无taskset/128CPU，预算均7200s。新入口`.worktree/runner-memory/output/full-generation-v128-fast-20261104/`，每15秒更新progress。见`agents/full_generation_20261104/status.md`；启动不代表任务成功。


2026-11-04 全量生成按最新用户指定改为仅v128、10worker×THREADS32、无taskset。旧367606及40个在途任务已定向优雅退出；旧155项产物保留，66项成功继承，89项非成功+192未完成共281新任务。新PID2047613，实测10个isarch均T32/128CPU，入口`.worktree/runner-memory/output/full-generation-v128-10x32-20261104/`，进度每15秒刷新。见`agents/full_generation_20261104/status.md`。


2026-11-04 服务器重启后v128续跑已启动：新宿主PID101892，严格4worker×T32，无taskset/128CPU，三层7200秒。132项旧成果/14085条JSON样例逐SHA保留（后来66项11881样例仍按partial/failed保留），10中断+205未执行共215项队列。新入口`.worktree/runner-memory/output/full-generation-v128-4x32-resume-20261104/`，显式gpt-6.1-terra每60秒专项监控。状态见`agents/full_generation_20261104/status.md`，启动不表示全量PASS。


## 2026-11-09 历史分支清理脚本验证

受测入口 `.worktree/historical-branch-cleanup-20261109/cleanup_historical_branches.py`；命令 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s .worktree/historical-branch-cleanup-20261109 -p test_cleanup\*.py -v`：2项通过、exit 0，3.084秒。独立小仓库实际清理5个已合并分支，5个dirty工作树同提交detach后索引、暂存/未暂存diff和未跟踪文件均保留；核心分支、独立未合并分支、标签和远端引用保留；引用变化时拒绝过期清单。

真实三仓逐分支预检通过：25个本地分支，12个候选，11个关联worktree（5个dirty）。实际`--apply`因原`.git`只读在任何detach/删除前停止，exit 2、删除0，不记真实清理PASS。未改源码或IR，未重跑上轮功能测试。[状态与证据](../agents/historical_branch_cleanup_20261109/status.md)。


## 2026-11-09 std-gaps 合并树预检

在独立Git副本对模型isarch34903a1e与feat/sail-std-gaps7d7e76f3执行`git merge-tree --write-tree origin/isarch origin/feat/sail-std-gaps`：exit0，无文本冲突；结果regs.sail与isarch相同，x0修复保留。相对isarch新增变动为4份V源码和24份workaround。两分页cherry-pick的stable patch-id分别一致。仅验证Git合并树和补丁关系，不记类型、IR、语义或性能PASS；生产分支未变。[调查与证据](../agents/historical_branch_cleanup_20261109/std-gaps-analysis.md)。


## 2026-11-09 std-gaps合入isarch限定验收

候选模型cbb4766f、Isla79d0e335、runner fb9916b9。普通/SYMBOLIC严格类型190.15s/194.02s，严格v128 IR生成460.23s，均exit0；两个v128入口更新，其他IR保留历史来源。path merge6通过，executor396通过/5忽略，Python153通过/210子测试，真实IR向量定向22通过，原生fuzz20/20认证及20次变异/判定，均exit0。配置79/区域130/注释锚点22校验通过，7项预算变化原样继承。早期探针的初值类型与结果格式问题已修正，失败日志保留，不记为模型失败或PASS。未测硬件、其他IR配置或完整向量覆盖。

收尾脚本真实预检通过，并在隔离三仓实际执行快进及源分支清理，原主工作树与脏源工作树保全通过。实际原仓`--apply`因.git只读在写入前停止。完整日志和命令见[议题状态](../agents/isarch_std_gaps_merge_20261109/status.md)。


## 2026-11-09 origin历史分支清理脚本验证

受测`.worktree/origin-branch-cleanup-20261109/cleanup_origin_branches.py`。`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s .worktree/origin-branch-cleanup-20261109 -p test_cleanup_origin\*.py -v`：3项通过、5.183秒、exit0。隔离本地bare远端实删10目标并origin-prune，本地及核心远端分支/标签/upstream/暂存和未跟踪文件保留；远端在预检前或之后推进的两类情形均阻止删除，后者验证atomic精确租约。

参数校验通过，不等于真实联网dry-run。三仓真实`git push --dry-run origin --delete ...`均因代理不可达exit128；实时ls-remote也失败，真实远程删除和fetch-prune尚未执行。[命令及记录](../agents/origin_branch_cleanup_20261109/status.md)。


## 2026-11-09 全分支发布与仅清索引脚本验证

命令`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s .worktree/push-index-cleanup-20261109 -p test_maintenance.py -v`最终2项通过、1.356秒、exit0。临时bare远端实测单仓atomic推送全部测试分支与archive、设置upstream；非快进dry-run在任何实际发布前阻断。索引测试验证没有完整推送回执不能清理、部分暂存中间版可从原index+pack在独立存储恢复、工作区及未跟踪文件保留、仅移除缺失记录和重复执行幂等。初次测试入口的非ASCII bytes字面量已修正，不列为通过依据。

实际工作区原审计3处223条cached，207条历史精确覆盖；16条为旧源码/缓存，已保存恢复材料。调查期间观察到外部清空索引并移除dead记录；本会话清理脚本先因变化停止，后续只读终核为空。12分支origin上游已由外部设置，真实网络回读仍因代理不可达失败，未把本地缓存当作本发布计划完整成功。源码/IR未修改，不新增功能PASS。[完整清单与证据](../agents/push_index_cleanup_20261109/status.md)。

## 2026-11-09 执行帧 CoW 与 MMU 归档

候选Isla7885b24d，基线849900a6，官方Z3 1fd1d3613，离线8路构建。frame默认6通过、tracetool执行器498通过/5忽略、数组内存34通过，axiomatic类型检查和格式检查通过。新增读计数回归先复现路径串扰，修复后自定义区域和回调两种模式均通过。只读真实预检、隔离主线快进与重复执行通过；原仓主线尚未合入。未生成IR、未做make或端到端性能验收。[完整范围、命令与审查](../agents/cow_local_frame_20261109/report.md)、[结构化结果](../agents/cow_local_frame_20261109/verification.json)。

MMU本轮仅归档和关停，无新增动态PASS。旧运行44393文件/169658699字节已清理，保留Markdown和处理后数据；历史计数和2026-11-05后处理结论修订均保留。[最终报告](../agents/mmu_symbolic_experiment/final-report.md)。


## 2026-11-10 两个 Isla 分支合并前审查与修复

基线 `daf61c04`；受测版本为 loop `9a6cd0ac`、quick `9a4f5c91` 各自加本轮未提交修复，链接用户指定 Z3 5.4.0。两树格式检查通过；loop 库839单元+53集成+3文档通过，quick 库814单元+53集成+3文档通过（rustdoc须同值RUSTDOCFLAGS）。顶层分别233/240通过，均有与修前相同的缺 `rv64d.ir` 七项失败；不得记为全量PASS。无新增失败，未跑 isarch 长时实测或合并树。问题、命令和失败清单见 [限定审查](../agents/isla_premerge_review_20261110/review.md)。


## 2026-11-09 isarch 方案 B 候选限定验证

受测模型 `34903a1e`，Isla 基线 `a8b610dd` 加当前模型重生 IR，runner 基线 `38801d0c` 加 replay-p0 动态前态。独立源码重建 release，链接官方 Z3 5.3.4.0，默认 feature。严格 SYMBOLIC IR 生成退出 0，458.56 秒；当前入口为 `isla/rv64d.ir` 与 `isla/ir/rv64d_v128_e64.ir`。

命令：`cargo test --offline --manifest-path isla/isla-lib/Cargo.toml --lib path_merging -- --test-threads=8` 为 6/6；同入口过滤 `executor::tests` 为 396 通过、5 忽略。`python3 difftest-xiangshan/smoke/isarch-fuzz/run.py --mode python --output output/isarch-python-smoke` 为 153 通过、210 子测试。原生入口同脚本 `--mode native`（新 IR、32 线程、路径预算 60 秒、外限 360 秒）：20/20 corpus entry 认证，20 次变异及判定，退出 0。实际独立工作树命令见[验证记录](../agents/isarch_integration/verification/native-command.json)。

探索包含 excluded memory 路径修剪与局部超时，不代表 STORE 全路径完成。未运行硬件测试或其他 IR 配置回归。原 Git 元数据只读，候选可交付，原仓库分支导入和清理尚未执行。[状态与证据](../agents/isarch_integration/status.md)。


## 2026-11-09 std-gaps正式合并候选验证

模型cbb4766f（父34903a1e、7d7e76f3），Isla基线87895be0。普通/SYMBOLIC严格类型检查190.15s/194.02s均exit0；严格v128 IR重生460.23s、exit0，更新rv64d.ir和ir/rv64d_v128_e64.ir。path merge6通过；executor396通过/5忽略；Python153通过/210子测试；新IR向量边界22项通过；原生fuzz20/20认证、20次变异/判定，全部exit0。workaround79配置/130区域/22锚点校验通过。原生探索有预算及excluded memory修剪，不宣称全路径；未测硬件或其他IR配置。中间探针初值类型和返回格式问题保留原日志，修正测试入口后通过。[命令与证据](../agents/isarch_std_gaps_merge_20261109/status.md)。


## 2026-11-11 三节点path merge接续与整数位计数候选

独立Isla集成树31a36d2f加未提交整合修改，round2精确浮点IR，官方Z3 5.4.0。第20–25轮及语义复验后当前IR确认213/347，旧IR历史121分列。MUL嵌套部分mapping拒绝修复通过7项／29旧样本回归，真实MUL finished/4；LOAD_FP finished/23。第25轮CPOP卡在整数窄化的SMT检查，已停止全节点，取消项不记超时。

候选isarch-count-bounds仅将原生位计数累加缩到表示0..len的最小位宽再零扩展，保留原溢出检查。枚举状态上下文测试原实现1秒返回Z3Unknown，修后两定向测试0.05秒。cargo fmt通过；cargo test -p isla-lib：856单元通过、7忽略、全部集成及3文档通过；顶层cargo test：234通过、原7项缺IR失败，无新增失败。release成功，整条CPOP及代表回归仍待实机结论。命令、源码快照、日志及逐clause结果在.worktree/integration-run-20261110，摘要见[三节点状态](../agents/pathmerge_remote_20261110/status.md)。

后续实机结论：第26轮7项状态／用例数与基线一致，29旧样本全接纳且后态一致。第27轮CPOP在preston 2.46秒、CPOPW在4090 7.54秒，均finished/1、退出0、无错误或未完成路径。当前IR确认215/347，第28轮已用三节点推进剩余132项；尚未完成全量验收。

2026-11-11向量候选补充：primop_util::merge_val复用build_ite_with逐元素严格合并，保持长度、位宽与具体整数限制。真实执行差分夹具先2条无法合并，修后1条且语义等价；完整库858单元、全部集成与3文档通过、7忽略；顶层234通过及原7缺IR失败；release成功。第29轮7项状态／完整用例数一致、29旧行为全接纳且后态一致。MASKTYPEI第30轮约7分钟原主要incompatible_state变0，整条未结束，主动结束单项后在第31轮三节点继续；不记为整条PASS或2h超时。二进制isarch-live-vector，IR未变。

2026-11-11资源扫描竞争：第31轮du返回1自动全停，确认数215不变；历史stderr被旧异常格式丢弃。项目atomic_json并发更新复现ENOENT，新增3项测试red→green；修复后全scheduler101项通过（75.64秒），三节点usage真实查询正常。仅明确临时文件消失最多整棵重扫3次，不采用部分计数；其他资源错误仍停止。第32轮沿用isarch-live-vector／round2 IR恢复三节点132项，不重复Rust回归；整条全量仍未完成。

2026-11-11无用格式化候选：第32轮MASKTYPEV分叉大量位于断言消息dec_str，加载时已有assertions_to_jumps不读取消息却仍执行格式化。候选只消除已无消费者、同基本块已声明局部String、合法类型上总能得到结果的纯格式化；不改Sail与IR文件，不跳过断言。端到端red 4路径，修后无消费者1路径，有消费者仍4路径及真假结果，失败断言保留；引用／全局写／跳转入口／未知／抽象／模型函数负控通过。库861单元／全部集成／3文档通过、7忽略；顶层234通过及原7缺IR失败，无新增失败；release成功。第33轮三节点7项完整用例数一致、29旧行为全接纳后态一致。isarch-dead-formatting来源patch已包含新模块；第34轮继续132项，当前215/347，整项性能结论待实测。

2026-11-11 原生default生产集成：库862单元、全部集成／3文档通过；顶层234通过、仅原7缺IR失败；release成功。三节点FWVVTYPE依赖／maps核对均为官方d6c9b4fbb，内核态CPU已低于1%；整项尚未结束，不能记完整PASS。见[实测状态](../agents/pathmerge_remote_20261110/status.md)。

2026-11-11 原生default＋共享初值候选：库865单元／全部集成与文档通过，顶层234通过／原7缺IR失败；7项代表语义回归通过。CSR859旧行为以858严格成员＋1实际缓存完整随机关系证明签收，847条；三节点C_ADD均finished/1（4.410／2.258／7.190秒）。外限同机T32最长291.856×1.5取438秒，第42轮132未确认项恢复；整批尚未验收。见[状态](../agents/pathmerge_remote_20261110/status.md)。

2026-11-11 第45—49轮：NaN(div)通用分类候选库867单元／7忽略、全部集成及3文档通过；顶层234通过及原7缺IR失败，无新增失败；release成功。6项21旧行为及F32全24旧行为严格回归通过。MASKTYPEV第46轮完整finished/19、75.44秒，无中断／未完成路径，当前216/347；F64与FWVV仍438秒外限超时，不能记2h超时或整项PASS。第49轮F64采样内核0.107%，官方Z3原生default保留；普通队列停止。详见[状态](../agents/pathmerge_remote_20261110/status.md)与实测rounds。

2026-11-11 第50轮只读取证：原生default／官方库／T32，首条60秒SMT超时后自动取消，76.15秒结束、退出143、预约归零，不计完整确认。转储为RMM F64乘法异常标志；同机单线程首次普通check SAT/6.064秒、check_assumptions SAT/57.296秒、push SAT/54.477秒。未改生产代码；这只证明该查询调用形态影响显著，不证明整条提速。[候选方案](../agents/pathmerge_remote_20261110/query-call-proposal.md)。

2026-11-11 第58—66轮：单次查询浮点分流候选库872／顶层同原7缺IR失败、7项45旧行为回归通过；同preston T32，CSRReg24.73→26.34秒，F32104.42→57.84秒，MASK130.14→126.12秒。第64轮官方Z3三节点批量MOVETYPEV finished/25，确认217；MVVCOMPRESS主要incompatible_state拒绝全停。后续帧内128位普通整数合并候选库873／全部集成文档、顶层234通过／原7失败、7项903旧行为回归通过。第66轮incompatible_state消失，但尾部循环has_back_edge56/56在80.53秒触发保护取消，非外限超时、无完整clause签收。atomic独审仅发现单线程.load不兼容，已同轮最小修复／语法与重建、分配器及并发读通过，尚未部署。见[状态](../agents/pathmerge_remote_20261110/status.md)与[独审](../agents/pathmerge_remote_20261110/z3-atomic-review.md)。


## 2026-11-11 第67轮批量结果与第68轮外限校准

第67轮官方Z3／原生default／isarch-single-query-fp／T32三节点实测：MMTYPE finished/24（preston23.078秒）、NISTYPE finished/40（preston90.784秒）、MVXMATYPE finished/136（本机433.072698秒），新增3确认至220/347。MASKTYPEX本机438.940秒外限timeout/124，全停后预约0；未报告错误／panic／未完成路径，合并成功持续增长至1669、仅2回边拒绝。非2h超时，不计确认。新最长完整执行使同节点分组derive外限更新650秒；第68轮按此接续112普通项，15已批准单列项不变。完整证据见[专题状态](../agents/pathmerge_remote_20261110/status.md)及实测rounds.md、wall-timeout.json。


2026-11-11第69轮停止规则验证：普通合并拒绝仅观察；通用入口新增--continue-on-timeout，纯外部124继续而执行／资源错误全停。全scheduler107项通过（87.846秒）；补全局problem保护后最终定向16项通过，驱动／外限／旧行为20项通过。真实串行批次首项高拒绝＋timeout，第二项finished；global problem不会被143取消掩盖。待修清单known-slow.json记录最后原因／源位置，重启跳过deferred；无Rust／IR／Z3改动。详细日志位于实测stop-policy-*.log。


第69轮启动验收：第69轮启动验收通过：round69-official-bulk-20261111-115417，driver PID/SID4060986、PPID1，stdin=/dev/null，stdout/stderr写独立日志；run_remote/controller各自独立会话，实际命令已核对--continue-on-timeout。三节点实际RUNNING本机2＋preston1＋4090为1，预约64／32／32，等待请求自动补位，无problem／STOP。当前223/347，官方Z3／default／T32／650秒；证据round69-launch-verification.json。


2026-11-11第70轮资源查询续修：单节点查询失败改为resource_paused＋5/10/20/40/60秒退避，保留已有任务，其他节点独立采样；连续5次失败只告警，成功恢复准入，不解除执行身份隔离。实际磁盘／缓存触线仍全停。查询60秒、du45秒有界，带阶段和timings诊断。113项全套112通过／旧模拟SSH项35秒超时，该项原命令复测16.770秒通过；最终资源／storage／QoS定向及驱动20项通过，未放宽测试门槛。实测证据resource-retry-*.log／resource-retry-node-samples.json；第70轮225确认、105普通待跑、17单列，derive外限909秒。


2026-11-11运行中节点偏好调整：preston priority降10，4090为50、本机100不变；权重均为正，preston保持最小1。QoS9项通过，实际配置模拟T32顺序为本机3→4090为1→preston为1，同时释放远端后优先4090。现有主控不热加载，因此当前批次不中断、下次启动生效；非新的clause求解验收。证据实测node-preference-change.json及rounds.md。


2026-11-11第71轮停写误报修复：VAESKF2_VI空日志创建于排队前，实际Popen后0.486秒误触发旧mtime>30分钟。新判据仅已启动且曾有字节输出后1800秒无增长，全程单调时钟；监控运行龄不再包含排队。TDD red2失败3错误，定向18、全scheduler118（45.108秒）、驱动20项全部通过。恢复前228/347，119未确认按8超时＋15原已知慢＋5启动取消＋91无启动记录互斥分组，恢复96项，910秒外限，新优先级本机→4090→preston。证据实测round70-log-stall-timeline.json、round71-unconfirmed-status.json与log-liveness-*.log。


## 2026-11-11 第72轮：VMTYPE合法初态域与旧行为回归

第71轮唯一真错误VMTYPE在三个旧版均复现；GDB定位到process_vm的%i→%i64、vext_mem_insts.sail:658。模型vstart全部写入口只保留低7位，配置漏配初态域。三份ISA配置补完整0..127，不限制vstart<vl、不改Isla生产逻辑或模型／IR。TDD真实red，全部128合法值测试green；cargo fmt，库874单元及全部集成／3文档通过；顶层234通过／原7缺IR失败，无新增失败。

冻结single-query-fp源码独立重编isarch-vstart-domain，VMTYPE在preston/default/T32完整finished/645、103.107秒；8项53旧行为全部接纳且后态一致。第73轮官方Z3/default/T32/910秒恢复45普通项，三节点实际2＋1＋1及脱离会话通过；不更换Z3或引入循环候选。修改文件、来源、失败与最终日志见[诊断](../agents/pathmerge_remote_20261110/vmtype-overflow.md)及实测vmtype-overflow/、round73-launch-verification.json。


2026-11-12第80轮整数向量：精确18项未确认白名单，仅4090／preston，冻结round9＋atomic／同IR配置／default／path-merging／T32，每项外限7200秒、不乘系数。WMVVTYPE运行76.165秒，vext_arith_insts.sail1912:51–1912:90出现6条内部60秒CheckSatAssuming超时，最长61.154873秒，按新真实错误全停；VXMTYPE运行79.473秒后取消，14等待取消、2未派发。0完成、0外限超时，新增0，仍284/347，不构成2h预算PASS。任务采样RSS最高5.141GiB，无资源触线；driver／守护退出、本轮三节点isarch0、预约0，新STOP保留。第79轮正常结束后才归档旧浮点STOP，未改其目录／监控。两次terra追加monitor-20261112b.log；活动maps未取得，退出后loader依赖已核对。详见[逐项结果](../agents/pathmerge_remote_20261110/round80-int-vector-results.md)。


## 2026-11-12：第79轮单次SMT 10m探针（两项均未完成）

冻结round9＋atomic／原IR配置／default／T32，RFWVVTYPE本机在7200秒外限后退出124，监督总耗时7216.554秒，采样峰值107.07GiB；无已记录600秒超时，但持续计算至外限。VFUNARY1在4090运行1909.141秒后于fdext_regs.sail523:6–523:23发生600秒CheckSatAssuming超时，错误后监督取消143，采样峰值15.52GiB。其6条600秒operation记录（Assuming4／CheckSat2）全在523，最长601.806589秒，无其他已记录超时位置；成功调用无逐次计时。两项完成用例数未报告，不能签为PASS或写0条。

21周期常驻terra监控完成，最低可用内存108.73／32.75GiB，无OOM或资源触线；RSS32例外只用于探针，普通默认保持。为该例外新增通用调度资源配置，TDD及全123项测试通过，未改Isla/Z3源码或默认参数。主文件在探针结束时校验不变，后续round80另会话接续；本探针未导入主结果，仍284确认。[结果、统计、资源与退出交接证据](../agents/pathmerge_remote_20261110/round79-smt-timeout-probe.md)。


## 2026-11-12 通用原语步骤0–2：阶段验证

独立round9复制候选、模型本地提交e1e4f089、新严格RV64D/V128 IR：普通／SYMBOLIC严格检查通过，库914项／原语9项及小IR8项通过，顶层234项通过且仅原缺IR七项失败，release与make MRET4通过。候选本机default/T32、默认SMT超时及7200秒外限完整完成VCPOP_M7.909秒／4条、VBREV_V60.537秒／34条、VGMUL_VV1709.536秒／6条；本阶段VGHSH及旧样本尚待验收，不作整体PASS或集成部署结论。数学等价的分步组合条件、失败证明的修订依据及原始证据见[实施报告](../agents/pathmerge_remote_20261110/primitive-impl-results.md)。


2026-11-12第81轮整数向量：用户授权17项单项错误不连带取消，排除WMVVTYPE；冻结round9＋atomic／同IR配置／default／path-merging／T32／每项外限7200，无新增单次SMT设置。现有单元素batch／独立run隔离，不改scheduler默认，6项测试含运行中错误→成功接续通过。VXTYPE在preston完整finished／680条、1495.547秒、采样峰值13.857GiB，新增1至285/347。后续VVMTYPE在preston的owner预检20秒超时、controller125，requests/jobs均0，已确认未启动；基础设施故障全停，VVTYPE运行1526.021秒后取消、峰值11.802GiB，14未派发。0外限超时，已运行2项均无SMT超时位置；未跑齐17项，不作全批PASS。7次terra完成，driver／守护退出、本轮三节点isarch0、预约0，新STOP保留；停止后owner握手0.249秒恢复，未自动重跑。原始unknown保留并有未启动审计。[逐项结果](../agents/pathmerge_remote_20261110/round81-int-vector-results.md)。


## 2026-11-12 通用原语步骤0–2：最终修订IR限定验收

修订模型d91d5ca3保留原语e1e4f089及冻结round2已有8份SYMBOLIC覆盖；严格生成481.680秒。default/T32、默认SMT／7200秒外限：VCPOP_M7.938秒／4、VBREV_V127.394秒／34、VGMUL_VV1377.116秒／6、VGHSH_VV1475.690秒／7，均完整且错误／超时／未完成／遗漏为0。主22项按预期完成，888旧样本全接纳且后态一致；库914通过／7忽略、顶层补IR后241全通过、MRET4通过。

首版遗漏get_16_random_bits等已有模型覆盖导致CSR unknown_extern，已按冻结源码修订；历史结论仍只适用其受测版本。额外VAESKF1在修订候选300.865秒／32.046GiB和旧round9＋旧IR同机对照327.430秒／32.436GiB均资源取消，无OOM，不记PASS或2h超时。仅本次原语范围可接纳；未全347验证、未部署／推送／更新gitlink。[完整证据、等价条件与风险](../agents/pathmerge_remote_20261110/primitive-impl-results.md)。


2026-11-12第82轮：冻结round9＋atomic／原IR配置／default／path-merging／T32／每项外限7200，16项排除VXTYPE和WMVVTYPE。VVMTYPE运行3470.241秒，采样RSS32.023502GiB触发32GiB资源全停；VVTYPE运行3472.923秒后取消、峰值13.499413GiB，14未派发。0完成、0外限超时，累计仍285/347；16项未跑齐，不作全批PASS。执行error_count均0；VVTYPE在vext_utils_insts.sail636行记录60.087944758秒REGION_SMT_REJECT，3条嵌套拒绝携带相同错误，不按3次独立查询计数，不是全停原因。专用驱动预检重试默认0、本轮显式2，10项测试22.906秒通过，另2项慢位置汇总测试通过；实际预检失败／重试0。scheduler及冻结输入不改。13次terra后driver／守护退出、本轮三节点isarch0、预约0，新STOP保留。[逐项结果](../agents/pathmerge_remote_20261110/round82-int-vector-results.md)。

## 2026-11-12 scheduler 网络恢复独立候选

复制当前 dirty scheduler 于 `.worktree/scheduler-resilience-20261112/`；基线123项99.799秒通过，最终 `python3 -m unittest discover -s scheduler/tests -v` 148/148 PASS、126.613秒，py_compile及根仓 `git apply --check`通过。新增25项覆盖握手重试、失联恢复、超期重排、全节点不可用、迟到错误、审计及真实短进程。未替换根 scheduler／第82轮，未进行生产节点或真实 isarch 验证；日志为副本 `final-validation.log`，适用候选及补丁，不外推生产。见[报告](../agents/pathmerge_remote_20261110/scheduler-resilience-report.md)。


## 2026-11-12 向量segment／整寄存器超时诊断

只诊断，未改生产、集成树、冻结输入或主队列。九项历史最后实际尝试均为第75轮isarch-vstart-domain＋atomic／default／path-merging／T32／1145秒外限；不能称2h结果。独立冻结round9＋atomic／同round2 IR与原配置／default／path-merging／T32，四正式代表外限1800秒：VLSEGTYPE1807.181秒／572完成路径／采样峰值10.879GiB，VSSEGTYPE1805.744秒／2991／12.881GiB，VLRETYPE1807.435秒／2741／15.299GiB，VLXSEGTYPE1807.747秒／122／20.798GiB，均外限124、无完整通过。精确时长以各result.json为准；路径标记不是完整JSON用例数。

VLSEG3次、VSSEG1次独立推演SMT超时后回退；VLRE未记录到超时；VLX14次独立超时＝4推演＋9实际执行＋1最终收集，实际9条错误及1收集超时保存10份查询。首次3个实际错误在sys/mem.sail45对齐检查，含128位幂／移位、除法和余数，无数组select/store；不表示所有后续查询无数组操作。PMA的不可达打印使静态效应摘要保守拒绝；本次只定位，未验证优化收益。satp=0、Bare、PMP关闭，不能归为PTW；完整fork列表中的三项assert函数均0。

无内存保护触发；indexed初版短运行283.657秒主动取消，正式重跑按用户MemAvailable<20GiB保护，未套用32GiB单项上限。共享节点竞争限制耗时比较，其他五项未独立测round9，2h完整完成均未验证。27次terra调用26完成，1次模型列表刷新超时；最终复核成功，后台与转接退出，诊断模型进程0。证据、曲线、参数、停止原因与建议见[报告](../agents/pathmerge_remote_20261110/seg-diagnosis-report.md)。


## 2026-11-12 第83轮整数向量：部分完成，节点资源保护全停

冻结round9＋atomic／原round2 IR和配置／原生default／path-merging／T32／每项外限7200，无新增SMT设置。16项中VVCMPTYPE完整204条、1505.564秒、峰值13.109GiB，确认285→286/347；4项RSS终止已逐项接续。随后4090可用内存19.922230GiB触20GiB底线，VVMSTYPE节点资源终止、VXCMPTYPE取消，7项未派；VVTYPE／VVMTYPE因适配器漏统计环境提前结束，修复后补跑被新资源全停阻止。0纯墙钟超时、0求解错误；9项完整日志无SMT超时记录，成功query无逐次计时。17项专用测试4.116秒通过；50次terra完成，本批模型进程与预约0、未确认旧attempt0、STOP保留。原始证据未删，默认scheduler停止规则未改。见[逐项结果与证据](../agents/pathmerge_remote_20261110/round83-int-vector-results.md)。


**2026-11-12 scheduler 热重载候选（待合入）**：scheduler 热重载／动态CPU独立候选已交付；配置、队列、RSS、drain与CPU准入已实现，暂不支持在途接管。全套178项通过后仅作收尾核心26项及并行命令兼容2项验证，编译和相对当前根仓补丁 --check通过；未应用根 scheduler，待 Claude 合并。[报告](../agents/pathmerge_remote_20261110/scheduler-hotreload-report.md)。

## 2026-11-12：修复版 emu 四场景随机填值 campaign

XiangShan 3f20ac89e（511ca530d + #6903 移植）、只读 randfill release、E2 U/S 副本、random seed=42、class_cap=1、Rust A/B 变异与完整认证。Sv39 LOAD/STORE 与 Sv48 LOAD 各 1000/1000 agree；Sv48 STORE 998/1000 agree、2 次 public-4090server 100 秒超时，正式无语义分歧，R-XS-001=0。两例在独立目录本机重放均 agree；正式原失败不改算成功。完整认证 4000/4000，1013 个超宽叶 PPN 页错误输入三方一致。两组新冒烟各 50/50、public-4090server 单节点等价性 20/20。

正式 isarch 墙钟合计 7220.4 秒，平均每千例 1805.1 秒；节点分担 local/4090/preston=2716/663/621。正式三节点峰值各 4，求解 T8。原 LOAD 父进程随流断开退出，接管者未重启且不编造退出码；其余场景退出 0。模型探索 partial（errors=5/5/7/7）与历史观察器失败、旧配置取消、一次短时本机五路偏差分别记录，不能当作全域 PASS。完整命令、配置、cause、失败输入和耗时见 [报告](../agents/rust_testcase_20261112/campaign-20261112/report.md) 与 [机器汇总](../agents/rust_testcase_20261112/campaign-20261112/summary.json)。


## 2026-11-12：LOAD / STORE 缓存 v2 在准备阶段按 brief 停止

六个实际 isarch 的帮助全部退出0：testcase／randfill 无缓存选项，集成R9、旧缓存冻结版与两个原语程序有双格式读写。R9和构建时间更新但已退役的deps程序在补齐必需arch参数后，缺corpus负例分别0.08946／0.08898秒退出1，均提示需要已有corpus；首次漏arch探针另存，不算有效证据。当前读取分支源码确认跳过探索，但不调用正常类枚举出口，无法从缓存独立导出初始corpus。需要改Rust，按本轮brief停止；未探索LOAD/STORE，缓存大小／类数／models/errors/timeout、judge及远端读取均未测，无缓存实验PASS。无Rust、模型、scheduler或Git写入。见[报告、实际命令与最小方案](../agents/fuzz_strategy_20261112/exp/cache-v2/result.md)。


## 2026-11-12：原 cache 轮次双格式快照与有限语义验证

只读复用集成 R9；原 campaign IR / E2 Sv39 / 固定 ld、sd 编码，删除 x1 固定值，快照生成关闭代表样本枚举、T2。LOAD / STORE 各 148 条路径、68 个排除区域错误、partial，快照生成均退出 1；二进制分别 7,277,460 / 7,309,235 字节，现场探索 135.487 / 131.307 秒，读入至 DTO 恢复完成 2.123 / 1.654 秒。JSON / bin 交叉检查、DTO 重建和静态事实重算通过。

LOAD 检查子集的 12 个类身份及后态在现场、缓存及 public-4090server 一致，远端整次 24.943 秒；此为限定 PASS，不含全域或完整类集合。STORE 正常／异常各 6 个检查输入在现场和缓存均因路径身份变化断言失败，退出 -6；不可写 PASS。完整守卫类总数与身份全集未验证，两个 clause 的全 DAG 语义等价未证明。没有改 Rust、模型、scheduler 或 Git，原超线程中止、错误外限中止和不明 SIGTERM 均保留。原配置并非 cache-v2 的全符号配置，结果不迁移。命令、受测版本、失败输入、逐阶段时间和最小后续方案见[报告](../agents/fuzz_strategy_20261112/exp/cache/result.md)与[数据](../agents/fuzz_strategy_20261112/exp/cache/data.json)。

## 2026-11-12 通用原语步骤3–4：七目标完整，KF1未完成

保留候选`isarch-primop34`、模型da73b441、严格R3（cd3675c9…），path-merging／default／T32／默认SMT／7200秒外限。DF506.777秒/33、DM1894.718秒/48、EF520.845秒/33、EM600.752秒/39、SM4K525.832秒/9、SM4R1866.737秒/33、VIOTA148.338秒/34全部完整；缓存路径与用例数一致，错误／超时／未完成／遗漏／pending均0。KF1在503.448秒32GiB保护取消，不能记PASS。DM在4090，其余密码项preston，VIOTA/KF1为禁止本机实验规则之前的已有本机记录；新接续均只远端。

919库／241顶层与附带测试通过，普通及SYMBOLIC严格检查、800表项及IR接线／布局通过；lookup与prefix全域等价范围见专题。15项限定旧回归按预期结束（C_FLW不适用），888旧样本全部接纳、后态一致。额外SMT重放／依赖投影实验因KF1和DM触32GiB已撤回，不含在保留候选中。可局部接纳数学原语，未合入或推送；旧VSM4K被中断基线的补跑尚在4090进行，本条不提前认定其完成。证据及命令见[追加报告](../agents/pathmerge_remote_20261110/primitive-impl-results.md)、`step34/retained-targets.json`和`lookup-final-remote/`逐项记录。

原语步骤3–4收尾补充：旧VSM4K对照在4090运行1808.491秒后因默认日志30分钟停写保护退出143，执行错误0／OOM0、采样峰值1.712GiB，未完成，非7200秒外限超时。新候选七目标及888样本结果保持。全部本任务整项运行结束，常驻关闭；最终证书`step34/final-acceptance.json`明确八目标非全完成、旧VSM4K基线非完整，不把保护中止记PASS。


## 2026-11-12 WMVVTYPE 通用乘法降宽：完整通过，未并入

独立 `.worktree/wmvv-20261112`（Isla31a36d2f＋捕获的集成R9改动＋本次通用乘法优化），原round2 IR／difftest配置／atomic Z35.4／default／path merging／T32／SMT默认60秒，通过scheduler在public-4090server单次完整运行117.351秒、60条，exit0、status=finished，错误／panic／超时／未完成／遗漏均0；54正常退役、6非法指令。TDD有效红灯2失败2通过，修复后4/4及整库906通过／7忽略；fmt、release、diff检查和集成补丁只读check通过。无workaround／执行次数限制／固定x1／PPN绕过，不改Sail行为；未切换冻结R9、未改gitlink或主确认286/347。最初旧Z3版本环境失败单列保留。owner和本次进程已释放，未取得活动maps，不外推全347项。[报告及证据](../agents/pathmerge_remote_20261110/wmvv-results.md)。


## 2026-11-13 scheduler 单任务内存保护

master fdfbf6ca仅提交scheduler；根仓全量pytest193 passed／138 subtests passed（128.01秒），收尾guarded Make路径核心5项0.36秒通过，未重复全量。4090／preston的64MiB无害scope实测memory.max=67108864、memory.swap.max=0，events全0，未制造OOM；当前session active、Linger=no。日志与受测边界见[报告](../agents/pathmerge_remote_20261110/scheduler-memguard-report.md)。

## 2026-11-13：cache-fuzz 实现限定验证（当时真实探索进行中）

更新：本段保留实施阶段记录；真实探索已超时停止，最终结论见本文件下方“cache-fuzz 真实探索超时收尾”。

受测为 `.worktree/isla-cachefuzz-20261112`：Isla `31a36d2f` 加保留的 R9 dirty 生产基线及本次未提交增量，官方 Z3 d6c9b4fbb，独立 /data1 构建目录；未合入 testcase/randfill。先红后绿，bootstrap 3/3、元数据4/4、缓存格式17/17通过，cargo fmt及差异检查通过，release构建1m20s。小模型2类现场/缓存一致；即使没有可执行IR函数，也完成缓存枚举、完整judge2/2、普通缓存导出与样本检查。旧schema缺pure_definitions范围而明确拒绝，不引入哈希语义准入门槛。

本条只确认实现与小夹具；真实Sv39 LOAD的T8、枚举1线程、class_cap=1长跑仍在持续导出，未写出最终缓存，STORE、真实完整类身份集合、约50 mutant和远端加载均待完成。新旧实验不互相继承PASS。命令、生产增量、基线与边界见[本轮报告](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md)和[自审记录](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/implementation-review.log)。


### 第84轮整数向量候选：队列回归（2026-11-13，真实clause待测）

独立集成dirty基线31a36d2f＋记录补丁，通用FIFO→LIFO队列候选在6层布尔分叉fixture完整保留64条赋值；单线程队列峰值23→6，四线程峰值14，无遗漏／重复。release构建通过。15项正式队列已用scheduler fdfbf6ca的32GiB单任务scope准备，仍等待4090／preston的其他controller释放，尚无候选clause结果，主确认286/347。旧R9比较阶段缺统计环境，1809秒停写取消，不计2h或SMT错误。详细来源及后续结果见[第84轮报告](../agents/pathmerge_remote_20261110/round84-int-vector-results.md)。


## 2026-11-13 原语A/B/C：KF1与compress修复，11目标复验后接纳

自己的primitive本地分支（Isla生产d8e02043、测试HEAD3779c1b2，保留round9继承dirty；模型bc5aa9a2）及严格R5，isarch-primop-abc-v1，在preston通过scheduler热队列一次验证25项：24 finished、RV64D的C_FLW not-applicable，错误／超时／未完成／遗漏／pending／sampled均0。T32／path-merging／default／默认SMT／外限7200秒，无workaround或执行次数限制，32GiB scope保护保持。KF1完整29.849秒／6条／采样RSS0.627GiB，MVVCOMPRESS完整9.363秒／18条／0.876GiB；指定11目标全部通过，最长ZVKSM4RTYPE458.289秒／33条。七组888旧输入全部接纳且后态一致。

R4裁剪辅助域仍scope OOM的失败保留；同Rust生产代码的R5把模型Rcon控制流改为精确数据查表后成功，原断言／普通match保持。stable_pack的实际22形态归纳、小N符号对照、全域活动mask、最大128×8资源通过；925库／241顶层及附带测试、两个追加证明分别通过，普通／SYMBOLIC严格检查通过。本次致命问题检查无未关闭项。

登记前重新核对主状态，progress与final-status由286更新为298/347，仅新增11目标及MVVCOMPRESS，KF1只更新复验。基线isarch-current／ir-current／model-current指向新候选，原树／冻结产物及他人候选保留；不改主STOP／remote_driver、不push或改gitlink。未全347或其他VLEN复测，旧确认依据数学等价与旧输入语义检查继承，非哈希门禁。controller退出、预约0，事件监听收尾。详细逐项用时、瓶颈、源版本、证据路径与证明边界见[追加报告](../agents/pathmerge_remote_20261110/primitive-impl-results.md)；机器汇总为`.worktree/primop-run-20261112/abc/remote-v2/final-summary.json`。


## 2026-11-13：cache-fuzz 真实探索超时收尾（未完成）

受测版本与上述实现限定验证相同：独立R9 dirty基线＋本次未提交增量，冻结 `bin/isarch`／Z3 d6c9b4fbb。PMP符号化首轮枚举7.5小时仍未收敛、未产缓存，保留71,891条部分代表及日志；没有可靠wait状态或最终models/errors/timeout摘要。

用户批准改用 `sv39-pmp-open-proposed.toml`（PMP全许可场景默认值，GPR／指令字段／satp根PPN仍符号化），每项探索严格两小时，任一超时停止整轮。LOAD实际采用T8／qfaufbv／solve-state／class_cap=1／枚举1线程，无CLI具体前态、固定编码、x1钉值或PPN偏好；06:26:50启动，08:26:50结束，墙钟7200.254秒、外层退出124、timed_out=true。最后完成终态枚举子集164条路径、11,045个类，未产出gen JSON、双格式缓存或最终摘要；未知models/errors/timeout计数不补0。254次合并拒绝不等于模型错误。

wrapper、isarch、记录器均已退出，按用户决定未启动STORE或后续缓存／现场完整类身份对照、真实初始corpus judge、约50 mutant、远端加载。远端只做过目录／资源探测，所留文件保留。本次现场collector终态枚举先于缓存写出，墙钟包含枚举成本，不能单独判定纯符号执行超过两小时。PMP配置变化／拒绝覆盖缺口是已知局限；24项小夹具测试不替代真实验收。本轮未Git提交。

[全开配置未完成报告](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result-full-open.md)、[实际命令](../agents/fuzz_strategy_20261112/exp/cache-fuzz/runs/load-pmp-open-explore/command.json)、[退出状态](../agents/fuzz_strategy_20261112/exp/cache-fuzz/runs/load-pmp-open-explore/execution.json)、[退出观察](../agents/fuzz_strategy_20261112/exp/cache-fuzz/runs/load-pmp-open-explore/exit-observation.json)、[两轮末次统计](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/final-partial-snapshots.json)。


## 2026-11-13：cache-fuzz E-cfg双缓存生成与LOAD验收

更新：本段保留LOAD先完成时的记录；STORE和远端均已收尾，最终限定验收见下方。

沿用独立R9 dirty基线＋23文件缓存入口增量、冻结bin/isarch／Z3 d6c9b4fbb，用户改用pathid-free-x1原E-cfg／IR；satp固定、GPR符号化，LOAD/STORE编码分别0x0000b103／0x0020b023，T4／枚举4线程／qfaufbv／SMT5秒／class_cap1／path_cap4。无CLI具体前态或PPN偏好。每项探索外层7200秒，LOAD903.652秒、STORE535.402秒写出双格式缓存，各148条路径、582／584类，均无超时或未完成路径。两者均继承来源场景的68条排除内容区错误、退出1、manifest partial；不能记整项探索PASS。

LOAD限定缓存验收通过：现场／缓存枚举／judge三个582类身份集合完全一致；生成的582份初始corpus全部认证，50/50 mutant接纳且certify-all通过，0耗尽；读缓存整项3272.035秒、退出0、探索耗时0。缓存阶段至DTO恢复1.293秒，首次corpus生成2912.126秒、认证286.625秒，内部到loop3204.349秒，loop64.458秒。首次启动包含串行生成与认证，比本次现场并行导出慢，不以恢复缓存的1.293秒代表完整启动或全流程加速。

STORE缓存验证与单次远端LOAD尚在运行，未预先签收；全开配置未收敛的结论和证据保留。未改Rust生产源码／冻结程序、未Git提交，未接emu。见[本轮报告](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md)、[E-cfg边界](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/config-audit-ecfg.md)、[LOAD完整身份核对](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/load-ecfg-class-comparison.json)、[全开历史](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result-full-open.md)。


## 2026-11-13：cache-fuzz E-cfg最终限定验收完成

仅签收已捕获路径及path_cap=4导出类的缓存检查，不签整项探索完整覆盖。受测版本／配置与上方LOAD条目相同，生产代码和冻结程序未再修改。LOAD／STORE各148路径、582／584类，现场、缓存枚举、judge三个身份集合逐项一致；初始corpus582/582与584/584全部认证，各50/50 mutant接纳且完整认证，0耗尽。缓存整项3272.035／2384.947秒、均退出0、探索耗时0；DTO恢复阶段1.293／1.175秒，首次corpus生成2912.126／2004.498秒，认证286.625／298.633秒，内部到loop3204.349／2309.390秒。首次串行生成成本仍为性能限制。bin＋manifest分别7.528／7.559MiB，JSON＋manifest72.088／72.103MiB。

public-4090server通过scheduler复用已认证的582份corpus完成一次必要LOAD加载／完整judge／1个认证mutant，717.895秒；582类与现场一致，Isarch／包装器／任务均退出0，execution_confirmed=true，无新探索，主控退出／预约0。job14a3b3ad8b414d3a984b06b640b1a509，attempt e4a856dbe02a4b67a1cce0c353b4d3f5；19份必要输入及输出保留用户批准的独立目录。此前完整bootstrap重复本机验证而耗时过长，主动取消5464.637秒／143，cancelled=true、timed_out=false、execution_confirmed=true，原证据保留，不计PASS；包装器错误退出码预期在复用尝试前已修正，旧尝试未实际走到该最终检查。

两份源缓存仍为partial、各68条排除内容区错误；源探索903.652／535.402秒、均在7200秒内，执行／SMT超时和未完成路径均0。PMP／satp／特权级／指令形态及class_cap/path_cap边界按E-cfg限定；全开符号PMP7.5小时未收敛与后续开放根PPN的2h超时保留为局限，不再重跑。没有接emu，没有新增硬件结论，没有Git提交、推送或gitlink变更。

[最终报告](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md)、[完整结构化数据](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/ecfg-final-summary.json)、[远端核对](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/remote-ecfg-assessment.json)、[原始远端结果](../agents/fuzz_strategy_20261112/exp/cache-fuzz/runs/remote-ecfg-scheduler-reuse/results.jsonl)。


## 2026-11-13 第84轮整数向量：15项完整，原16项目标已齐

独立候选以31a36d2f＋只读复制的集成dirty基线为参照，v1增加DFS队列及驻留诊断，6个carry项用10处等价进位数据转换的新严格IR，其余原IR；最后WVVTYPE／WVXTYPE／WMVXTYPE／MVVTYPE的v2另复用WMVV专线通用乘法降宽。通过scheduler fdfbf6ca原样副本，在4090／preston以atomic Z3／原生default／path-merging／T32／7200秒外限／默认SMT60秒／单任务32GiB scope验收，未新启本机isarch、未改scheduler源码或执行域。

15/15均完整finished，共2486条，最终错误／执行及SMT超时／未完成／遗漏／pending／sampled均0；原16项中的VVCMPTYPE沿用第83轮成功记录、不重复跑。6个carry项29.103–339.955秒、采样RSS1.443–3.621GiB；最长VVTYPE5754.406秒／718条／14.027GiB，最大采样RSS为RMVVTYPE21.957GiB。VVTYPE保留2条既有Sail断言过滤、6次底层合并SMT慢点观测（16行嵌套记录），回退后完整；不把合并拒绝记成执行错误。

历史失败保留：原R9比较阶段缺统计环境，1809.377秒停写保护；WVVTYPE v1在vext_arith_insts.sail1766行两次真实60秒执行SMT错误，v2后完整90.153秒。其余v2三项完整76.758／47.850／931.680秒，均无慢SMT或内部错误。实际验证为64赋值队列回归、全域进位等价SMT与严格Sail编译、4乘法＋5除法回归、fmt／release；未重复专线906整库测试，未全347回归。累计313/347，本线新增15、并行线新增12；候选未并入，主CURRENT／gitlink不动、未push。

7个新旧stage均ended，driver／observer／recorder退出、预约0、未决0，两个远端按本线attempt目录核对无残留，15个成功scope的OOM均0。5822条基础设施审计事件主要为owner等待重试、恢复与CPU回退，不等于任务失败次数；三组等待取消均未实际执行。所有旧证据／STOP归档保留。RSS为进度采样峰值。见[最终逐项报告](../agents/pathmerge_remote_20261110/round84-int-vector-results.md)、[结构化结果](../.worktree/int-vector-r84/run/round84-summary.json)、[退出与资源审计](../.worktree/int-vector-r84/run/round84-final-cleanup-audit.json)。


## 2026-11-13 第84轮并入原语新基线：30目标＋888旧输入全部通过

在原语3779c1b2＋实际继承dirty上另建本地Isla分支，仅叠加DFS／诊断和一份WMVV通用乘法降宽；534件原语源码不变。模型12ce9bba叠于bc5aa9a2，只改10处进位数值转换，原语Rcon／stable_pack等完整保留。严格合并IR98.958秒生成，原R5的2047函数均保留；队列1／乘法4／除法5、fmt及release通过，没有重跑旧906／925全库。源码与旧冻结资产均保留，未push、改gitlink或提交继承dirty。

同一isarch-int-vector-integrated-v1／严格新IR／原语配置，atomic Z3、default、path-merging、T32、外限7200秒、默认SMT60秒、32GiB scope，经scheduler fdfbf6ca热队列在preston一次完成37任务：16整数向量＋13原语＋WMVVTYPE这30目标全部finished，共3048条；另7组检查共888旧输入全部接纳且后态一致。37结果为36 finished、RV64D的C_FLW not-applicable。错误／超时／未完成／遗漏／pending／sampled均0；最长VVTYPE1473.662秒，最大采样RSS为RMVVTYPE21.386GiB。VVTYPE代表718→712，旧16条合并smt_error拒绝消失、断言过滤仍2；不作跨节点多增量的单因素速度归因。

37个完整日志17105条所见慢SMT均未超时，最大46.726秒在vext_utils_insts.sail441行；0合并拒绝、0其他错误／panic／Poison／unknown_extern。1946条基础设施事件主要为持锁等待、重试及恢复，VVTYPE／MVVTYPE／RMVVTYPE短暂断连均恢复原attempt；37任务各一个attempt，无重派、未决或残留。WVXTYPE的scope退出ENOENT诊断保留，独立退出0／Result success及已见OOM0交叉签收；C_FLW过短未采到memory.events，不补0。其余36任务OOM计数0，37任务无scope OOM判定。RSS为采样峰值，不是内核HWM；短项不能以约6MiB采样代表实际需求。

已备份后接纳本地isarch-current／ir-current／model-current，integer-vector-baseline.json登记来源；主progress／final-status313→314/347，只新增WMVVTYPE，重验不重复计数。旧确认按等价与成员检查继承，范围为本次30目标＋7旧输入组，未全347重跑。本线driver／controller／记录器／事件观察器全部退出、预约0，无本机新isarch或额外远端轮询。见[最终追加报告](../agents/pathmerge_remote_20261110/round84-int-vector-results.md)、[实际结果及样本报告](../.worktree/int-vector-r84/integration-v1/acceptance-summary.json)、[接纳记录](../.worktree/int-vector-r84/integration-v1/adoption.json)、[退出／scope审计](../.worktree/int-vector-r84/integration-v1/closure-audit.json)。


## 2026-11-13 未确认项只读核对：33项清单完成，VISG候选待远端

主progress314/347与final-status逐项对齐，未确认33项、无遗漏或重复；24 timeout／7 interrupted／2 error是基线状态。初始认领seg9／fflags5／无人19，本线接手VISG后无人18项浮点。33项均有历史实跑；取消不当未跑，R75约1145秒不冒充满2h，末次RSS不冒充峰值。21:09补充seg三项最新已结束结果。

VISG模型17fa16e8复用32项lookup_bits，四份SMT证明及普通／SYMBOLIC严格检查通过；复用原基线二进制。38任务（31目标＋888旧输入）热队列已建立，但两远端连续被seg批次持有，本线实际执行0，不记性能PASS或新增确认。driver不重启；文件事件观察、全过才接纳的自动收尾已独立后台运行，结束将追加实测。未push、未改gitlink或生产主工作区源码。[逐项清单及证据](../agents/pathmerge_remote_20261110/unconfirmed-list.md)。


## 2026-11-14 共用队列R7旧输入回归：6/6完整、714全部接纳

三节点按原资源规则调度，实际六项均本机；R7冻结二进制／原R9 IR／原lazy配置，atomic Z3／default／T32／7200秒，采用已提交单任务RSS保护和10GiB磁盘门槛。VCPOP_V、F_BIN_RM_TYPE_S、F_UN_RM_FF_TYPE_D、FLI_S、VMTYPE、VSETVLI全部完整，714旧输入全部接纳且后态一致。最长VCPOP_V1208.694秒，最大采样RSS为VMTYPE8.486GiB；R7未包含成功慢SMT计时，不编造慢查询零值。五目标已放行；首项RFWVVTYPE398.151秒/RSS16.470GiB后在ieee_fp_exceptions336–350真实60秒SMT错误，dump冷官方普通check6.67秒SAT。VFUNARY1另于1722.175秒/RSS12.640GiB仍在523超时，冷query0.60秒SAT；其余目标继续。R8补总函数准入，TDD/库935/顶层原七/fmt/release/限定独审过，自有29项首个VCPOP/preston567.652秒完整34条、34旧样本全过、merge16407/16403/fork137，另F_BIN41.945秒/24条、F_UN37.405秒/18条、FLI23.313秒/16条完整，VMT另409.156秒/645生成/645旧输入全过，VSET由4090自然接单81.887秒/3生成/3旧全过，六回归714/714完整接纳且后态一致；首RFW414秒真实SMT错误/11.446GiB，其他待接单实际0退役、未测。R9本地检查过但尚无实际执行；静态核对同链RM相等漏项后实际0退役。R10补zeros/ones、标量ITE及同sort通用Eq，TDD28/库940/原缺IR七/fmt/release/独审通过，持续热队列已提交待空前缀重验，首项仍等节点；R7 FVV另7203.152秒外限未完成/采样22.654GiB/无执行错误，无summary。18基线浮点及VISG尚无结果，R7未合入、不新增主确认。[逐项结果及边界](../agents/pathmerge_remote_20261110/unconfirmed-list.md)。


## 2026-11-14 seg R17首份CPU证据与R18候选（目标待验）

R15九项0/9失败结论保持；不再放宽预算。R15仅加默认关闭的进程级SMT累计观测，路径恢复不撤销真实调用的回归1项通过，独立release133.977秒、fmt通过。普通C采样夹具验证49个CPU样本／30个资源点、非零ELF PT_LOAD和scheduler cache链接地址还原，均通过；这些不是clause性能通过。VLSEGTYPE／VSSEGTYPE／VLRETYPE已追加三节点共享热队列，原67项保持、不另开controller，T16／SMT60秒／7200秒／默认8192和深度16不变。尚无真实CPU／完整完成结果。[后续报告](../agents/pathmerge_remote_20261110/seg-fix-results.md#r17cpu与sail行成本采样2026-11-14准备中)。

## 2026-11-14 共用队列R7五目标收尾：0/5完整

R7六回归／714旧输入虽全过，五目标最终为2项单次SMT错误（ieee_fp_exceptions336与fdext_regs523）、3项7200秒外限超时，无目标完整，不能并入；单项留证后均正常接续，未连带取消。18项当前基线浮点及VISG38仍未派发，不新增主确认。详见[完整结果与计时边界](../agents/pathmerge_remote_20261110/unconfirmed-list.md)。


## 2026-11-14 seg R17首CPU与R18组件验证补记

VLSEG两分钟136513样本，Z3求解98.79%、try_region99.16%（重叠），Sail热点range_util:22／pma:112，实际ELF返回地址确认89.45%来自原昂贵完整快照路由；首项仍原次继续2h，另两项尚待各自样本。R18据此仅移植完整查询前缀复用，查询17项／库921通过9忽略、release74.878秒、fmt与致命自审通过。MRET旧4输入＋VLSEG完整代表已追加同一共享队列并排在三诊断之后，原70项保持；所有预算不变。候选尚无实际性能通过，R15仍0/9。[候选证据](../.worktree/seg-fix-20261112/seg-evidence/r18-prefix/source.json)。


## 2026-11-14 seg三项CPU证据、R17完整控制与R18旧输入回归

R17 VLSEG实际本机7200.284秒／124、error0、未形成完整summary；5秒自身记录的采样峰值RSS3.193GiB、末次fork2425／解释完成938，未完整通过。三CPU代表均已采样：VLSEG／VSSEG／VLRE的Z3求解调用分别占98.792／95.867／90.773%样本，全部SMT或Z3栈占99.736／98.518／98.831%，不能与包含合并栈相加；热点均range_util:22／pma:112。R18 MRET手工12.285秒完整退出0，旧4输入全部接纳且后态一致，所有不完整／错误计数0。后两诊断和R18 VLSEG代表仍原次手工运行，未宣称九项性能通过。新增实验改由6adba182常驻daemon；不杀或重放旧任务，不再互斥占节点。内存停线available<2GiB，执行／求解预算保持。[逐项证据与在途PID](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

## 2026-11-14 float18转常驻daemon：已提交，尚无实跑结论

当前R84基线18项以float18-CLAUSE-r1唯一id追加共享daemon，T32／default／path-merging／120m；标准command_task显式携带原ELF及glibc／atomic Z3依赖。相对通用入口的首次校验拒绝已修为绝对/usr/bin/env并记录applied；多次status后queued18、结果0，不签PASS、不新增确认。未触碰fflags／seg手工任务和占位。[队列与证据](../agents/pathmerge_remote_20261110/unconfirmed-list.md)。


## 2026-11-14 通用合并第 2b 块：E-cfg LOAD 守卫覆盖与双向 judge

只读genmerge第2块程序和第1块baseline（HEAD31a36d2f加各自dirty），沿用cache-fuzz原ecfg4b IR／E-cfg／qfaufbv／SMT5秒／class_cap1／path_cap4／stride1，T32、单步外限1800秒。新探索69.843秒完成20路径／71类，manifest complete／错误和未完成0。新自认证71/71（72.928秒）、旧582份到新DAG完整认证582/582（105.957秒）、新71份到baseline完整认证71/71（178.443秒），全部语义字段一致。旧代表命中新78类：8类各64份，槽位0–63全有认证见证；其余70类各1份，7类未被新path_cap4导出但DAG仍覆盖。两次不必要开销分别181.959／792.511秒主动取消，不计PASS或外限失败。按简报有限判据等价成立，不作全输入域证明。未修改生产源码，所有自有进程退出，无Git操作。[完整报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-2b-result.md)、[处理后汇总](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-2b-evidence/summary.json)。

- 2026-11-14 seg：R17三代表自然2h均124，无完整summary、error0，CPU均主要在SMT／Z3；采样峰值RSS3.193／4.137／7.113GiB。R18完整VLSEG7201.156秒124、error0、无summary，前缀复用不足，未提交余8项。MRET旧4输入通过仅作功能回归，不作九项性能验收。[证据及增长曲线](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14 seg R19组件／功能回归：新3项先红后绿，库924通过9忽略、fmt通过；release110.504秒。4090单次MRET8.169秒退出0，旧4输入全部接纳且后态一致，summary所有bad0。VLSEG完整代表在途，未以此签seg性能PASS。[版本、增量和真实结果](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

## 2026-11-14 通用合并第3b块：实现完成，真实场景验收受阻

受测为 genmerge worktree 的 HEAD `31a36d2f`＋既有 dirty＋第3b块独立增量，未提交。新增6项、区域分析31项通过（重叠5项，1项外部IR忽略），一次release通过。E-cfg固定LOAD／T32／qfaufbv／DAG-only：第3a程序50.791秒完整20路径；第3b程序名义355秒未完成、整步364.426秒／137，无完整DAG，已保存运行中VmHWM51.69GiB。后者仅收集2条normal，不是完整路径数。旧582份／新代表双向judge未执行，全符号LOAD／STORE按简报异常停止；不能转署历史PASS或认定消除99.01%拒绝。全部本轮进程退出，候选未合并。[完整报告与命令](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3b-result.md)。


## 2026-11-14：第3c块读取条件共享及E-cfg限定验收

受测为`.worktree/isla-genmerge-20261114/`，HEAD31a36d2f叠加保留的第1／2／3a／3b dirty及本轮三文件增量。24GiB cgroup、零swap、外限295秒加5秒强杀，本机T32，无scheduler。原第3b复现有cgroup oom_kill=1，栈和合成TDD确认共同读取条件指数复制；改用SMT定义共享后，E-cfg153.245秒、19路径、RSS约0.38GiB、manifest complete。旧582/582份、新67/67份双向具体语义认证通过；94项不同相关测试经分组／定向复验通过，5项按原标记忽略，一次release成功。原字符串ret_val差异及带抓栈运行partial均独立保留，未静默转为PASS。

全符号LOAD／STORE各一次296.937／296.524秒、退出124，无完整DAG；峰值RSS约3.62／3.67GiB。末完整周期missing_arm均0，但步数预算拒绝1019／850，终态推进少于第3a历史；不签全符号覆盖或性能通过。所有本轮进程退出，未提交／合并。具体命令、版本、字段语义、周期分布和独立补丁见[完整报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3c-result.md)。

- 2026-11-14 seg R20准备：独立模型首版严格SYMBOLIC IR生成1479.892秒退出0；正式FunctionRegions只读确认三个代表热点由全函数End缩到本轮继续点。首故障通用控制流关系UNSAT、4个错误变体SAT；非完整Sail形式证明、非性能PASS。正式实跑前继续每字段分布，最终IR尚在生成。[证据](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14 seg：R19 VLSEG4090原次7201.058秒124，无summary、error0，采样峰值RSS4.344GiB；未达标。R20最终等价模型严格IR223.447秒通过，正式CFG确认每字段无回边join。已有daemon实际MRET23.742秒完整2条、旧4输入均接纳且后态一致、所有bad0；仅功能回归。VLSEG／带旧4样本的VSRE两个代表已入低优先级共享队列，余7项未放，未预签九项PASS。[完整证据](../agents/pathmerge_remote_20261110/seg-fix-results.md)。


- 2026-11-14：seg R21通用边界／前态读取候选组件验证：3项静态先红后绿、读环2→1／写环仍2→2的状态关系检查通过；受影响库927通过／10忽略，fmt及release通过。带真实终止摘要的CFG纠正R20 store结论；R20两个代表仍原次运行，R21尚未实跑，无九项性能PASS。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14：seg R20 VLSEGTYPE原次满2h，7201.750秒退出124、error0、无完整summary；R21 MRET8.324秒完整通过、旧4输入全一致，两个新代表已提交，九项性能仍未签收。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

## 2026-11-14：全符号第3d块，3a／3c两小时对照

受测为genmerge HEAD31a36d2f的两份冻结dirty release：3a来自impl-3b-evidence/isarch-before（150094920字节），3c来自target/release/isarch（150098112字节）；原cache IR／fullsym场景，T32、default、path merging、DAG-only、双格式、summary，程序120m／scheduler122m。四项各一次，全部走已有共享daemon。

| 任务 | 节点 | 秒数／退出码 | DAG／正常＋异常 |
| --- | --- | --- | --- |
| 3a LOAD | 本机 | 5822.697／143 | 32GiB RSS保护，无DAG；已收集57583＋3402，完整量未知 |
| 3c LOAD | 4090 | 2759.081／0 | complete／3193＋342 |
| 3a STORE | 本机 | 5024.726／0 | complete／31363＋1512 |
| 3c STORE | preston | 1028.869／0 | complete／2059＋152 |

三个complete manifest错误、超时、未完成等计数全0。3c LOAD／STORE各3份新代表经完整judge接纳、唯一且全部具体语义字段一致；3a STORE的相同三份交叉judge在1503.198秒外限124，未完成，不作跨版本签收；两份已返回记录缺少新代表的mip=0前后态字段，原始差异保留，不直接解释为具体值变化。抽查前的文件声明失败及旧E-cfg样本缺mip前态均保留；新代表由Rust从本轮DAG导出，导出10分钟外限124不冒充完整corpus生成。

完整3c直接missing_arm均0；region_escaped 3402／1512、step_budget 3321／1476、直接init_mismatch 504／224仍在。不同节点不作纯版本加速比，有限样本不证明全域等价。第3c原295秒短窗结论仍按历史预算成立，本轮独立补足2h完整性数据。全部本轮请求退出已确认，未改源码、IR、T1、共享配置或Git引用，未提交。命令、来源、完整统计、同周期及退出凭据见[报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3d-result.md)。

- 2026-11-14：seg R20 VSRE-STARTFIX原次7201.910秒退出124、error0、无完整summary；R20代表0/2，未放余7。R22普通寄存器终值候选先红后绿、M2组24／完整库929通过、10忽略；R21两代表原次继续，性能未验收。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14：seg R23完整查询前提／临时目标候选，新回归先红后绿，完整库930通过／10忽略（53.05秒）、fmt通过；两项旧接口计数断言已按新接口修订，语义检查保留。release中，尚无isarch性能结果；R21／R22三个原次继续。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14：seg R23 release97.983秒成功，MRET15.343秒完整通过、旧4输入全一致；只追加VLSEG／VSRE两个代表至现有daemon，R21／R22三个原次保持。预算不变，无新九项性能PASS。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14：seg R21 VSRE本机4623.301秒因实际CheckSatAssuming 60秒超时被daemon单项取消，error1、无summary，不算2h外限或PASS；其余4原次保持。R24整寄存器直接坐标候选3825组／930325元素关系通过，严格IR生成中，未跑新isarch。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

- 2026-11-14：seg R21 load5714.117秒／R22 load4669.191秒／R23 load1574.312秒／store1570.313秒被共享control显式取消，error0、均未满2h，不作性能判断。R24直接坐标模型严格IR78.642秒通过（2056函数名集合保持）、MRET8.165秒完整且旧4一致；仅新VSRE代表入队，无新九项PASS。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。


<!-- impl-4-load-diag -->
**通用合并第4块诊断LOAD（2026-11-14，限定实测完成／余项等待）**：`4c3557c4`＋默认关闭的通用计时补丁，原fullsym／IR、T32、default、path merging、DAG-only；scheduler分配4090，1970.572秒／退出0／complete，3193＋342终态、尝试135291／fork3536，与3d工作量一致。根区域30642.350线程秒，区域外SMT24126.295秒为已统计成本最大项；全部694740次SMT分账对齐。候选复用原完整上下文大公式查询入口；24项定向通过，2条查询旧断言失败经原基线复现。STORE诊断及两项改后复跑按用户指示优先级0继续等待，不插T1队、不取消；效果和语义补验未完成。[进行中报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-4-result.md)。


## 2026-11-14：反馈消融前置审计，未进入四臂运行

起点master cef87a61／Isla4c3557c4，仅建独立工作树与只读审计。第3d块原缓存complete，但包含SailException；原已judge代表中两份是Hypervisor不支持的模型内部错误。用冻结E2 Rust L1读取六份原样完整judge样本，6/6因未知terminal字段拒绝，未启动emu；最新testcase候选源码与全符号输入域也有差距。非对齐原场景关闭，NEMU一致性未测。按brief要求停止并给出范围选项，未导出完整corpus、未实施四臂、未测R-XS-001；无本轮scheduler任务或在途进程，不记实验PASS。[报告与原始证据](../agents/fuzz_strategy_20261112/exp/ablation/result.md)。


**通用合并第4块收尾（2026-11-15，限定验收／无接纳提速）**：独立 `4c3557c4`＋通用计时补丁；诊断LOAD 1970.572秒／3535终态、STORE1215.574秒／2211终态均complete及退出0，3份完整运行的计时分账对齐。General冷快照实验LOAD7320.843秒／124／无DAG、STORE3001.700秒complete但区域外SMT增长，查询改动已撤回。最终8项相关回归、fmt／release／diff检查通过；LOAD完整诊断DAG、STORE完整实验DAG各6新＋3旧代表共18/18完整judge通过，所有具体前后态／result一致、guard_unique与post_unique均true，ret_val显示差异0。两次5分钟导出为部分，各39／57份，不算全部类别枚举。全部8项请求退出已确认，优先级始终0，无手动取消，不提交；两条继承查询断言失败及全域等价限制另列，不签失败LOAD的语义。[报告与逐项证据](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-4-result.md)。此前“余项等待”为当时阶段记录，以本段收尾状态为准。

## 2026-11-15：逐区域计时诊断合入验证

Isla `isarch@2542b1f590accc8ed4ee8b9f2b8ffa134180ce22`（起点 `4c3557c4`），仅最终9件诊断／测试／CLI文件。`cargo fmt --all --check`、计时2项、诊断6项及 `merge_diagnostics_tests` 5项（后5项重叠，共8项不同测试）全部通过。启用 `smt-thread-interrupt`，独立 `.tmp/generic-merge-4/target`，官方Z3 `d6c9b4fbb`，`-j 8`；测试编译1分04秒、全部默认release目标构建3分06秒通过，保留原编译警告。只审本块，未发现新的合入阻塞，无新增源码修复；主线未前进，直接快进无冲突。查询策略实验已撤回，未应用实验补丁；未重跑全库、全Clause、两小时探索或18份历史judge。小证据保存后删除计时工作树，其他工作树保持，不push。[命令、记录与报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-4-result.md)。

## 2026-11-15 scheduler 分派跳过不可达节点

基线 b68ca2ce 加候选修改，TDD先3失败／1通过，隔离副本相关30项／3个子测试通过（19.57秒，eatmydata行为验证），未全套或真实远端断网。无在途或待确认旧证据时全节点不可达持续等待，在途规则不变；现有后台 worker 的首次启动确认丢失已补短进程回归。无测试进程残留，生产未操作。命令与边界见 [scheduler 验证记录](../scheduler/RESULTS.md#2026-11-15默认分派跳过不可达节点)。


## 2026-11-15 香山物理地址／CLINT 本机调查

当前修复版emu `3f20ac89e9`、ready-to-run `4cf9983` 当前NEMU so：43地址主矩阵全部DUT GOOD，17个DRAM正常写读；4个CBO刷新／别名补测均完成。共同普通RAM `[0x80000000,0x80000000000)`，8190GiB，顶界5／7。19个MMIO地址目标访存全部skip；独立NEMU41完整、24同／17异，另两个flash STORE宿主ABORT，不作设备差分PASS。低端PMA旧“全禁”分析纠正为RW、X=false；CLINT mtime在DUT只读。Sail仅源码推断；未改生产、不提交、进程全退出。[具体命令、版本、逐地址结果与限制](../agents/fuzz_strategy_20261112/exp/physmap/result.md)。

<!-- fullsym-plat-20261115 -->
## 2026-11-15 香山全符号平台 LOAD／STORE 对照（进行中）

Isla `78a2f132` 独立release、本机T32/default/path merging、120m／122m及24GiB scope。旧fullsym STORE已完整3271.145秒／退出0，complete，2059正常＋152模型异常，全部执行错误／超时／未完成为0；区域尝试／成功／拒绝68439／63172／5267，与3d相同。主完整平台两项已有真实单次SMT超时，仍按原预算收尾；其余阶梯和有限语义抽查继续，不签整体PASS。[实时报告](../agents/fuzz_strategy_20261112/exp/fullsym-plat/result.md)。

本轮续记：旧fullsym STORE六份新正常终态代表完整judge 6/6通过，631.414秒／退出0；每份唯一接纳且一致，guard_unique／post_unique均true，完整result和全部前后态逐字段相同，ret_val显示差异0。仅这六份具体输入，不是全域证明。

## 2026-11-15 PMA 第1、2步独立候选：限定验证通过

受测版本为 Isla `a9c1181a` 加 `.worktree/isla-pma-target-20261115` 本轮未提交增量，Rust1.93.1／官方Z3 5.4.0（d6c9b4fbb）。44项定向测试、fmt、全二进制编译检查及一次release通过；真实九段香山配置与旧编码逐字段一致，新旧写法启动均退出0、指令目录输出相同。配置／IR／cache schema均未改，不外推大型旧缓存语义或性能；第3–6步未实施，未提交、待Claude review。具体命令、日志、失败修正与边界见[交付](../agents/fuzz_strategy_20261112/exp/pma-target/impl-1-result.md)。


## 2026-11-15：原子／非对齐访问小探针（有限结论）

既有香山emu `3f20ac89e9`、ready-to-run `4cf99835`，本机M/Bare单例顺序、12000周期／35秒外限：六个程序退出0且快照完整，印证对齐MMIO原子LR5／SC7／AMO7、非对齐原子LR4／SC6／AMO6（含MMIO），普通DRAM非对齐及跨16字节LD/SD完成。第七个普通非对齐MMIO LD为DUT5／NEMU4，difftest退出1；不记全组PASS，后续SD及空洞／DRAM顶界未测。准备阶段一次no-diff运行无结果快照，不作语义通过。没有Sail／Isla动态验证，没有生产改动或提交，进程全退出。[命令、版本、结果与限制](../agents/fuzz_strategy_20261112/exp/pma-target/sem-evidence/probes.md)，[标准与源码解释](../agents/fuzz_strategy_20261112/exp/pma-target/semantics.md)。

本轮续记：旧fullsym LOAD完整6018.568秒／退出0，complete，3193正常＋342模型异常，全部执行错误／超时／未完成为0；区域尝试／成功／拒绝135291／125312／9979，与3d相同。RSS采样峰值5.161GiB；有限语义抽查正在接续。

## 2026-11-15 PMA 单一根表修订：复验通过

同一独立树／基线 `a9c1181a` 的未提交修订只保留 `[[pma_regions]]`，atomic／backing为可选元数据；旧九段编码与迁移前逐值一致。44项定向、fmt、全二进制编译检查及本轮一次release（1分22秒）通过；未改动真实配置目录查询退出0、10.309秒，与首轮旧配置stdout相同。首轮namespace证据已归档，本轮命令及结果见[更新交付](../agents/fuzz_strategy_20261112/exp/pma-target/impl-1-result.md)。后续禁区不再需要调用前置条件接口，本轮未实现；未提交、不push。

本轮主运行已最终退出：完整香山基础配置LOAD／STORE均外限124，无manifest，实际7323.804／7325.243秒；RSS采样峰值7.808／9.121GiB，OOM事件均0，scope均无剩余进程。两项未完成，不计PASS；PMP／PMA／CLINT归因尚在执行。

## 2026-11-15 PMA 第1、2步合入验收

受测及合入版本 Isla `1205968e16e60056194c62e58acbf08690afadab`，起点 `a9c1181a`，Rust 1.93.1／官方Z3 5.4.0 d6c9b4fbb，独立 `.tmp/pma-target/target`。44项定向（PMA16、cache6、samples8、hints6、includes4、嵌套枚举4）、fmt及一次release构建全部通过。未改动的 `isla/configs/riscv64_xiangshan_fullsym.toml` 配已有rv64d.ir执行 list-instructions，60秒外限内退出0，10.563秒；九段编码逐字段匹配迁移前冻结值。审查只修通用测试夹具模型名与过时注释；不作全库／长实验／全域等价或性能结论。已快进合入isarch，指定工作树已删除，不push。[完整命令与结果](../agents/fuzz_strategy_20261112/exp/pma-target/impl-merge-1-result.md)。

本轮阶梯续记：仅开非对齐的STORE在2503.394秒／134失败，无manifest；终态CheckSat单次60秒超时使exec.rs:2010的expect panic，OOM0。保留原预算及源码，不重跑；不是Sail模型异常终态或两小时预算耗尽。

本轮修订与版本界限：非对齐STORE的失败点经78a2f132冻结源码核对，为终态查询match对非Sat／Unsat直接panic，前一续记的“expect”用语不准确。运行期间T1主线已推进1205968e，并由a9c1181a把低端PMA从hole改成MMIO；本批继续brief指定78a2f132及原配置，不把旧结果转署新PMA。

本轮语义续记：旧fullsym LOAD六份新正常终态代表完整judge 6/6通过，1009.589秒／退出0；每份唯一接纳且一致，guard_unique／post_unique均true，完整result和全部前后态逐字段一致，ret_val显示差异0。合计旧fullsym LOAD／STORE各6份通过，不签收未完整的香山基础配置或全域等价。

本轮非对齐LOAD续记：5133.626秒／134，无manifest，终态CheckSat单次60s超时（wall62.340s）触发冻结exec.rs:2010直接panic；RSS采样峰值11.882GiB、OOM0。非对齐两项均未完整；不改源码、不调预算、不重跑。

本轮PMP STORE续记：7325.252秒／124外限，无manifest；RSS采样峰值7.602GiB、OOM0，scope为空。未完整，不作语义PASS；后续PMA／CLINT尚在运行。

本轮PMP LOAD续记：7322.664秒／124外限，无manifest；RSS采样峰值9.047GiB、OOM0、scope为空。PMP两项均未完整，最后CLINT LOAD已启动。

本轮PMA STORE续记：7326.774秒／124，无manifest；RSS采样峰值7.826GiB、OOM0、scope为空。当前9项已结束，PMA LOAD及CLINT两项仍运行。

本轮PMA LOAD续记：7324.381秒／124，无manifest，OOM0、scope为空。当前10项已结束，仅CLINT LOAD／STORE仍在原预算内运行；此前PMA STORE的RSS按原始字节三位小数换算应为7.827GiB。

本轮CLINT STORE续记：7322.138秒／124，无manifest、OOM0、scope为空；当前11项已结束，仅CLINT LOAD运行。

本轮最终收尾：CLINT LOAD 7321.911秒／124，无manifest、OOM0、scope为空。全部12项探索为2 complete、8外限124、2终态查询panic134；完整旧fullsym两项各6/6新正常终态代表judge通过。共16个探索／导出／judge scope全退出，未改源码、未作Git写操作；冻结78／原低端PMA=hole，不转署T1新MMIO配置。最终表、全部拒绝类别、计时与根因top见[最终报告](../agents/fuzz_strategy_20261112/exp/fullsym-plat/result.md)。

## 2026-11-15 普通非对齐与 PBMT 候选验收

父仓库 `775031d4`、Sail `1c44b505`、Isla `83b66fd8`；严格 V128 SYMBOLIC IR 下30份标量样本完整judge、区域策略单测通过，含2/4/8字节、页表遍历、TLB命中及PBMT=00对照。只交付任务分支、不合并、不push，原始失败与未验证边界均保留。[报告与命令](../agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-result.md)。



**普通非对齐合入（2026-11-15）**：Sail `bddb0d29`／Isla `8799be8e`；逆序提前翻译回归已修，新严格IR（110.904秒、164份模型输入逐文件一致）、32/32完整judge、策略单测及fmt通过。旧全符号目录查询问题未修；T1／超时攻坚采用新模型需重生成IR，消融第一阶段仍冻结旧缓存。不push。[合入、证据与边界](../agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-merge-result.md)。

**2026-11-16 消融通用判定修复（限定验证）**：ablation独立树4c3557c4＋继承改动；完整judge／快档／带输出检查器在已知前态排除候选路径后不再误报缺字段，匹配路径仍严格拒绝缺字段，事务正常回滚。3项修前失败、修后通过，相关37项通过；真实LOAD／STORE完整corpus认证待重跑，不宣称实验通过。[证据](../agents/fuzz_strategy_20261112/exp/ablation/raw/admission-shape-green.log)。

**2026-11-16 消融接续实测**：独立4c3557c4候选；STORE631份完整DAG认证全部唯一且一致，L1保留438／排除193（177内存域、16缺字节），scheduler738.170秒、preston、退出0确认。LOAD小跑四臂各4例，16/16三方一致且首请求相同，444.242秒、本机、退出0确认。初始R-XS-001已独立确认，计case0，不据此比较反馈检出速度。正式运行进行中，不能作整体PASS。[结果及局限](../agents/fuzz_strategy_20261112/exp/ablation/result.md)。

**2026-11-16 全符号超时攻坚（代码交付／局部正确性PASS，完整性能未验收）**：Isla独立分支 `fix/fullsym-timeout-20261115@11bc6c2b`，基线56bae3f2。终态Unknown／SMT超时改为丢弃、计数与partial；提交后有效模型可复用，已有符号改绑清缓存。最终查询19＋事务／低预算32＋终态4共55项通过，六份实际导出的定向字节读写完整judge逐字段一致。审查修补前冻结候选在原基础配置、原cache IR、T32/default/DAG-only下，LOAD6556.210秒RSS超过32GiB、STORE3984.245秒scope OOM，均143且无DAG；32768及131072预算实验未完整并撤回。最终改绑修补后未整Clause复验；不签全符号PMP／非对齐覆盖或硬件通过。本任务28项scheduler请求全退出、退出确认完整，未push／merge。[报告、版本与原始证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/result.md)。


## 2026-11-16：内存统计最终提交9b182bdd与64GiB复验准入停止

独立分支 `fix/fullsym-timeout-20261115@9b182bdd`，内存统计9/9、报告器6/6、release和格式检查通过；限定审查两项P1同轮红绿修复。最终版本LOAD请求本机准入等待至少1818.587秒后按30分钟无进展规则取消，退出130、确认未执行，STORE未提交；无探索耗时、RSS或分账实测，不算模型超时／64GiB失败，也没有完整性能PASS。无本任务pending或遗留进程，不合并／push。[完整记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/mem-run-result.md)。


## 2026-11-16：preston 手动 LOAD 在空闲检查阶段停止

03:16北京时间经scheduler同一严格SSH入口确认preston已有正式消融STORE 42运行（PID1680758、T32、scope active／24GiB／禁swap），按手动迁移简报停止。LOAD 314159未拷贝、未smoke、未正式启动；依赖与模型语义未测，无新增PASS、任务或后台进程，本机任务及scheduler队列／daemon未修改。[预检记录与原始采样](../agents/fuzz_strategy_20261112/exp/ablation/raw/preston-manual-20261116.md)。


## 2026-11-16 全符号短探针：候选限定验证，性能停在准入

独立Isla9b182bdd＋undo补丁，将保存点三张完整表副本改为逆序撤销日志。两层不改写、4096已有位向量的资源回归旧版403008字节失败，候选≤16384字节通过；不是RSS测量。事务36项（含新增两项）、保存点内存1项及区域低预算差分1项通过，fmt／diff、release及help退出0。首次并行transaction过滤组28项因原SMT初始化依赖失败，同组串行后36/36通过，失败日志保留。

9b182bdd的T16基线LOAD／STORE及undo LOAD，共3项经共享scheduler排队；首批等待1829.940秒仍无节点，按brief停止规则全部取消／130且确认退出，均未执行。未取得step_budget、模型热点、终态速率或RSS数据；120分钟完整配置与六份judge未启动，性能不签PASS。候选不提交、不合入，无本任务遗留进程，原64GiB运行只读。[完整结果及命令](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


## 2026-11-16中午 undo双短探针：完成判读，性能未接纳

9b182bdd＋原undo补丁、原IR／配置，T16、程序15m、scheduler外限20m。只投两项候选，不重跑基线；LOAD在4090运行802.773秒、STORE本机811.031秒后按用户允许窗口主动取消，均143且确认退出，无遗留。取回完整日志，使用原9小时T32基线前期周期作比较；执行器源码未变，无新cargo／judge／长跑。

名义12分钟预算失败根成本占比LOAD93.29→92.59%、STORE92.88→94.98%，热点每次失败仍约980次查询，主要浪费未消除。RSS2—10分钟斜率103.43→41.27／129.02→70.18MiB/min；但STORE10—13.25分钟55.96→128.31。STORE终态31→147，线程／节点／负载不同不作版本加速比，不签性能无损或完整性。下一步建议通用短预算试探＋定期完整重试，尚未实施。[对照表、命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


## 2026-11-16：反馈消融复现修复通过，正式长跑部分完成

独立Isla工作树 `.worktree/isla-ablation-20261114`，4c3557c4加冻结dirty修改，3c缓存／原IR／非对齐关闭，T32／取点batch32／硬件并发4。通用父solver生命周期修复：真实DAG3父×4次取点修后12/12一致（修前9次重复均不同）；相关变异7／随机填值9项通过。候选路径缺字段3项红绿、样本37项，以及初始共同基线相关fuzz37项、fmt／release已通过。scheduler LOAD四臂小跑各4例、16/16三方一致、四臂首请求相同；正式STORE42实际B0/B1首请求也逐字段一致，B2/T正式未运行。

全部候选LOAD994／STORE631份完整认证，硬件过滤后648／438份；为每路径最多两类的有界抽样，非完整守卫类corpus。两项正式STORE均满12h外限124、execution_confirmed=true、scheduler errors为空，分别preston43212.380秒／本机43205.753秒。STORE42 B0满2000／84727请求，留出74签名27桶；B1原始913／21952请求，只有911次完整观察，留出52/27，corpus有效观察截至867（原始868）。STORE314159 B0为636／32384请求，留出50/27、corpus438。1/16组满额，3547次完整硬件观察；旧LOAD取消片段不计入，无正式B2/T及LOAD数据，不能签32000例PASS。

共同636例B0两初值签名46/50，样本方差8，B1为48；B1只有一个部分初值，不记方差0，2000例方差均不可估计。R-XS-001初始corpus已独立检出，均case0；已有分歧不算新发现，新增重放签名候选为空。B1末尾两次基础设施失败被原程序计入cases且其中一次按字段覆盖新增entry，原始数据保留，绘图和比较截止911，此计量缺口单列未改源码。

本轮无在途计算请求；正式目标未完成，按brief停在下一轮资源／生成输入域决定点。建议经通用接口加入四臂共享硬件输入域，先验judge及首请求再冻结重跑，尚未实施；替代方案为维持整个类取点并增大墙钟、按臂独立调度。未重启daemon、未动他人任务、未提交／合并。[完整结论、曲线与证据](../agents/fuzz_strategy_20261112/exp/ablation/result.md)。

## 2026-11-16：消融v3共同硬件输入域的有限验证

独立ablation工作树4c3557c4加冻结dirty源码，通用变异11项、适配2项、fmt／release通过。4090 LOAD／STORE各8父entry×16次=128次取点，均完整目标路径judge及L1接纳，任务444.169／269.361秒，均退出0并执行确认。四臂小跑两初值、每臂4例、两子句共64有效例完成，任务826.810／630.588秒，均退出0并执行确认；四组首请求逐字段一致。40三方一致、24差分不一致，无新增独立重放确认签名候选，R-XS-001在初始corpus计case0。以上只验收输入域和小跑，正式32000例已冻结提交、结果待完成，不署正式PASS，不混入旧部分数据。见[本轮结果与证据](../agents/fuzz_strategy_20261112/exp/ablation/result.md)。


## 2026-11-16 C／D证明复用短测：均未整体过门

C（完整公式UNSAT复用）及D（顶层合取规范化、前提包含复用）均独立树，基于9b182bdd＋undo，保留8192预算与原模型／查询策略。D在C上增强前提仍重复调用的负例先红后绿，43项有限检查、fmt／diff、release通过；不作为全域judge。C原红日志被分叉覆盖成0项，该文件不计验证通过，结果已注明。

每项T16、程序12m／测量窗13m／scheduler20m外限，四项均约780秒结束且execution_confirmed。D12分钟LOAD合并／终态211.90低于undo262.88，STORE308.60高于undo但低于旧基线318.35；根成功比例也未同时满足两个对照。活动快照命中比C增加，热点失败每次仍约968／963查询，未整体接纳，不judge／延长／提交。无路径超时的11.5分钟辅助窗口仍未过门，避免以收尾路径timeout造成的成本比下降冒称收益。以后12m起步，数据有希望才30／60，单次含外限与停止宽限≤2h。[数据、原始日志、命令及限制](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

## 2026-11-16 全符号配置二分（STORE限定，已收尾）

原9b程序/旧IR，同本机/T16，9项配置短测、每批≤3、实际scheduler外限20m；70项变化键已完整冻结。名义12m旧配置1999终态，现配置73；旧配置仅加PMP64/32/10为192终态、预算失败96.73%，PMP16仍94.04%。恢复旧PMP组并关非对齐588.621s complete；再恢复旧地图组约489.4s complete，均471正常＋4模型异常、错误与超时0。其余7项13m测量截止，无complete结论；不同域不推同域加速/覆盖，未测LOAD、未judge。全部退出确认，无遗留，不改源码、不提交。[报告与完整证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

## 2026-11-16 通用SMT查询去重生产提交与有限验证

独立Isla提交53a83324，基线9b182bdd；最终10项去重／跨段、3项循环及3项见证／访存／增量模型回归共16项通过，release与fmt通过；现基础配置／IR、T32关闭合并诊断的六份既有样本judge 6/6通过，48.564秒退出，限这些Machine／PMP OFF输入。原诊断代表985→800查询、75→61/轮，未据此签整Clause性能；旧5m LOAD合并比例下降仍保留。新方针下通用增强提交保留，非退化与真实分段叠加仍待稳定候选验证。所有本路11项请求退出；首次本机输入遗漏触发过共享停止，事故及影响单列。[完整版本、命令、数据与前置条件](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter-dedup-result.md)。


## 2026-11-16 通用轮次分段＋出口活跃性＋去重叠加（有限验证通过，STORE非退化未通过）

基线9b182bdd；纯分段203b565d→7ca5be28→6c22584f，组合203b565d→7ca5be28→504038c2→e37858ba。纯分段15项、组合32项定向回归及两版各6/6完整judge通过，release/fmt/diff检查通过；judge限Machine/PMP OFF六份输入，符号64轮关系另由结构回归验证。新增8项探索＋3项judge全部T32、程序2m、scheduler外限3m，11项全确认退出。

首原型切点后因已存在死I64局部槽拒绝；双方End处不合并非RETURN局部vars后，2m STORE21次热点成功分段，普通继续帧推进到第15轮。组合匹配7512步形状查询900→732，但STORE已提交合并/终态基线10.706、纯分段9.576、组合9.056，RSS斜率575→841→859 MiB/min；不签非退化或整Clause加速。代码按用户新方针保留为可审查提交，不合生产、不push、不改gitlink/模型/配置。[完整数据、命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


## 2026-11-16：judge 保守预筛限定对拍

独立96c41a82＋既有ablation前置候选，LOAD3535路径、同64 corpus entry＋32 mutant、4090/T32、batch32：完整遍历与预筛均返回0，96份全部认证输出JSON逐字段相等。初始认证261.26→29.65秒，32 mutant认证180.24→9.90秒；4项通用回归、release和fmt通过。程序600秒／外限11分钟的基线与120秒／3分钟的候选均完成。先前包装错误返回1、抽样类号空洞返回125与原v3短探针124分别保留，不计整任务PASS。未提交、未合并；实际LOAD短测25.6分钟主动收尾，共76个完整硬件观察（70 agree／6分歧），20个取消基础设施失败排除；旧30分钟32个，前32语义输入、认证与硬件观察相同。全部10项队列退出、无残留进程组。正式2000×四臂未完成，6分歧不作本轮新增bug归因。完整记录见[报告](../agents/fuzz_strategy_20261112/exp/ablation/raw/judge-cost/result.md)。

- 2026-11-17：全符号合并独立fef41037，曲线9项及最终10项定向、fmt/release、LOAD/STORE各3份完整judge通过。T32 STORE30秒／外限1分钟：94完整轮翻译占比0.262%，不实施A；目标函数20次无同task实参重复且未返回，暂不做B。两项配置名字启动失败修订后重提成功，最终基础配置未变、无在途；完整DAG与性能非退化未证。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 求解器任务1：独立62de535c，5项dump回归/fmt/release通过；两次T32/30秒捕获及≤1分钟离线对照共8项退出。r1命名冲突离线数据无效；r2冷启动CLI较进程内快，但各语义保持改写未压平，未实施性能候选/新judge，完整慢因未穷尽。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 进程内求解差距：独立69a12005，6项定向回归/fmt/release通过；T1/4/8/32依次30秒，T1缺数据仅补2分钟；同Context10配对均SAT同断言数，第8轮@7 2722→654ms且搜索工作减少。fresh有退化反例，未改生产策略/模型/配置，未新做judge。7项均收尾，完整DAG未证。[证据](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17：a8051515前缀固化实验默认关闭，10项定向回归/fmt/release与六份PMP OFF judge通过。T32/30秒native A/B未改善；固化LOAD有希望才补1分钟，第9轮累计SMT34.76→19.54秒、同工作前缀，STORE第6轮退化。数据够后取消候选并确认，11项全退出；不签完整DAG/全域非退化，不升长跑。[结果](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 见证求值：独立26f76c97默认关闭；影子6–9轮成本覆盖均≥80%、误报SAT为0。限定回归/fmt/release与6份PMP OFF完整judge通过；5份PMP ON已接纳输入期望后态一致，但两项探索Timeout，非完整差分。T32/30秒同二进制根成功合并／终态未降，2分钟LOAD19／STORE20轮、完整64轮仍0，性能门槛未过；不默认启用。16项已退出、无本路在途，未合主线/未push。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 局部补全诊断：独立c9aa36f6默认关闭；原生SAT本已刷新见证。T32/30秒STORE两个热点490个SAT全部固定旧赋值冲突，A=0、未知0，停止“固定旧值只补新变量”方向，未做执行快路及无候选的1分钟A/B。14/11/10项套件、fmt/release、6份PMP OFF完整judge通过；5份PMP ON有限后态一致，整体探索仍Timeout。4项已退出、无本路在途，未push/未合主线。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 可选布尔证明预算：独立1d0f0f62默认关闭；首版分支类型复用范围错误已由红测修补，BranchFeasibility不继承预算，r1排除。修补版T32/30秒同二进制额度1048576：LOAD12→12轮、STORE15→12，第10轮下游分支查询约2.4→7–8次、总SMT更高，停止不升1分钟。有限回归及6份PMP OFF judge通过，5份PMP ON期望后态一致但探索Timeout；11项已退出。未push/未合主线。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 最佳组合阶梯：源码不变1d0f0f62，冻结26f76c97仅见证快路开，T32。STORE5/10分钟最大26/32轮，LOAD10分钟33轮，未观察完整64收尾；RSS峰值4.11/4.97/5.43GiB。单调用64轮SMT外推线性约STORE107/LOAD90min、幂律169/172min，非实测；单成功路径PMP1–18次，完整clause路径与重试因子未闭合。不能签clause≤2h，放弃2分钟代理门槛。3项已退出，无新优化／源码提交／push。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 出口统一验证：独立26f候选保持默认关闭，T32同二进制30秒LOAD/STORE吞吐48→16／32→14，查询回退区域外，无完整轮次改善；6/6旧judge通过，但PMP五份短测未完成，语义门未过。区域回归仅复现基线同3失败，未新增失败；7任务已退出，不提交、不合入，clause≤2h仍待解决。 [完整验证记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 断言义务收尾：修好本分支3项回归（96c41a82均通过），最终区域107/107、查询去重11项及6份旧judge通过；T32短测推进到64轮展开但未完成出口提交，五份PMP输入仍未完成验证。12项任务已退出，保留默认关闭候选；未push/合入，后续选项见报告。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 义务域修订停止：4份补采检查在入口/前序/类型域下cfg=0x10、A=NA4反例仍SAT，固定模型复核通过；加回自身成功条件才UNSAT。按停止条件停STORE30秒，T32终态/分钟32→14，目标完整提交0；107区域/14查询义务/2诊断回归通过，2探针均退出，默认关闭未提交。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 常量假断言死臂收尾：指定segment-dedup树HEAD1d0f0f62+未提交前置/修补，两处复用带完整守卫的死臂事务；T1–T4、111区域（5忽略）/14查询义务/fmt/release通过。30秒T32/4090的STORE吞吐24→48、LOAD48→72个终态/分钟，但完整64轮提交均0、RSS上涨，按简报不升级；pmp2开启侧judge未完成，双方后态一致及目标下游耗时未验证。9任务已退出，无本路在途，不提交/合并/push。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 纯函数摘要原型（Isla `exp/pure-summary-20261117@516b4608`＋未提交修改）：官方 Z3 5.4.0／d6c9b4fbb、64MiB 测试栈、独立数据盘 target。真实 IR 定向分析 1 通过，原始 20／加载后 19 函数读集一致；2–4 轮合成完整返回关系、正常域与读取守卫差异 UNSAT，失效及形状验证通过。最终 24 定向（含 13 新增）／111 区域（5 忽略）／14 去重义务及 fmt 通过。原型默认关闭，未运行真实 64 轮、性能或 judge，未提交、无在途。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#纯函数摘要原型)。


## 2026-11-17：PMP条目数0/2/4诊断（仅诊断，count=N）

固定witness-eval冻结isarch-witness-fast/defer关与const-false-dead-arm冻结isarch-deadarm/defer开、旧冻结rv64d.ir及只覆盖sys_pmp_count的配置。T32/4090，24项按30s/35s/1m→120s/125s/3m执行；完整探索0/24。count=0的LOAD/STORE仍在pt_walk@157预算失败36/26次，PMP之外阻塞已确认，不能签64条目交付或完成曲线。

首份STORE部分DAG（count=2基线30s、31正常+4模型异常）通过冻结基线缓存读回，8s导出35份样本。四项resident尝试均无成对输出，其中同SH基线因缺pmpaddr_n panic134，其余包装124，语义核对未完成。最大已返回SMT77.582s，采样RSS峰5.536GiB。29/29项退出确认，scope OOM=0，无本路遗留。未改源码/模型/基础配置、不提交；没有cargo测试或完整性能PASS。

提交用现有 `python3 scheduler/scripts/append_queue.py --batch <本轮batch文件>`；每项实际argv、输入和环境在task JSON，collect.py取回、analyse.py汇总、audit.py核对12对及29项退出。超时诊断行可能重复，不把日志行数当未完成路径总量。命令、预算、版本、全部24项指标和未验证项见[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)、[逐项表格](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/pmp-small-count-20261117/tables.md)、[退出审计](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/pmp-small-count-20261117/exit-audit.json)。


2026-11-17 死臂候选2分钟对照收尾：516b4608仅加默认关闭诊断，1项只读/111区域（5忽略）/14去重义务/fmt/release通过。四项T32/4090、程序2m/包装130s/scheduler3m全退出；候选STORE/LOAD均52轮、完整64轮提交与出口开始均0，限时截在展开。单轮中位约0.43→3.8秒且check0；RSS约8GiB、末段约3.2GiB/min增长。目标下游无样本，不升5/10分钟；未提交，未动他路。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2-分钟对照)。


2026-11-17 每轮耗时归因收尾：f3cf4715仅默认关闭诊断，同二进制T32/4090的STORE关/开30s各一次；1项分账/111区域（5忽略）/14去重义务/fmt/release通过。native push/pop/assert占增长65.27%（16–25轮53.03%），CPU样本约73.2%循环栈经过Z3_solver_push→内部化/位爆破；保存点克隆仅3.19%，未归因时间10.95%。已按>=50%停止，不升档、不跑LOAD、不实施方案；2项退出、无OOM，不提交，未动他路。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#每轮耗时归因)。


## 2026-11-17：延迟Z3作用域限定验证

2026-11-17 延迟Z3作用域收尾：独立a286b00c默认关闭候选，T1–T5/区域116（5忽略）/去重义务14及fmt/release通过；额外事务1项基线同失败。30秒斜率STORE/LOAD下降43.5%/42.0%，2分钟64轮提交30/29、基线0/0；RSS10.38/10.51GiB、下游22–26秒及终态下降仍待处理。PMP两输入judge未完成，完整DAG未验收。10项均退出、OOM0，无在途，不提交/合并/push。程序30s/包装35s/外限1m与程序120s/包装130s/外限3m，同二进制T32/4090；日志含收尾，仅局部性能结论。[版本、命令及证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域)。


<!-- lazy-pmp2-judge-current -->
2026-11-17 延迟Z3作用域PMP=2补验：96549e16/原冻结程序，--timeout为逐路径预算；放宽墙钟至5分钟后双方均进入resident。关闭侧sample0未接纳、sample1接纳一次，147个后态寄存器及内存/返回与历史普通模型一致；开启侧恢复1923路径后32GiB scope OOM，成对语义未验收，按停止条件不升10分钟。6项全退出/无在途，源码与基础配置未改、无Git写操作。[证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域-pmp2-judge)。


<!-- whole-clause-20261117-result -->
2026-11-17 整条clause只读定位（未通过完整性验收）：原冻结lazy-scope程序/候选96549e16、完整IR及current.toml，defer/见证/lazy/成本探针开，T32、4090、无SMT上限。STORE程序7200s/外限7500s，226.083s scope OOM；LOAD600s/900s，数据充分后取消195.651s。各32次PMP64轮提交；正常终态0/0，模型异常9/7，无DAG。PMA range_subset已返回31/27次，中位65.634/47.492s；其墙钟区间并集占54.70%/49.17%，不等同累计线程秒比例。RSS采样HWM29.908/21.213GiB；2项确认退出，只有STORE scope OOM=1。源码/模型/基础配置未改，不提交。[命令、分账、位置、限制及退出证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#整条-clause-运行)。


<!-- store-64g-20261117-preflight -->
2026-11-17 STORE 64GiB 预检：BLOCKED，未运行。4090 物理内存 67,066,011,648 字节（62.460 GiB），小于 64 GiB；按 brief 停在提交前，7200s／7500s 仅为计划。无新性能、内存收敛或完整 DAG 结论，原 32GiB 结果仍仅适用于原条件。[原始预检与判断](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#store-64gib-整条运行)。


<!-- store-64g-local-20261117-result -->
2026-11-17 STORE 64GiB 本机只读运行（完整性未通过）：原冻结lazy-scope程序／候选96549e16、完整IR与current.toml、T32，public-Super-Server预检247.444GiB物理／201.378GiB可用、准入113.84核。程序7200s／外限7500s，实际一次STORE在scope181.767s OOM，64GiB峰值、scheduler188.841s退出137。32次PMP64提交、正常0／SailException9，无DAG；PMA已返回查询2015.354线程秒／T32容量33.35%，新增pmaCheck／phys_access_check必需查询拒绝。活动帧逻辑净增长2.173GiB，全部RSS归属未测。两项启动失败未进入STORE，三请求全退出、无在途，临时资源覆盖已清除；源码／配置未改、不提交，跨节点不作加速比。[本机完整证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#store-64gib-整条运行本机)。

2026-11-17 区域预算配置：96549e16独立候选，默认8192、-1关闭共享/循环步数预算，TOML/CLI非法值拒绝；118区域（5忽略）/14去重义务/fmt/diff/release与有限配置验证通过。T32/PMP=0/4090的30秒及120秒双方StepBudget均0；120秒正常终态919/709、RSS采样峰5.342/5.170GiB，短档方向相反，不签性能结论。8请求执行退出确认/OOM0，无在途，不提交合并push。[证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域预算可配置-1-关闭)。


## 2026-11-18 分段去重线配置迁移

a286b00c＋dbfc6e70源码整合＋本轮迁移：区域111通过5忽略、去重义务14、查询32、配置3、CLI2／release／fmt通过；exec76通过7缺IR失败（基线75／7）、samples8、path_cache7（基线6）。冻结默认样本逐字节相同。单次本机T32／64GiB／judge310秒未进入resident，124退出，无后态结果、无遗留；未提交／Git merge。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#分段去重线环境变量改配置)。


## 2026-11-18 延迟作用域语义签收（未通过）

2026-11-18 延迟作用域语义签收未完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧仅一次T32本机96GiB；逐路径30s/包装310s/外限360s，实际311.451s返回124，仍在探索、2853条已保留路径，0份judge。scope峰5.340GiB、采样RSS峰5.307GiB、OOM0；未进入resident，不能证明大内存解决历史OOM。只读确认全部恢复solver同时保留，已描述按路径/有界批次判完释放方案，未实施。已退出无遗留，不改源码/基础配置，无Git写操作。 [完整记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟作用域语义签收)。


## 2026-11-18 延迟作用域语义签收（第二次，15 分钟窗口）

原冻结程序/96549e16、PMP=2完整两输入，开启侧本机T32/96GiB仅一次；逐路径30s、包装900s、scheduler外限1000s。403.234s退出1，探索332.617s保存2810路径，恢复17.845s、judge25.547s；sample0未接纳，sample1接纳一次且guard_unique/post_unique为真，148前态/147后态寄存器、前后内存与返回逐字段同关闭侧及历史模型。scope峰68.816GiB、RSS采样峰68.586GiB、OOM0。有限两输入签收PASS；探索partial/394路径超时/3模型异常，全域等价与完整DAG未验证。本任务已退出无残留，不改源码/基础配置，无Git写操作，首次报告保留。 [完整记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟作用域语义签收第二次15-分钟窗口)。


## 2026-11-18 无 SMT 生成 DAG

2026-11-18 无 SMT 候选实验已按内存停止条件收尾：96549e16独立树未提交，两个单变量开关及全关／第三种均默认关闭；8定向、118区域（5忽略）、18去重义务、双格式缓存1与摘要2及fmt/release通过。T32本机64GiB：全关LOAD115.489s零check仍scope OOM，无完整DAG；第三种仅30s，长档未测。26请求中22执行、4启动前取消，全退出无残留。剩余关系／状态内存、动态切片形状与a+b缺声明问题；完整clause目标仍开放。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-生成-dag)。


<!-- nosmt-memory-attribution-20261118 -->
2026-11-18 无 SMT 内存归因完成：bf1ef7a2／原 isarch-final，本机 T32／64GiB；精确60s开销过大后用100s存活分配采样。91.63s RSS32.959GiB，Rust31.002／Z3约0.579GiB，记录载荷深复制24.569GiB；返回前沿记录随折叠序号二次增长，64轮后下游继续复制。最小方向是共享不可变历史与读取载荷（未实施）。未取64GiB时刻堆快照、未验证STORE／完整DAG／judge；4请求全退出、无scope OOM或遗留，不改源码／配置，不做Git写操作。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-内存归因)。


## 2026-11-18 合并历史共享：内存改善，关键judge OOM未签收

2026-11-18 合并历史共享候选按OOM停止：指定caa1b084独立树11文件／661行，4项新TDD及118区域／14去重义务／7转储／59配置／3 CLI通过，原7缺IR失败保持。100秒LOAD末次RSS11.082→7.852GiB、记录clone采样22.03%→未观察到；正常终态0、无完整DAG。关键PMP=2两输入judge恢复3683路径后触96GiB scope OOM，0行输出、语义未验收；8请求全退出无遗留，不提交／合并／push。后续推荐单独处理resident按路径／有界批次恢复判完释放，再复验。 [命令、版本、数据与停止边界](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并历史共享)。


## 2026-11-18 共享合并历史两输入语义签收

2026-11-18 共享合并历史两输入有限语义签收PASS：冻结isarch-final，本机T32／190GiB、逐路径30s／包装900s／外限1000s，518.199s退出1；探索386.879s保存3935路径、judge59.763s。sample0未接纳、sample1唯一接纳，148前态／147后态寄存器、内存及返回逐字段同关闭侧和历史模型；scope峰111.471GiB／OOM0。探索partial／222路径超时，完整DAG与全域等价未验证；实际judge仅一次，前置127启动失败原证据保留，所有请求退出无遗留，不改源码／基础配置、不提交。 [命令、版本与逐字段证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#共享合并历史语义签收)。


## resident judge 分批恢复（2026-11-18）

2026-11-18 resident judge 分批恢复候选收尾：指定 caa1b084 独立树，默认批大小=T、flag/TOML；3新TDD、118区域／14去重义务／7转储／60配置／3 CLI、release/fmt通过，exec原76＋7缺IR失败保持。本机T32／96GiB，4260路径134批、8520次bind，solver峰32、scope峰7.355GiB（历史68.816）；接纳报告及全部Sample字段同历史。守卫记录编号不同导致历史整行字节FAIL，按最保守停止，不签整体严格验收、不投4090；1项实际模型执行已退出无残留，不提交／合并／push。 [结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#resident-judge-分批恢复)。


## 欠账验证（isarch@fe2c9e08）

2026-11-18，当前fe2c9e08的PMP=2两输入与4090／62GiB以内judge均通过有限语义签收：本机3618路径、scope峰5.112GiB；4090 2847路径、scope峰4.706GiB，solver峰均32、OOM均0。sample0未接纳、sample1唯一接纳且前后状态／内存／返回同参照。两项均已退出；探索仍partial，完整DAG／全域未验收，不改源码或Git。共享controller继续服务另一会话任务。 [结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#欠账验证isarchfe2c9e08)。


## 2026-11-18 表达式化简与共享：收益门未过，不实施

2026-11-18 表达式化简与共享评估完成：fe2c9e08／T32／4090，LOAD和STORE各120秒取得8份PMA慢查询，选5份离线；约572万展开节点已共享为3683–3696个DAG节点。三种通用化简均仅少65次树节点出现、DAG反增2，内部化计数完全相同；完整重放无稳定收益，按brief不实施生产开关、不做候选在线A/B或合并签收。6项实际请求全退出、OOM0；controller继续服务他路。源码未改，无Git写操作，完整DAG与未化简assumptions收益未验证。 [版本、参数与完整对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#表达式化简与共享)。


## 2026-11-18 配置统一迁移候选

fe2c9e08＋指定config-layout工作树增量：配置63、区域118/5忽略、去重义务14、共享历史4、限制31、CLI3、isarch配置应用9、样本8、缓存7、主入口27通过；release两个入口及fmt通过。78份现存workaround与混合规则共79组运行时策略一致，ITYPE默认样本48945字节逐字节相同。树外迁移只交补丁尚未应用，exec整组短测未完成，基线integration夹具编译失败保留；不签全仓PASS。[详细结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#配置统一迁移)。


## 2026-11-18：共享终态保存历史语义签收

2026-11-18 共享终态保存历史6ff879d5通过有限签收：本机T32／96GiB、程序900s／外限1000s，2911路径／91批／5822次bind全部完成；sample0=0、sample1唯一接纳，148前态／147后态寄存器、内存／终态／返回及按序守卫赋值均同fe2c9e08本机参照。scope峰4.763GiB、OOM0；现有非空记录缓存回归实际1项通过、DTO记录1→1。探索partial／376路径超时，不签完整DAG／全域；5请求（含2次启动127及一次0项筛选）全部退出，无遗留，不改源码／基础配置、无Git写操作。[证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#共享终态保存历史语义签收)。


<!-- flat-merge-20261118-final -->
2026-11-18 平铺队列候选完成：fe2c9e08独立树＋未提交增量，新增开关位于execution_limits顶层（recursive默认，ordered_events=false默认）。区域127/5忽略、去重义务14、共享历史4、配置/CLI各1及fmt/release通过；4090六项T32/30s全部按窗口退出，OOM0，无本任务遗留。flat更早产出正常终态，但跳过有环区域且查询成本增加，不签算法提速／完整DAG／全域语义，不建议合并、不做judge。 LOAD正常终态0→222/233，STORE1→156/226（无序/有序）；每项30秒，不是整条clause完成时间。[完整范围](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺队列合并angr-式)。


## 2026-11-18：无 SMT 与内存修复配置整合

perf/nosmt-memory-20261118@fc7cc763（父6ff879d5、ae8db4b3）完成合并；config66、区域121/5忽略、去重义务18、共享历史5、限制31、CLI5、缓存7、resident3、摘要3、配置应用9、样本8、入口27均通过。默认ITYPE48,945字节一致；本机T32 LOAD30秒包装／50秒外限，真实check0、72个未认证异常候选，限时124，RSS约3.177GiB；无manifest／完整DAG，不签新版本PMP=2。三请求全退出、不push、不动主线。 [结果与限制](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-与内存修复并入新配置结构)。

## 2026-11-18 区域合并利用率第二轮

固定任务提交d9491ef9（父0c985a9f、fc7cc763）完成配置迁移与限定回归。无SMT、T32、本机、120s逐路径/130s包装/150s外限、80GiB scope的LOAD/STORE深度16/不限×预算8192/关八项全部退出124。16层侧每项576次深度回退，不限侧0但正常候选吞吐均未提高；全部不兼容均为exceptionType_to_str@79构造子解包。最大区域/采样事务深度34/66、RSS峰3.917–4.206GiB，无栈溢出/OOM/遗留。停2分钟档，5/10分钟、预算热点、完整DAG及语义未验；不合回isarch、不push。[结果、精确命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并利用率第二轮)。


## 2026-11-18 构造子解包回退

fc7cc763上的独立候选：80份真实错误保存点普通SMT全部UNSAT。受测v1本机T32、同冻结程序/no_smt/PMP64的300秒四项均预算收尾：LOAD总终态/分钟340.95→270.70，正常978→594，RSS4.204→5.444GiB；STORE337.03→372.78，正常986→863，RSS4.147→4.377GiB。最深构造子错误消失后转为String等值合并限制，不签整体性能收益。

最终v2修补符号重定义改变守卫含义，18项、release/fmt/diff通过；v2性能未复验，未把v1数据移署v2。15请求确认退出；无真实新增根出口签收或完整DAG/judge，默认关闭、未提交/合入。[报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#构造子解包回退)。

## 2026-11-18 平铺合并第二轮（候选未签收）

任务分支76235a36（父4ef44861、fc7cc763）完成配置迁移、预算内循环队列和来源诊断；区域137/5忽略、config55+选项1、义务18、历史5、limits31、CLI1、fmt/release通过。PMP64六策略/输入组合分别30秒及120秒、同T32/4090/同二进制，12项均124、回边拒绝0但真实循环仍死臂拒绝、PMP64提交0。PMP2两模式judge各900秒仍探索、无接纳输出，未签有限语义；14请求退出/OOM0，无在途，不合入isarch。[完整结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第二轮)。


<!-- baseline-regress-20261118 -->
2026-11-18 基线回归核对完成：4090/T32、逐路径120秒/包装130秒/外限150秒，fe2c9e08与fc7cc763的LOAD均32次PMP64提交、最远64；scope峰8.151/8.059GiB、OOM0。旧32与平铺递归0统一重算仍成立，但平铺的逐路径预算为30秒且使用候选构建；本轮未复现主线归零，不触发提交二分。两项124全退出、无遗留；完整DAG/STORE/全域未验，无源码或Git修改。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基线回归核对)。


<!-- region-defaults-signoff-20261118 -->
2026-11-18 区域默认值两输入有限签收PASS：d9491ef9／本机T32／PMP2，新默认省略深度和步数预算，对照16/8192；程序900秒/外限1000秒、96GiB，两个defer候选关闭、不开no_smt。新/旧3025/1567路径均判完，sample0未接纳、sample1唯一接纳，148前态/147后态寄存器、内存/终态/返回及99个按序守卫赋值同owed参照；scope峰4.940/3.952GiB、OOM0。两侧最大区域12、预算回退0，未验证越过旧边界路径、完整DAG或全域；探索partial。4请求全退出（含2次启动127），无本任务残留；不改源码/现用配置/模型，无Git写操作。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域默认值语义签收)。


## 2026-11-18：PMA查询搜索拆解（只读离线）

fe2c9e08五份原始查询、官方Z3 d6c9b4fbb／5.4.0、本机单线程，每check30秒。数据ITE相等判断展开与通用掩码恒等式的有效差异证明43次UNSAT；完整组合五份SAT且模型满足原式，check2.261–3.340秒。两份同期原式→组合6.768→2.063、4.587→2.259秒，Python改写另约0.36秒。真实目标均相同，另用同前缀互斥模拟目标排除旧见证复用：低→高第二项9.759→0.115秒，高→低6.609→4.536秒，均SAT；跨前缀统一复用无稳定收益。无在线实现、isarch运行或Git写操作；未签T32、完整DAG、judge或全域收益，早期失败／预算／资源偏差保留。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pma-查询搜索成本拆解)。


<!-- flat-merge3-design-stop-20261118 -->
2026-11-18 平铺第三轮（授权选项 B 前的历史阶段）：复用审计和共享核心方案已交付；仅合入固定上游为f0f916bf，未重构／补死臂。19去重、5历史、56配置及fmt通过，区域两次栈溢出、集成夹具编译失败；新性能／judge未执行，请求0。不合回isarch、不push。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第三轮)。

<!-- unify-smt-nosmt-20261118 -->


### 2026-11-18：有/无Z3逻辑统一有限验证

6faf20b7（生产同fc7cc763）独立补丁：改前3项/最终4项特征通过，区域122（5忽略）/去重义务21/共享5/配置66/原语10/查询13/CLI5/主入口27、fmt/release通过；4090/T32默认ITYPE48945字节及check28一致，无SMT30秒check0、69/77候选全未认证，SMT逐路径120秒/包装130秒/外限150秒的PMP64成功提交32、最远64同基线。5执行均退出/OOM0；1本机未启动取消，3未入队。不签全域/完整DAG/STORE/PMP2；保留1处D和普遍结构优先范围，不合入。[审计、命令与退出证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有无-z3-逻辑统一)。


<!-- fold-const-20261118 -->
2026-11-18 条件恒值折叠（fc7cc763＋指定候选未提交增量）：有限验证通过；16项T32探针确认结束、OOM0。五分钟无SMT LOAD正常候选136.44→25.48/分钟、STORE120.92→36.00/分钟；解包叶子1679/1360→0/0。性能门未过，默认关闭、judge未做；SMT两分钟无正常终态且折叠计数未采集，不作提速结论。[数据与适用范围](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#条件恒值折叠)。

### 2026-11-18 区域测试并行隔离

`isarch@ef5e571b` 的八线程基线三次均在相同诊断断言失败。加测试隔离补丁后，官方 Z3 5.4.0、64 MiB 测试栈下，八线程连续五轮和单线程一轮各通过 124 项、各忽略 5 项，去重 22、共享历史 5、配置 55、诊断 6 项及 fmt 通过。[命令、逐轮结果和验证范围](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域测试并行隔离)。

<!-- arm-error-leaf-20261118 -->
## 2026-11-18 臂内执行错误叶子

合并前 `847ed6a1`，本机无 SMT T32/PMP64 关开各 30/120/300 秒，4090 有 SMT defer＋lazy 各 120 秒。五分钟 LOAD 和 STORE 分别收集 88/154 个未认证错误终态，正常终态每分钟 11.34→93.66/281.21→212.31，性能门未过。首轮 8 项含 Fork 元数据 panic 诊断，修正后正式 16 项按预算退出。24 项退出确认。

合并 `ef5e571b` 后 `07aa32fa` 的串行区域测试 125 通过、12 忽略。去重 22、共享历史 5、配置 56、isarch 缓存和 CLI 及 release 通过。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#臂内执行错误叶子)。


## 2026-11-18 Sail 模型符号写法还原

独立分支 `2edce019` 已完成限定验收，尚未合入。六处 P1 和显式 SEW P2 已还原，`assert_nfields` 因四条段访存的负长度 panic 保留。最终 IR 的五个目标共 9 组样本逐字段一致，3 项原生单测及严格 VVTYPE 绑定通过。LOAD/STORE 自由符号短窗仍退化，无 SMT 早退。107 个执行已确认退出，另 3 个在启动前取消。[详细结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-模型符号写法还原)


### 2026-11-18：平铺第三轮局部汇合与有限语义签收

`0bc1af75` 已合入 `isarch@ddddefc8`，上游 13 项嵌套汇合失败验收无忽略，148 区域回归通过（原 5 忽略），22 去重义务、5 共享历史、57 配置、fmt、release 通过。早先冻结 `ef42b028` 的同版 4090/T32 PMP64 两分钟六项均 32 次提交；正常终态每分钟 0–0.5，全部终态曾经过根拒绝且含成功合并记录。主求解器同位置范围查询 83／82 断言，单对不证明耗时原因。最终版两种事件模式均通过原 PMP=2 两输入有限签收；探索 partial，守卫结构不逐字节一致。25 项共享队列请求已收尾，OOM 0。独立候选未合回或推送；完整策略一致和真实 DAG 待验。 [逐项数据与退出证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-signoff)


### 2026-11-18：平铺第三轮默认递归合入前核对

候选 `0bc1af75` 对 `isarch@ddddefc8` 的默认 ITYPE 各 48,948 字节且逐字节一致。默认递归 PMP=2 两输入与 owed-verify 后态及返回逐字段一致，探索 partial。8 线程区域测试 148 通过、5 个既有忽略。4090/T32 120 秒 PMP64 的默认参数加 defer／lazy，基线 LOAD／STORE 0／5，候选 0／1，均未达 32 次。候选使用历史配方时为 32／32。默认参数门槛未过，暂不建议合入。9 个请求确认退出，OOM 0。 [命令、差异清单与原始数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-merge-ready)

<!-- progress-metric-20261118 -->
2026-11-18 进展指标重定。LOAD、T32、冻结 IR，受测 220d30c1／1e243a99／a201c1c7，30 个五分钟请求全部 124、无排空及结束摘要、无资源停止。PMP2 无 SMT 基线 1202.03 秒仍有 7527 项待处理。折叠在 PMP64 减少积压，PMP2 无 SMT 增加积压。构造子候选未证明收敛加速。平铺第二轮终态均混合。 [结果与退出审计](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#进展指标重定)。

## 2026-11-18 workaround 目录删除

受测 Sail-RISC-V `8b454ed1`、Isla `bebb68fd`。删除前 `tomllib` 解析对账 78/78 份，核实 284 项执行限制及 156 个来源字段。候选的 5 个 `make -n` 目标展开、Make 回归 2 项、`isla-lib` 配置 57 项、isarch 入口 25 项、配置与摘要 6 项、调度器输入 11 项、格式及旧路径扫描均通过。未执行真实求解或差分测试。 [命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#workaround-目录删除)


### 2026-11-18：平铺第三轮共享策略验收

实测 `d2591776`。串行与 8 线程区域测试各 150 通过（5 忽略），内层汇合失败 13 项通过。两种组织者的 ITYPE 样本与 `0bc1af75` 字节一致。PMP=2 两输入均通过有限签收，完整样本和按序守卫赋值相同，字面守卫编号不同，探索 `partial`。PMP64 的 4090/T32 两分钟历史配方 LOAD／STORE 各 32 次提交，默认参数加 defer／lazy 为 1／2。8 项执行退出，OOM 0。 [统一实现、证据与边界](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-unified)

合并后的 `b0e89796` 补验通过。区域串行和 8 线程各 161 通过（5 忽略），内层合并失败 13、Poison 4、去重 22、共享历史 5、配置 61、合并枚举 25（2 忽略）。ITYPE 两样本与旧档逐字节一致，两种组织者的 PMP=2 两输入均通过有限签收。四项均确认退出，OOM 0。 [并入最新 isarch](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-isarch-sync)。


## 2026-11-18 异常抛出和 match 失败过滤

受测候选 `5b3620c3`，基线 `41321334`。区域串行和八线程各 159 通过，嵌套 13、配置 72、去重 24、共享历史 5 通过。空过滤配置的 ITYPE 各导出一条 48,948 字节样本，逐字节一致。PMP=2 两输入复验完成 957 条路径的 1914 次绑定，接纳与完整架构字段符合已签收结果，探索状态为 `partial`。 [实施、命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基于最新-isarch-的可合入分支)


### 2026-11-18：Sail 内层合并端到端

提交 `35e05846`。递归和平铺的 S1 皆为 9→6，预期 2，Z3 确认只合并同一 a 内的 z=2、3。旧递归同为 6 条。48 项正向性质及 6 项 SAT 对照符合预期。原有 282 项前后结果一致。 合并计数断言共 20 失败，原有用例每种位宽各 139 通过、2 项既有失败。 [命令和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-端到端内层合并失败不连累外层)


### 2026-11-18：Sail 内层合并 XFAIL 签收

测试分支 `80e794c8` 已并入 `94250843`，可合入 isarch。B64、B129 各 17 通过、10 XFAIL，旧 282 项结果逐项一致，Rust 172 通过。外层按兼容性分组仍待实现。 XPASS 单独验证退出 1，两个位宽各保留 2 项既有失败。 [命令和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#并入最新-isarch-与-xfail)

## 2026-11-19 汇合点按兼容性分组合并

Isla `fe38bdc8` 完成汇合点跨臂分组。递归和平铺的 S1–S6 路径数均为 2、1、3、2、2、2，54 项 Sail property 通过。串行区域测试 162 项通过、5 项忽略，PMP=2 LOAD／STORE judge 均通过有限签收。 额外 SMT 保存点回归与旧二进制复现同一缓存断言。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#汇合点按兼容性分组合并)。

## 2026-11-19 PMP=2 live 常驻判定超时回归

`isarch@08585f92` 和 `19955761` 在 4090／T32 判完各自全部保留路径，两输入有限语义验收通过。两版分别保留 177／164 次真实 SMT 超时的错误记录，进程均退出 1。 [命令、计数与逐字段对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-恢复-live-常驻判定)

## 2026-11-19 求解器超时分支同步分组合并

Isla `2731b181` 合并 `fe38bdc8` 后通过串行区域、缓存往返、54 项 Sail property 与三轮 PMP=2 live judge。三轮退出 1，接纳结果与各自参照逐字段一致，探索丢弃均为零。 [命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-同步汇合点分组合并)


## 2026-11-19 有限域枚举去上限与同步

候选 `6cdce385` 已同步 `isarch@2731b181`，取消隐式候选数量上限，配置拒绝旧字段。65 候选零实际 SMT 查询，串行区域及还原 IR 的无 SMT LOAD／STORE 30 秒冒烟通过。候选待合入。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-同步-isarch-并取消有限域上限)

## 2026-11-19 三个候选并入

基于 Isla `6cdce385` 的独立提交 `b0a01fe0` 通过串行区域、配置、54 项 Sail property 及 4090／T32 的 PMP=2 两输入有限签收。2,726 条保留路径判完，sample0 未接纳、sample1 唯一接纳，前后态、内存及返回与参照一致。探索仍为 partial，守卫记录数由 99 变为 95。scheduler 与任务均已确认退出。 [实验配置、对照及证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#三个候选并入)


## 2026-11-19 三个候选本机收尾

本机 T32 的四次 PMP=2 judge 均判完保留路径。裁剪 99／95 条记录归一化后一致，两条恒值查询均 UNSAT。错误叶子和具体值合并均通过两输入有限签收，组合固定指令场景判完 4,859 条路径，退出 0。PMP=64 无 SMT 两分钟正常终态均为 28，具体值不兼容 15→0。三项默认关闭，提交留独立分支。 [报告、命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#三个候选收尾)

## 2026-11-19 全符号 LOAD 的载荷拒绝与 PMA 对照

Isla `perf/translateaddr-20261119@2a8cfa62`，原 `rv64d.ir`、Z3 5.4、本机 T32。27 项定向测试和 release 构建通过。无 SMT 同配置 120 秒复测，`union_payload` 从 159 降到 90。10 分钟档实际 602.18 秒、峰值 RSS 10.211 GiB，`translateAddr@13` 根成功 0/67，结束的根均为 `state_effect`，完整 DAG 未验收。开启 Z3 后做等长 300 秒对照，`bv_rewrite` 关／开时 PMA 查询中位耗时 25.16／6.24 秒，全部根成功 286／363。PMP=2 judge 两样例结果与冻结参考一致，接纳的样例后态逐字段相等。 [实验记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#load-120-秒探针的载荷拒绝)

## 2026-11-19 全符号 LOAD 的调用效应与扩展位宽

Isla `740a4793`、`17895cf8`、`56ae7c0f`，原 RV64D IR、Z3 5.4，本机 T32。效应开关同二进制 120 秒对照的全局根成功为 806／24。最终候选 120／300／600 秒窗口实际 121.03／301.54／603.24 秒，峰值 RSS 7.470／12.740／17.952 GiB。各有 24 次成功根、45 次内层状态不兼容，`translateAddr@13` 无结束记录。关闭效应延后后的隔离短测命中 82 次零扩展有限域候选，原位置报错为 0。三个提交的 PMP=2 judge 逐路径 300 秒均通过两输入有限签收，接纳记录逐字节一致，最终版 222.11 秒退出 0。全符号 LOAD 完整 DAG 待验。 [逐档结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#调用效应与零扩展位宽)


## 2026-11-19 区域分组保留寄存器读事件

Isla `24ab6001` 对照 `ed6d8063`，官方 Z3 5.4。四叶夹具中，递归与平铺从各有三组漏读恢复为四组各保留一次 `ReadReg`，与普通分叉相同。严格模式重复读取和无 SMT 变体均通过。最终串行区域 230 项通过、19 项忽略，相对基线无新增失败。冻结 RV64D IR、PMP=2、固定 LOAD 和两份 r4 输入，本机 T32、逐路径 450 秒。首轮到限退出 124，复跑在 1654.73 秒退出 0，全部 4,859 条保留路径完成判定。输入接纳 0／1 次，守卫与后态唯一，前后态和守卫向量与参照一致。 [配置、命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域分组保留寄存器读事件)


## 2026-11-19 第二批路径合并缺省开启

Isla `17fb3953` 对照 `80624e91`，官方 Z3 5.4。本机串行区域 269 项、B64／B129 的 `nested_merge_` 54 项通过，场景逐项与基线一致。PMP=2 固定 LOAD、T32、逐路径 450 秒，28 条保留路径全部完成判定，两份输入接纳 0／1 次，93 位守卫及前后态一致。原 IR 的无 SMT 120／300 秒探针，区域根成功 325／333，`translateAddr@13` 结束 52／57，峰值 RSS 2.759／3.543 GiB。 [配置、命令和数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#第二批路径合并缺省开启2026-11-19)

## 2026-11-19 按需求解重测

Isla `9971520e`（基线 `adfd96bc`）、官方 Z3 5.4.0、原 IR、本机 T32。两模式区域串行各 269 项库测试通过。PMP=2 逐路径 450 秒，两侧判完各 4859 条保留路径，两份输入的判定一致。按需首轮在 1500 秒时仍在探索，2700 秒窗口补跑 2139.31 秒完成。八次性能探针均到窗结束，10 分钟 LOAD 按需侧峰值 RSS 10.38→11.13 GiB，根成功 299→281。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#最新-isarch-的按需求解重测)


## 2026-11-19 无 SMT 合入后两小时长跑

Isla `isarch@4bb6a77b` release／官方 Z3 5.4.0，原 IR、全符号、本机 T32、无 SMT，程序／外限各 7200／7800 秒。LOAD／STORE 串行运行 7207.04／7213.02 秒，均由程序限时触发 SIGTERM、无 manifest，保留 363／361 个未认证正常终态。峰值 RSS 25.02／61.73 GiB，最后排队 867／49 项，实际 SMT 查询均为零。两项均已退出。 [实验报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-长跑合入后)

### 2026-11-19 Sail 符号写法还原复验

Isla `dc9e5396`、Sail-RISC-V `d877550e`／`2edce019`、官方 Z3 5.4、本机 T32。两版各通过 9 份 `--check-samples`。全符号 LOAD／STORE 八次短测到限，峰值 RSS 还原版低 38%–60%，翻译结束为 0。历史 PMP=2 配方不满足 Sail 总条目数类型。合法 16 条／2 条可用的定向 judge 在两版均通过历史两输入签收，逐路径 600 秒，守卫在两版间一致。合法配置全符号补跑到限，完整 DAG 未验收。 [详细报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-符号写法还原分支复验)

### 2026-11-19 指令内具体候选汇合

Isla `45bd4732`（场景元数据 `53f44eb5`），官方 Z3 5.4.0。串行区域 274 项、有限域 12 项、嵌套合并 property 54 项、A–E 290 项通过。B64／B129 的 E1、E2、E3、E5、E6 均从四或五条降到一条，E4 两条保留 XFAIL。PMP=2、T32、逐路径 450 秒，26 条保留路径均完成两输入判定，接纳为 0／1，守卫与前后态同参照。探索含逐路径超时。 [结果及证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#具体消费者的指令内候选汇合)

## 2026-11-19 PMP 检查区域开销分账与优化

Isla 基线 `eb34aa2a`、最终版 `508ee68e`，均为官方 Z3 5.4.0 release。原 IR 的全符号无 SMT LOAD 在本机 T32、120 秒短窗中，两组完整 PMP64 检查的 CPU 中位数 13.02／14.68→8.34／6.08 秒。区域及有限域 285 项、嵌套 property 54 项通过，场景逐项无新增失败。逐路径 600 秒的 PMP=2 judge 两侧各判完 2,174 条路径，样例接纳次数均为 0／1，样例 1 的守卫与后态唯一。全符号 LOAD 完整 DAG 未生成。 [版本、命令和逐项验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmpcheck-cost.md)

### 2026-11-19 PMP 检查开销第二轮

Isla 基线 `5c84a41c`、候选 `8f275f81` 和官方 Z3 5.4。本机 T32 原 IR 无 SMT 全符号 LOAD 相邻 120 秒的只计时对照，42,705 步组线程 CPU 中位数 11.05 → 8.38 秒。区域与有限域 289 项和两位宽嵌套 property 54 项通过，全量场景无新增失败。PMP=2 逐路径 600 秒，基线和候选各判完 2,174 条路径，样例 0 接纳 0 次，样例 1 唯一接纳且守卫和后态唯一。 [命令、分账与对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmpcheck-cost.md#第二轮常量化简折叠历史与读取汇合)


## 2026-11-19 不同位宽的位向量与联合载荷合并

Isla 基线 `5c84a41c`、候选 `ba5c8309`，官方 Z3 5.4.0。区域串行 239 项、有限域 12 项、S1–S6 property 54 项、A–F 场景 338 项通过，A–E 新增失败 0。PMP=2 原 IR、T32、逐路径 600 秒，68 批共 2,174 条路径判完，样例接纳 0／1，归一化守卫和前后态与基线一致。全符号 LOAD 的 120 秒和 300 秒观察均到限，完整 DAG 待验。 [逐项验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#不同位宽的位向量与联合载荷合并)


## 2026-11-19 切片端点的有限域组合枚举

Isla 基线 `e426746b`、最终候选 `a0f5d447`。官方 Z3 5.4.0。串行区域 240 项、有限域 19 项、B64／B129 嵌套 property 54 项通过，全量场景 356 PASS，无新增失败。PMP=2 本机 T32 逐路径 600 秒，两份输入接纳为 0／1，2,174 条恢复路径的签名及 101 位唯一守卫和后态与既有签收一致。全符号 LOAD 两档零实际 SMT 查询，第 88 行原阻塞已越过，读取请求长度仍使路径终止。 [逐项验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#切片端点的有限域组合枚举)
## 2026-11-18 workaround 目录删除

受测 Sail-RISC-V `8b454ed1`、Isla `bebb68fd`。删除前 `tomllib` 解析对账 78/78 份，核实 284 项执行限制及 156 个来源字段。候选的 5 个 `make -n` 目标展开、Make 回归 2 项、`isla-lib` 配置 57 项、isarch 入口 25 项、配置与摘要 6 项、调度器输入 11 项、格式及旧路径扫描均通过。未执行真实求解或差分测试。 [命令与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#workaround-目录删除)

## 2026-11-19 探索限制最终核查

Isla `c652949e`，官方 Z3 `d6c9b4fbb`。74 配置、257 区域、54 property、24 fuzz、2 Z3 线程中断与 14 scheduler 测试通过。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-探索限制最终核查)


## 2026-11-19 Isla 旧审计分支移植

Isla `92945c96` 对照 `chore/old-branches-20261119@4a51c5c3`，官方 Z3 5.4.0。串行区域 243 项、有限域 24 项、嵌套 property 54 项通过。两位宽全量场景 364 PASS、32 XFAIL、24 TODO，逐项无退化。本机 T32 的 PMP=2 judge 重放同样 68 批共 2,174 条路径，两份输入接纳 0／1，101 位唯一守卫及前后态与基线一致。前两轮候选在整进程外限内只完成部分重放，第三轮完成签收。 [决定表与验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/old-branches-decisions.md)

## 2026-11-19 可回滚的直接内存写

Isla `perf/memory-writes-20261119@b294ea0e`，基线 `92945c96`，官方 Z3 5.4.0。区域串行 285 项、有限域 23 项、嵌套 property 54 项通过。场景矩阵 402 PASS、12 XFAIL、6 TODO，零新增失败。PMP=2 本机 T32、逐路径 600 秒，复跑完成 2,174 条路径，样例 0 接纳 0 次，样例 1 唯一接纳，守卫和后态与既有签收一致。 [结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#可回滚的直接内存写与逐事件守卫)


## 2026-11-19 Z3 直接链接与全量测试清理

Isla `fix/z3-link-tests-20261119@49c1c05e` 基于 `92945c96`，构建时核验并直接链接官方 Z3 5.4。Rust 工作区 1,645 项通过、0 失败、20 项原有忽略。区域与有限域串行 261 项、嵌套 property 54 项通过，420 格场景判定与基线一致。PMP=2 本机 T32 逐路径 600 秒，分阶段判完 2,174 条路径。样例接纳 0／1，守卫与后态唯一并和既有签收一致。 [命令和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#z3-直接链接与全量测试清理)

## 2026-11-20 工作树清理复查

三仓预检后移除 4 个 Isla Git 检出及其已并入分支，逐项恢复并核对 37 项证据条目，复查 63 个文档证据路径。/data1 可用空间由 216.40 GiB 增至 240.20 GiB。 [逐项清单与复核](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/worktree-cleanup-plan.md#2026-11-20-0158-cst-复查结果)

## 2026-11-22 缺失样例前态寄存器

候选 `.worktree/isla-sample-missing-pre-20261122` 删除普通 judge、带 judge 输出检查和快档分类的完整前态键集预检。缺失字段不再被固定填值，而由路径约束下的完整 SMT 模型补入见证；显式冲突字段仍不接纳。`cargo test -p isla-lib samples` 为 31 passed、0 failed、1 ignored，release 构建通过。long11 B-retry 的缓存读回任务固定 `public-Super-Server`、T32、scheduler 外限 600 秒，但 worker 在启动前返回 `Errno 11`，因此无 `judged.jsonl`、接纳数或不一致数；任务被停止时 node 为 null，不是模型超时。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md)

2026-11-23 daemon 重启后，v2 调用点探针正常完成：38 个逐轮互斥记录合计 13.049 秒，`other` 为 13.029 秒（99.8445%），其中 `split_misaligned@pc=11` 为 12.332 秒；没有顶层表达式结构相等命中数据，不能认定可去重或承诺收益。long11 的唯一输入确实缺少 `mip`，回放实际读取／校验缓存后被 scheduler 的 32 GiB RSS 限额终止；`report.json` 缺失、`judged.jsonl` 为 0 字节，故真实缓存接纳结论仍未测。此前 daemon 未执行的记录为历史状态。 [调用点记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md) · [样本回放记录](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md)

## 2026-11-24 P-G B 臂入口

Isla `ee7db87e` 加未提交候选。真实 LOAD 同线程热入口 CPU 中位 5.647 → 0.352 ms，同批大冷入口 31.119 → 15.548 ms。T64 同二进制 600 秒对照成功根 44 → 47，`translateDataAddr@6` 4 → 7，CPU 和峰值 RSS 分别为关闭的 1.032 和 1.321 倍。区域臂、两库 release 和 Sail I1–I6 通过指定范围，完整 property 套件的两项失败在 B64 和 B129 均由原基线复现。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-entry-1ms.md)

## 2026-11-25 P-G B 臂入口合入 isarch 后的复验

合入 isarch `32028a56` 后，候选 `727f2544` 的同线程热入口中位为 0.318 ms，同批大冷入口改善 2.19 倍。T64／600 秒关闭和缺省开启各 47 个成功根，CPU 和峰值 RSS 为关闭的 1.019、1.278 倍。门槛 150 认领 227 次但少 1 个翻译根，沿用 200。 区域臂、release 与 Sail I1–I6 复验通过，完整 property 套件仍有 4 项基线失败。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-entry-1ms.md#合入-isarch-32028a56-后复验)

## 2026-11-25 PMP／PTE 必死错误叶

Isla `e900dacf` 加未提交候选，冻结 RV64D、本机 T64。Sv39／LOAD／STORE 首轮翻译根的提交中位数分别为 21.61 → 0.21、54.06 → 0.87、56.02 → 0.87 秒，观测到的 NA4 和 PTE 认证叶均归零。LOAD／STORE 的错误叶快照存活堆峰估计分别为 0.918 → 0.050、0.476 → 0.001 GiB。isla-lib release 1,427 项、isla release 303 项、Sail I1–I6、区域臂、路径合并夹具及 MRET 在指定范围通过。两项全模式探针仍未生成完整 DAG。 [逐根计时和验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-pmp.md)

### 2026-11-25 有限域化简同窗对照

Isla `e6e97435` 对 `8bfefb88`。T64 第 420–1420 秒，两处 320,414→145,815，未达 ≤50,000；前 600 秒成功根 33→33、CPU 2,783.59→2,844.45 秒。isla-lib 1,456 通过、26 忽略、1 过滤，Sail 18 项通过，MRET 2 用例、0 错误。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-finite-domain-calls.md)

### 2026-11-26 寄存器写日志跨函数读取

`c06bd9a4` 对 `789f0760`，固定 LD T64 第二轮两读 256 → 8 个定义，复测第二对 Z3 墙钟 10.08 → 14.46 秒。600 秒同窗内，STORE 成功根 51 → 58，LOAD 33 → 33。 [报告与回归结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-overlay-register.md)

### 2026-11-26 OV2 写日志下标比较与 Z3 搜索

`832598ef` 对 `4150a70f`，T64 固定 LD 第二对 6.74／8.08 → 6.77／4.48 秒。600 秒成功根 LOAD 33 → 33、STORE 58 → 59；scheduler 代理返回 125，两场按进程确认退出。[版本、语义和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ov2-z3-slow.md)

### 2026-11-26 冻结 LOAD 长根的同机一小时对照

`f0d13cf2` → `35e64943`，本机 T64，600/1800/3600 秒各窗均保住相同 33 个成功根。3600 秒内过 100 万步的长根 2 → 3；task 275、278 同里程碑分别约 57 → 34、51 → 27 分钟。全库 1,472 通过、27 忽略、1 过滤。81 个 Sail 场景及 MRET 对照一致，保留 I7/I8 既有 8 格叶数失败。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root.md)

### 2026-11-26 PM 整体 2 小时 LOAD／STORE 长跑（不合入）

PM `1ffb6e09` 对主线 `f0d13cf2`，冻结 RV64D IR 与逐字节相同场景，本机／4090 T64、`--timeout 7200s`。两场均跑满 7200 秒，均未生成完整 DAG，到限后分别 5.08／15.54 秒发布 partial 缓存。LOAD 成功根 33／6 终态、3 个读根在途（约 6446–7049 秒）；STORE 成功根 32／1 终态、3 个写根在途（约 6817–7011 秒）。PM 使 STORE 写根准入 `StateEffect` 拒绝 19→0，四个 `vmem_write_addr@106` 入口均进入推演；代价是完成的 LOAD 读根 43–45→250–255 秒，STORE 峰值 RSS 21→31 GiB。逐路径超时、错误终态、panic、栈溢出均为 0，bincode 读回结构校验 `dto_equal=true`。按完成性、耗时、语义一致三项均不达标，不合入。 [并列与逐根对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pm-2h-1126.md)

### 2026-11-26 LOAD 长根整数窄化与读长优化（审查中，未合入）

主线 `f0d13cf2` 上 Astra 三个提交 `35e64943`，本机 T64、600/1800/3600 秒同窗。三个 `vmem_read_addr@149` 长根到 100 万 IR 步根内耗时约 57→34、51→27 分钟（1.7–1.9 倍），task 274 基点到限为 685,778 步、候选约 35 分钟到 100 万步；各窗均保住相同 33 个成功根、2 个部分提交，8 场 manifest 均 `partial`、6 条已认证正常路径、0 错误，已发布路径签名与基点相同；峰值 RSS 14.76→13.44 GiB。整数窄化联合投影省约 11.9 万次化简、1381 秒，读长单候选断言投影调用降约 7.1 倍。486 格 Sail、484 份路径 JSON、MRET 与基点一致，保留 I7/I8 既有 8 格叶数失败；全库 1,472 通过、27 忽略、1 过滤。三个目标根到限仍在途，末次定点栈全在 `sym_bits::concrete_length → proven_symbolic_i128_in_scope`，尚无整根十倍加速或完整 LOAD DAG。Codex sol 正审查三处"充分条件"可靠性，回报后决定是否合入。 [候选报告与逐根对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root.md)

### 2026-11-27 LOAD 长根优化审查与合入前复测（已合入 `e80727c4`）

Codex sol high 审查 `perf/load-long-root-20261126` 四个提交，三处"充分条件"均判定可靠，另发现一处可复现崩溃：`0de37342` 的选择图入口在窄化检查前递归展开深定义链，256 KiB 线程栈上 SIGABRT（栈在 `Graph::build_definition`）。修复 `e80727c4` 在构图前用 `exp_stats` 保守估计每条引用链的栈深，超过 `SCALAR_PROOF_DEPTH=128` 只放弃本次可选证明；补了 5000 层逐次加一的深定义链回归，修复前崩溃、修复后通过。库测试 1473 通过、27 忽略、1 过滤。合入前补测本机 T64、600 秒同窗（同一冻结 IR、场景与探针）：根结果与基点完全一致（33 成功根、2 部分提交、6 条已认证正常路径、0 错误），峰值 RSS 7.00 对基点 6.76 GiB；task 275 同墙钟步数 365,109→631,483、到 365k 里程碑 173.6→158.7 秒，task 274／278 到 365k 分别 201.3／176.7 秒，均不劣于修复前候选。486 格 Sail、484 份路径 JSON、MRET 与修复前候选零差异（472 PASS、8 FAIL、6 TODO，8 格为 I7/I8 既有失败）。合入为 `f0d13cf2..e80727c4` 快进，无合并提交。 [审查报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root-review.md) · [候选报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root.md)

### 2026-11-27 合入后 2 小时 LOAD 长跑（`e80727c4`，完成性无改善）

4090 T64、`--program-timeout 7200`，与主线 `f0d13cf2` 同节点同 loader 并列。**仍未生成完整 DAG，完成性与主线完全相同**：33 成功根、2 部分提交前缀、6 条已认证正常终态、3 个 `vmem_read_addr@149` 长根到限仍在途，退出码 124、无 panic／栈溢出、memory guard 记录 oom 为 0。净收益在资源与推进深度：峰值 RSS 17.02 对 18.53 GiB（−8.1%），到限后 7.10 对 8.32 秒发布 partial 缓存；三个长根在同一 7200 秒里推得更远（task 274 853,791→1,006,377 步，task 278 1,006,034→1,326,857 步且末次登记 age 仅 54.7 秒）。缓存读回退出码 0、`dto_equal=true`，manifest 的 `path_signatures`／`normal_paths`／`execution_error_paths`／`completeness`／`certification`／`category_counts` 与主线全部相同。末段瓶颈仍是 `concrete_length → proven_symbolic_i128_in_scope`。 [逐根对照与口径](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-1127.md)

### 2026-11-27 合入后 2 小时 STORE 长跑（`e80727c4`，与主线逐项相同）

本机 T64、`--program-timeout 7200`，与主线 `f0d13cf2` 同节点并列。跑满 7216.11 秒、退出码 124、无 panic／栈溢出／逐路径超时丢弃。**完成性与主线完全一致**：141 成功根、13 拒绝、3 部分提交前缀、23 条已认证正常终态、6 条 `ProgramStop`，仍未生成完整 DAG。manifest 的 `path_signatures`／`normal_paths`／`execution_error_paths`／`model_exception_paths`／`completeness`／`certification`／`category_counts`／`stop_reason` 与主线全部相同，读回 `dto_equal=true`（23 路径 65 段，4.66 秒）。唯一差异是资源：峰值 RSS 21.00 对 21.27 GiB。LOAD 长根优化的四个提交只改整数窄化、读长投影与延迟出口检查路径，对 STORE 无影响，与预期相符。 [逐项对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md)

### 2026-11-27 `concrete_length` 入口重复度实测（负缓存不可行）

探针 `7370912b` 在 `proven_symbolic_i128_in_scope` 入口加只读计数器，本机 T64 复跑 600 与 1800 秒 LOAD 窗。**更正此前的采样外推口径**：历史 `costs.json` 的 393,267 次／1367 秒是以该栈帧归因的 Z3 原生操作外推，不是入口调用数；直接计量为 600 秒 100 次、1800 秒 129 次。按同一有限域索引内的 `(sym, site, domains 世代)` 计，`distinct_keys` 等于总调用，`repeat_calls` 与 `negative_repeat_calls` 均为 0，忽略索引身份和世代后才有 20／26 个 `(sym, site)` 组（相同符号号表面重问 80／103 次，但每换索引或世代须重新证明）。按该键的负缓存预计节省 0 次调用（0.00%），暂不实现。两场行为与基线一致（33 成功根、2 部分提交、6 已认证终态、路径签名相同、逐根差异 0），库测试 1474 项通过、MRET 与格式检查通过。下一步改为减少每次入口内部的投影工作。 [完整报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-concrete-length-probe.md)

**2026-11-28 继续帧汇合选边**。候选 `e23fd022` 的全矩阵 1,224 格与 `ed9f52b0` 一致，保留 L14 长跑四格的退出 −11。isla-lib 单测 1,533 通过、27 忽略，跳过一项基点已知失败。冻结 SD (4,2) 首段写入版本 55048 用于第二段首个 PTE Select，写侧 PMP 为 7.318、28.661 秒。程序限时前未到第三、第四段写侧。 [报告与验证记录](../agents/path_merge_calibration_20261128/result-merge-select-impl.md)

**2026-11-29 MRET 冒烟与无 H 前态配置。** Isla `5a800d56`、Sail-RISC-V `569a6306` 的默认 Make 冒烟退出 0，`finished`、2 条用例、0 条错误与未完成路径。定向 STORE TOML 补齐特权级白名单和 MPP 域后在两版 IR 上同样通过。isla-lib 单测 1,541 项、集成测试 52 项、文档测试 3 项通过。 [命令和逐项对照](../agents/path_merge_calibration_20261128/result-mret-hypervisor.md)

**2026-11-29 L14 递归控制值拆片**。Isla 私有候选 `9287f43d`，4090、`-T 32`。冻结 SD 首片前两笔 PTE 为 15.72／21.98 秒，分支可行性 SMT 查询为 0。SD 1200 秒长档两次首段写侧 PMP 为 18.27／24.93 秒，`n=2` 实写后经回边进入第二段，整组 `@298` 到限待证。LOAD 600 秒窗首段用时 363.02 秒，单片到达 `@277`，整组到限待证。L14 的 12 格通过，全矩阵 1,260 格逐格一致。 [逐项证据](../agents/path_merge_calibration_20261128/result-l14-query-regression.md)

**2026-11-29 片间并行事务探针。** 在 Isla `9287f43d` 上验证三项预期红测。两个带非 SMT 事件的前沿无法分别导出，内层回滚后仍有逻辑臂连接及远端认证记录。撤回探针后基线库测试、Python 单测和格式检查通过，SD 并行未测。 [命令、结果及红测补丁](../agents/path_merge_calibration_20261128/result-slice-parallel.md)

**2026-11-29 区域保存点回滚。** 私有候选 `715c8496` 的两项回归在 `9287f43d` 复现后转绿。全矩阵 1,260 格逐格一致，库单测 1,544 项、集成 52 项、文档 3 项及 Python 22 项通过。库测试按简报跳过 `i128_to_i64`。 [命令、结果与日志](../agents/path_merge_calibration_20261128/result-savepoint-rollback.md)

**2026-11-29 带守卫递归控制量。** `c3306a2b` 的定向红绿测为 10 → 5 笔读，L14 仍按具体值拆片，矩阵首跑超时格复跑后 1,260 格逐格一致。SD 短档写侧 PMP 于 185.07 秒结束，旧快版为 78.99 秒。LOAD 首片首段 210.81 秒抵达单片出口。 [命令、日志与未达项](../agents/path_merge_calibration_20261128/result-recursion-guarded-keep.md)

**2026-11-29 页表递归返回阶段的共享守卫。** 4090、`-T 32`、冻结 SD 同轮短档中，Isla `63df97b2`／`f5e11553` 的首片写侧 PMP 结束于 79.01／79.04 秒。SD 长档 `n=2` 完成第二段写入，第二段页表返回 76.52 秒，第二段 PMP 37.06 秒。`n=4` 首段完成 3 笔 PTE 后到限，整组汇合未观测。LOAD 首段 114.49 秒到单片 `@277`。全矩阵 1,260 格逐格一致，Rust 及 Python 验证通过。 [采样、命令与计数](../agents/path_merge_calibration_20261128/result-ptwalk-return.md)

**2026-11-29 LOAD 前缀交付组查询。** 冻结 LOAD 4090 `-T 32` 双臂对照的程序／外限为 420／450 秒。`63df97b2` 和 `2d082383` 分别在 407.11 和 340.90 秒进入 `prefix_group_certification`。私有候选 `7cc8ae47` 的 600／630 秒 LOAD 复验在 347.28 秒完成 `n=2` 首段 RAM 读取，未出现目标查询，第二段推进到 PMP 后到限。并发的 1200／1260 秒 SD 于 883.80 秒完成第二段写入并提前退出。矩阵 1,260 格逐格一致，1,548 个库单测和 22 项 Python 测试通过。 [公式、计时和提交](../agents/path_merge_calibration_20261128/result-load-native3.md)

**2026-11-29 跨片断言与跨段成功守卫。** 4090、`-T 32`、1200／1260 秒，候选 `9b7ba5af` 的 `n=2` 第二段活动守卫在入口缩为一个常量。第二段写侧 PMP 39.23 秒，首段 12.48 秒。`n=4` 首段译址 241.15 秒、写侧 PMP 20.43 秒，整组 `@298` 到限未交付。候选与 `2d082383` 的全矩阵 1,260 格逐格一致，Rust 全库和 Python 回归通过。 [逐站数据、命令和测试](../agents/path_merge_calibration_20261128/result-segment-carry3.md)

**2026-11-29 前片化简分账与片内消费修复。** `d995a40c` 对照 `4fc6865b`。4090 `-T 32`、SD 1200／1260 秒中，`n=4` 首段译址 234.44 → 126.92 秒，候选完成第二段 5 笔 PTE 后到限。LOAD 600／630 秒中，4090 及本机 `n=2` 读侧 PMP 段间比值 3.68／3.23，第二段实际读宽均缺测。同形红绿测复现 29 → 1，唯一候选为 4 字节。全矩阵 1,260 格逐格一致，库单测 1,554 项、集成 54 项、文档 3 项和 Python 22 项通过。 [计时、命令及证据](../agents/path_merge_calibration_20261128/result-history-cost4.md)

以 `d77c384c` 为基线、私有提交 `174c3f1e` 为候选，本机冻结 SD 交付 2,127.80 → 1,852.90 秒，LOAD 为 1,801.58 → 2,163.08 秒。四场均 complete、零错误、零未完成路径。R10 后续段耗时与 LOAD 总时长未达标。[报告](../agents/path_merge_calibration_20261128/result-seg-growth54.md)

**2026-12-01 汇合点探针全矩阵。** Isla 基点 `44d18864`，私有候选 `39f2dbab`。B64／B129、通用／长跑、off／recursive／flat 2,280 格全部交付，2,124 PASS、128 XFAIL、28 个既有 FAIL。57 项运行器单测通过。 [命令、逐格对照与输入审计](../agents/path_merge_calibration_20261128/result-join-probes59.md)
