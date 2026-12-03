## 2026-11-24 全符号 T1 当前状态

**Load／Store DAG 路径数核对（2026-12-03，完成，数量级未对上）。** isla `c44c6ab0`：限定 M 态对齐 Load，PMP 放开 1 项时守卫类 254 与不合并一致，放开 2 项时不合并 1,361、工具 661（1,361 条样本在合并 DAG 上全部接纳且后态一致）；缓存读回时 `count` 静默无输出；完整 Load 缓存展开 45 分钟无组合产出。后续处理未开展。 [报告](../agents/dag_path_count_20261203/report.md)

**向量密码的完整求解仍待解决（2026-12-01）。** 主线 `e91f33ee` 与组合 `e666e196` 的五项在 300 秒档都因栈溢出提前退出。独立修复 `26383fd9` 使五项都能推进到 300 秒程序限时，完整数仍为 0/5，待单独审查。寄存器分层读取在 `960d5d7a` 的配对轮次更快，但 VAESEM 整窗峰值 RSS 从 917 升至 3,237 MiB。 [诊断、验收与交付提交](../agents/path_merge_calibration_20261128/result-crypto-regress50.md#合并-e91f33ee-后的复验)

**循环入口有限域第三轮（2026-12-01）。** 私有候选 `b2551924` 可从 `960d5d7a` 快进，2,352 格和整库通过。待解决 VMVRTYPE 的出口汇合开销并完成同工作量验证，待解释冻结 SD 的共同进度点时差。 [实测与剩余缺口](../agents/path_merge_calibration_20261128/result-loop-domain50.md#第三轮)

**六处内层汇合（2026-12-01）。** 私有候选 `8df2f834` 已通过 2,340 格和 1,637 项库测试。此前探针审查所列 48 个 XFAIL 已全部转为 PASS，待 Claude 核对私有分支。 冻结 SD／LOAD 的最大共同访存区域分别提前 8.81／64.37 秒。 [根因、冻结负载和交付提交](../agents/path_merge_calibration_20261128/result-inner-join62.md)

**汇合点探针审查（2026-12-01）。** 私有分支 `b4b2358c` 已在 `7a2b79ab` 上验收。待执行器跟进六个场景的循环出口、异常包装或变宽操作续接，涉及 48 格。新加的混合终态、重叠读写和变宽引用格式化均通过。 [位置、输入分组与复现](../agents/path_merge_calibration_20261128/result-tests-review61.md)

**增量选择图与约束依赖切片的四组评估已完成（2026-12-01）。** 私有提交 `1d7f72b4`、`671a4dcb` 删除两项及配置。选择图首段加速未带到 LOAD 后段，单开切片时 FVFMTYPE 120 秒完成路径 72 → 69。2,280 格的判定及路径数逐格一致，库测试及旧字段拒绝已验证。 [证据](../agents/path_merge_calibration_20261128/result-switch-eval57.md)

**AMO 两处可达性查询仍到限（2026-12-01）。** 同节点对照的 `d77c384c` 和两项私有候选均剩 164 条未完成路径。MMIO 补采的 30 次目标查询全部为 Sat，局部反证可安全删除死组，尚未解决主要耗时。交付候选 `49bff35c` 的整库和 1,860 格矩阵通过。 [证据](../agents/path_merge_calibration_20261128/result-amo-witness52.md)

**浮点向量有限域上界复用（2026-12-01）。** 私有候选 `c49aff90` 使 12 条 clause 中 4 条在 600 秒内写出完整 DAG。其余 8 条到限，出口义务重放仍是共同热点。全矩阵及库测试通过，待主线审查。 [逐项证据](../agents/path_merge_calibration_20261128/result-vec-fp54.md)

**公共续接路径合并回归（2026-12-01）。** 测试分支已交付，两项提交 `6db9e1af`、`d0ce68b2`。1,836 个旧格执行行为一致。待验证三个实现分支能否消除 188 个形状或续接缺口，并修复断言、周期、字符串前缀和组合汇合崩溃共 40 个 FAIL。 [最小复现与归属](../agents/path_merge_calibration_20261128/result-merge-tests53.md)

**零字节数据读写已在私有提交 `a35ca6b1` 修复（2026-12-01）。** 基点 `e2362199`，`zero-byte-store` 12 格转绿，其余 1,800 格逐格一致，库测试通过。 [结果](../agents/path_merge_calibration_20261128/result-zero-byte49.md)

**2026-11-29 分段访存循环与 clause 筛查进展。** isarch 当前 `bf1a85fa`。已合入：配置补丁 `edc514af`、`const_primops` 替换 Sail 函数 `cbceeaab`、共享首段译址 `f8838649`、回边历史定义缩写 `734a5699`、`Ok` 分支析取改写 `811d3cff`、义务前缀共享与诊断增量计数 `465f3313`、段宽具体化 `a491b13c`、L7 精确守卫与顺序 RAM 确定读值 `6f3df128`、六个确定场景判据写死 `30ef4849`、联合投影依赖剪枝 `f41ed31b`、路径合并完备化首批移植 `bf1a85fa`。未达：后续段译址降到首段 1.6–2.2 倍（`seg-account14` 再分账）；SD `@298`、LOAD `@277` 整组汇合未观测（`join-check10`：`a491b13c` 上 SD 1800 秒到限于 `n=8` 第 6 段，LOAD 1200 秒到限于 `n=8` 第 4 段，无错误；正式 2 小时 `join-2h13`（`f41ed31b`）首次走到整组出口（约 4150 秒），卡在出口义务认证（约 1,100 秒）与候选出口可行性检查（>1,700 秒），`exit-cert21` 诊断）。clause 续筛 250／345。 [STATUS](../STATUS.md#t1-全-clause-path-merge-符号执行) · [验证记录](../docs/RESULTS.md)

**出口义务重放达到 12 秒目标（2026-11-28）**。私有分支提交 `22d12efe` 在冻结 SD (2,4) 上用 5.93 秒重放，切片加重放 6.13 秒。SD (4,2) 已交付，(2,4) 在后续提交阶段到限。库测试和路径合并矩阵已核对。 [验收报告](../agents/path_merge_calibration_20261128/result-obligation-replay.md)

**循环与跨段状态回归（2026-11-28）**。私有 Isla 分支 `perf/loop-capability-tests-20261128`（`cb566775`）已完成 R1–R15 的定义与 14 个场景验证。入口按值分组、读时已定选择、四轮守卫规模等缺口落在 64 个 XFAIL；L14 的四个长跑合并格执行失败。原有 1,056 格逐格一致。 [评审、矩阵与缺口](../agents/path_merge_calibration_20261128/result-loop-capability.md)

**STORE 写根与 LOAD 读根仍待提速。** 私有提交 `96c9722a` 的 STORE 同根前五次整数窄化从 319.280 秒降至 0.075 秒，三个写根仍未完成；1800 秒独立成功根为基线 81、候选 32。LOAD 600 秒成功根 33／33，候选仍在发布前触及外限。共有根及共有前缀逐根叶数持平。两个慢读根及写根早段均采到求具体位长。 [逐根、叶数与语义验收](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge-complete.md#2026-11-26-非写根第二轮)

枚举解包守卫复用 `a73e2dcb` 已验证并合入 isarch（2026-11-28 核对）。STORE 第 243 行在线 4/4、原场回放 7/7 命中。外取 Sail I7／I8 的路径数仍有 8 项基线失败。 [验证报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-unwrap-reuse.md)

**首次读绑定候选未达到总调用目标。** T32 同窗首次读 241,928→72,842 次，全进程同窗 955,733→739,003 次。剩余最多的是联合候选收窄和定义投影。候选 `79ff2411` 已合入 isarch（FR）。 [实测与反例](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-first-read-simplify.md)

**2026-11-25 合入版两小时长测已收尾。** Isla `4a98d3ce`。本机 T64 STORE 到限后约 28 秒发布 partial，保留 13 条正常终态，3 份样本后态核对通过，读回静态事实重算到限。4090 T48 LOAD 自动重跑满两小时，6 条正常终态、5 个读根在途，7800 秒外限内无缓存。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125b.md)

**2026-11-25 LOAD／STORE 全符号长跑已结束。** Isla `f0a1a6e8` 两项均跑满 7200 秒，正常终态 6／8，完整 DAG 和 partial 均未发布。冻结版本的 SIGTERM 只补诊断。整场限时选项在两项退出后合入 `1978d0b0`，合入版长跑缓存待验证。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-long-1125.md)

**LOAD 共享访存入口已验收。** LH/LHU、LW/LWU 各自共享一次读并保留两个编码代表。地址分片已移除，STORE 恢复原有 4 个入口。 [最终改动与回归](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-entry-split.md#最终保留共享访存入口)

**2026-11-25 PMP／PTE 必死错误叶候选已完成性能对照。** Isla `e900dacf` 的隔离候选将本机 T64 的 LOAD／STORE 首轮翻译根提交中位从 54.06／56.02 秒降到约 0.87 秒，两项观测到的 NA4 和 PTE 认证叶均归零。两项仍未生成完整 DAG。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-pmp.md)

**整场停止后的 20 秒发布门槛仍待解决。** 最终本机 T64／300 秒 LOAD 到限后 52.30 秒发布，正常退出流程返回 124。独立探针单次文件同步用时 34.97 秒。非空 LOAD 的静态事实重算与抽样通过。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-graceful-stop.md)

**顶层区域跳过入口查询已按契约条件停止。** 双臂夹具原生查询 2→0，普通回退补查通过。单边可达时迹新增死臂读，Force 可由正常返回变为退出 86。已撤回候选。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-skip-entry-check.md)

**入口见证复用已完成定点验收。** Sv39 STORE 双侧检查从 76.892 秒降至至多 0.551 秒。完整 LOAD／STORE 在限时内结束的根较少，整指令收益尚未证实。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-skip-entry-check.md#保持契约的提速)

**标量候选上界原生实现已在 isarch。** 基于 Isla `32028a56` 的缩小 Sv39 LOAD 对照在五个第二轮读点跳过联合枚举，求域中位 11.98→5.28 秒，120 秒内总 CPU 增加 4.1%。整配置 T32／2400 秒两组在该读点均未返回。增量重写合并后两轮夹具复验通过。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-scalar-domain-persist.md)

**LOAD 末段待量第二次 RAM 读长。** 五个长根末次标出的元数据汇合都已返回。本机 T32 短探针已验证带符号栈，下一步在合入版按读长入口和出口测墙钟及联合枚举次数。 [诊断与观测方案](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-late-roots-diagnosis.md)

**逐路径限时放宽至 7200 秒后，LOAD 在 4090／T48 仍未生成 DAG。** 程序限时到达时，`vmem_read_addr@149` 还有 5 个长根在途。日志记录 6 条正常终态、0 条错误叶，未观察到逐路径超时丢弃。未发布 manifest，读回和抽样缺少缓存输入。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-relaxed.md)

**LOAD 稀疏代入候选已完成对照。** 本机 T32／1500 秒两侧各结束 2 个目标长根，候选的共同窗口 CPU 下降 44.2%，采样峰值 RSS 增加 8.3%。目标根整体推进及完整 DAG 等价未签收。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-incremental-rewrite.md)

**原生增量重写及化简优化已合入本地 isarch `4a98d3ce`。** 六个旧字段报未知字段，Rust、Sail I1–I6 和 MRET 通过。简报指定合并版在本机 T64／600 秒 LOAD 结束 49 个根，未见 panic。 [合并验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-incremental-rewrite.md#合入-isarch)

**Z3 化简调用点收缩未达到总量 10% 目标。** 同窗基线 2,039,386 次，第二轮 1,138,594 次，均结束 49 个根。第三轮 1,246,174 次、结束 40 个根，首次读绑定仍有 1,064,969 次。运行中观察到同一 AST 会随子图引用状态变化而获得不同的原生化简结构。 [逐轮结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-incremental-rewrite.md#z3_simplify-剩余调用点)

**LOAD 化简与代入的增量调查已完成。** Z3 的 C API 每次新建改写器。LOAD／T32 长根的联合代入有 90.25% 同根重复，有界窗口内完整键重复 0 次。优先验证子图复用，保持活跃前缀的候选失效条件。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-simplify-incremental.md)

**P-G 线程名额隔离已完成。** 名额 1 强制取回与关闭组的 300 秒根数及合并尝试均在 5% 内。名额 64 的长根进度落后，独立候选的 600 秒根数验收仍未通过。 [评审与方案](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-expected-model-review.md)

T1 LOAD 两小时 bincode 的 `fuzz/main` 读回探针已停止：指定二进制无法解析同目录 `scenario-B-retry.toml` 第 77 行 `senvcfg = "symbolic"`，两个 `domain_witness` 开关在缓存读取前均退出，未得 corpus 或守卫类数据；不能把该缓存接入四臂实验。 [证据](../agents/fuzz_strategy_20261112/exp/pagetable-loop/result-probe-load2h.md)

**STORE 四臂补跑及域宽度核对已完成。** 新二进制的 B0／B1／B2／T 在 T32、同一初值、各 200 例下都自然结束；宽域在固定 64 类 LOAD／STORE 导出上未改变 `empty_in_domain` 或 corpus entry 数。冻结共同域未替换，未重跑四臂。 [结果与异常修复](../agents/fuzz_strategy_20261112/exp/pagetable-loop/result-store-and-domain.md)

**LOAD、STORE 均未生成完整 DAG。** 两项各需在前态全符号条件下于 7200 秒内无错误、无 panic、无未完成路径地结束。本轮受测版本为父仓 `e78b9961` 固定的 Isla `0d6431cc`。

### 当前阻塞与取证

**SymBits 原生候选已收束抽象事件并移除开关。** 同机 LOAD／T64／600 秒成功根 46 → 47，CPU 4406.36 → 4197.79 秒，峰值 RSS 9.57 → 10.75 GiB。候选保留在指定工作树。 [实现与验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits-native.md#修补与原生化)

**SymBits 原型已验证，缺省关闭。** Sail `levelMask` 从 4 条路径减到 1 条。LOAD 本机 T64／600 秒成功根 45 → 46，两个目标位置提前约 164 秒，CPU 时间增加 3.6%，峰值 RSS 增加 7.8%。候选保留在独立工作树。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-symbits.md)

**阶段 2 定长汇合候选已验证，性能目标未达。** 4090／T32／600 秒 LOAD 两侧各汇合 33 个根，其中各有 2 个翻译根。开启侧在 `pt_walk` 记录 21 次定长汇合，守卫值创建数下降 0.50%。两侧均未到达 `vmem_read_addr@149`。开关缺省关闭，候选未提交。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage2-consumer-continuation.md)

**有限域候选直接求值的 4090 复测已完成。** LOAD／T64 四场均结束 33 个根，相同两个翻译根的开关差异为 +1.45%，与复测波动处于同一量级。STORE 四场各结束 22 个根，4 个翻译根均未在 400 秒内结束。 [复测](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-eval-remeasure.md)

**阶段 3 选择图与出口约束切片已完成四场对照。** 4090／T32 下，LOAD 600 秒完成根 33 → 34，STORE 400 秒两组均为 22。两种负载的原生分支检查次数下降，累计耗时增加。两个开关缺省关闭。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage3-choicedag-coi.md)

**有状态内存读回调候选通过验收。** 串行与远程臂在有状态读取前统一返回 `ImpureMemoryRead`。4090 T32／600 秒两组各完成 33 个根，其中各有 2 个翻译根。候选未提交。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-memory-callback-state.md)

**有限域候选直接求值已验证。** Isla `d861e248` 加独立候选。4,096 个差分样本和 Sail I1–I5 通过。本机 T64 的 LOAD 600 秒结束根数 47 → 40，翻译根耗时中位数增加 45.3%。STORE 400 秒两组均结束 28 个根，翻译根耗时中位数下降 5.4%。 LOAD 未达到升至 1800 秒采样的条件。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-ground-eval.md)

**P-G 候选已在独立工作树解完与 isarch 的合并冲突。** 候选 `00d88aa6` 合入 `f3f3da2e` 的内容，等待提交。阶段 3 双开与 P-G 的交叉回归、Rust 两库（已知旧失败除外）、Sail I1–I6 两组和 MRET 均通过。P-G 总开关缺省关闭，根错误叶缺省串行。 [合并回归](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-merge.md) · [缺省值依据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-finish.md)

**缺省值候选已验收。** Isla `3db6b6bf` 的独立工作树将符号标量统一入口和 P-F 改为缺省开。Rust 整库仅有已知旧失败，Sail I1–I5 全过。本机 T64 的 STORE 400 秒汇合四个翻译根，LOAD 600 秒汇合七个，与同机基线一致。候选未提交。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-defaults-on-1124.md)

**LOAD 长根 CPU 采样未覆盖第二轮 RAM 读长处理。** Isla `33d18fcc` 本机 T64／3300 秒四窗取得 19,606 条有效样本，前两窗的 Z3 化简占 62%–77%，后两窗的 Z3 代入占 47%–50%。五个长根入场较历史运行晚，末窗仍在地址翻译。调度已确认退出 124。 [采样报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-read-length-profile.md)

**化简与代入调用方已定位。** 离线展开恢复 17,832 条目标栈。联合候选改写和分支候选排除分别占 34.10% 和 26.42% 的有效样本，相同输入的重复率仍缺证据。 [调用方与优化方向](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-z3-simplify-callers.md)

**STORE 同等配置重比确认当前版线程栈溢出。** 4090／T64、600 秒、64 GiB RSS 上限，`42ded6f1` 两场到限退出 124，`33d18fcc` 在两种求解器策略下均于页表遍历阶段提前退出 134。四场均无翻译长根完成时间，约 275 秒的区域计时差异方向随运行变化。 [四场对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-same-config.md)

**LOAD 600 秒四臂对照已完成。** Isla `33d18fcc` T64，Super-Server／4090 两次基线均各完成 7／2 个翻译根。仅 P-F 完成 1 个，P-G 单开和双开均为 0。七场均到限退出 124，未见 panic 或栈溢出，均无完整 DAG。 [逐根结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-pfpg-600.md)

**合入 A、B 后的 STORE 600 秒复测仍未生成完整 DAG。** Isla `0d6431cc` 在 `public-4090server` T64 到限退出 124，四个原始翻译长根完成 1 个，剩余 3 个在提交阶段。拒绝为 0，无线程栈溢出。末窗主要耗时在错误叶认证。 [复测](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-600-retest.md)

**64 MiB 进程栈复跑仍发生执行线程栈溢出。** T64 的第二次运行在 1,957.984 秒退出，日志同样有 6 条已检查正常终态、0 条错误叶。两次都在 `add_to_TLB@54` 附近留下同一标量范围检查。无 manifest 或 bincode，溢出线程的实际栈大小和调用栈仍未知。 [两次报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-2h-bincode.md#第二次)

**阶段 1 候选的五个 LOAD 读长已从 65 收到 4 个。** 五个原始前缀独立排除了全部越界值；在线推演在读点的有限域拒绝和操作数回退均为零。T64／1800 秒有 11 条已认证正常终态，五个后继根尚未完成出口认证，未生成完整 DAG。 [阶段 1 取证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1.md)

**上一版读长结果。** 基于 Isla `28682378` 的 RAM 读长候选在 T64／1800 秒探针中汇合七个原始长根，最后一根在 782.4 秒内汇合，保留 11 条已认证正常终态。四个复杂请求完成首次推导。三个后继在 `sail_mem_read@78` 因有限域候选不足而拒绝，65 个候选读长中有 36 个尚无法排除的越界值。候选集合是上界，逐值可达性尚未认证。另两个后继根（task 276、279）在 `set_X@31` 受延后或无 SMT 模式限制而整根回滚。上轮 Isla `42ded6f1` 的 T64／600 秒 STORE 探针中，四个原始长根均在 550 秒内汇合。 [LOAD](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md) · [根诊断](../.worktree/isla-read-mem-bytes-20261123/artifacts/load/final.json) · [STORE](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md)

**原生 Z3 分支查询已成为部分后段窗口的主要开销。** STORE 在 450–570 秒的 21 条活跃栈中有 17 条位于原生 Z3 检查。基于 Isla `8893fa65` 的早期错误叶回放版 LOAD 在 750 秒后有 108／219 条位于原生分支查询，另有 28 条位于终态认证。上一版 RAM 读长探针全窗有 122 条原生分支查询栈，1650–1770 秒末窗以有限域推导为主，阶段 1 普通重试对照在 1500–1770 秒的 65 条活跃栈中有 63 条进入原生可满足性检查；最终候选同窗 50 条中有 42 条在有限域。 [STORE 采样](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-within-clint.md#store-基线) · [早期 LOAD](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-errleaf-replay.md) · [最新 LOAD](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-read-mem-bytes.md#末窗热点)

### 剩余待办

- **路径合并配置单份定义已交付（2026-11-28）。** 私有候选 `106d9380` 集中 TOML、运行时选项及 CLI 字段声明。已盘点的缺省开启项都有关闭侧测试，保留字段。候选全矩阵与基点逐格一致，MRET 冒烟通过。 [实现与验证](../agents/path_merge_calibration_20261128/result-config-single-def.md)
- **S1 与合并条件选边已完成合入准备（2026-11-28）。** 私有候选 `381ea4c4` 通过简报验收，待 Claude 合入 isarch。STORE／LOAD 长跑留待后续安排。 [合入准备报告](../agents/path_merge_calibration_20261128/result-s1-merge-prep.md)
- **合入后复测。** 统一标量入口、任意层拒绝局部化、最少路径数分组和 JSON 完整原因名均已合入受测版本。T64／600 秒 LOAD、STORE 复测和 LOAD 开关对照已完成，两侧 1800 秒复测仍按总排期执行。 [总排期](../STATUS.md#待办按顺序) · [阶段 1](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1.md) · [阶段 1b](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage1b.md) · [最少路径数](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-min-paths.md) · [JSON 原因名](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-json-reason-names.md)
- **D 拒绝原因分类候选已交付。** 六类 `category()`、`category_counts` 和现有部分提交开关的只读汇总完成。Rust 整库仅有已知旧失败，Sail I1–I5 的 15 项全过。候选未提交，待 Claude 复核归类。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-reason-category.md)
- **阶段 4 候选已交付，LOAD 性能验收未通过。** T64／600 秒关闭并行完成 44 个根，原版 P-G 和阶段 4 各完成 31 个。阶段 4 少启动约 41% 的 B 臂，仍未到达 `vmem_read_addr@149`。双阈值和根错误叶并行认证通过夹具，开关缺省关闭，未升 1800 秒。 [阶段 4 报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stage4-nested-parallel.md)
- **后续阶段。** 选择图与根出口约束切片见阶段 3 对照。LOAD、STORE 两侧生成完整 DAG 后升至 3600 秒，继续其余 345 个 clause，按需推进 `SymBits`。[依赖及验收](../STATUS.md#待办按顺序)
- **运维。** 11 月 24 日按保护清单清理 7 个构建目录，收尾可用 220.08 GiB，400 GiB 目标仍缺约 180 GiB。scheduler 主守护已恢复。另有 codex-companion 回合完成误判待查。 [清理与恢复报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-infra-cleanup-sched.md)

### 本轮之前的验证和处置

**第五次 PMP 后停顿定位（已收尾）**。Isla `ec45fa52` 的 T64 LOAD 栈指向 `pt_walk@502`／`@516` 动态切片的有限域处理，217 条中 93 条在候选断言化简。历史 LOAD／STORE 后段原生 check 增量为 0。已交付局部定宽拼接建议，完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stall2-sample.md)

**合入后综合探针（已收尾）**。主 Isla `ec45fa52` 的 T64 LOAD／STORE 各跑 600／720 秒，完成根 31／22，仍有 7／4 个长根在途。两场最后上报的最深位置均为 `pt_walk@412`，各自的首个未判定位置分布均为空。两场均未升档，完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-combined-probe.md)

**2026-11-23 错误叶事务内分段共享（已合入 `51c8aff0`）**。独立候选在 Isla `8f8a4371` 上按根共用冻结的事务内事件。相同进度下事件向量缩小 87.1 倍，600 秒峰值 RSS 56.62 → 10.59 GiB。指定测试、release 和 scheduler 退出核对通过。完整 LOAD DAG 待验。 [工作树报告](../.worktree/isla-errleaf-mem2-20261123/result-errleaf-mem2.md)

**STORE 复测与 LOAD RSS 归因（2026-11-23）**。Isla `9d19f35c` 本机 T64。STORE 四个长根均完成第五次 PMP 折叠序列，600 秒完成根 22，已结束区域 20,590 → 29,964，峰值 RSS 13.98 → 31.01 GiB。LOAD 580 秒的 glibc 在用 52.37 GiB、空闲 0.34 GiB，jemalloc 堆样本至少 37.39 GiB 来自错误叶快照。完整 DAG 待验。两场各结束 52,429 个区域时，峰值 RSS 为 54.36／55.09 GiB（glibc／jemalloc 加堆采样）。四项 scheduler 均已确认退出。 [实验与分账](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-rss.md)

**相关断言的稀疏代入已验证**。基于已合入的 Isla `9d19f35c`，32 条共享断言、16 个候选的首次全量代入／结构判定由 528／512 降到 16／32。T64 LOAD 七个原始长根均在 `pt_walk@269 → zeros@0` 以 `solver_unknown` 结束，同根第六次折叠及成功长根汇合均为 0。298.37 秒触及 64 GiB，未发布 DAG。 [逐根拒绝与新热点](../.worktree/isla-fd-project-20261123/result-fd-project.md#fd-related)

**分支候选排除复用已完成机制验证**。在 Isla `4880c857` 上通过新旧对照和指定串行回归。T64 LOAD 在 535.52 秒出现第五次 PMP 扫描；600 秒完成根 31，七个长根仍在途。275–395 秒明确归属分支候选处理的活跃栈从 116/175 降至 0/175。剩余有调用者证据的最大开销为单锚点值投影。 [第二轮报告](../.worktree/isla-fd-project-20261123/result-fd-project.md#fd-branch)

**有限域投影候选已完成机制验证**。Isla `610f50f1` 工作树通过两步计数对照、五组限定回归与 release 构建。T64 LOAD 的第四次 PMP 折叠在 272.23 秒出现，基线为 550.95 秒。400 秒仍有七个长根；第四次扫描开始后的 175 条栈，116 条落在 `finite_domain_bool` 的分支候选代入。 [实现与逐根证据](../.worktree/isla-fd-project-20261123/result-fd-project.md)

**`pt_walk` 上界修复后验证**。父仓 `083b4b55` 固定 Isla `880a12f5`。T64 LOAD／STORE 各跑 600 秒，完成根 31／22，长根仍为 7／4，父链 `@535` 最大组数均为 1。LOAD 后段区域完成速率降至 7.6 个／秒，未提交 30 分钟档。两项 scheduler 已确认退出，完整 DAG 待验。 [探针结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ptwalk-probe.md)

**`pt_walk:73` 栈采样**。Isla `ebd92a44` 的 T64 LOAD 单场，程序／调度 400／480 秒，30 次 GDB 附加取得 210 条活跃线程栈。189 条指向有限域单锚点投影，联合有限域有 8 条。scheduler 已确认退出。已交付局部复用有限域的修改意见，DAG 大小与组合增长率待测。 [采样报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-stall-sample.md)

上界修复前的检查点中，父仓 `f95a4cbc` 指向 Isla `41adcf45`。NA4 前态约束、有限域 `%i→%i64` 精确跳过、保守端点和 `get_X` 出口义务、样本缺前态字段修复，以及嵌套 `solver_unknown` 局部化均已合入。`prefix_compact`、`root_cert_split`、`arms_as_tasks` 当时均已合入并缺省关闭。LOAD 与 STORE 均未生成完整 DAG。后续 Isla `c5fcb93a` 撤回 `root_cert_split`，审查发现出口义务为 Sat 或 Unknown 时继续执行可能漏掉错误域。 [撤回与验证历史](../docs/RESULTS.md)

**P4 第一版（历史）**。原 `arms_as_tasks` 版本在 T64／180 秒 LOAD 中成功导入 7 个 B 后缀，当时尚未覆盖 `pt_walk`／`pmpCheck` 的嵌套形态，整程加速也未得到验证。后续递归并行已合入 P-G，LOAD 开关实测列入合入后探针。 [初版实现](../.worktree/isla-arms-tasks-20261123/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-arms-tasks-impl.md)

**P5 对照的历史前提**。需要在同版本触发对应的嵌套拒绝后再对照 `partial_commit_*`。旧版 T64／300 秒 STORE 未出现嵌套 `solver_unknown`，当轮未做对照。后续拒绝局部化验证列入阶段 1b。 [STORE 探针](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-probe.md)

**2026-11-23 范围义务基线测试**。从 Isla `41adcf45` 复现旧断言失败。安全窄化可由精确有限域证明并提前返回，测试更新返回值与义务数量两处断言后，指定串行筛选 1 项通过。修复 `5fa4bf65` 已合入。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md)

**2026-11-23 long11 `mip` 配对回放**。Isla `fbc2250a` 在本机 T32、单项 RSS 128 GiB、增栈至 256 MiB 后完成两项回放。保留和省略前态 `mip` 均接纳同一路径且守卫相同。保留侧后态一致，省略侧有 1 条不一致，期望 `mip=0x8`，见证 `mip=0x0`。缓存仍为 `partial`。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-verify.md)

**2026-11-22 `pmpCheck` 循环记录收束候选**。`prefix_compact` 已于 Isla `76e97af1` 合入，缺省关闭。T64 LOAD 600 秒 records 127,832／122,697 → 511／511、峰值 RSS 21.13 → 19.03 GiB；STORE 300 秒 records 120,832／82,781 → 384／384、RSS 10.18 → 10.10 GiB。区域／事务最大深度未变，未产生完整 DAG 或 judge。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pmp-loop.md)

**2026-11-22 get_X 范围义务（候选完成）**。`perf/getx-defer-20261122` 在延后区域把符号寄存器索引的原始位宽范围检查登记为出口义务；两项新增回归、`read_register` 4 项、`finite_domain` 24 项、`merge_diagnostics` 8 项和 release 构建通过。固定 `public-Super-Server` 的 T32／600 秒 LOAD 探针中，历史 7 个 `get_X@16` `general` 未判定根均转为成功区域，根级 `solver_unknown=0`；无已检查正常终态，不能签完整 LOAD。待 Claude 提交／合并。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-getx-defer.md)

**2026-11-21 NA4 前态合法性**。Isla `perf/na4-prestate-20261121@ffbca73c` 已交付。G=10 的 9 份断言位置冷重放均转为 UNSAT，单次 1.57–3.98 毫秒。G=0 小场景保留 NA4，库、双位宽矩阵和 PMP=2 签收通过。待 Claude 合并并用候选场景复测全符号 LOAD。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#na4-前态合法性)

**2026-11-21 long10 路径探索与缓存发布（已收尾）**。Isla `5a008335` 在本机 T32 的带 SMT 全符号 LOAD 中用 43 分 16 秒结束路径探索，收集 242 个已检查正常终态和 6,338 个已检查错误叶，另有 102 条最终逐路径到限。发布阶段的采样峰值 RSS 为 44.24 GiB。7,200 秒程序到限时仍在写段文件，保留 82.17 GB JSON 和 2.10 GB bincode。日志未见 panic，未发布 manifest，缓存读回和抽样 judge 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long10)

**2026-11-21 long9 路径探索与缓存发布（已收尾）**。Isla `71626c6a` 的带 SMT 全符号 LOAD 在 31 分 32 秒结束路径探索，记录 190 个已检查正常终态、5,015 个已检查错误叶和 84 条最终逐路径到限。缓存发布准备阶段触及 16 GiB 主机可用内存保护线，进程峰值 RSS 180.21 GiB。无 panic、无缓存文件或 manifest，抽样 judge 条件未满足。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long9)

**2026-11-21 缓存发布流式化**。Isla `5a008335` 已合入 isarch。发布逐条转换、校验和写出，schema 7 跨段引用错误叶共享前缀。三个集成测试目标的修复 `d6102065` 已通过测试和构建，待 Claude 合并。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#缓存发布流式化) · [集成测试修复](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#集成测试修复)

**2026-11-21 long8 路径探索与缓存发布（已收尾）**。Isla `71626c6a` 的带 SMT 全符号 LOAD 在 30 分 21 秒结束路径探索，记录 151 个已检查正常终态、4,511 个已检查错误叶和 73 条最终逐路径到限。缓存发布准备阶段触发 96 GiB RSS 上限，采样峰值 98.04 GiB，无 panic、无 manifest，缓存发布待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long8)

**2026-11-21 全符号 LOAD 位宽和缓存发布（long7 已结束）**。long7（父仓 `1eb35b9c` 对应 Isla，带 SMT LOAD，T32，程序 7,200 秒）跑满限时，无位宽 panic，仍无完整 DAG、无 manifest，缓存发布修复（`5078e03c`，测试 `6c7cfa09`）实跑待验。已合入 isarch：`fix/enum-counter`、`perf/range-narrow`、`perf/errorleaf-memory`、`perf/timeout-account`、区域臂内位宽不一致改 `ExecError::Type`（`1eb35b9c`，成因为推断）、插件保留映射 `nf` 上下界（`a950ec4f`）。Sail P2 还原合入 sail-riscv isarch（`5c9ac9ac`），须用新插件重生成 IR，生成后行为待复验。 [long7](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long7)

**2026-11-21 long7 长尾首项优化**。候选 `perf/long7-tail-20261121@71626c6a` 已交付。T32 十分钟 LOAD 在 `checked_mem_read` 的目标解包处将出口义务登记从 52 次降至 0 次，记录到至少 53 次守卫复用。已检查正常终态 35 → 58，峰值 RSS 35.72 → 36.65 GiB。长尾原生 check 的净收益和完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#首项优化)

**2026-11-20 long4／long5／long6（均未得完整 DAG）**。long4 A 60 个已检查正常终态、2,432 个已检查错误叶，因缓存发布断言 panic 退出（已修，实跑待验）；发布约 28 分钟、38 GB JSON、峰值 RSS 60.63 GiB，归属未查清。long4 B（无 SMT）因 14 条最终到限退出。long5 在 996 秒因 `bvand` 27／36 位 Z3 错误退出，long6 在 1,010 秒由位宽检查定位到 `vmem_tlb.sail:144:12` 退出，缓存发布均未到达。 [long4](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#load-两小时长跑带-smt-与不带-smt新头) · [long5](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long5) · [long6](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#long6) · [bvand-sort](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#bvand-sort位宽一致性检查long5-的-bvand-36-位对-27-位)

**2026-11-20 SATP 查因 C（已交付，结论修订）**。位宽返回合并拒绝已消失（具体值合并缺省开）。`translationMode@56` 的 `solver_unknown` 是延后构造子检查的内部 Unknown，原生 Z3 调用 0，缺省 `defer_ctor_checks` 已修。当前阻塞是 Bare／分页翻译区域卡在 `pt_walk`（无 SMT：切片端点有限域代入加每次 PTE 读的 PMP 检查；带 SMT：`svAddr` 切片子范围义务）。试验分支 `exp/satp-20261121`（`f4bd2b42`）、`exp/satp-slice-bounds-20261121`（`eeec6c6d`）无净收益，未合入。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-satp)

**2026-11-20 范围义务的延后证明（已交付）**。Isla `perf/range-narrow`（`d8deb5c3`）已合入。`defer_range_proofs`、`defer_ctor_checks` 缺省开启。120 秒 LOAD 的窄化处回退 7 → 0，`get_X@16` 总回退仍为 7 次，均在后续寄存器向量索引检查。库测试、B64／B129 场景和 PMP=2 两输入签收通过。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#范围义务的延后证明)

**2026-11-20 错误叶内存（已交付独立候选）**。Isla `perf/errorleaf-memory`（`6eeb54ea`，已合入）共用错误叶前缀并分批释放认证求解器。T32 300 秒 LOAD／STORE 的 head 堆下降 32.2%／29.6%，缺省 64 叶峰值 RSS 下降 2.7%／7.8%。库测试、场景回归和 PMP=2 judge 签收通过。 整体峰值 RSS 收益未达 10%，仍已合入。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶内存)

**2026-11-20 smt-long3 查因 A2（已交付）**。Isla `f3f349ec` 三项新测试、八项相关回归通过。原 1,200 秒预算最终到限 14／10 条，新账 SMT 中位占比 79.40%／83.29%。未观察到被回滚的原生 check。优先复用分派守卫和共同延续。原 154／173 条到限路径缺失连续轨迹，2,400／3,600 秒完成数仍无法可靠估计。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-查因-a2)

**2026-11-20 带 SMT 长跑查因 A（诊断完成）**。五份同站点重采的分派公式覆盖 64 项 PMP，冷重放主要花在 Z3 搜索。原长跑 179／202 条到限诊断的路径 SMT 占比中位数为 26.5%／25.4%，回滚后的完整成本待分账。三处区域 `solver_unknown` 来自延迟区域内的符号构造子解包，计时快照内部 check 为 0。 后续按审计第 10、6、9 项验证候选。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-查因-a)

**2026-11-20 smt-long3 查因 B（已收尾）**。原 IR 与配置的 T32 短窗定位错误叶复制的执行迹和批内 Z3 状态。两小时旧进程缺分配器快照，匿名 RSS 未完全对账。`get_X` 的范围查询在臂内返回 Unknown，根事务跳过出口验证。枚举修复已合入（`fix/enum-counter`，`da2fbccc`），29 项相关库测试通过、2 项既有忽略。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-longcause-b)

**2026-11-20 带 SMT 长跑第三轮（收尾，完整 DAG 未达）**。Isla `5af7617e`、还原版 IR、官方 Z3 5.4.0、PMP 64／可写 32，本机 LOAD／STORE 各 T32。两项到两小时，有 445／547 个已检查正常终态、6,211／8,787 个 PMP NA4 错误叶。PMP／PMA 结果分派占累计 Z3 check 时间的 32.61%／33.37%，峰值 RSS 52.56／51.79 GiB。原生 Z3 超时、求解丢路径、panic 均为 0。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long3-5af7617e)

**2026-11-20 错误叶认证开销**。Isla 候选 `perf/errorleaf-cost-20261120@5af7617e` 复用同一根区域内错误叶的 Z3 上下文。本机 T32 十分钟 LOAD／STORE 的 NA4 累计 check 时间下降 78.8%／82.8%，正常终态由 22／0 增至 88／88，峰值 RSS 由 13.10／11.05 增至 15.91／15.39 GiB。四项均到限，完整 DAG 待验。 库全量、嵌套 property、场景及 PMP=2 两输入签收通过。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#错误叶认证开销)

**2026-11-20 带 SMT 长跑（`f61bd2dc` 已收尾，完整 DAG 未达）**。还原版 IR、官方 Z3 5.4.0、全符号、PMP 64／可写 32，本机 LOAD／STORE 各 T32。两项到两小时，记录 88／15 个正常终态和 5,024／7,102 个已检查 PMP NA4 断言错误叶，无 manifest。主要开销落在错误叶的断言位置，枚举及候选重试查询去重耗时占 0.28%／0.031%。 [长跑报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#smt-long2-f61bd2dc)

**2026-11-20 带 SMT 复跑（`49f6ba7b` 已收尾，完整 DAG 未达）**。相同还原版 IR、本机并行各 T32，LOAD／STORE 都到两小时，记录 476／484 个已检查正常终态和 169／173 条逐路径超时错误，均无 manifest。PMP／PMA 结果分派占约 45% 的累计 Z3 check 时间。Z3 进程级分配估计为 16.50／19.02 GiB，内置枚举计数回绕，已用外部采集补齐查询分账。 [复跑报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#带-smt-长跑复跑49f6ba7b还原版-ir)

**2026-11-20 loops-calls 与 isarch 合并**。Isla 主线已包含循环与调用的合并提交 `f61bd2dc`，原任务分支和检出已清理。库测试 1,222 通过、0 失败，嵌套 property 54 项通过。全量场景 414 PASS、6 TODO，仅 B8、B10、B12 的合并格从两条变为一条。B11 保留独立错误叶，PMP=2 两输入签收与参照一致。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#loops-calls-与-isarch-合并)

**2026-11-19 确定性汇合计划与页表汇合分账**。Isla `perf/joinplan-20261119@9e848aff` 已交付确定性汇合计划与分账。串行区域 246 项、有限域 23 项、嵌套 property 54 项通过，全量场景无新增失败。PMP=2 两输入语义签收通过。120 秒对照汇合 CPU 47.79 → 30.42 秒，五分钟根成功均为 141，汇合 CPU 接近，RSS 1.48 → 1.62 GiB。完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#确定性汇合计划与页表汇合分账)

**2026-11-19 可回滚的直接内存写**。独立 Isla 分支 `perf/memory-writes-20261119@b294ea0e` 已完成实现。C6、C7、C11、H2 合为一条，全量场景零新增失败。PMP=2 复跑判完 2,174 条路径，接纳 0／1，101 位守卫与后态和既有签收一致。该候选提交已进入 Isla 主线。 [结果与取舍](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#可回滚的直接内存写与逐事件守卫)

**2026-11-20 工作树清理复查**。移除 4 个已完成的 Isla 检出和 4 个已并入分支，保留 46 个附加工作树。证据在原路径，核对 63 个文档证据路径。/data1 可用空间净增 23.80 GiB。 [逐项清单和空间测量](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/worktree-cleanup-plan.md#2026-11-20-0158-cst-复查结果)

**2026-11-19 工作树清理（已收尾）**。移除父仓 3 个、Isla 48 个、Sail-RISC-V 4 个检出，并清理 target-pma-query。 /data1 清理后复测的可用空间净增 139.26 GiB。已核对 316 个文档证据路径。46 个附加工作树因队列引用、未提交内容或待审等原因保留。 [逐项清单和空间测量](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/worktree-cleanup-plan.md)

**2026-11-19 带 SMT 长跑（已收尾，完整 DAG 未达）**。`isarch@92945c96`、还原版 IR、PMP 64／可写 32、官方 Z3 5.4.0，本机同批各 T32。LOAD／STORE 均到两小时，分别记录 326／394 个已检查正常终态、157／162 条逐路径到限错误。两项均无缓存 manifest。下一处实测热点为 `phys_access_check` 的 PMP／PMA 结果分派，枚举诊断的会回退计数待修。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#带-smt-长跑最新-isarch还原版-ir)

**2026-11-19 访存请求长度有限域**。Isla `perf/read-size-20261119@3a0837a7` 已交付。读长度接受安全的穷尽上界，切片计算补齐位向量左移。区域、有限域、B64／B129 property、全量场景和 PMP=2 两输入签收通过。原 IR 本机 T32 的 STORE 120 秒、LOAD 120／300 秒均观察到零枚举终止、零执行错误叶，各窗口均到限。完整 DAG 待验，下一处采样热点为 `pt_walk@61` 的到达片段汇合。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#访存请求长度的有限域枚举)

**2026-11-19 指令内具体候选汇合**。独立分支 `perf/consumer-no-split-20261119@53f44eb5`，E1、E2、E3、E5、E6 在 B64／B129 和递归／平铺均达 1 条，E4 保留 2 条 XFAIL。区域、有限域、全量 Sail 场景和 PMP=2 限定签收通过。待接到更新后的 `isarch` 复验，并处理 E4 的符号切片端点。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#具体消费者的指令内候选汇合)

**2026-11-19 无 SMT 长跑第三轮（已收尾，完整 DAG 未达）**。`isarch@4e0ad168`、原 IR、本机并行各 T32、PMP 64／可写 32。LOAD 到两小时还剩 765 项排队，保留 518 个未认证正常终态。STORE 在 105.42 秒清空队列，140 个终态和 332 条执行错误，缓存为 `partial`。两项 `retry_operand` 为 0，主要执行错误集中于 `sys/vmem.sail:88:14` 的符号量枚举。旧头 `eb34aa2a` 依指令中止，全部进程已退出。 [结果、同刻对照和证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-长跑最新缺省)

**2026-11-19 全符号 LOAD 有限域前缀**。全符号 LOAD 的有限域前缀索引已在独立分支 `perf/fd-prefix-20261119@138b8650` 交付。区域和有限域串行测试 282 项通过，PMP=2 同配置两输入语义签收通过。原 IR 本机 T32 十分钟仍有 15 个 `translateAddr@13` 在途，结束数为 0，完整 DAG 待验。采样中的下一批热点为进度及内存诊断的表达式大小统计、Z3 表达式化简。 [结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#全符号-load-的有限域前缀复用)

**2026-11-19 path merge 场景测试**。独立 Isla 分支 `test/merge-tighten-20261119@16d8c047` 已采用共同正常后继合一的口径。63 个场景，B64/B129 三种模式合计 262 PASS、68 XFAIL、48 TODO，入口退出 0。D4/D9 已合为相同全域守卫，D3 仍有三条。待补条件事件、初始化与错误终态等观测。[逐项清单与复现](../agents/path_merge_scenarios_20261119/review.md)

**2026-11-19 初始观察长窗复测（完成）**：三个初值的 LOAD／STORE 四臂共 24 项均完成 200／200 个有效 mutant，64／64 初始观察复用、初始 emu 重放 0、程序限时无截断、独立新分歧为 0。42 的 B1/B2/T 与初值 7 的 14 项以 `-r2` 补跑，均为 `success`、`execution_confirmed=true`；三初值只陈述数据，不作反馈优劣结论。[结果、任务及结构化数据](../agents/fuzz_strategy_20261112/exp/fuzz-loop/result-initobs-long.md)。

**2026-11-18 平铺合并第二轮（已收尾，未签收）**：任务分支76235a36，新配置及预算内循环支持、区域137/5忽略通过；12项PMP64短/中窗均124、真实循环仍死臂拒绝，PMP64提交0。两事件模式PMP2 judge各900秒无判定输出，不建议合入；14请求退出、OOM0、无在途。[完整结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第二轮)。

**2026-11-18 合并历史共享候选语义门（阻塞）**：共享实现及限定回归已完成，100秒LOAD末次RSS11.082→7.852GiB；PMP=2两输入judge在恢复3683路径后触96GiB scope OOM，0输出，尚无成对语义签收。按brief停止，8请求均退出，不合入。后续需先处理resident按路径／有界批次恢复判完释放，再复验原两输入；完整DAG／STORE／两小时目标仍开放。[结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#合并历史共享)。

**scheduler 指定节点（2026-11-16，代码已合入）**：父仓库 `a14ed548`，队列可选 `nodes`，非法修订拒绝并保留旧队列，无可用白名单节点时等待；相关74项通过。工作树／分支已删，不push；共享daemon未重启，下次重启才生效，本轮无重启待执行项。[交付记录](../agents/fuzz_strategy_20261112/exp/sched-nodepin/result.md)。

**2026-11-18 变异字段权重候选交付**：实现／限定验证完成，894个有效短测，默认保持；共同前缀未见覆盖优势，待Claude统一审查／合并。无在途、未提交。[结果](../agents/fuzz_strategy_20261112/exp/ablation/result-mutweights.md)。

**全符号平台实验（2026-11-15，执行中）**：按 fullsym-plat brief 在本机直接运行 V1 非对齐、V2 PMP、V3 组合、V4 CLINT 地址对齐的 LOAD/STORE；指定2542b1f5程序、T32、最多四项并发、120m/122m、scope内存保护。不改源码/IR/前态约束，不提交。计划与证据见 [实验目录](../agents/fuzz_strategy_20261112/exp/fullsym-plat/plan.md)。

**调度器会话节点分配（2026-11-19，独立分支已验收）**：会话名单热重载、队首与重试隔离、提交和状态入口通过本机全量回归（332 项）。[状态](../agents/scheduler_sessions_20261119/status.md)。
**第4块计时诊断（2026-11-15，已合入本地主线）**：Isla `isarch@2542b1f5`，父gitlink随本轮更新；最终只保留逐区域计时诊断，通用查询复用实验负收益已撤回。计时2项、诊断6项及诊断模块5项（有重叠）、fmt、独立target完整release通过。本轮无新的阻塞问题或源码修复，主线直接快进无冲突。区域外求解与区域内 `step_budget` 成本仍待后续优化；未宣称提速或全域等价。小证据已保存、计时工作树已删、消融及其他工作树保留，不push。此前第4块“未提交”为历史阶段说明。[合入与验证](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-4-result.md)。

**通用合并第3步（2026-11-14，已合入本地主线）**：Isla `isarch@4c3557c4`，父gitlink随本轮更新；111项定向测试、fmt、独立target的完整release构建通过。第3d冻结候选LOAD 2759.081秒／45.98分钟、STORE 1028.869秒／17.15分钟均complete，各3/3新代表judge通过；3a LOAD触发32GiB RSS保护、无DAG，基线STORE交叉judge25分钟未完成。不同节点不算纯版本加速比，历史第3b资源失败及第3c短预算未完成不代表当前阻塞。3e抽检与跨版本全域等价仍单列；原worktree及原二进制保留，不push。[合并与验证](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-merge-3-result.md)。

**新版33项复跑（2026-11-14起，被其他会话取消／验收未完成）**：4c3557c4／各线原IR；0通过、17失败、0超时、0未知；7中断、9未运行，0待终态。默认32GiB、内外120m；fflags仅移除新版拒绝的旧lazy_region_conditions，以r2补排。[逐项结果与证据](../agents/pathmerge_remote_20261110/newbin-4c3557c4-report.md)；剩余16项于22:31被其他会话reload CLI取消，是否恢复须澄清。

**第 2 块语义补验（2026-11-14，按限定判据通过）**：旧582/582份 corpus entry 被新DAG接纳且后态一致，新71/71类代表自认证及baseline反向认证通过。旧代表命中新78类，8类各承载64个具体更新位置；新导出的71类之外7类仍在DAG内并已认证。146条路径口径追加作废；不推广为全输入域／全符号等价。只读程序、全部退出、无Git提交。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-2b-result.md)。

**未确认项与VISG（2026-11-14，新daemon已提交）**：float18共18项已用append_queue追加常驻daemon，id为float18-CLAUSE-r1，timeout120m／T32／当前基线，初始queued18。标准command_task携带原glibc/atomic Z3，实际summary再验收；不动fflags/seg手工任务和占位。主确认314/347，旧R7不能并入，VISG未测。[证据](../agents/pathmerge_remote_20261110/unconfirmed-list.md)。

**第84轮合并复验（2026-11-13，已接纳）**：已在原语3779c1b2／模型bc5aa9a2上合入整数向量、DFS／诊断与一份WMVV通用乘法降宽，模型自有12ce9bba。30/30目标均≤7200秒完整，7组888旧输入全部接纳且后态一致；37任务正常结束，无执行错误／超时／未完成／遗漏。最长1473.662秒，最大采样RSS21.386GiB。已接纳本地CURRENT，主确认313→314/347，仅新增WMVVTYPE；原语资产／旧证据保留，未push、未改gitlink或提交继承dirty。本线全部退出、预约0、残留0。[报告](../agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**第84轮独立候选（2026-11-13，历史初次验收）**：第84轮15/15均在7200秒内完整完成，原16项含第83轮VVCMPTYPE已齐；最终错误／超时／未完成／遗漏均0。进位数据转换等价改写使6项以29.103–339.955秒／采样RSS1.443–3.621GiB完成，32GiB上限未提高；复用通用乘法降宽后最后4项完整。最长VVTYPE5754.406秒，最大采样RSS21.957GiB。当时累计313/347（本线新增15、并行线新增12），当时候选未并入；后续接纳见上条，未全347复测。本线全部退出、预约0、远端无残留；没有本机新isarch或scheduler源码修改。[报告](../agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**seg／整寄存器修复（2026-11-14，R24单代表在本机原次运行）**：R20两代表均自然2h未完成；R21 VSRE在4623.301秒实际SMT错误、error1。R21 load／R22 load／R23两项被共享control取消，均未满2h，不作性能判断、不重放。R24整寄存器直接坐标模型3825组关系、严格IR78.642秒、MRET8.165秒通过；仅新的VSRE已由daemon派到本机原次运行，旧4 VSRE后态仍待检查。预算不变，无新九项PASS。[报告](../agents/pathmerge_remote_20261110/seg-fix-results.md)。

**LOAD / STORE 缓存 v2（2026-11-12，按 brief 停止，待 Rust 入口）**：六程序帮助核查与两次有效 CLI 负例完成；R9／最新原语 deps 支持双格式缓存且读取分支跳过探索，但只能带已有 corpus 进入 fuzz，没有从缓存独立枚举初始 corpus 的入口。需要改 Rust，按禁止自行实施的条件停止；LOAD/STORE、类身份集合、judge、远端加载均未测。见 [报告与最小实现方案](../agents/fuzz_strategy_20261112/exp/cache-v2/result.md)。

**LOAD / STORE 路径缓存旧轮（2026-11-12，部分验证／需修身份）**：两份双格式快照各 148 路径／68 错误、partial；LOAD 本机／4090 的 12 个类身份与后态一致，STORE 现场／缓存均触发路径改变断言。未验证全类集合，未改 Rust；按原 brief 停止实施并交付最小方案。该轮沿用 campaign 的配置，不作为 v2 全符号验收。[报告](../agents/fuzz_strategy_20261112/exp/cache/result.md)。

**第83轮整数向量（2026-11-12，资源全停，已收尾）**：第83轮因4090可用内存19.922230GiB触20GiB底线全停，已收尾。VVCMPTYPE完成204条，累计286/347；4项RSS资源终止均独立接续，随后1项节点资源终止、1项取消、2项适配器提前终止、7项未派发。两项补跑尚未执行；新STOP保留。17项测试通过，50次terra完成；本批三节点isarch0、预约0、未确认旧attempt0。[报告](../agents/pathmerge_remote_20261110/round83-int-vector-results.md)。

**修复版 emu campaign（2026-11-12，指定预算完成）**：3f20ac89e、randfill release、明确 U/S 的 E2 副本、随机初值 42、class_cap=1。四场景各 1000 mutant：Sv39 LOAD/STORE、Sv48 LOAD 各 1000 agree；Sv48 STORE 998 agree、2 次 public-4090server 超时，独立本机重放 2/2 agree。正式分歧与 R-XS-001 均为 0，完整认证 4000/4000；冒烟各 50/50、单远端等价性 20/20。保留旧失败、取消与短时并发偏差；模型探索仍 partial，不宣称全域覆盖。不改 Isla 源码或 Git。见 [报告](../agents/rust_testcase_20261112/campaign-20261112/report.md) 与 [进度](../agents/rust_testcase_20261112/campaign-progress.md)。

**T3 Rust testcase 审查与移植完成（2026-11-28）。** 私有 Isla 提交 `3d40c6e6` 核对 20 份 testcase 金标准、256 份执行记录和 8 份取消记录。47 项定向测试、release 与本机和 4090 各 5 份复放通过，待主线合入。 [审查及移植报告](../agents/rust_testcase_20261112/report-review-port.md)

**T3 随机填值（2026-11-29）。** 私有候选 `d094a531` 已将样本导出接入 `--witness-randomization`。Sv39 STORE 1/1 通过 judge，同种子样本语义字段一致，待主线审查。 [拆分与移植报告](../agents/rust_testcase_20261112/result-randfill-split.md)

**Verilator 翻译并行测速（2026-11-12，进行中）**：默认／16／32 单组串行测速，输出隔离于 `difftest-xiangshan/work/vtest/`；主构建保留，不运行 make。选择实测更快的 16／32 并保存本地补丁。[计划](../agents/verilate_jobs_20261112/plan.md)、[状态](../agents/verilate_jobs_20261112/status.md)。

**通用原语步骤3–4（2026-11-12，已收尾／待局部接纳）**：七目标完整、KF1仍32GiB未完成；919库／241顶层及附带测试、15项旧回归、888旧样本全部接纳且后态一致。仅保留lookup／prefix，额外引擎实验撤回；旧VSM4K1808.491秒日志停写保护取消，未完成，非2h超时。未合入，常驻关闭，步骤5未做。[逐项用时与证据](../agents/pathmerge_remote_20261110/primitive-impl-results.md)。

**scheduler 网络恢复（2026-11-12，Claude已应用根仓）**：用户确认已应用抗波动补丁并148项测试通过；本轮核对根代码与nodes.conf已包含resilience默认机制。旧交付报告“未替换”适用于交付时；第83轮直接使用根实现及默认参数，不叠加旧外层重试，不宣称本会话重新跑过148项。[交付报告](../agents/pathmerge_remote_20261110/scheduler-resilience-report.md)。

**seg／整寄存器超时诊断（2026-11-12，诊断完成）**：九项历史最后为第75轮1145秒；冻结round9＋atomic／同IR配置，四代表各1800秒，均外限退出。VLX已定位实际SMT错误及失败查询，其他代表定位PMA合并障碍与部分推演慢SMT；无内存触线，不作2h通过。27次terra调用、26完成、1次基础设施超时，最终复核成功，后台退出。五项未独立测round9。未改生产或主队列。[报告](../agents/pathmerge_remote_20261110/seg-diagnosis-report.md)。

**第82轮整数向量（2026-11-12，资源全停）**：VVMTYPE运行3470.241秒、采样RSS32.023502GiB越过32GiB保护；VVTYPE运行3472.923秒后随全停取消、峰值13.499413GiB，14未派发。0完成、0外限超时，累计仍285/347。两项执行error_count0，VVTYPE在vext_utils_insts.sail636行有60.087945秒REGION_SMT_REJECT，不是整项错误或停止原因；3条嵌套拒绝不按3次查询计数。预检重试可选默认0，本轮显式2，10项测试通过，实际预检失败／重试0；另2项慢位置汇总测试通过。13次terra完成，driver／守护退出、本轮三节点isarch0、预约0，新STOP保留。冻结round9＋atomic／同IR配置／default／path-merging／T32／外限7200均不变。[结果及证据](../agents/pathmerge_remote_20261110/round82-int-vector-results.md)。

**第81轮整数向量（2026-11-12，基础设施全停）**：VXTYPE完整finished／680条、1495.547秒、采样峰值13.857GiB，确认增至285/347。随后VVMTYPE在preston的owner预检20秒未回应，controller125、requests/jobs均0，已确认未启动；按基础设施故障全停，VVTYPE运行1526.021秒后取消、峰值11.802GiB，14未派发。0外限超时，两个已求解项无SMT超时位置。单项执行隔离用现有单元素batch／独立run，scheduler默认不改，6项测试含运行中错误后接续通过；7次terra完成、driver／守护退出、本轮三节点isarch0、预约0，新STOP保留。停止后握手0.249秒成功，不掩盖当时故障，也未自动重跑。[逐项结果与未启动审计](../agents/pathmerge_remote_20261110/round81-int-vector-results.md)。

**通用原语步骤0–2（2026-11-12，限定验收完成／待Claude合入）**：模型e1e4f089＋d91d5ca3，新严格IR；四目标完整完成（4／34／6／7条），888旧样本全接纳且后态一致，库914／顶层补IR后241、MRET4通过。主22项完成，额外VAESKF1新旧round9同机均触32GiB取消，不计确认；未全量回归、未推送或切换主基线。[结果与等价范围](../agents/pathmerge_remote_20261110/primitive-impl-results.md)。

**第80轮整数向量（2026-11-12，已全停）**：18项精确白名单、冻结round9＋atomic／同IR配置／default／T32／外限7200，仅4090与preston。WMVVTYPE在4090运行76.165秒，vext_arith_insts.sail1912:51–1912:90的CheckSatAssuming报6条内部60秒超时，最长61.155秒；按新真实错误全停。VXMTYPE运行79.473秒后取消，14等待取消、2未派发；0完成、0外限超时，确认仍284/347。driver／守护退出、预约0、本轮三节点isarch0，新STOP保留。第79轮正常退出后才归档旧STOP，未改其目录／监控。两次terra与采样见monitor-20261112b.log；未取得活动maps，退出后loader与缓存依赖已核对。[逐项结果](../agents/pathmerge_remote_20261110/round80-int-vector-results.md)；[方案](../agents/pathmerge_remote_20261110/round80-int-vector-plan.md)。

**三节点 path merge 实测（2026-11-12，第79轮探针收尾）**：主确认284/347不变；冻结round9＋atomic、单次600秒／外限7200秒，两项均未完成。RFWVVTYPE本机纯外限124、总7216.554秒、RSS107.07GiB、无600秒记录；VFUNARY1在4090运行1909.141秒后600秒SMT错误，6条记录最长601.807秒，全在fdext_regs.sail523，RSS15.52GiB。21周期常驻监控完成，无内存／OOM触线，主文件保护期内未动；之后第80轮由另一会话接续。参数不推广到主队列。[完整结果](../agents/pathmerge_remote_20261110/round79-smt-timeout-probe.md)。

# TODOs — 当前协作状态

**WMVVTYPE 专线（原专线验收完成，已随第84轮合并接纳）**：通用乘法降宽原在4090完整117.351秒／60条，906库测试通过；已去重合入原语基线，合并版preston复验39.939秒／60条完整且默认SMT60秒不变，主确认新增1至314/347。原专线与冻结R9证据保留，本轮没有重跑906库。[专线报告](../agents/pathmerge_remote_20261110/wmvv-results.md)；[合并结果](../agents/pathmerge_remote_20261110/round84-int-vector-results.md)。

**isarch 方案 B 整合（2026-11-09，候选已实施／限定实测通过，原分支收尾阻塞）**：Python 153/210、path_merging 6、executor 396/5 ignored、原生 fuzz 20/20 认证及 20 次变异均退出 0。原 Git 元数据只读，候选已保存，原分支未清理。[状态](../agents/isarch_integration/status.md)。

**两分支合并前审查（2026-11-10）**：loop-region-merge 与 isarch-quick-failures 限相对 `daf61c04` 审查及当轮修复完成；带修复后可合并，无新增失败，顶层仍有原有缺 IR 七项失败；合并树待验证。[状态](../agents/isla_premerge_review_20261110/status.md)。

**路径合并与缓存实测（2026-11-10，主轮运行／第二轮等待）**：只测名单 221 项，双并发、T32/2h、无限制预算；主轮 PID 2128518 保持运行。新增独立第二轮：环境错误按原 tactic 补跑，指定 Poison 错误改 default；等待主轮完全收尾后再启动，其他错误／partial／超时不补跑。当前候选四项，名单随主轮更新；五项规则测试通过，最终汇总合并两轮。[状态](../agents/pathmerge_cache_all_clauses_20261110/status.md)。

**执行帧 CoW（2026-11-09，候选完成／主线快进待执行）**：独立 feature 提交7885b24d基于849900a6，新增纯读取契约和默认深拷贝保护，适配现行路径合并。frame6、trace执行器498/5忽略、数组内存34及axiomatic检查通过；真实预检和隔离快进／重复执行通过。原.git只读，主线仍849900a6；未推送或移动gitlink，无性能PASS。[交付与执行入口](../agents/cow_local_frame_20261109/status.md)。

**MMU 实验关停归档（2026-11-09，完成）**：按用户决策，现行路径合并已解决关注场景的路径规模问题，fuzz保留更大探索空间，停止旧预算调优。归档只留Markdown和处理后JSON/CSV；清理旧运行目录44393文件、169658699字节，仅留报告入口。历史超时计数仍为下界，36例后处理不算语义接纳证明。[最终报告](../agents/mmu_symbolic_experiment/final-report.md)。

**三仓及各工作树暂存区外文件审计与清理（2026-11-09，完成）**：审查 52 个实际 Git 工作目录，按内容语义比对保留分支（runner 的 isarch/float/memory、Sail-RISC-V 的 isarch/fix/zvksha2-sew-assert/model-fix-vd-nf、Isla 的 isarch/feat/linearize-tri-strategy-grafted/feat/witness-randomization）。恢复 79 份未暂存工作文件到各自索引版本，安全删除 4,538 个确认无用的旧副本、编译缓存与字节码（无沙箱阻挡）。Sail-RISC-V 主区旧浮点副本已清除；Isla 历史浮点审查树、旧内存修复树及诊断源码树均已干净；独有的 COW、MMU 采样预算、semantic-mutation 实现及历史证据文档保留。两个功能工作区残留的 10 个已暂存 IR 文件亦已 unstage 并清除。全程未运行测试、未计算或生成哈希，备份快照完好。[完整审计及清单](../临时工作树（已不保证存在）)、[专题状态](../agents/unstaged_cleanup_20261109/status.md)。

**Isla Git 历史大体积 IR 永久清除与远端同步（2026-11-09，完成）**：按用户要求，使用 `git-filter-repo` 将 `rv32d.ir`、`rv64d.ir` 及 `ir/rv64d_v*.ir` 从 Isla 仓库历史（`isarch`、`feat/linearize-tri-strategy-grafted`、`feat/witness-randomization` 及 tag `allai`）中彻底抹除，upstream `master` 保持原 SHA `b898a55d` 不变。仓库打包体积由 101MB 缩减至 29MB，已强制推送到 GitHub 远端；isla-runner 主仓库 `isarch` 分支子模块 gitlink 已同步更新至新 SHA `849900a6` 并推送到远端。[专题状态](../agents/push_index_cleanup_20261109/status.md)。

**Sv39 局部线性化与笛卡尔积后处理 A/B 对照（2026-11-03，完成／实测限定验证）**：在 临时工作树（已不保证存在） 下对齐单线程 60s 硬时限负载完成三组实测。基线 179 路径（123 废弃 Fault）、89,017 次 Z3 查询、46.33s SMT 耗时；局部线性化（压平 PTE 两检查）后路径降至 105（降 41.3%）、Z3 查询降至 36,314（降 59.2%），并穿透至 1GiB/2MiB/4KiB 全部 3 级结构模板，但因权限和更新分支存在仍超时；基于模板的笛卡尔积后处理在 70.36ms 内批量解出 36 个微架构用例（0.452ms/例），100% 通过 Sv39 合法性核对。确立了“控制流骨架探索 + 数据流笛卡尔积扩增”的提效依据与边界。[报告](../临时工作树（已不保证存在）)、[状态](../agents/localized_path_merge_review/status.md)。 **2026-11-05 修订**：其中“100%通过Sv39合法性核对”依据手写小公式与写死模板，不能证明合法，现为待复验；新设计见[后处理展开方案](../agents/localized_path_merge_review/plan.md)。


**Isla通用分支设计解读与组合对照（2026-10-24，完成／只读核查）**：refactor/general-support与fix/general-review均为09fe582；相对7b7337b的14提交／19文件已沿执行、编码、物化、域约束和错误链路解释。原工作区对已解决fix＋float候选仍986同／15异／新增14，差异主要为复审修复、联合编码及五IR修复，无缺失；未合并或重跑功能测试。[详细说明](../agents/general_support_review/design-comparison-20261024.md)。

**Sail-RISC-V旧分类分支清理（2026-10-24，完成）**：按用户要求删除本地feat/sail-riscv-by-category-20261019；工作树保留为detached 3ea3cbaf，两条20261022模型分类分支保留，未删除文件或操作远端。[记录](../agents/sail_riscv_commit_review/status.md)。

**微架构反馈量与创新性（2026-10-23，文献讨论）**：核实 DRVFuzz 2026 的有序语义转移并补充压力、事件路径、数据传播与双执行反馈；提出语义条件下的实际事件关系、来源和向量子事务等候选，区分已有 DV 方法与待查新贡献。仅新增研究文档，无实现／新实验；下一步讨论指标与 DUT 可观测性。[专题](../agents/semantic_mutation_fuzzing/microarchitecture-feedback.md)、[来源](../agents/semantic_mutation_fuzzing/microarchitecture-feedback-sources.json)、[状态](../agents/semantic_mutation_fuzzing/status.md)。

**Isla反馈覆盖率知识准备（2026-10-22，文献整理完成）**：按用户当前要求先学习2025–2026 CPU／软件fuzzing如何选反馈，再谈本地CPU工具的指标；当前不继续实现／实验。已核实结构／数据／语义／目标反馈与不同调度作用，补读FuSS全文并比较其与SysFuSS／S²F／ColorGo的求解闭环，区分观测反馈、奖励、判错和评测。下条pilot保留历史适用范围。[系统综述](../agents/semantic_mutation_fuzzing/coverage-feedback-review.md)、[来源](../agents/semantic_mutation_fuzzing/coverage-feedback-sources.json)、[当前状态](../agents/semantic_mutation_fuzzing/status.md)。

**Isla 语义约束变异（2026-10-22，实验设计完成／生成侧 pilot）**：对照 2025–2026 工作并建立 E0–E7 独立对照。既有随机化2fefa72上两个目标开关各三次，共12次退出0／168条记录；vl并集5→13、1→8，中位命令耗时约+10.11%／+6.43%。仅为生成侧取值多样性观察：旧导出字段随开关变化，VSETIVLI覆盖旧vl；无新增DUT／RTL覆盖／检错PASS。新变异器与反馈闭环尚未实现，下一步选完整可重放访存种子、补E0负对照。[实验矩阵](../agents/semantic_mutation_fuzzing/experiments.md)、[结果及限制](../agents/semantic_mutation_fuzzing/pilot-results.md)、[状态](../agents/semantic_mutation_fuzzing/status.md)。

**Sail-RISC-V双议题按model重组（2026-10-22，完成／限定验证）**：共同基线4f2ac293；内存分支1fa93117含2提交，通用＋浮点分支18389a89先4通用后10浮点，通用边界0de6edd1。每提交含model文件，配套151路径保留，后者末端tree等于3ea3cbaf；最终32次精确普通／SYMBOLIC严格检查均通过。两新worktree干净、未push；原工作区／索引字节／旧分支／父gitlink与根仓float/memory指针保持。未生成IR或新增数值／C++／硬件验收。[交付与提交索引](../agents/sail_riscv_commit_review/topics-20261022.md)。

**Sail-RISC-V分支引用清理（2026-10-21，完成）**：按用户要求删除本地feat/sail-riscv-review-20261016与同名-readable分支、本地跟踪引用origin/fix/zfa-bf16-assembly；追加授权后也删除GitHub分支fix/zfa-bf16-assembly，push及远端不存在核对均退出0。原split工作树保留为detached cfde70ec，功能归组分支3ea3cbaf及原暂存改动不变。历史交付记录保留。[状态与核账](../agents/sail_riscv_commit_review/status.md)。

**根仓双议题版本与Sail-RISC-V独审（2026-10-21，完成／限定验证）**：float@3bb9e8d固定Isla be1296b＋模型候选3ea3cbaf并保存独审，memory@8b24dc8固定47ac90c＋4f2ac293，独立工作树均干净。两套manifest/gitlink/checkout/origin/IR哈希及初始化核对通过，原工作区保留；TLS查询失败、未push、无联合功能验收。独立subagent确认工具链P1和三个测试入口P2，未发现新确证数值／最终状态回归；18个普通C++算术包装704880调用一致（含重复），不外推其余包装或SYMBOLIC。[版本入口](topic-versions.md)、[实施与证据](../agents/branch_merge_review/status.md)、[独立审阅](../agents/sail_riscv_commit_review/independent-review-20261021.md)。

**分支与合并选择核查（2026-10-21，调查完成／未实施合并）**：定位Isla内存47ac90c、仅浮点be1296b、通用09fe582与随机化2fefa72；原7b7337b仍有24个dirty路径。Sail-RISC-V三条拆分链最终tree相同，仅较原索引少12pyc。确认detached cf128bb仅合浮点，通用＋浮点54fb4e8e仍待提交；7组文本合并试算已列冲突。建议按职责整合、保留可选项，未运行功能测试或移动分支，远端TLS查询失败。[报告与选择](../agents/branch_merge_review/report.md)。

**Sail-RISC-V 按功能重组提交（2026-10-19，完成／限定验证）**：`feat/sail-riscv-by-category-20261019@3ea3cbaf`，独立工作树 临时工作树（已不保证存在）；准确基线4f2ac293，11个模型功能＋1个忽略规则提交。最终完整tree等于755fea6e，151路径保留；22次精确中间树双模式严格类型检查通过，原两个工作树/旧分支/索引/gitlink保持，新worktree干净、未push。本轮未生成IR或验数值/C++/硬件。[交付与证据](../agents/sail_riscv_commit_review/commits-by-category-20261019.md)。

**FLI/BF16 上游修复PR（2026-10-18，已发布／待审阅）**：[riscv/sail-riscv #2030](https://github.com/riscv/sail-riscv/pull/2030)，`fbacdfff`，e5acebb0基线1提交/5文件。Sail0.20.3全模型严格检查、定向C/C++与104文本/LLVM编码、32往返、GNU12项及格式/拼写通过，DCO通过；未验完整CMake/CTest/其他CI，原子仓和gitlink保留。[记录](../agents/sail_riscv_commit_review/pr-1a135b24-20261018.md)。

**1a135b24 上游核查（2026-10-18，完成／问题仍在）**：官方最新master `e5acebb0`（0.16）仍有FLI常量索引文本和四条BF16分隔错误；抽取实际映射104条被LLVM全部拒绝，临时模型补丁后104文本/编码及32往返通过；GNU另确认FLI静默错码。检索未见专门修复，#1008为相关通用议题；未发布issue，原子仓/索引/gitlink保留。[证据与建议](../agents/sail_riscv_commit_review/upstream-1a135b24-20261018.md)。

**FLI小常量可读性复核（2026-10-18，完成／限定PASS）**：四个长小数的精确值核对正确；普通/科学计数/十六进制浮点形式在GNU as2.45.50及LLVM MC22.1.8下共24次FLI.S汇编编码一致，`0x1p-16` 等写法可读且可用。未改生产映射或验H/D。[证据](../agents/sail_riscv_commit_review/fli-syntax-20261017.md#2026-10-18-四个小常量的可读写法)。

**FLI GNU/LLVM语法复核（2026-10-17，完成／限定PASS）**：官方文档/源码及15次独立汇编确认，GNU as2.45.50/2.46与GCC14.2接受 `fli.s f0, 0x10`，但按16.0生成索引25，LLVM MC/Clang22.1.8拒绝；正确1.0文本在全部工具保留索引16。未改变模型/IR/索引/gitlink或运行硬件。[证据](../agents/sail_riscv_commit_review/fli-syntax-20261017.md)。

**Sail-RISC-V 合并价值说明（2026-10-16，审阅完成）**：按指定起点1a135b24至cfde70ec共22个实际提交，逐项说明价值、依赖及接纳条件；优先正确性修复，共用后端和大范围lane优化需补精确验证。确认d59577a0兼含widening reduction SEW8合法域修复。无新功能测试、未合并或改变源码/索引/gitlink。[逐提交建议](../agents/sail_riscv_commit_review/merge-value-20261016.md)。

**Sail-RISC-V 分批提交（2026-10-16，已完成／限定验证）**：临时工作树（已不保证存在）、`feat/sail-riscv-review-20261016@cfde70ec`新增23个单功能提交；163件完整复制、151件非缓存入库、12pyc保留本地。最终tree与原索引排除pyc后一致，原HEAD/分支/索引字节/补丁/文件及父gitlink保留，新worktree干净、未push。42次逐层双模式类型检查、汇编104/FLI32、flags方程、完整C++、BF16两项CTest、共享类型/AMO及move14通过；旧vector helper构造器失败，其他旧fixture/workaround/工具链边界仍在，未验全量或每层C++。[实际提交与完整文件索引](../agents/sail_riscv_commit_review/commits-20261016.md)。

**Sail-RISC-V 逐文件说明（2026-10-15，调查完成／未提交）**：当前HEAD/gitlink与163路径暂存补丁哈希均与10-14审阅一致；14个建议commit的逐文件说明覆盖151个非缓存路径，另列12个pyc排除项，并给出共享文件的函数/hunk边界。本轮未重跑功能验证，未改子模块源码/索引或实际拆分。[完整清单](../agents/sail_riscv_commit_review/file-details.md)。

**Sail-RISC-V 分批提交审阅（2026-10-14，调查完成／待用户判断）**：`feat/isla-workarounds@4f2ac293` 的163个暂存文件整理为14个建议单元，区分公共Bool接口、小修复、共用浮点后端和向量改写；未stage/unstage/commit或改生产源码。当前汇编104文本/编码及32FLI往返通过，4项lane源码检查通过；旧合法性fixture/纯比较恢复失败、minmax检查器过时，workaround坐标与空白检查失败；12个暂存pyc建议排除。完整后端还依赖仓库外Sail编译器补丁，精确中间候选及全模型未复验。[方案、文件映射与检查](../agents/sail_riscv_commit_review/report.md)。

**两分支试合并核对（2026-10-08，完成／意图一致）**：`feat/float-only-20261008@be1296b`＋`refactor/general-support-20261007@09fe582` 的合并候选相对原isla最终内容986同／15异／新增14，含通用与IR后续修复；两处冲突已在隔离目录解决。用户澄清等价指代码意图／预期效果，允许bug fix，按此口径一致；前轮否定仅限文件树／精确行为。另已按用户要求创建干净detached基线工作树临时工作树（已不保证存在）@7b7337b`，原工作区保留。候选93库＋25bin、浮点10、集成15、默认编译／fmt通过；原HEAD／索引／两层补丁／1001源码保留，未提交或移动生产分支，未make／全量／硬件。[核对记录](../agents/float_support_review/merge-check-20261008.md)。

**通用复审第二轮修复（2026-10-08，已接入／限定PASS）**：`refactor/general-support-20261007@09fe582`，40b2a48／83cd0dd／09fe582均为`fix(scope): 中文说明`，修复复审三P1及一P2。精确89＋25、组合93＋25及持久集成／默认编译／fmt通过；两种版本V128/V256的VSETIVLI各12gen、MRET4／ITYPE32／SRET6。原isla HEAD／索引／24文件不变，浮点剩余保留，未push／全量／硬件／整体性能验收。[交付与证据](../agents/general_support_review/fix2-20261008.md)。

**仅浮点修复（2026-10-08，已提交／限定PASS）**：`feat/float-only-20261008@be1296b`，`5ceb3ad`＋`be1296b`均为`fix(scope): 中文说明`。补齐4旧IR helper、修复5IR快速FPR状态，保留RV32 SD31及历史v512实际256。1615helper、180状态＋20guard、原定向/legacy及4组make通过，旧V256 FLEQ.S0→16gen，独审通过。原isla HEAD／索引／两层补丁不变，未push／全77／硬件。[交付](../agents/float_only_review/fix.md)。

**通用分支最新复审（2026-10-08，完成／发现回归）**：`4b141eb` 对 `7b7337b`，主审与独立 gpt-6-astra high 确认三组 P1（MixedBits 访存／具化消费者、选模后编码拒绝丢失合法见证）及一组 P2（assert 转换与 mapping 默认拒绝）。新增 5＋1 探针基线通过、当前失败；同 IR V128/V256 VSETIVLI 各 12→0 gen／退出0，VS 非零诊断恢复12；原定向与 MRET 仍通过。整体未验收，不改生产代码／分支，待修复后复验。[报告](../agents/general_support_review/rereview-20261008.md)。

**仅浮点分支复审（2026-10-08，完成／发现新增P1）**：`d04883b` 删除全局分派但4份自带IR未迁移，helper对照基线4过／分支4败；公共旧IR入口退出0但0gen。d012继承FPR Dirty缺陷；327例／67helper数值及BF16无活动元素修复通过。旧限定PASS不覆盖这些缺口；未改生产代码。[报告](../agents/float_only_review/report.md)。



**仅浮点分支（2026-10-08，已完成／限定PASS）**：feat/float-only-20261008从7b7337b直接新增28f626a至d04883b六提交，无通用提交/未提交层，工作树干净。浮点10、legacy35、Target23、库68＋bin25及MRET4/BF16 39 gen通过；基线既有x0失败单列跳过。原isla保持不变。[记录](../agents/float_support_review/float-only-20261008.md)。

**通用审查修复（2026-10-08，已接入／限定PASS）**：`refactor/general-support-20261007@4b141eb`，三个 `fix(scope): 中文说明` 修复 MixedBits 消费者、宽值物化及 MPP 字段域；保留 Sail reset 的 MPP=0 例外。精确 81＋25、组合 85＋25、持久集成 8＋2＋3及定向/默认编译/fmt通过，精确与组合 V128/V256 MRET 四组各退出0、4 gen。独审通过，原工作树和通用浮点剩余保留，未push/全量/硬件。[交付与证据](../agents/general_support_review/fix.md)。


**浮点专用提交整理（2026-10-07，已完成／限定PASS）**：新工作树isla-float-20261007在2792afd上新增bc7bc59至2d46ce7六类提交，工作树干净；浮点10、legacy35、Target35、库83＋bin25及MRET4/BF16 39 gen通过。仅runner增加MixedBits兼容修正，原两工作树不变，已知通用回归未修；详见float-split-20261007记录。

**通用分支独立审查（2026-10-07，完成／发现回归）**：受审 `2792afd` 相对 `7b7337b`，主审与独立 gpt-6-astra high 一致确认两个 P1：MixedBits 拼接后消费者 Type；同一 V256 IR 的 MRET 基线 4 gen→分支 0 gen，退出仍为 0。另有 MPP 能力域遗漏。定向回归通过，但不能据此验收分支；缓存局部 Z3 调用 20,000→1，未证整体提速；全库两版均受旧 enum sort 重名阻断。无生产修改/提交。[报告与证据](../agents/general_support_review/report.md)。


**通用提交按类型重做（2026-10-07，已完成）**：4089545已替换为416b94f至2792afd的8类提交，各层定向测试通过；最终tree一致，原工作区及浮点剩余不变。工作树/分支沿用，未push；详见通用归并记录接续节。

**通用修改归并（2026-10-07，已完成）**：在临时工作树（已不保证存在）新分支已带入全部Isla改动，`4089545`一个commit收纳通用部分；浮点剩余未暂存，原工作区保留。精确候选定向测试及候选/完整组合MRET通过。[范围与验证](../agents/float_support_review/general-split-20261007.md)。

**局部结构修整（2026-10-07，已完成）**：四文件内联单调用逻辑、移除空转发、调整对象归属并恢复match布局；基线82、修改后82库＋25bin＋10浮点、默认编译/fmt及MRET通过。原索引和注释保留，未提交。[计划与验证](../agents/float_support_review/local-structure-20261007.md)。

**worker panic独立提交（2026-10-06）**：`7b7337b`，候选有界panic/执行器回归和编译/fmt通过；其他暂存及工作区内容保持，未push。[记录](../agents/float_support_review/solve-process-commit-20261006.md#接续worker-panic-记账独立提交)。

**smtperf测试独立提交（2026-10-06）**：`d9f0fe0`单文件+3/-1；两种feature各4/4、fmt通过，无生产逻辑变化，其他暂存/未暂存保留，未push。[记录](../agents/float_support_review/solve-process-commit-20261006.md#接续通用-smtperf-测试修正独立提交)。

**solve进程管理独立提交（2026-10-06，已完成）**：`1eddd68`提交四个脚本中的监督/清理及测试；候选12项、工作区MRET通过。浮点入口仍暂存，其余修改与原分层不变，未push。[计划和验证](../agents/float_support_review/solve-process-commit-20261006.md)。

**轨迹临时分支清理（2026-10-06）**：已按确认名单删除5个临时分支、移除两个trace worktree并清理3个失效登记；保留两个回退点和其他功能分支，运行输出已备份。主HEAD、暂存区及未提交文件核验不变。[记录](../agents/float_support_review/trace-composition-20261006.md#临时分支清理2026-10-06完成)。

**FLOAT-01 itrace数据归属（2026-10-06，限定PASS）**：重做两提交为 `69cf43a`＋`a9884b2`，恢复itrace::ItracePerInstr及itrace_records，通用接口保留trace命名；61/62项定向、fmt和MRET通过，原暂存两层补丁不变。未全量复验、未push。[记录](../agents/float_support_review/trace-composition-20261006.md#itrace-数据归属修正并重做两提交2026-10-06完成)。

**FLOAT-01 提交重做（2026-10-06）**：按要求将平级修正合入轨迹提交，当前 `9da2eaa`＋独立writer `48619f2`，替代旧三提交；最终tree不变，原验证适用，第一提交61项定向通过，暂存区/未提交文件不变，未push。[记录](../agents/float_support_review/trace-composition-20261006.md#按原提交重做2026-10-06完成)。

**FLOAT-01 tracetool平级结构（2026-10-06，限定PASS）**：`4a84366` 已迁回，itrace/ftrace/btrace平级，公共状态、writer和共享序列独立。三层定向、CLI、MRET同层输出对照通过；原暂存/未暂存分层保持。未push、未跑全量。[证据](../agents/float_support_review/trace-composition-20261006.md#tracetool-平级归属修正2026-10-06完成)。

**FLOAT-01 轨迹组合重组（2026-10-06，已迁回／限定PASS）**：`9d8b915`主轨迹＋`c1d6bc6`独立writer，替代旧三提交；静态清单、实际分支、签名及生成结果在精确和完整同层MRET对照一致，三层定向测试通过。原暂存/未暂存改动保留，备份分支和worktree保留；未push、未跑全量。[实施与验证](../agents/float_support_review/trace-composition-20261006.md)。


**catalog CLI（2026-10-05，已提交）**：`d21ad62` 新增 `--no-itrace-catalog`，默认行为不变；精确候选与工作区CLI开关对照、定向/编译/fmt及工作区MRET通过，未push；[计划与证据](../agents/float_support_review/catalog-boundary-20261005.md)。

**FLOAT-01 itrace 容量比较（2026-10-05）**：`64f74f3` amend 为 `5c376fb`，ChunkCapacity重载比较、默认Unlimited，可配置Limited(256)。两配置定向/编译/fmt及精确候选MRET通过，原暂存/未暂存补丁不变。[记录](../agents/float_support_review/catalog-boundary-20261005.md#容量类型与比较运算符-amend2026-10-05完成)。


**FLOAT-01 itrace 独立提交（2026-10-05）**：`64f74f3` 在 `ef4ea1d` 后单独提交共享前缀和writer唤醒，itrace.rs无剩余差异。精确候选定向/编译/fmt通过，完整工作区MRET退出0、4 gen；其他未提交改动保留，未跑全量、未push。[详细记录](../agents/float_support_review/catalog-boundary-20261005.md#后续两项-itrace-改动独立提交2026-10-05)。


**FLOAT-01 catalog 边界收缩（2026-10-05，限定 PASS）**：已amend为`ef4ea1d`，三文件仅含catalog/实际边/路径签名及显式输出模式；Vec/切片恢复，前缀共享与浮点使用的采样/frame接口移至暂存层，原其他修改保持。三层测试64＋24／82＋24／83＋24及executor/itrace/default/fmt通过；`make solve ALL=MRET THREADS=1 ITRACE=1`退出0，4 gen及trace观测与旧版一致。未跑全量；[详情](../agents/float_support_review/catalog-boundary-20261005.md)。

**FLOAT-01 catalog 局部修补（2026-10-03，限定 PASS）**：已 amend 为 `8545e7c`，exec.rs 相对父提交生产区仅 +13/-3，恢复原回调/排序/早退；撤销终态账本及case-id，仅保留catalog/实际边/共享前缀/路径签名关联。三层候选64＋24／82＋24／83＋24及定向检查通过，`make solve ALL=MRET THREADS=1 ITRACE=1` 退出0、4 gen。原浮点、IR、脚本和挂起修复继续保留未提交；未跑全量，旧schema证据不迁记。[详情](../agents/float_support_review/catalog-local-patch-20261003.md)。

**FLOAT-01 挂起修复（2026-09-30）**：原PID及父cargo已退出；异常完成记账/原panic传播、trace阻塞唤醒已修。红例10秒超时→修后通过，executor84/itrace72/isla库83及原挂起测试通过，每命令限时10秒；全isla-lib枚举重名失败、make solve未跑。未提交，保留原改动；[验证](../docs/RESULTS.md)。下条保留修前现场。

**FLOAT-01 挂起测试现场（2026-09-30）**：旧 catalog-minimal 候选 PID 1363231 约34小时未结束，trace writer 忙等占满一核；测试等待 pending=1，但 worker 已退出。异常完成记账漏洞与现场一致，原始 panic 待恢复；本次非 PASS。未改代码/杀进程；下一步补有界 panic 回归并修生命周期与阻塞唤醒，见 [状态](../agents/float_support_review/status.md)。

**MEM-COVER-01 T3b 最新 v3/v2 独立复验与上游发布（2026-09-30，限定 PASS）**：原 `case-007` 错位 `vsse32.v` 已最小化，**对齐**普通 RAM 也在最新 v3 `09453ff8` 停于目标 store 前；`--no-diff -C30000` 同样无进展，unit-stride 对照 GOOD TRAP。最新 v2 `e7bab53` 的对齐／错位 strided、unit 和 no-diff 四项均 GOOD TRAP。两名 agent 仅按[完整无附件 issue 正文](../agents/memsolve_branch_coverage/vsse32_issue/issue-body.md)独立构建/运行，核账见[findings](../agents/findings.md)。用户审核后已发布 [XiangShan #6655](https://github.com/OpenXiangShan/XiangShan/issues/6655)；线上正文一致，无附件、无模板标签（当前账号无加标签权限）。未证明独立 RTL 根因。此前“错位”为原发现地址，非现行必要触发条件；旧 `case-004` 仍与 #5279 同类，不计原创。

**MEM-COVER-01 T3b 原载体与 GitHub 去重（2026-09-30，限定复核）**：`case-007` 的错位 `vsse32.v` 确在目标 store 前停止提交，无 DiffTest 跑至 30000 周期仍冻结；普通 RAM 条件下未找到同条件上游报告，暂列新症状候选，独立根因待对齐对照／波形。`case-004` 的错位 `vse32.v` 已提交但首个读回仍为 `0xa5`，与既有 XiangShan #5279 同类，不计独立原创 bug；真实 RAM 写效与读转发机制未拆分。E 线草稿的 `vse32` 目标 PC 有误，须修订。[详细核账](../agents/findings.md)、[议题摘要](../agents/memsolve_branch_coverage/status.md)。

**FLOAT-01 73df 标量 `execute` arm 限定核账（2026-09-30）**：51 个 clause 的 `execute` 本体共 242 个词法 arm，51 份完整 trace 观察到 228；其余 14 个是固定 RV64／FLEN64 下不可达的 `xlen`／`flen` 断言失败臂。共享 helper、译码 guard、短路因素和 ITE 数值选择尚无同版完整可达分母，不能据此声称源码 branch 全闭合；[口径与证据](../agents/findings.md)。

**FLOAT-01 catalog观测范围收缩（2026-09-29）**：已amend为 `323021b`，只纳入catalog及关联信息；恢复原错误退出/trace策略，summary.complete只报告，保留8早退/1次最终SMT查询及原注释。精确64＋24、暂存82＋24、完整工作区83＋24及默认定向/编译/fmt通过（过滤已知x0失败），未跑全量solve/重放。原27文件暂存及exec.rs未暂存浮点层保留；[现行证据](../agents/float_support_review/catalog-commit-review-20260929.md#catalog限于观测信息2026-09-29)。31523ab及更早catalog记录为历史。

**FLOAT-01 XiangShan GitHub 浮点 issue 清单（2026-09-29，逐条核完）**：`OpenXiangShan/XiangShan` 全 898 条 issue 标题／正文和公开时间线均已读取；37 条时间线第二页补齐。四名 Sol＋主 agent 按 180/180/180/180/178 分批逐条判断，898/898 编号、顺序、评论数机器核对通过。[表格文件](../agents/float_support_review/xiangshan-github-float-issues.md)现列 27 条直接相关 XiangShan 浮点报告（12 open／15 closed）、17 条重复／参考模型／无效等相关报告及 7 条性能／FP 代码配置／构建交集；新识别 #2890 的 `vfmacc.vf` 工作负载、#3735 的 FP 调度参数笔误、#4980 的 MMIO `fld` DiffTest 同步，#6410 的 FP 泛化推论另列未证。关闭不自动等于本地修复；未运行硬件。[逐项总账](../agents/float_support_review/github-issue-audit/summary.json) SHA `491c2e30…af5cbb`、[快照](../agents/float_support_review/github-issues-all-20260929.json) SHA `b6af07e4…0c15e`、[完整公开时间线](../agents/float_support_review/github-issue-details-20260929.json) SHA `af17f7dc…990e29`。

**FLOAT-01 77 项直接入口完整 trace 基线（2026-09-29，整组未通过）**：隔离 `e893` IR／`196809a4` 运行器、无抽样、`make solve-fd-nonmem` `-j4`／300-270-30秒／ITRACE 已完成全 77 项启动退出：51 标量＋4 向量自然完成，55 份完整 JSON／1432 `gen`，22 向量外限 124 且无最终 JSON；进程/JSON/trace 守恒错误0，资源未止损。超时前缀 2635 次 fork，热点为 vstart 上界486、vm判断286、LMUL正负100、重叠检查158；`FVFTYPE`／`VFUNARY1` 局部抽样与隔离 `FVVTYPE` 按 lane 延迟计算候选均未在300秒内收束。只计符号执行基线，源码有效 if/else、enum、数值域覆盖未签；正式77项签收仍0/77。[逐项报告和证据](../agents/float_support_review/vector-sampling-20260929.md#直接入口完整-trace-批次与卡点2026-09-29)。

**FLOAT-01 标量运行结果本地备份（2026-09-29，PASS）**：73df v3 的51个标量求解目标（1344 gen）JSON／日志／trace、冻结IR／配置／运行器，以及当前工作区 XiangShan DiffTest 输入、ELF、逐例结果、重试诊断和受测emu/NEMU已封为本工作区`archives/_raw/float-scalar-73df-20260929.tar.zst`（约80MiB，SHA-256 `c0111394…09815`）。5639个原始文件／链接有逐项清单；压缩包完整性、tar内容与现存原件比较、原件逐项哈希均通过。原件保留；`_raw/`被Git忽略，仅本机备份。[备份说明](../archives/float-scalar-2026-09-29/README.md)。

**MEM-XREF-01 GitHub 内存 issue 对照（2026-09-29，限定范围 PASS）**：核对 XiangShan #6475/#6486/#6296/#6605/#6085、已合并 PR #6316 和 Sail-RISC-V #1574/#1752；当前工作区定向 `vsseg3e32` 触发 ROB 断言，nf=2 对照通过；GitHub #6486 原 ELF 在本地 emu 复现同 PC store 数据分歧，合成单指令非零源值用例通过。旧 #6475 自动批次未选触发编码，属于生成／见证覆盖而非 pipeline 无法编译；#1574 缺错位成功见证且当前配置关闭错位访问；#6605 locked PMP 被旧配置及重放前导排除；#6085 旧批无最终 JSON。已纠正“向量／AMO 低地址错位都被 pipeline preclass 跳过”的泛化：W24 与当前正则仅匹配标量 `sb/sh/sw/sd`。没有 Z3 SAT 错判证据，#6486 所需精确前态与序列依赖尚未拆开。定向[机器核账](../difftest-xiangshan/work/github-memory-review/evidence.json) SHA-256 `55c8474a…f45521`，分组与版本限制见[专题报告](../agents/memory_github_xref/report.md)；不迁记历史内存分支的全量 PASS。

**MEM-XREF-01 已修复 bug 触发覆盖补账（2026-09-29，限定 PASS）**：旧 Vext JSON 的 #5809 `vmv.x.s`＋`vill=1` 原始行经当前工作区 pipeline 重编后，XiangShan `a13efc8` payload 报 cause 2、GOODTRAP／退出 0；#5744 修复提交在当前 HEAD 祖先链，计“历史求解触发条件覆盖并验证修复后行为”，不计当前 DUT bug、73df 标量浮点或 d012 官方求解。旧 trap 补跑基线 `case-4815` 已曾记 success；最初 Retire-only 批次过滤和后续补跑不可混写。#5739 缺 `csrr vl` 序列，#6316 缺 MMIO／NC 条件证明，均不计覆盖。[逐项归因](../agents/memory_github_xref/report.md#已修复-bug-的触发条件覆盖另列的向量非访存例)、[机器核账](../difftest-xiangshan/work/github-memory-review/fixed-coverage-evidence.json) SHA-256 `4af0be30…33f615`；旧 Vext IR／配置未重新绑定。

**FLOAT-01 浮点向量抽样接续（2026-09-29，整组未通过）**：现工作树的 Sail 宽度 guard 与 Isla 终态编码见证修复已实施、未暂存；Sail 双后端严格检查、实验 V128 IR 生成、Isla 23 项定向测试通过。同 IR 的独立具体编码／状态样例八包894/894通过，限列定输入。IR `e893e127…4d9`＋运行器 `196809a4…a81c8` 的 26 向量 60 秒、8 路×T2 预检中，仅 `VFMVFS`／`VFMVSF` 自然退出并有完整 JSON（6／18 可编码 gen），另 24 项外限无最终 JSON。局部采样仍未使 `FVFTYPE` 收束；BF16／widening 的每路径5次 fork 试验没有 Retire。两项成功目标仅完成终态与观察分支核账，尚未证明静态源码分母、值域、物理译码及完整回放；正式77项签收仍0/77。正式主 IR 仍 d012，未运行全量 `make solve-fd-nonmem`。[实施、版本、逐次结果与下一步](../agents/float_support_review/vector-sampling-20260929.md)。

**FLOAT-01 历史全批卡点回查（2026-09-29，只读）**：d012／1dcc 分别确有77项目标的全启动退出账本，但不是77项全完成；73df剩余20个向量的19×30分钟＋`FVFTYPE`两小时均外限无最终JSON。19份原日志58,845个实际fork集中于译码、变量宽度guard、LMUL/寄存器组与vstart；`FVFTYPE`两小时95,679次已完成SAT检查的累计耗时占匹配worker窗口约98%，没有单次长期阻塞。旧FullEncoded32入口的结论不直接迁给当前直接`zexecute`。[版本与聚合证据](../agents/float_support_review/vector-sampling-20260929.md#已有完整批次与长时卡点复核2026-09-29只读)。

**FLOAT-01 catalog 回调结构恢复（2026-09-29）**：用户要求保留注释并继续最小化结构改动，已amend为 `31523ab`。恢复父提交原callback布局/日志/注释，通过原submit_itrace追加信息；隔离64库＋24bin、工作区82库＋24bin及默认collector/编译/fmt通过（过滤已知x0失败）。原27文件暂存保留、无unstaged；未跑全量solve/硬件重放。[现行证据](../agents/float_support_review/catalog-commit-review-20260929.md#恢复回调原结构和注释2026-09-29)，下方6fef及更早记录为历史。

**FLOAT-01 当前工作区 XiangShan DiffTest（2026-09-29，PASS／限定范围）**：冻结 73df IR、v3 Isla 二进制、FD 配置的 51 个标量 JSON 共 1344 条，在本仓 `difftest-xiangshan/xiangshan@a13efc8` 的 MinimalConfig `emu` `8714169…a85ee`＋同 checkout NEMU SO `9188e7d…ef43` 重跑；1322 条可支持输入（1145 Retire＋177 Illegal）最终全部 GOODTRAP／退出0，32 个 FPR 原始位值与 fcsr 的 Isla post 检查通过。22 条 BF16 Retire 于 payload 报 cause 2，单列为本配置不支持；FPR 一位错误负对照停在指定检查循环。首轮30秒、24路产生超时后封存，120秒、24路及5条低并发重试形成最终成功账本，不把超时 trace 计 PASS。[本地逐例审计](../difftest-xiangshan/work/float-v3-20260929/current-workspace-audit.json) SHA-256 `97b8dfe3…cb610bf`；[实施／运行记录](../agents/difftest_xiangshan_v/status.md)。未发现此输入分区的香山 bug；C++/Isla 全量重放、物理译码与源码 branch 闭合仍未完成，77 项正式签收不变。

**FLOAT-01 catalog 封装收敛（2026-09-29）**：按用户最小改动要求，已amend为 `6fefb6b`，exec.rs移除六个单调用/无生产调用函数，保留信息和行为；隔离64库＋24bin、主工作区82库＋24bin及默认collector/编译/fmt通过（仍过滤已知x0失败）。原27文件暂存保持、无unstaged；未跑全量solve/硬件重放，见[现行证据](../agents/float_support_review/catalog-commit-review-20260929.md#撤销单调用封装2026-09-29)。下面f5aa/d740均为历史阶段。

**FLOAT-01 catalog 最小修正（2026-09-29）**：已按用户要求 amend `d740e02` 为 `f5aa97d`；仅撤 exec.rs 两处结果白名单并补 finished 记账，保留物化/信息关联/模块结构。隔离66库＋24bin、主工作区84库＋24bin及默认定向/编译/fmt通过（库过滤已知x0失败），未跑全量solve/硬件重放。原27文件继续暂存、无unstaged，见[实施证据](../agents/float_support_review/catalog-commit-review-20260929.md#最小修正与-amend2026-09-29)。以下 d740e02 审查为修复前历史。

**FLOAT-01 d740e02 职责复审（2026-09-29）**：静态审查发现通用 collector 只接受两类 ExecutionResult，将 EBREAK/WFI 等正常架构结果误判为执行器错误（P1）；单提交主线及层级边界基本合理，建议拆开 catalog/格式选项和编排/报告模型。未改 Isla 源码、未新跑动态验证；下一步补异常结果回归并修分类，见[审查报告](../agents/float_support_review/catalog-commit-review-20260929.md)。

**FLOAT-01 catalog 单提交收拢（2026-09-29）**：按用户纠偏将窄范围 `1b7276b` amend 为 `d740e02`，父提交仍 `b18d6b7`；catalog、分支轨迹、终态关联及前缀共享统一7文件，浮点/完整状态等其余改动继续暂存。72项trace、83项executor、65库＋24bin及默认编译/fmt通过；另有原提交可复现的target x0测试失败，过滤后回归，未跑全量solve。原index及31个工作区文件字节保持。见[提交与验证](../agents/float_support_review/status.md#catalog-单提交收拢2026-09-29)。

本文件是根仓库动态议题状态总表。目标与验收口径见 [GOAL.md](GOAL.md)，逐次验证与历史证据见 [RESULTS.md](../docs/RESULTS.md)及保持原位的 `agents/` 专题记录。下表从议题状态提炼，历史实验的“已完成”不自动代表当前工作树的 PASS。

**FLOAT-01 catalog 原因回查（2026-09-29）**：已核实其用于解决 assert 改写后的运行时PC/原IR定位失配；紧凑输出则是后续有明确批准与历史体积对照的优化。删编码wrapper不消除assert定位需要。本轮未改代码或重跑实验，见[专题说明](../agents/float_support_review/status.md#catalog-引入原因回查2026-09-29)。

**FLOAT-01 编码残留清理（2026-09-28）**：用户限定只清理暂存新增范围、保留原有求解后编码输出；已在工作区 `exec.rs` 删除编码模式框架/校验/专属字段及FS/VS钉值。真实物化16组合红绿通过，84库＋24bin（itrace,smt-thread-interrupt）及fmt检查 PASS；未重新暂存、未跑全量 solve/重放。catalog仅解释未改，见[实施接续](../agents/float_support_review/scope-review-20260928.md#用户明确边界后的实施接续)。

**FLOAT-01 范围 review（2026-09-28）**：按实际 `isla@b18d6b7`＋31 个暂存文件完成聚焦/封装审查，未改生产代码。FP 核心方向合理；发现 FS/VS 全局见证约束冲突、不可达完整编码入口、隐式 trace 格式变化及 Python 测试环境硬编码。默认 features 小测试 10＋24＋84 PASS，系统 Python 清理兼容测试 FAIL；修复与全量复验未进行，见[审查报告](../agents/float_support_review/scope-review-20260928.md)。

**FLOAT-01 最新接续（2026-09-28）**：恢复直接 `zexecute` 入口后，73df 隔离 IR 与 v3 运行器（SHA-256 `4e315e9a…59ae0`）、FD 配置 `20851fdb…723d0` 的 51 个标量目标在完整符号输入配置域、`make -j48`、1800/1740/30 秒、ITRACE 下全部正常退出并逐条核对 JSON/日志/trace，1344 gen；[逐项目标账本](../isla/target/float-solve-evidence/direct-entry-73df-batch-20260928/evidence/batch-v3-scalar-audit.json)。这是**求解候选 51/77**，物理译码、C++/Isla 重放及源码 branch 闭合未签；当前 v3 整组正式验收 0/77。向量 v2 的 `-j16` 批次因具体编码失败和 Sail `execute` Assertion 主动中止，最终 23 启动、7 份不完整 JSON、16 项无最终 JSON、3 项未启动，0 项完成；v3 `VFMVFS` 定向预检仍 3 Retire＋3 Illegal＋2 物化错误＋1 Assertion、退出 1，26 向量全未完成。现有 replay runner 对当前 `isla-lib` 有 6 处 API 编译不匹配。旧 56cc 的 57/77 与重放保持历史版本限定；正式主 IR 仍 d012。根因、源文件行号、运行版本和后续顺序见[浮点专题最新状态](../agents/float_support_review/status.md)。

## 更新规则

- 每项分别写**实施**和**验证**。验证用 `PASS`、`FAIL`、`未测`、`待复验`、`阻塞` 或 `待核实`；PASS 必须有可追溯证据。
- 修改实现、IR 或关键配置后，受影响的旧 PASS 退回待复验；历史结果保留在 `docs/RESULTS.md` 或专题文件。
- 本表给当前判断和下一步，实验过程、完整命令及日志分析写入专题文件。修改细节后同步本表对应行。
- 对仅有历史记录、无法判定现行版本的议题，标“历史/待核实”，不要推测为已验收。

| ID | 议题 | 实施 | 验证 | 证据与下一步 |
| --- | --- | --- | --- | --- |
| DOC-01 | 按 nacc_boom 方案重构项目级文档 | 已完成 | PASS（原路径、链接与静态检查） | [议题摘要](../agents/agent_collaboration_rules/status.md)、[实施与修正记录](../agents/agent_collaboration_rules/migration.md)；`agents/` 文件留在原位。 |
| INIT-01 | 依赖仓库初始化 | 已实现 | PASS（入口静态验证） | [历史状态](../agents/init_repositories/status.md)、[提交整理](../agents/commit_workspace_audit/status.md)；当前 `init.sh --help` 已核对，动态 checkout 结果以原记录和现工作树为准。 |
| INST-01 | 指令扩展分组表 | 已记录实现 | 待核实 | [状态](../agents/instruction_extension_tables/status.md)；复用前核对当前 Isla 代码和测试。 |
| ZSTORE-01 | zSTORE 路径爆炸与 PMA/PMP | 历史多阶段实现 | 待复验 | [状态](../agents/zSTORE_path_explosion/status.md)、[审查](../agents/zSTORE_path_explosion/audit.md)；先确认当前 IR/配置，再决定 Phase 5 结论能否复用。 |
| VMASK-01 | read_vmask A/B 迭代 | 历史研究 | 待核实 | [状态](../agents/read_vmask_ab_iterate/status.md)、[报告](../agents/read_vmask_ab_iterate/report.md)。 |
| VINIT-01 | V 扩展上下文初始化 | 历史实现 | 待复验 | [状态](../agents/v-ext-init/status.md)；原记录的测试结果只对应当时 assembly-gen 版本。 |
| VDEDUP-01 | V 扩展 SYMBOLIC 去重 | 历史实现 | 待复验 | [状态](../agents/v_symbolic_dedup/status.md)、[性能](../agents/v_symbolic_dedup_perf/report.md)。 |
| VDEDUP-02 | V 去重性能对照 | 已完成历史实验 | PASS（所记四类样本） | [状态](../agents/v_symbolic_dedup_perf/status.md)、[报告](../agents/v_symbolic_dedup_perf/report.md)；不代表全量 V 扩展性能。 |
| VWORK-01 | V IR 与 workaround 绑定 | 历史流程，候选已移除默认绑定 | 2026-09-25 验证仅适用原版本 | [历史状态](../agents/v_symbolic_ir_workarounds/status.md)。 |
| VWORK-02 | workaround 配置直接归 Sail-RISC-V | 历史流程，候选已删除模型侧目录 | 79 配置解析、Make 入口、Rust 告警测试及 f8ce849 的 132 区域／22 锚点通过，迁移时暂存源码坐标检查失败。结果适用原版本。 | [历史状态](../agents/workaround_ownership/status.md)及[目录删除报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#workaround-目录删除)。 |
| VVTYPE-01 | saturation qfaufbv | 历史实现 | PASS（所记定向测试） | [状态](../agents/vvtype_saturation_qfaufbv/status.md)；性能差异只有单轮信号。 |
| VVTYPE-02 | 局部限制与均衡采样 | 历史实验 | PASS（当时 30 分钟验收） | [状态](../agents/vvtype_balanced_local_limits/status.md)；对应旧 IR/配置。 |
| ARA-01 | Ara 批量 PoC | 历史实验已归档 | 待核实 | [状态](../agents/ara_poc_batch/status.md)、[冻结证据](../archives/ara/2026-09-23-poc-batch/README.md)。 |
| XS-01 | XiangShan RVV DiffTest | 历史 harness 实现 | 待复验 | [状态](../agents/difftest_xiangshan_v/status.md)；区分 fake smoke 与真实 DUT 回归。 |
| XS-02 | XiangShan Issue 草稿复现 | 历史实验已归档 | 待核实 | [状态](../agents/vext_issue_draft_reproduction/status.md)、[冻结证据](../archives/xiangshan/2026-09-23-issue-reproduction/README.md)。 |
| XS-03 | XiangShan/NutShell fuzzing | 隔离 worktree 历史实现 | 阻塞（真实 smoke） | [状态](../agents/xiangshan_nutshell_fuzzing/status.md)；需匹配 emulator 与 diff-so。 |
| SAIL-01 | Sail-RISC-V 符号执行改进研究 | 研究完成，方案待定 | 未测 | [状态](../agents/sail_riscv_improvement/status.md)、[报告](../agents/sail_riscv_improvement/report.md)。 |
| FLOAT-01 | Isla 浮点及统一 Sail 双后端 | 既有类型复用、状态/宽位输出/纯 helper 修复已冻结1dcc候选；C++/SoftFloat 与 Isla/Z3 共用模型P0通过，共享模型/CMake与公有adapter已应用；统一IR348147生成并通过decoder结构独审，v7修复平台源码快照遗漏，完整C++模拟器已链接，67 helper三方已过；下一V纯判断/AMO前端候选组件独审及合批构建通过，IR56cc69的V/AMO真实接线独审通过，严格129项保留/1项退役迁移及独审通过，官方两代表已启动，D FMA自然完成、V FMA外限124但已进入数值前沿，全77长批1800/1740/30秒的j8运行出现资源压力/信号退出，已停调度（26完成/6信号失败/8中断/37未启动）；j1 FVFTYPE亦因RSS增长至约119.5GiB受控停止，完整trace前缀共享已实现且72+2测试通过，组件独审通过，新j1完整30分钟峰值34.8GiB、17 Retire，但外限124无JSON；caller两表达式组件及完整e6a IR/SSA/严格行为迁移独审通过，准备新FVFTYPE对照；后续23家族j1全部自然完成，合并同56cc跨stage唯一完成50/77、23新增9692完整回放及独审通过；H/S FMA与三BIN_RM续批自然完成且27320输入双独审通过，VFMV又自然完成，VFMERGE独立长预算39分19秒自然完成，同56cc57/77唯一完成、20未完，完整30603输入首轮回放prepare失败；7615个vd=0 LLVM拒绝经Sail/IR guard逐case独审后，新目录30603输入全120片回放完成且真实退出0，完整数值/phase双独审与最终联证通过，57完成目标全部可用输出80416（80283gen＋91direct＋42derived）已闭环，机器映射排除重复并分列32runID/3源binary；e6a FVFTYPE仍30分钟外限无JSON，但五配置89定向双后端完整独审已过；LMUL+unary新441c同源CPP/IR完整构建PASS，strict/source及完整IR独审均通过，67 helper新83＋17586三方实际回归独审通过，新441c FVFTYPE2h仍外限124无JSON；RF/RFW/VFUNARY1新30分钟队列全外限124，BFVV与RFW独立2h均外限124无JSON，新441c VFUNARY1两小时仍外限124无JSON，接续nan86f FVFMTYPE30m亦外限124无JSON，新89整指令回放及来源/phase/数值独审通过、最终包已封，nan_unbox单行ITE经组件独审后已生产应用/双strict通过，下一86f112完整CPP/IR构建及完整IR/strict/source独审通过，新nan86f FVFTYPE两小时仍外限124无JSON，新67 helper及89整指令回放完整双独审通过；回放trace receipt六次读取减为3真＋3复用经小包独审通过；修订归约两helper经组件证及nan前件桥后应用、双strict通过，组合a040完整构建和完整IR/strict/source双独审PASS，新67 helper及89整指令配对最终独审通过，下一RFW stage因旧snapshot schema/多前像不兼容在启动前拒绝，显式装配经入口独审f43ad通过、a040 RFW/RF分别7200.76/7201.04秒外限124无JSON；fc4新67/89双独审及89最终封包已齐；首次FVVMTYPE/FVFMTYPE stage随后人为中断且无JSON，本轮新建两份独立stage以同517源码/b42二进制/新IR及79配置按1800/1740/30秒完整域/trace重启，运行中不计完成；最小默认off Z3诊断v2独审通过、独立30m诊断1800.55秒外限124无JSON，最终查询统计独审通过（199501完成调用/匹配worker窗口FFI97.942108%），匹配a040基线同预算独立诊断1800.60秒外限124无JSON，最终199004完成查询/97.864493%有限统计已独审；valid_reg_group末尾Eq热点隔离候选组件独审通过，生产来源桥已独审并应用、完整双strict通过，下一CPP/IR已完整构建PASS（fc4ce909），双独审/严格迁移已通过，新67 helper证f5313cf0及89 native/phase最终证8e774fd9与交付40296a3d已通过；同e7ba新版诊断1800.66秒外限124、无最终JSON，219605完成调用/FFI匹配窗口97.636480%，不计官方完成；源码合同导航v12共262入口并接17类剩余义务，56cc BF三配置symbolic RM局部历史证本轮封存（ceb6750e、无新动态运行），后继导航c2c42e05补已有encoder/bits引用，17全局/8 BF门仍OPEN、未迁fc4；历史PASS按各自冻结版本限定，正式主IR仍d012 | 1dcc定向累计9583/9583、helper及FD/VPR direct列定门槛PASS；新348147的17586 helper三方、9583定向结果/trace及direct通过；两热点仍外限124；1dcc全77为50自然退出0/27外限124，全组未通过；50项全部输出重放通过，27项无JSON、源码分支闭合未完成；统一双后端P0及公有adapter隔离门槛通过，完整67 helper列定数值三方通过，348147历史18584输入双后端配对及独审通过；56cc18584数值/状态配对及9583定向/严格trace通过；新发现decoder/encoder审计漏隐式异常lets，完整闭包纯读FAIL；经normalEnd域静态证明及独审恢复列定成功输入等价，动态observer三组25910全量及独审亦通过；fc4列定67 helper及89整指令新双后端复核PASS，旧56cc完成库存57/77、20未完，两个fc4新官方目标均1800秒外限124、无最终JSON，branch17门OPEN；旧证据保留，分支闭合待验 | [当前状态](../agents/float_support_review/status.md)、[统一方案](../agents/float_support_review/unified-backend-plan.md)、[77项审计](../agents/float_support_review/solve-audit-batch.md)。1dcc批按300/270/30秒完整trace结束，50完整目标的日志/trace守恒及18477条gen重放已核；旧c5批41退出0/36外限仅诊断，不转记。普通make solve排除浮点，使用solve-fd-nonmem；10访存不验收，不进入独立内存分支。09-28追加：fc4 FVVMTYPE/FVFMTYPE官方求解运行约7分钟后被人工终止、无JSON不计完成（库存57/77不变）；57目标80416 case分支覆盖核账完成——指令层控制流基本全达、Illegal全归因零残留，数据通路层系统性未达（BF16向量Retire全vl=0、标量操作数仅+0/qNaN两值、rm=101/110译码分支零覆盖），见[分支覆盖汇总](../agents/float_support_review/branch-coverage/SUMMARY.md)与[分布图](../isla/target/float-solve-evidence/branch-coverage-distribution-20260928/distribution.md)，补例走定向通道。本轮另核fc4 67 helper/89整指令终证哈希，重启两独立官方stage后FVVMTYPE/FVFMTYPE分别1800.64/1801.05秒外限124、无JSON，57/77保持；完整源码/IR相等顺序隔离候选构建PASS，五分钟同runtime诊断局部Eq调用162→30、FFI64.787→16.006秒，两边均外限124无JSON；30分钟新IR诊断也外限124/无JSON，五处Eq相对fc4旧诊断1612→384、FFI642.207→144.109秒，局部终态606→684，整项目标仍OPEN、不计官方完成；追加RM纯比较隔离候选完整CPP/IR及67 helper的83＋17586三方列定回归PASS，30分钟同runtime诊断RM位点448次／228.735秒→0、局部终态684→732，仍外限124/无最终JSON；同73df新版89原输入重新物化后五配置CPP/Isla实际配对89/89、178阶段异常写0，限列定输入不迁官方库存（[限定复核](../isla/target/float-solve-evidence/num-elem-order-rm-eq-replay89-20260928/independent-scope-review.json)）；fc4另有FADD.S保留rm=101原89定向证和本轮rm=110双后端新见证（[限定证](../isla/target/float-solve-evidence/fc4ce-rm6-directed-20260928/final-summary.json)），不迁56cc官方覆盖。见[退出账本](../isla/target/float-solve-evidence/fc4ce-resumed-two-targets-20260928-summary.json)与[性能对照](../agents/float_support_review/solve-fix-performance.md)。09-28本轮新IR续验：73df的FVFTYPE两小时诊断和FWFTYPE/VFUNARY0/FVFMATYPE/FVVMATYPE各30分钟诊断运行中；FVVMTYPE/FVFMTYPE同73df完整域1800秒均外限124无JSON，57/77仍不变（[双目标账本](../agents/float_support_review/status.md)）。09-28又追加：Z3无原生随机满足赋值经四路研究定论（实测/文档/中英社区，[汇总](../agents/float_support_review/z3-random-model/SUMMARY.md)），据用户指示在worktree实现`--witness-sampling <seed>[:dims]`见证值采样注入（splitmix64采样+check-sat-assuming，UNSAT回退，默认关零行为）、独审A–G全过并合回主isla工作树（VFMVFS A/B verdict全同、vl 6值→15值含VLMAX、同seed元数据一致；主树--lib 96/bin 23/专项14全绿），[实施记录](../agents/float_support_review/solve-fix-value-sampling.md)。随后按用户架构裁定重构下沉 smt 封装层（`isla-lib/src/smt/witness.rs`+isarch单开关`--witness-randomization <seed>`，删除isarch层维度实现），r2独审整改（fmt、f*实为BitVec(64)事实更正）后通过，r3增强（CLI无值自动seed、TOML键witness_randomization）后按用户指示改为纯净分支交付：`feat/witness-randomization`@`2fefa72`（纯f4f8e45基线仅witness，10文件+1255/−8，纯树测试全绿+e2e VFMVFS off=on一致、vl 5→8值），`feat/float-support`已回退`fc9ba69`仅含6个浮点批次，后续合并时再合witness；官方启用前须stage预检单独记账。09-28接续：73df候选对旧20未完目标均已建立独立完整域诊断stage；其20项隔离诊断全外限124无JSON（19项30分钟＋FVFTYPE两小时），库存57/77不变；两小时Z3单次检查均<5秒、实际fork6828，主因为路径增长，见[路径爆炸诊断](../agents/float_support_review/path-explosion-diagnosis-20260928.md)；按用户纠偏停止新跑和盲目优化（FVFTYPE两小时，其余30分钟），0项新增签收；机器队列及逐次退出见浮点专题状态。 |
| REPO-01 | 旧仓库 agent 重构提案 | 仅计划，未实施 | 未测 | [历史方案](../agents/repo_agent_restructure/plan.md)；其更大范围目录/子模块方案未获确认，不并入 DOC-01。 |
| MEM-REVIEW-01 | Isla 内存支持分支调查 | 静态调查完成；无代码修改 | 未测（动态） | [状态](../agents/memory_support_review/status.md)、[报告](../agents/memory_support_review/report.md)；远端 f06371f：已接初始内存和事件输出，未接同址读写一致性，事件逆序，压缩访存未续执行，真实读写/硬件重放尚缺验收。 |
| MEM-IMPL-01 | Isla 内存一致性实施（feat/memory-consistency） | W2-W6 subagent 实施完成：MemoryCallbacks 数组一致性（`memory_model.rs`）、事件正序、pre/post 物化、ExecuteAs 续执行、空区域约束修复、Solver Sat 模型缓存与超时降级、零配置全符号语义；W7 完成：显式区域联立 Unsat 早判死（回调返回 bool + 读/写后 check_sat 立即 BadRead/BadWrite）；W8 完成：区域约束语义分层（默认不生成区域地址约束、成功与 fault 路径并存；其 `ISLA_RISCV_CONSTRAIN_ADDR_TO_REGIONS` 白名单开关已被 W9 删除）；W9 完成：`region_type = "excluded"` 判死区域替换白名单（`smt_excluded_constraint`"触到即死"+ 立即 check_sat，具体地址命中直接 Err，零判死=零约束）；worktree `isla/.worktrees/memory-consistency`（基于 f06371f，已收口 commit 59e2b5d，含用户并行改动）；W12 完成：`difftest-xiangshan/pipeline.py` 消费 pre/post（前导 sb store/0xA5 填充/post 逐字节检查+park、两遍 ELF 窗口、`--sample-mode`），测试 +428、改动仅限 3 个允许文件；W14 完成：`riscv64_difftest_mem_excluded_pma.toml`（pma 对齐 emu 8TB + PMP 寄存器钉死 NAPOT-RWX）与 pipeline.py 预分类（tests +9 共 44/44），根仓库收口 commit b11a6f6 | 部分 PASS：单测（isla --lib 115 过+1 预存红、isla-lib 223 过）、CLI 三件套、零配置 zC_LD/zLOAD 闭环、zSTORE 定向模式闭环（19 写事件全 ∈ sym_ram、data==post 19/19）、W8 两档 600s RC=0（默认档 77 Retire/2554 AccessFault）、W9 两档（默认档复现 W8 基线逐项一致；判死档写事件落 MMIO 52→0、2579 gen 自洽）、W12 重放单测 34/34 与端到端成功路径 104/104 GOODTRAP（探针 256MB 上界 2/2）均有证据；fault 抽样 9 条 W13 裁定 5/2/2（5 条 pma 顶界 vs emu 8TB 不对齐、2 条低位 NEMU/emu mcause 真分歧、2 条 PMP 假 fault；证据 `/tmp/isla-memimpl-w13-20260927-053000/`）、W14 修复后 fault32 复跑 9 失败→0（30/30）、green 新分布 128 gen=24 成功/104 fault/图内假 fault 107→0、定向图外对照边界精确（证据 `/tmp/isla-memimpl-w14-20260927-065108/`）、W15 销案勘误（"2^43 非单调"为探针误读销案、35 探针手算 100% 吻合非 Isla bug；size 修正 0x7FF80000000，green 24 OK/104 FAULT 为修正后基线且 24 写事件全归 8TB 内、`-p isla --lib` 117 过/1 预置败；证据 `/tmp/isla-memimpl-w15-20260927-080623/`）、W16 后 `-p isla --lib` 118/118 全绿、预置失败清零（rv64_target_trait 断言未跟上 fd92696 设计变更；证据 `/tmp/isla-memimpl-w16-20260927-084122/`）、zC_LD 收敛与事件不能同得（fork 悬崖 9↔10）、无预算不收敛、默认档 fault:success≈33:1 为受限 | [状态](../agents/memory_support_review/status.md)、[实施计划](../agents/memory_support_review/plan.md)、[pipeline 计划](../agents/memory_support_review/plan-pipeline.md)；证据 `/tmp/isla-memimpl-w6-1532/`、`w7-1748/`、`w8-20260926-234713/`、`w9-20260927-023425/`、`w12-20260927-050541/`、`w14-20260927-065108/`、`w15-20260927-080623/`；WT 59e2b5d（W2-W14）→ f1fb43f（W15）→ 21b4388（W16）→ d643e0e（W17）→ 0c4fd52（W20）→ 898e267（W21）、根仓 b11a6f6→8cadc13→608f756→8631735→5ba0cec→6c56001（W18），此后每 W 一 commit；W10 转入 MEM-PMA-01、W13-W16 完成、"2^43 非单调"已销案；队列已清（rv64_target_trait 已由 W16 清零）；遗留：RV32::reg_list 旧语义、④⑤ 真分歧上报不修、mcause 断言、符号化平台属性、zC_LD 探索优化、MMIO 细化、unsat dump 撞名、按平台地图过滤、多指令序列。 |
| MEM-PMA-01 | Isla 符号化 PMA | S1 已完成（W10，同 worktree `isla/.worktrees/memory-consistency`）：TOML `[[pma_regions]]`（base/size + ram/rom/mmio/hole 别名或明细字段）→ `config.rs` 自校验解析 → `target.rs` 构造 `Val::List` → `isarch_main.rs` 写 `zpma_regions`；未配置不注入，IR 与模型零改动；S0 重放环境地图确认 DRAM [0x80000000,0x90000000)（W13 修订：该 emu 实际有效 RAM 为 [0x80000000,0x80000000000) 8TB，256MB 宏属 difftest csrc 侧不约束 emu）；S2 已完成最小实现（W17，worktree d643e0e）：PmaSize{Concrete|Symbolic{min,max}}、size="symbolic"+可选 size_bounds（默认 [0x1000,2^43) 锚 emu 顶界）、域校验硬失败、setup_pre_state 后 checkpoint 前注入、solve_pre_state 侧通道输出 size、新配置 `riscv64_difftest_mem_excluded_pma_sym.toml`；S4 pipeline 侧已完成（W18，根仓 6c56001）：解析 pma size 模型值、map-hypothesis 过滤（成功<顶界/fault≥顶界，不一致跳过计数）、`--map-limit` 可配、hypothesis_consistent 诊断，并修 8 字节占位 .data 误判 code-overlap；S3 属性符号化仍候选 | 部分 PASS：单测 6/6 GREEN、`-p isla --lib` 117 过+1 预存红、isla-lib 250 全过（跳 3 预存 enum）、fmt、shell config-error PASS（zSTORE shell 用例 180s 盒 SKIP，600s 证据覆盖）、三件套 3/3；zSTORE 600s 三组端到端——RED 复现 W9 基线、GREEN 131 写事件全落地图内且边界精确（max addr=0x8fffffff）、UNCONF 与基线一致；emu RAM 大小构建覆盖未确认为待核实（W13 实测修订为 8TB）；S2（W17）spike 三点单测过、钉址同址两类路径（Retire_Success+写事件/AccessFault）3/3 稳定 ~1.0s、具体基线回归一致、超域对照证域约束生效、回归 119/119+fmt 过（证据 `/tmp/isla-memimpl-w17-091536/`）；S4（W18）测试 61/61、case0 真机 GOODTRAP 1.39s、case1 正确跳过、W12 ok 重建 104/27 逐数一致、fault32 30/2 与预分类一致（证据 `/tmp/isla-memimpl-w18-20260927-104711/`） | [计划](../agents/memory_support_review/plan-pma.md)、[状态](../agents/memory_support_review/status.md)；证据 `/tmp/isla-memimpl-w10-20260927-032747/`（RESULT.txt/judge.py/三组 JSON）；S3 属性符号化为后续候选；S4 遗留：zLOAD 符号条目、多符号 region 仅记录 sizes。 |
| MEM-COVER-01 | 内存 clause 分支覆盖对照（W19+G1-G8） | 调查与对照完成；W20/W21 修复已提交（0c4fd52/898e267）；W24 campaign（WT e4410fe）完成生成+24 路重放并分诊 F1-F8；六线并行轮（2026-09-29）：C 修 F3/F4 并顺带修 F6(a)(b)（worktree 0d70b06+根仓 419dafb）、D 增 csr_sym_vs（9f82a87）、A 在隔离分支 model-fix-vd-nf@46f8273a 移植上游 #1752+#1744（不合回）、B1/B2/B3 上游交叉对照（纯研究） | 部分 PASS：45/48 clause 有 JSON、zAMO 670 gen、Zcd 恢复 32/32/24/24；W24 重放 1683 实跑 1307 pass（77.7%，剔环境类 89.8%）；上游对照定论——F1=PR#1752 已修（0.13）、F2=PR#1744 已配置化、F5=difftest#969、F8=裁定实现自由、#1574 判 Z3 未覆盖；C 复验 F3 7→0、F4 30→0、合计 517 pass（isla 127 绿/pipeline 77 绿）；A 探针 F1 翻 6/F2 翻 2、重放 4/4；D 四 clause 3-9 倍恢复超旧 survey；E 线定向复现已知 XiangShan bug 4/4 全触发（T1 #6475、T2 #6486 精化错选源、T3a #6316 类 v2/v3 均现、T3b #6296 族新变体疑似新 issue、T4 #6605 恶化为停摆） | [状态](../agents/memsolve_branch_coverage/status.md)、[合并矩阵](../agents/memsolve_branch_coverage/coverage-matrix.md)、[CSR 审计](../agents/memory_support_review/csr-audit.md)；证据 `/tmp/isla-memsolve-survey-20260927-125738/`、`campaign24-20260928-193712/SUMMARY.md`、`github-xref-b{1,2,3}/NOTES.md`、`model-fix-20260929/`、`isarch-fix-f3f4-20260929-005822/`、`vs-explore-20260929-004109/`、`xs-known-bugs-repro-20260929-034817/`（均在 /data1/baiyifan/tmp/）；emu 谱系：根仓 `difftest-xiangshan/xiangshan`@a13efc8775=v3（四 bug 全活）、`isla-xiangshanv2`@f86f50b83=v2；候选：P1 值域 signposting（启动）、模型修复转正、ldu 枚举过滤、LOAD 汇总修复、错位采样偏置、cherry-pick #1603/#1625/#1900、#1800/F5/E 线草稿上报、F7 前置 LR、VLX/VSX 泳道、emu 升级评估。 |
| MEM-BUGHUNT-01 | 找 bug 能力改造（signposting/预分片/守卫过滤） | 第一波 P1/P2/P3 已完成并提交（worktree 60ca0e0/58c9766/47ac90c、根仓 488803f）：P1 `[[value_hints]]`、P2 `[[encoding_slices]]`+`--instruction-bits` 向量译码 panic 根因修复、P3 译码回环过滤+preclass 可见化；第二波 P4 账本/P5 模式库/P6 序列重放待启动 | 部分 PASS：错位形态 0→192（#1574 类材料）、VSSEG 28/28 组合且 vsseg3e32 重放**无定向参数自动命中 #6475** ROB assert、VLX 缩域 32 条破超时、ldu 16→0、测试 140/148/80 绿、回归逐项一致（zSTORE 128/2579 按 P2 口径注记）；F 线验收战役完成：#6475 自动级 155 例、#6486 自动级 295 例含 41 例真分歧、三族新 DUT bug 候选自动发现（NC-1 死锁/NC-2 垃圾访存/NC-3 mtval+0x10）、AMO 过滤后全量重放 0 失败、zSTORE 错位 0→256+——改造达标；T3b 未复现（待原载体复验） | [计划](../agents/memory_support_review/plan-bughunt.md)、[findings](../agents/findings.md)、F 线产物根仓 `.tmp/accept1-20260929-124451/`（gitignored）；上游上报包 7 项（E 线四草稿+NC-1/2/3）；证据底座=W24 campaign+B 组归因+E 线定向复现。 |
| PREEXEC-01 | C ADD pre-exec constraints | 仅见计划 | 未测 | [计划原文](../agents/c_add_pre_exec_constraints/plan.md)；待核对实施状态。 |
| COMMIT-01 | 工作区提交审计 | 历史批次完成 | 待核实 | [状态](../agents/commit_workspace_audit/status.md)；仅描述 2026-09-23 批次。 |
| LOOPMERGE-01 | path merge 支持循环内分叉合并 | M0–M2、vector_update 改纯已提交，经合并前审查修复（6861c94e），与 QUICKFAIL-01 合入集成分支 `feat/isarch-integration-20261110`（c1559ad8）；226 个 clause 集成实测运行中 | 合并树 isla-lib 单元测试 844 通过；实测进行中 | [状态](../agents/loop_region_merge_20261110/status.md)、[设计与计划](../agents/loop_region_merge_20261110/plan.md)、实测目录 临时工作树（已不保证存在） |
| QUICKFAIL-01 | isarch 快速失败修复（Poison/Z3、浮点函数缺失、无合法编码、未完成路径、LOAD_FP panic） | 四类修复和 Z3≥5.4.0 检测已提交（9a4f5c91，审查修复 02e92c2d），已合入集成分支 c1559ad8；剩 CPOP/CPOPW、LOAD_FP、浮点 helper | 原 Poison 37/39、无编码 10/10、未完成 22/22 通过（10 分钟外限）；make solve-MRET 通过 | [状态](../agents/isarch_quick_failures_20261110/status.md)、[诊断](../agents/isarch_quick_failures_20261110/diagnosis-20261110.md)、[修复后结果](../agents/isarch_quick_failures_20261110/after-fix-20261110.md) |
| GENERIC-01 | Isla 对 Sail 模型通用：模型语义迁到配置或模型侧 | 合法初态域、RVV 初态规则已迁到 `[constraints].initial` 与 `symbolic_registers`（集成分支 31a36d2f）；随机数待模型侧实现；映射名后续 | 等价证明通过；7 个 clause 回归一致 | [状态](../agents/isla_model_agnostic_20261110/status.md)、[审查](../agents/isla_model_agnostic_20261110/review-20261110.md) |

没有独立 `status.md` 的专题仍以其计划或报告作为证据入口。新增议题先在本表登记，再按根 `AGENTS.md` 的要求建立可审阅方案。

**初态 TOML 部分符号化（2026-10-29，已实现／限定验证）**：8948cc4已按要求合入refactor/general-support，支持通用位模式0/1/?/x，无架构字段别名；89/25及核心279（跳三项enum）通过，make solve-MRET四条初态断言通过；全量受基线可复现enum错误阻塞。原工作区/父gitlink保留。[状态和证据](../agents/initial_state_config/status.md)。

**初态配置合入后复审（2026-10-29）**：8948cc4实际复现两项P2配置panic（非法数值UTF-8／不支持的寄存器类型），已由ef882f0修复并合入general，负例退出1；90/279（跳三项）/25及MRET验证通过；[建议与证据](../agents/initial_state_config/review.md)。

**通用＋浮点组合复审（2026-10-29，完成／有待修项）**：ef882f0＋be1296b对7b7337b，发现独立runner缺ISAConfig新字段的P2；临时兼容补丁后1615helper/180state/20guard及94/25/267（跳三项）/20集成通过，公共短入口和显式初态约束通过。主体设计可接受，需修runner再正式合并；旧ret_val未具化与FS/VS偏好配置建议另列，未改正式分支。[报告](../agents/general_float_review_20261029/report.md)。

**种子候选包（2026-10-29，抽检／非全面覆盖）**：W19 内存调查 45 个 JSON、35 非空共 4124 条，含失败退出与空文件；本地精简目录及逐文件哈希核对完成。一个 VSETIVLI smoke 和一个 STORE 例本机重放成功；STORE sh 缺成功样本，LOAD 含 ldu 且生成退出非零。尚无全面模型路径覆盖、全量重放或迁移验证。[状态](../agents/semantic_mutation_fuzzing/status.md)。

**general/float顺序合并（2026-10-29，完成／限定验证）**：feat/float-support按2dbad3b先合general、9217e17再合float并补runner字段、31506ee修ret_val；独立GPT-6.1 Sol最终审阅通过。94/25与五make入口通过，最终1015件与受测候选一致，工作树干净；原24dirty文件完整stash保全。未push/未改父gitlink，未全77/硬件验收。[交付与证据](../agents/general_float_merge_20261029/status.md)。

**术语统一与提交说明修订（2026-10-29，完成）**：新增TRANSLATOR.md并由AGENTS.md声明为中英文术语依据；“物化返回值”改为“具体化返回值”，feat/float-support提交说明重做为daa8bb1，代码tree及父提交不变，未push。[术语](../TRANSLATOR.md)、[记录](../agents/general_float_merge_20261029/status.md)。

**两源分支术语统一并合回（2026-10-29，完成）**：general cc7700b、float-only99a28b0各自新增术语规范/入口，符号值动作改用concretize；目标顺序合并至75e7440。90＋3、65（跳原一项）及独立runner编译、最终94＋3通过；独立review确认无语义回退。general原dirty保留，未push/改gitlink。[状态](../agents/terminology_concretization_20261029/status.md)。

**术语合并历史重整（2026-10-29，完成）**：按澄清重做原两个merge，当前0df2388先general、42ac15e再float、b0138b7重放返回值修复；移除第一父链上的额外同步merge。最终tree完全不变，独立review核对通过，未push。[记录](../agents/terminology_concretization_20261029/status.md)。

**根仓float/memory更新（2026-10-30，完成／版本核对）**：float bb9d271固定Isla b0138b7＋模型18389a89，memory1731207固定Isla47ac90c＋模型1fa93117；gitlink/manifest/checkout/IR哈希及两套初始化检查通过，工作树干净。未重生IR/联合功能/推送。[记录](../agents/branch_merge_review/root-version-update-20261030.md)。

**根float/memory JSON语义独立复审（2026-10-30，完成／存在阻断）**：专项能力有正面测试，但memory源码/IR两项错配、float FLI文本错码及无partial覆盖合同阻止整体目标签收。18个新探针、1615helper/180state/20guard及30数组测试有证据；只读、未改分支。[报告](../agents/json_semantic_review_20261030/report.md)。

**JSON语义复审修复准备记录（2026-10-30；已完成，现行结果见末尾）**：同步两套IR、补结果合同与SC域，汇编要求GCC/Clang均通过且编码一致。[计划](../agents/json_semantic_fixes_20261030/plan.md)。

**JSON语义复审修复（2026-10-30，完成／限定验收）**：根float90bb726与memory31ef3b9固定新模型和完整重生IR；95/149项isarch、42项执行限制、浮点22步/1615helper通过；GCC/Clang264项JSON＋16项内存往返通过。partial/诊断/来源合同、SC双结果与源码预算迁移已提交。源码全控制流、全77/全访存域及硬件仍未验收，动态终值超时探针未触发。[报告](../agents/json_semantic_fixes_20261030/report.md)。

**双议题subagent独立复审（2026-10-30，进行中）**：分别评估当前float/memory固定模型、IR、JSON及覆盖证据，独立给出修改意见，源码只读。[计划](../agents/independent_topic_review_20261030/plan.md)。

**双议题subagent独立复审（2026-10-30，完成／未实施修复）**：float发现非法BF16布局Clang拒绝、默认算术见证全qNaN退化及ExecuteAs假完成；memory发现concrete/符号数组状态分裂、漏源GPR破坏重放及异常ret_val含Sym。14＋7有界新探针，两个独立报告分列实证与能力缺口；六个受审工作树版本/干净状态保持。[汇总](../agents/independent_topic_review_20261030/summary.md)。

**NaN-boxing显式分支恢复（2026-10-31，实施中）**：按用户要求恢复nan_unbox原if，完整重生浮点IR并核对两侧见证，不以未证实的性能收益保留路径合并。[计划](../agents/nan_unbox_branch_restore_20261031/plan.md)。

**NaN-boxing显式分支恢复（2026-10-31，完成／限定验收）**：根float1c7a354（Isla80231ce9／模型9c339044）恢复nan_unbox原if，五IR重生；普通严格检查、23步回归、两源boxing四组合及416＋20双汇编/make-FLEQ通过。四算术52→208条，有限数源0→40条；单次耗时9.78→55.70秒，不作同覆盖性能比。memory未动、其余review问题未修。[报告](../agents/nan_unbox_branch_restore_20261031/report.md)。

**分支合并同类盘点（2026-10-31，只读完成）**：nan_unbox以外仍有flags条件更新、min/max与分类/饱和、向量mask/归约及合法性聚合。局部存在1566→12、8lane256→1等实测，不能外推完整Clause收益或全覆盖；未批量回退。[报告](../agents/branch_folding_inventory_20261031/report.md)。

**浮点分支合并并行消融（2026-10-31，进行中）**：五组独立副本控制变量，完整Clause主测、组内A/B交替三重复，记录时间/fork/输出/覆盖及超时；不改生产分支。[协议](../agents/branch_ablation_20261031/protocol.md)。

**浮点分支合并并行消融（2026-10-31，完成／限定域）**：五组逐项完整IR与AB/BA/AB三对。min/max 5.510→12.816秒、20→36见证；mask 7.65→11.17秒、27→54，归约4.17→5.21秒、12→24；显式分支补条件见证。flags算术ITE约52.288秒完成、if三次60秒超时；NaN规范化与饱和同样ITE完成/if超时，分类及宽域guard双臂超时。guard窄域小幅耗时/非法分区取舍，不算等覆盖加速。生产版本/干净状态保持、未实施回退；全格式/全部调用点未验。[汇总与建议](../agents/branch_ablation_20261031/report.md)。

**消融2小时预算续测（2026-10-31，进行中）**：用户明确每Clause7200秒；原60秒超时只作历史短预算证据。flags算术、分类/NaN/饱和及宽域guard重测，两臂同预算，撤去30秒路径/10秒SMT截断，独立pair并行。结果待后台任务；生产未改。[修订协议](../agents/branch_ablation_20261031/protocol.md)。

**两小时消融核查更正（2026-11-01，续测中）**：分类769.93/1099.23秒、310/508条，两臂三次完整，if补齐十类；宽域guard132.69/133.68秒、81/108条均完整。发现未传SMT参数仍默认60秒，flags/NaN以partial退出而非外限；三项受影响实验现显式SMT7200秒重测，不沿用旧完成性建议。[核查](../agents/branch_ablation_20261031/budget-2h-audit-20261101.md)。

**浮点超时性能定位（2026-11-01，调查完成／未改生产）**：flags慢于包含f32/f64除法的changed可达性查询；NaN慢于isNaN(sqrt)查询。相同dump重放flags qfaufbv60秒unknown，qffp三次约3.71秒SAT；NaN37.74→约0.209秒。等价sqrt输入NaN/负非零条件在原query约0.108秒SAT，差异UNSAT。增量seed影响和完整Clause仍未验证，不以延长限时或合并分支替代性能处理。[报告](../agents/branch_ablation_20261031/solver-diagnosis/report.md)。

**Z3统一策略源码调查（2026-11-01，query验证完成／未接入）**：源码和probe确认Sail枚举阻断default的is-qffp分类；qffp直接调用提前浮点转换。统一simplify→dt2bv→fpa2bv→simplify→default通过25真实慢dump（flags9.3–16.8秒、NaN0.21–0.41秒）及10混合类型探针，2次C API带假设与模型原断言回读为true；完整Clause7200秒及seed接入未验证。[证据](../agents/branch_ablation_20261031/z3-strategy-source/report.md)。

**Z3上游贡献评估（2026-11-01，准备完成／未发布）**：六行独立例子仅增加无关枚举即可使default变慢；三次无枚举中位0.109秒，含枚举15.826秒（6.613–16.028），dt2bv后0.209秒。master相关浮点probe代码限制仍在，未编译master；建议提出受限混合类型分发性能议题和回归，而非正确性bug或无条件放宽datatype。未向社区发消息。[评估与草稿](../agents/branch_ablation_20261031/z3-upstream-assessment/report.md)。

**Z3性能issue发布（2026-11-01，完成）**：按用户要求提交并回读核对官方 [Z3Prover/z3 #11500](https://github.com/Z3Prover/z3/issues/11500)，包含独立枚举/浮点最小例、三重复对照和受限策略分发建议；OPEN，未创建PR或修改生产。[记录](../agents/branch_ablation_20261031/z3-upstream-assessment/status.md)。

**Z3 default浮点/枚举源码修复（2026-11-01，完成／限定验证）**：独立上游8fbb275分支fix/default-fp-enum-11500中新增受限mixed分发dt2bv→qffp，保留数组/ADT/proof等原路径。红例资源预算unknown→SAT；fpa及4组既有测试PASS、41query预期一致，2真实query假设双侧模型回读为true。未替换生产Z3/Isla、未PR；全Clause7200秒未验。[报告与补丁](../agents/branch_ablation_20261031/z3-upstream-fix/report.md)。

**Z3补丁独立审查（2026-11-01，进行中）**：两位reviewer独立审查源码等价性与动态类型/模型/证明边界，源码哈希冻结；发现问题后修复复审，不把既有自测当独审。[安排](../agents/branch_ablation_20261031/z3-upstream-fix/independent-review/plan.md)。

**Z3补丁独立审查完成（2026-11-01，修订后复验通过）**：两位独立reviewer发现大枚举性能/预算P2及域测试不足，已增加4096模型成本护栏并增强自由枚举域UNSAT回归；原反例关闭。56/110双侧功能执行、成本边界、假设/增量/资源恢复及原模型断言检查未发现正确性变化；最终源码hash冻结。不能保证所有输入都更快或同预算UNKNOWN不变，全Clause未验。[独审汇总](../agents/branch_ablation_20261031/z3-upstream-fix/independent-review/summary.md)。

**Z3枚举策略恢复（2026-11-01，完成）**：按用户要求去掉4096模型成本护栏，恢复受限FP＋枚举dt2bv→qffp；保留增强域UNSAT测试。构建与五组回归通过；恢复后大例default约0.49/0.90秒、qffp约0.045秒，之前几毫秒差异仅适用护栏版。性能P2按用户选择保留开销，生产未改。[记录](../agents/branch_ablation_20261031/z3-upstream-fix/restored-no-cost-limit/report.md)。

**Z3两个最小替代PR（2026-11-01，已发布／有界验证）**：A953e433在default复用dt2bv，Bae64857受限FP/枚举直接qffp；分别独审，A初版lambda类型回退已用现有quantifier probe保护并复审。A90query/18API通过，B独立27query与三API模式通过，作者88/90在60秒内符合预期、另两flags显式7200秒query探针待结果。官方[PR11505](https://github.com/Z3Prover/z3/pull/11505)、[PR11506](https://github.com/Z3Prover/z3/pull/11506)及issue评论已发布；非堆叠方案，未改生产/未验完整Clause。[状态与代码结论](../agents/branch_ablation_20261031/z3-alternative-prs/status.md)。

**Z3 B长query续测完成（2026-11-01）**：两个60秒UNKNOWN的flags探针在7200秒显式预算下均SAT，395.04/436.12秒；结合88项短预算结果，90项均取得预期答案。计时含初期CPU共享/绑核调整，不作严格A/B性能比，完整Clause未验。PR11506及issue11500原评论同步更新。[证据](../agents/branch_ablation_20261031/z3-alternative-prs/B/combined-summary.json)。

**Z3 A/B交叉五重复（2026-11-01，开始）**：发布版A953e433与Bae64857，同八个query workload，各按AB/BA/AB/BA/AB五对；每workload同CPU、不同workload并行，显式SMT7200秒。含两条真实慢flags，记录全部耗时/结果/CPU/RSS与哈希，不改生产或PR。[实验计划](../agents/branch_ablation_20261031/z3-alternative-prs/comparison-five/plan.md)。

## 五重复交叉实验完成（2026-11-01）

最终A953e433与Bae64857，8个相同workload，各版本5次，AB/BA/AB/BA/AB，固定每组CPU，80/80均SAT且退出0，输入和二进制哈希核对一致。无预热，SMT7200秒/外限7210秒；机器共享，独立query而非完整Clause。

墙钟中位秒A/B：NaN0.1456/0.2356、flags6.4469/15.4842、最小例0.3525/0.2135、枚举6×256为0.1636/0.1198、512×256为0.5946/0.0676、1024×256为1.2632/0.0552、flags-7为6.3014/41.4227、flags-11为1.8329/119.0785。四个真实query均A更快；最小及三枚举规模query均B更快。不能外推全workload；短例进程启动/共享负载影响明显，B慢例波动较大（flags-7为41.29–234.50秒、flags-11为85.70–241.24秒）。原计时pilot因wait(timeout)轮询尾延迟废弃，正式80次全部从头重跑，未复用pilot数据。

[全部五次数据与原始证据](../agents/branch_ablation_20261031/z3-alternative-prs/comparison-five/report.md)。

**六成员枚举变量规模复测（2026-11-01，进行中）**：6成员固定，变量64/256/512/1024，最终A/B各5次交叉，共40次；保持旧合成约束，256输入字节核对一致。[计划](../agents/branch_ablation_20261031/z3-alternative-prs/enum-six-five/plan.md)。

**六成员枚举变量规模复测完成（2026-11-01）**：A953e433/Bae64857，64/256/512/1024变量，AB/BA/AB/BA/AB各5次，共40/40均SAT、退出0。墙钟中位毫秒A/B：39.20/29.71、63.34/47.29、70.09/45.64、91.69/52.29，A额外9.49/16.05/24.45/39.40ms。256输入与旧测试字节一致；每变量仅约束不等于C0，另有独立fp.isNaN(x)，不含真实浮点运算耦合；短时进程墙钟含启动/解析，机器共享，不能从跨规格非单调耗时推导算法下降。未改生产/PR。[五次原始数据与来源](../agents/branch_ablation_20261031/z3-alternative-prs/enum-six-five/report.md)。

**Z3 fork主线选择A与数据共享（2026-11-01，完成）**：msuadOf/z3默认main已指向953e433；独立证据分支2dec1be8公开120次数据/12输入/哈希与便携复现脚本（40次smoke通过）。issue11500评论6553829092包含逐次结果、命令及内容，远端回读一致；未替换生产Z3。[交付记录](../agents/branch_ablation_20261031/z3-alternative-prs/status.md)。

**Z3 fork预编译包Actions（2026-11-01，实施中）**：新增fork main原生五平台自动构建/测试/发布流程，显式GITHUB_TOKEN权限，本机打包验证后推送触发；未替换生产Z3。[计划](../agents/branch_ablation_20261031/z3-alternative-prs/fork-actions/plan.md)。

**Z3 fork二进制Actions（2026-11-01，已启用／首次云端构建待完成）**：main32f4df28，五平台native构建/fpa/解压smoke及GitHub Release/SHA256，无外部secret；本机Linux打包与actionlint通过。首轮[Actions41279354596](https://github.com/msuadOf/z3/actions/runs/41279354596)由push触发，尚未宣称发布成功，未替换生产Z3。[状态与验证]( ../agents/branch_ablation_20261031/z3-alternative-prs/fork-actions/status.md )。

**Z3 fork Actions首轮修复（2026-11-01，修订后云端构建中）**：首轮Make目标z3不存在失败，5292580e5改用shell；全新Make目标核对及当前提交本地重编译/fpa/迁移打包通过。最新[运行41279556474](https://github.com/msuadOf/z3/actions/runs/41279556474)进行中，release仍待矩阵成功。[原失败与修订证据](../agents/branch_ablation_20261031/z3-alternative-prs/fork-actions/status.md)。

**Isla使用fork Z3 A（2026-11-01，隔离加载与限定验证通过）**：实际Release5292580e5校验和通过；float isarch副本显式换新libz3，ldd -r/版本验证通过，default种子能力校验未阻塞，FLEQ_S 4.08秒/10条/finished/无错误超时。MRET新旧均partial/unfinished=1，未作完整验收。使用A须新库＋--tastic default；尚未正式重链接/修改生产或分支。[证据]( ../agents/branch_ablation_20261031/z3-alternative-prs/isla-integration/status.md )。

**Isla默认default与Make具体策略（2026-11-01，实施中）**：CLI不传参数改default，Make按已有Clause分组显式qffp/qfaufbv，不增报错规则，保留覆盖；float源码与memory Make分别处理。[计划](../agents/isla_tactic_defaults_20261101/plan.md)。

**Isla CLI默认default、Make具体策略（2026-11-01，已修改／限定验证）**：float缺省Default并支持qffp；memory已有default不重复改；两条源码与runner快照Make的ALL显式qfaufbv、非访存浮点显式qffp，无新增报错、保留覆盖。TDD2/2、4×347目标dry-run及新Z3下CLI不传参数/Make qffp两次FLEQ_S均10条finished。未提交/推送/更新gitlink，未全Clause回归。[修改与证据](../agents/isla_tactic_defaults_20261101/status.md)。

**采用维护者Z3策略（2026-11-02，准备）**：按PR11506扩展原probe，移除fork main A前处理，保留发布CI；先fpa/API/Isla隔离验证，通过后推进main。[计划](../agents/z3_maintainer_route_20261102/plan.md)。

**采用维护者Z3方案（2026-11-02，已切换fork main／新版CI待完成）**：maind5aa015a2正常合入PR11506 head6ef1c356（上游已MERGED），移除全局A，改为扩展原probe并在qffp内dt2bv；四solver/test文件与PR精确一致，保留发布CI。fpa/18API/64模型断言及Isla default/qffp两次FLEQ_S各10条finished通过；不外推旧性能数据，旧Release仍为A。[版本/验证/CI](../agents/z3_maintainer_route_20261102/status.md)。

**编译官方最新Z3（2026-11-02，实施中）**：官方master最新head独立检出/Release构建并验证default修复，保留现有fork与系统库。[计划](../agents/z3_official_build_20261102/plan.md)。

**官方最新Z3编译（2026-11-02，完成／限定验证通过）**：干净官方master1fd1d3613（#11506），Release shell/libz3/test-z3构建安装至.tmp/z3-official-20261102/install；版本含官方SHA。fpa、两个default原查询（flags-11 8.33秒SAT）、18API/64原断言模型回读及Isla隔离default FLEQ_S10条finished通过；未全Clause或切换生产/系统库。[版本与使用目录](../agents/z3_official_build_20261102/status.md)。

**Isla正式切换官方Z3（2026-11-02，实施中）**：用户已授权根/float/memory切换官方1fd1d3613，版本化用户前缀、Make链接参数与正式重新编译，不改系统库/父gitlink；保留在途源码。[计划](../agents/isla_official_z3_switch_20261102/plan.md)。

**Isla正式切到官方Z3（2026-11-02，完成／限定验证）**：用户前缀~/.local/opt/z3-official-1fd1d3613，根/float/memory Make显式链接及RPATH、Release真实重编译，四处程序版本均官方1fd1d3613；根Debug亦切换。6次浮点/定向访存smoke全finished、无错误超时，SMT初始化2/2通过。保留旧系统库/在途源码/既有输出，未提交/推送/更新gitlink，未全Clause回归。[证据与边界](../agents/isla_official_z3_switch_20261102/status.md)。

**2026-11-02：官方新Z3受控消融复测，冻结旧程序避免混入review修复，14workload×三对、固定SMT种子、完整Clause两小时外限及显式SMT两小时，12独立物理核后台已启动、进行中**。[计划](../agents/branch_ablation_official_z3_20261102/protocol.md)。

**2026-11-02：浮点review三项并行完成，assembly/ExecuteAs代码待主集成验证，数据条件非重叠核账已交付**。[计划](../agents/float_review_completion_20261102/plan.md)。


**浮点 review 三项集成（2026-11-02，限定验证／覆盖仍部分）**：真实BF16两批与压缩例13条JSON、78项GCC/Clang检查符合预期，保留Illegal路径及三种表示；ExecuteAs红绿例x8由7修为1027。数据条件6次Clause/40条JSON均finished，补左源sNaN/qNaN及估算正常/次正规活动lane；右源独立及BF16/多lane等义务未闭合。统计尾段快照红绿回归通过，collector11/11＋三表示5/5＋API1/1＋统计1/1；根与runner-float源码同步、正式Release构建及真实make solve smoke通过。独立复审P2关闭。未提交/推送/gitlink更新。[状态与全部证据](../agents/float_review_completion_20261102/status.md)。


**显式语义分支恢复（2026-11-02，实施中）**：按用户预算和特殊值控制流原则，独立GPT-6.1 Sol源码审阅5文件无阻断；先恢复min/max/minm/maxm、f32 NaN出口、十分类、两个mask循环及三个合法性helper。模型按model分类提交7f3f50d/fd71c9a，四配置完整IR、普通严格检查及五IR24步回归通过，Isla f152290已提交；真实make与72项双工具链检查通过；组合七Clause四项完成、三项后台继续。flags算术与饱和仍待消融完结，不以窄域结果代替。[计划](../agents/explicit_branch_restore_20261102/plan.md)。


## 2026-11-02 最终后台验证结果

七项新组合Clause全部退出0、finished、无错误或超时。FVVTYPE 3121.758秒（329条），VFUNARY1 1880.107秒（520条），RFVVTYPE 290.252秒（184条），其余四项15.471–150.914秒；均低于完整Clause7200秒预算。以validation/report.md和summary.json的最终记录为准，旧“运行中”记录仅适用于提交时快照。

单变量消融84/84已结束。flags算术和转换饱和的显式分支B各三次均触及7200秒外限，故不符合本轮恢复条件，保留ITE；不能写成这些情况不需要控制流或覆盖已经完整。其他格式/循环、右源独立NaN、BF16融合及多lane异常等仍有覆盖验证义务。


**剩余特殊值/活动lane控制流与超时定位（2026-11-02，进行中）**：按用户要求由独立GPT-6.1 Sol判定必要控制流后恢复源操作数NaN分类、其他格式NaN出口及剩余真实FP/BF16运算gate；FMA融合数值本身只验证不改算术。另用实验专用SMT调用观测定位flags/sat显式分支超时，不改生产求解器。前置版本模型fd71c9a、Islaf152290、根floatbfe6e43；实施/严格生成/组合预算待验证。


**剩余特殊值控制流（2026-11-02，定向验收通过／最终同步中）**：模型四类提交350a072/f263774/eb17b05/a9fd947，四配置严格生成与普通检查通过，Sol源码/实际CFG/动态结果独审通过。56项定向完整Clause全部退出0、156条JSON、3518断言通过；固定域及vl≤2，不宣称全域完整覆盖。flags超时主要为SMT累计成本，旧sat另有不活动lane先计算造成额外分叉；新活动gate已纠正，overflow显式化须另行复测。详见[状态](../agents/special_control_restore_20261102/status.md)。


## 2026-11-02：独立源NaN与活动lane分支

模型四分类提交350a072/f263774/eb17b05/a9fd947，Isla对应IR提交99a83bb9；四配置严格生成、普通严格检查、五IR25步回归通过。独立GPT-6.1 Sol源码、实际CFG、56项定向结果复核通过。156条JSON、3518断言、正式make solve及GCC/Clang60项编码检查通过。固定域与vl≤2，不代表全域完整覆盖。

flags超时主要为昂贵浮点异常约束导致多次SMT求解变慢；旧饱和实验对不活动lane提前计算，导致额外分叉，新的活动gate已纠正。饱和overflow显式化仍需重新预算实验；flags changed及其余特殊异常分界未全部恢复。见[本轮状态](../agents/special_control_restore_20261102/status.md)和[超时定位](../agents/explicit_branch_timeout_diagnosis_20261102/report.md)。未推送。


**2026-11-02：完整超时归因确认进行中**：按用户要求，路径上界/7200秒任务账、可靠原始query的tactic对照、正确活动lane循环的overflow A/B并行；此前300秒观测不用于排除tactic。见[确认方案](../agents/explicit_branch_timeout_diagnosis_20261102/confirmation-plan.md)。


## 2026-11-02：flags/sat超时完整归因确认

六臂冻结B的qffp/default/smt完整Clause对照均7200s外限exit124，无完整JSON；CPU约99.5–99.7%，更换这两策略未使本轮负载完成。插桩主路径2h账：flags结构上界332、创建256、执行返回150/收集返回149、排队106+collector中1；sat上界1033、创建435、执行返回199/收集返回198、排队236+collector中1。主树/编码辅助树/JSON分别计数。

flags已完成SMT查询约94.5%时间在collector，最长单次1038.658s SAT；sat最长4.819s、16951次已返回查询累积，兼旧8lane溢出组合。两项已返回check无UNKNOWN，外限截断时各一条刚开始的pending。旧源只加活动gate、保留overflow-if，同seed17三次57–64秒完整finished，确认不活动lane过早转换是重要原因。flags干净同具体FDIV_S编码诊断：原路径约束36.50秒，隔离后0.04–0.05秒，同机器码；不能据此直接删除生产约束。

独立review发现并修正计数混合、旧探针残留同核竞争、check边界误归属；先前240/455秒性能值撤回为受干扰诊断。未微观定位原17分钟query为何跨轮变动，不宣称tactic普遍无影响或会话历史bug。生产源码/模型/策略未改。完整证据见[确认报告](../agents/explicit_branch_timeout_diagnosis_20261102/confirmation-report.md)。


**编码约束分离与饱和显式分支（2026-11-02，实施中）**：用户授权，独立Sol源码/IR/实际结果复核；保留完整路径最终验证及全部编码候选，修normal/压缩和异常可达性，四配置同步。见[状态](../agents/encoding_constraint_isolation_20261102/status.md)。

**内存协同接纳审阅（2026-11-02，审阅完成／需修改后接纳）**：Sail-RISC-V c70482a7与Isla bdd047bc的分层方向可接受；9主探针16JSON重现concrete/数组初态分离及GPR漏导出两个P1、异常返回值Sym；另有静态字段求值错误传播缺口。8finished/1partial（动态宽度错误另已复跑定位）；另4次隔离IR断言确认全寄存器访存正常早退漏清零vstart（P2）。IR及模型哈希/预算坐标一致。未修改生产源码或移动分支，未全量/硬件验收。[报告与证据](../agents/coordinated_memory_review_20261102/report.md)。


## 2026-11-02：编码候选约束分离与活动 lane 饱和分支（完成／限定验收）

Isla `cf1aa14`、模型 `6202e23`：辅助编码仅保留指令字段原断言，所有候选仍在完整执行约束下验证；恢复活动 lane 内 f16→i16 overflow 显式分支。独立 GPT-6.1 Sol 源码、四配置 IR、实际 JSON 和官方库 Rust 回归签收通过。

完整旧显式 flags B / 当前正式浮点算术 / 新 VFUNARY0 分别 2626.07 / 1127.51 / 22.33 秒 finished，均 T1/qffp/seed17、Clause 与单次 SMT 各 7200 秒，原配置未缩域；错误及 partial 均零。56 项定向、126 项双工具链、15 项官方库 Rust 回归及真实 Make 入口通过。两版各 1258 条实际见证的指令、编码、完整前后态、返回值多重集合相同；不推断全域覆盖或严格加速比。

五 IR/四配置严格生成和 25 步回归通过；flags changed 与其他未验窄转换仍维持现实现。既有枚举同 Context 重放单测失败单列，不计入通过数。旧 eager lane 饱和 B 初版诊断7200.20秒外限exit124、无完整JSON，不替代新模型验收。根 float 更新组件与证据，本轮未推送。详见[本轮状态](../agents/encoding_constraint_isolation_20261102/status.md)。

**内存协同正确性修复（2026-11-02，修复及Sol独审完成／限定接纳）**：F1–F5沿既有结构修复；独审发现的四个汇编/编码错误出口亦补齐，无未关闭P1/P2。最终Release、Isla lib163/163、12组19JSON/65断言、vstart后态8/8、make C_MUL finished、GCC/Clang38/38通过；四配置5IR及636源哈希/补丁一致，预算79/130/22有效。Sol独立跑两探针finished。既存store动态宽度/MRET Poison仍partial，未全量/硬件验收、未提交或移动gitlink。[实施与证据](../agents/coordinated_memory_fixes_20261102/report.md)、[独审](../agents/coordinated_memory_fixes_20261102/independent-review/report.md)。


**浮点遗留项闭环（2026-11-02，发布已完成／实施准备）**：模型6202e23、Isla cf1aa14与根float a6b6ecd均已非强推到对应正式远程分支，逐项SHA回读一致。接续flags changed、其他窄转换/异常控制流及枚举重放，实施/IR/结果均由GPT-6.1 Sol独审。[计划](../agents/float_review_closure_20261102/plan.md)。

**内存符号化架构调研（2026-11-02，初步结论完成／未实施架构改造）**：核对 Isla bdd047bc 加在途修复与 isla-testgen，比较 angr/KLEE/QEMU/AFL；建议保留 Sail MMU/PMA/PMP 语义与字节数组内容分层，先统一具体/符号状态和最终模型见证，再测量并优化 concrete 快照、alias、checkpoint 与路径规模。旧审阅问题和当前修复分开记录；无新增动态/性能/硬件 PASS。[报告](../agents/memory_symbolization_architecture_20261102/report.md)、[状态](../agents/memory_symbolization_architecture_20261102/status.md)。


2026-11-02 浮点遗留项：旧float a6b6ecd及子模块已安全推送。新模型8ad5e8e、Isla42000be已实现并通过独立Sol源码审查；新IR/完整Clause/动态验收待完成，不继承旧PASS。见 [专题](../agents/float_review_closure_20261102/status.md)。


2026-11-03 用户补充Isla共同参照0008fae最小性原则；两Sol已签18纯数据分支与mask包装收敛候选源码，独立named模型树实施，冻结214版77预算继续，未宣称整体PASS。后续strict/IR/定向/预算分别记录。见[现状](../agents/float_review_closure_20261102/status.md)。

**Sv39 全符号页表实证（2026-11-03，预算实验完成／全量计数未完成）**：指定现成二进制与IR，Bare／具象Identity均1成功；全符号单线程60秒返回415条（76成功／291页故障／48访问故障），8564次已完成检查累计26.629秒；16线程返回3181条仍触限。两条原始数组/PTE见证独立核验通过；完整路径总数及过滤数未知。报告和日志在临时工作树（已不保证存在）。[状态](../agents/mmu_symbolic_experiment/status.md)。


2026-11-03 浮点最小候选已提交e9d69d2（core +16/-74），双Sol源码签收；ordinary/四配置strict及IR来源、数值依赖、必要控制已由Sol独审。e9 flags300组已新跑并独立限定签收，转换与异常等新版本验收接续，完整预算另批准备。冻结214的77项继续，当前尚未整体闭环；权威动态状态见[议题状态](../agents/float_review_closure_20261102/status.md)。


2026-11-03 e9最小候选的源码、严格IR、永久回归及新定向数值/汇编/Make均获Sol分阶段限定签收；77项完整预算新批pool16已启动（初始2，资源门扩容），未宣称整体闭环。当前进展见[议题状态](../agents/float_review_closure_20261102/status.md)。


2026-11-03 最新浮点架构指导：新增显式分支受理论/实测证据门限制，数据流保持原生求解，控制流分类不能自动批准新增fork。GPT-6.1 Sol正重新审定flags changed、窄转换及异常条件；此前数值签收不自动成为架构批准。冻结实验保留，裁决见[议题状态](../agents/float_review_closure_20261102/status.md)。


2026-11-03 最新双门Sol裁决完成：纯flags原因、窄结果选择和十二整数包装新增分支建议REVERT；changed/finite-valid/ROD模式证据不足OPEN，不继承旧架构批准。候选仅在议题目录准备，冻结e9/214实验继续。见[正式逐项裁决](../agents/float_review_closure_20261102/baseline-0008fae/architecture-decision-20261103.md)。

- 2026-11-03 [局部路径合并可行性评估](../agents/localized_path_merge_review/status.md)：当前非完整COW；历史合并有约束与任务保留问题。已制定等覆盖实验，未新增性能PASS。

**局部路径合并方案补充评审（2026-11-03，只读源码核查完成）**：明确 IPDOM/异常返回、独立 solver 合并、事件 guard 与当前 MultiRuntime 的边界；建议先独立批量见证，再限制纯数据区域合并。无实现或新增性能 PASS；详见[状态](../agents/localized_path_merge_review/status.md)。


2026-11-03 用户要求收敛结束float：77处纯data选择回退已按core/V/FD提交为最终候选0f7b8fbc，Sol已签实际源码。OPEN保持并延期memory合流；新IR/限定回归/两完整入口→独审→最终提交正在实施，不再扩通用配置研究，不宣称77全域通过。见[当前状态](../agents/float_review_closure_20261102/status.md)。

- 2026-11-03 [函数线性化三策略评审](../agents/linearization_tri_strategy_review/status.md)：静态评审完成；配置可行但现有 pass 不满足安全契约，Union/ITE_PHI 与断言边界需修正。未实施、未复现崩溃、无性能 PASS。


2026-11-03 三策略实施方案独立复审：self_test 对 Exit/Suspended/Dead 的判定及状态覆盖仍阻断签收；需强化网关、扩展安全检查、统一 CLI 调度。见[复审](../agents/linearization_tri_strategy_review/implementation-review.md)。无新增动态 PASS。


2026-11-03 float最终收敛限定验收完成：模型0f7b8fbc/Isla591693d，77纯data选择回退、OPEN冻结延期memory。Sol已签新strict/IR/104错误变异/安装26步/300状态/819+282+183转换/315异常/双工具链与Make/两完整域入口，最终限定签收无阻断；不声称全77预算或全域覆盖。组件已安全推送回读一致，根float封存接续。见[交付报告](../agents/float_review_closure_20261102/final-report.md)。


2026-11-03 float最终交付发布完成：根float0665526d7e14a207eb9928e282e627584b5635fe固定模型0f7b8fbc/Isla591693d；三远程分支均已非强推并逐SHA回读一致，float与两子模块工作树clean。GPT-6.1 Sol已签实际源码/IR/限定回归及2173路径最终根提交（新生产改动只在子模块；根含审查证据），OPEN冻结延期memory，memory未改未合。最终后发布收据见agents/float_review_closure_20261102/publication/post-publication.json，本轮不为自引用另加root commit。


2026-11-03 float→memory合流启动：固定float0665526d及子模块，目标memory31ef3b9；发现memory Isla两项未提交配置，原样保留。当前仅隔离冲突预检/独立Sol审查，不引入额外功能。见[合流计划](../agents/float_memory_merge_20261103/plan.md)。


2026-11-03 float→memory预检/Sol独审完成：父9/Isla15（dirty叠加16）/模型19配置冲突，另两处自动合并nat/OkErr接口不兼容。六仓HEAD及dirty原样保留，尚未实施合流或新IR/回归。见[预检报告](../agents/float_memory_merge_20261103/preflight-report.md)。


2026-11-04 float→memory正式六步实施中：独立候选merge-float-memory-20261104，按用户SchemaUnion/单最终Model原子failclosed裁决合核心；模型nat/region并集、全量strictIR及联合回归/三Sol分审同步推进，原dirty保护。尚未更新目标或宣称验收通过。见[状态](../agents/float_memory_merge_20261103/status.md)。


2026-11-04 float→memory限定合流发布完成：根memory `29aa4765`、Isla `4d085b14`、模型 `bf861b3e`，三正式远程逐SHA回读及原目标三仓clean均获Sol独立终核。Rust610/665、永久26/104负控、315/300、union9、nat8/helper4、ExecuteAs、定向Make和双工具链通过；原F1/原域访存partial/全域无退化未证与OPEN继续单列，未扩功能。完整索引见 `agents/float_memory_merge_20261103/status.md`。

2026-11-04 基于memory29aa4765启动ALL全量JSON生成：准备核验/资产冻结中，默认三个可用RV64配置共1041任务，RV32入口不支持明确登记；不修改生产实现。见[状态](../agents/full_generation_20261104/status.md)。


2026-11-04 全量JSON批次已正式启动：memory29aa4765/Isla4d085/modelbf861，实际已审bin3e44，ALL347×三个RV64配置=1041任务，12×T1，Clause/路径/SMT各7200秒。79qffp/268qfaufbv按配置，默认128别名/RV32 solve不支持实证登记；资产冻结、FIFO压缩日志，输出临时工作树（已不保证存在）。进度见`agents/full_generation_20261104/status.md`。


2026-11-04 用户要求全量生成仅v128并提并发：旧controller3047417和12个在途任务已定向优雅退出，原122项v128成果哈希不变；新controller367606仅重跑剩余225项，40并发×T2，无taskset/128CPU，预算均7200s。新入口临时工作树（已不保证存在），每15秒更新progress。见`agents/full_generation_20261104/status.md`；启动不代表任务成功。


2026-11-04 全量生成按最新用户指定改为仅v128、10worker×THREADS32、无taskset。旧367606及40个在途任务已定向优雅退出；旧155项产物保留，66项成功继承，89项非成功+192未完成共281新任务。新PID2047613，实测10个isarch均T32/128CPU，入口临时工作树（已不保证存在），进度每15秒刷新。已显式指派 gpt-6.1-terra 监控子代理对该批次持续巡检并输出快照至 `monitor-terra/`。见`agents/full_generation_20261104/status.md`。


2026-11-04 服务器重启后v128续跑已按用户指示完全停止并清理：控制器PID101892、监控采集器PID3837962及底层isarch求解进程已全部终止，临时运行目录临时工作树（已不保证存在）及相关分析文件已清理；机器恢复空闲。历史已归档成果（132项/14085条JSON样例）安全保留于archives。


**历史分支清理（2026-11-09，审计与脚本预检完成／本环境删除阻塞）**：逐一审计三仓25个本地分支，计划清理12个已由保留主线或组件gitlink覆盖的分支；5个未合并分支保留。隔离脚本验证2/2通过，真实预检通过，实际apply因.git只读在修改前停止（删除0）；保留所有worktree与备份。[状态](../agents/historical_branch_cleanup_20261109/status.md)。


**历史分支清理后续与std-gaps核对（2026-11-09）**：Claude已在沙箱外清理12分支，三仓真实引用已回读。std-gaps六项增量中两分页补丁已入isarch，四项向量/配置改动未入；独立副本合并树无冲突且保留x0，无新功能PASS。[状态](../agents/historical_branch_cleanup_20261109/status.md)、[具体分析](../agents/historical_branch_cleanup_20261109/std-gaps-analysis.md)。


**std-gaps合入isarch（2026-11-09，实施与验证中）**：用户已授权完整合并；独立副本进行类型检查、IR重生及回归。[状态](../agents/isarch_std_gaps_merge_20261109/status.md)。


**std-gaps合入isarch（2026-11-09，候选完成／全部要求的限定实测通过）**：模型cbb4766f、Isla79d0e335、runner fb9916b9。普通/SYMBOLIC严格类型、新v128 IR、path merge6、executor396/5忽略、Python153/210子测试、向量22、原生fuzz20/20认证及20次变异均exit0。收尾脚本通过真实预检与隔离执行验证，原.git只读，原引用导入和源分支删除待Claude沙箱外执行。[状态](../agents/isarch_std_gaps_merge_20261109/status.md)。


**origin历史分支清理（2026-11-09，审计与脚本准备中）**：用户授权清理10个已删除本地分支对应origin分支；真实dry-run因网络不可达失败，未修改远端。[状态](../agents/origin_branch_cleanup_20261109/status.md)。


**origin历史分支清理（2026-11-09，审计/参数校验/隔离验证完成，真实网络操作阻塞）**：10条目标，9条主线或组件覆盖、p0-replay明确退役（24独有提交不记整枝合并）。3项隔离验证通过；三仓真实dry-run因网络不可达退出128，未删远程或prune。外部--apply脚本已交付。[状态](../agents/origin_branch_cleanup_20261109/status.md)。


**全部分支推送与暂存区清理（2026-11-09，审计/脚本准备中）**：12分支与必要archive提交先推送；11个Git存储47条worktree记录中3处暂存共223条；仅清索引且保留工作区与备份。[状态](../agents/push_index_cleanup_20261109/status.md)。


**全部分支推送与暂存清理（2026-11-09，审计/脚本/隔离验证完成）**：12分支+5archive发布计划参数通过，网络不可达未验证全部远端引用；外部已清三处223条暂存及唯一dead记录，本轮终核cached空、文件保留。207条历史精确覆盖，16条旧源码/缓存独立保存；不称全部已合并。两项隔离验证通过。[状态](../agents/push_index_cleanup_20261109/status.md)。


- 2026-11-09 [暂存区外审计与清理](../agents/unstaged_cleanup_20261109/status.md)：52个工作目录审计完成：恢复79份未暂存文件、删除4538个文件；独有实现和历史证据保留。未测试，未计算或比对哈希。


**std-gaps合入isarch（2026-11-09，候选实施与限定实测通过）**：模型cbb4766f；双模式严格类型、v128 IR重生、path merge6、executor396/5忽略、Python153/210子测试、向量22、原生fuzz20认证/20变异均exit0。原仓库导入待沙箱外执行。[状态](../agents/isarch_std_gaps_merge_20261109/status.md)。


**2026-11-12 scheduler 热重载候选（待合入）**：scheduler 热重载／动态CPU独立候选已交付；配置、队列、RSS、drain与CPU准入已实现，暂不支持在途接管。全套178项通过后仅作收尾核心26项及并行命令兼容2项验证，编译和相对当前根仓补丁 --check通过；未应用根 scheduler，待 Claude 合并。[报告](../agents/pathmerge_remote_20261110/scheduler-hotreload-report.md)。

**cache-fuzz E-cfg（2026-11-13，限定缓存检查完成）**：独立R9 dirty基线＋schema2／自动初始corpus增量，24项相关测试完成。用户指定E-cfg／IR、固定satp和LOAD/STORE形态、GPR符号化、class_cap=1／path_cap=4；双缓存各148路径、582／584类，探索903.652／535.402秒，均在2h内。现场／缓存／judge类身份完全一致，初始corpus全部认证，各50/50 mutant接纳且认证，缓存执行退出0、无新探索。4090复用已认证corpus完成一次加载／完整judge／1个认证mutant，717.895秒、582类一致、退出0；首次冗余bootstrap主动取消5464.637秒／143并留证，不计超时或PASS。全部进程／主控已退出，远端预约0；未Git提交。[最终报告](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md)、[结构化汇总](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/ecfg-final-summary.json)。

**cache-fuzz 验收边界**：两缓存均保留来源场景的68条排除内容区错误、manifest partial；只确认已捕获路径及path_cap=4导出的类，不称完整Sv39覆盖。初次从缓存生成corpus仍有串行成本；旧全开符号PMP7.5小时未收敛、PMP全许可且开放根PPN的LOAD2h超时均保留为已知局限，不再重跑。实现、配置、来源及全开旧轮结论分开记录，数据有效性靠judge，不以哈希为门槛。[场景边界](../agents/fuzz_strategy_20261112/exp/cache-fuzz/inputs/config-audit-ecfg.md)、[全开历史](../agents/fuzz_strategy_20261112/exp/cache-fuzz/result-full-open.md)。

**原语A/B/C（2026-11-13，完成并接纳本地基线）**：KF1完整29.849秒／6条，MVVCOMPRESS完整9.363秒／18条；合并后11目标全部通过，25任务按预期结束、888旧输入全部接纳且后态一致。主progress／final-status均298/347（286＋12，KF1不重复计数）；基线为isarch-primop-abc-v1／严格R5／模型bc5aa9a2，本线controller与预约归零。仅RV64D/V128限定验收，非347全复验，不push／改gitlink。[报告与采用位置](../agents/pathmerge_remote_20261110/primitive-impl-results.md)。

**fflags R10（2026-11-14，714已过／首目标UNKNOWN）**：六回归完整，714旧输入全部接纳且后态一致；现有源码本地验证/独审均过。五目标交daemon仅RFW/4090实跑，末次RSS至少40.9GiB、无已记录SMT错误后SSH失联；结束未确认，本线只取消该job，daemon自行退出，其余四目标未启动。先恢复只读确认旧进程实际退出，不能重放或自起controller；未并入，不改CURRENT。[报告](../agents/pathmerge_remote_20261110/fflags-isla-report.md)。


**scheduler 单任务内存保护（2026-11-13，已提交）**：master fdfbf6ca，纯RSS／scope OOM只结束job，取消节点内存底线全停；193项全量及5项收尾核心通过，4090／preston用户scope已验证并启用。[报告](../agents/pathmerge_remote_20261110/scheduler-memguard-report.md)。


<!-- impl-3c-current -->
**通用合并第3c块（限定验收完成，全符号性能未验证）**：读取条件改用SMT定义共享，94项相关测试经分组及定向复验通过，一次release；E-cfg153.245秒／19路径／complete／RSS约0.38GiB，旧582份和新67份双向具体语义一致。ret_val符号显示差异保留。全符号LOAD／STORE各一次295秒名义外限均124、无完整DAG，RSS约3.62／3.67GiB，末周期missing_arm均0，步数预算拒绝1019／850；下一步须单独判断大区域成本，不能宣称整体提速。进程全退、不提交。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3c-result.md)。

<!-- impl-3d-current -->
**全符号第3d块（完成，限定结论）**：共享daemon四项各跑一次，3c LOAD／STORE 2759.081／1028.869秒均complete、3193+342／2059+152终态，各3/3新代表judge通过；3a LOAD 5822.697秒触发32GiB RSS保护、无DAG，STORE 5024.726秒complete、31363+1512终态。3a STORE交叉judge 1503.198秒／124未完成，不签收跨版本全域一致性；跨节点不算版本加速比。剩余3c拒绝region_escaped 3402／1512、step_budget 3321／1476，只记录、不实现。全部本轮请求退出已确认，不改源码、不提交。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3d-result.md)。


<!-- impl-4-current -->
**全符号第4块（完成，未接纳提速）**：通用计时诊断与8项定向回归完成；诊断LOAD／STORE分别1970.572／1215.574秒complete，最大共同成本为区域外求解。查询策略实验LOAD外限124、STORE负收益，改动已撤回；最终只保留诊断。每场景6新＋3旧代表完整judge全部通过，限这18份输入。8项请求全部最终退出、优先级始终0、未取消、不提交。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-4-result.md)。



**2026-11-14 消融实验（前置审计后待决定）**：原3d缓存的模型内部错误、全符号输入域与Rust testcase支持范围需要先明确处置；冻结L1对六份旧judge完整样本均在terminal字段反序列化时拒绝，未进入仿真。完整corpus及四臂未运行，不推反馈有效性。需选旧缓存硬件交集或硬件平台／非对齐一致后重建缓存，并明确既有Rust前置改动整合文件范围。独立树已建立，无本轮scheduler任务，未提交。[选项与证据](../agents/fuzz_strategy_20261112/exp/ablation/result.md)。


**2026-11-16 消融v3（正式运行中）**：共同硬件输入域经通用接口实现，变异11项、适配2项、fmt／release通过；4090两探针各128/128目标路径judge及L1通过，64/64小跑有效例、四组首请求逐字段一致。40例三方一致、24差分不一致，无新增独立重放签名候选，R-XS-001为case0。正式32000例已冻结并提交，每任务12h；用户直接改为seed42限定4090、seed314159限定preston，两LOAD已分别运行、STORE排队，禁止改nodes或重复提交，仍不能判断反馈效果。旧数据不混入，不提交／合并。[状态](../agents/fuzz_strategy_20261112/exp/ablation/status.md)。

<!-- fullsym-plat-current -->
**2026-11-15 全符号香山平台实验（已执行并收尾）**：冻结78a2f132／原低端PMA=hole，12项探索为2 complete／8外限124／2 panic134。主LOAD／STORE均无DAG（7323.804／7325.243秒）；仅非对齐已触发终态查询60s超时panic；PMP为最大已定位新增求解热点。旧fullsym两项各6/6新代表完整judge通过。16个scope全退出，OOM0；未改源码、未作Git写操作。不转署T1新MMIO配置；涉及Isla的后续处理只列问题。[最终报告](../agents/fuzz_strategy_20261112/exp/fullsym-plat/result.md)。


**2026-11-15 物理地址调查完成**：当前emu／NEMU 43地址＋4刷新补测完成，普通RAM为 `[0x80000000,0x80000000000)`；19个MMIO地址skip，设备差异不能按GOOD计一致。T1低端PMA修订、CLINT专项判定仅给建议，本轮不改生产、不提交，无在途进程。[结果与证据](../agents/fuzz_strategy_20261112/exp/physmap/result.md)。

<!-- pma-target-design-current -->
**PMA 与 CLINT 禁区设计（2026-11-15，设计完成／未实施）**：建议 PMA 解析和编码集中到 RISC-V target，权限／接线／测试范围分开；禁区在物理访问处约束并由 corpus／变异复核。Sail AMO／uncache 能力缺口及旧缓存缺记录的迁移已列明；六步 TDD 计划和待定项见 [设计](../agents/fuzz_strategy_20261112/exp/pma-target/design.md)。仅静态和文档检查，无动态 PASS；不改生产、不运行实验、不提交。

**2026-11-15 PMA 第1、2步候选交付，待 Claude review**：指定独立树完成迁移、新 namespace／元数据及通用生命周期；44项定向、fmt、编译检查、一次release与两次真实配置启动通过，九段编码逐值一致；未提交、未合并，第3–6步仍未实施。[交付与证据](../agents/fuzz_strategy_20261112/exp/pma-target/impl-1-result.md)。此前设计条目的“未实施”指设计阶段。


<!-- pma-semantics-current -->
**2026-11-15 原子／非对齐语义调查完成（方案未实施）**：标准、香山与Sail对照及AMO／SC补全建议见[报告](../agents/fuzz_strategy_20261112/exp/pma-target/semantics.md)；普通非对齐MMIO目标应为access_fault，但Sail拆分前检查尚缺。本机六程序完成、一个DUT5／NEMU4分歧中止，后两项未测；不改生产、不提交，无在途任务。

**PMA 后续修订（2026-11-15，候选待 Claude review）**：撤回上轮namespace方案，仅保留 `[[pma_regions]]` 与同表可选元数据；44项定向、fmt、编译检查、一次release和真实配置启动均已重新通过。LoadedConfig／Target／cache兼容不变，未提交、不push；后续禁区改用已有内存数组约束与配套配置，不再需要调用前置条件接口，本轮未实施。[最新报告](../agents/fuzz_strategy_20261112/exp/pma-target/impl-1-result.md)。

**2026-11-15 PMA 第1、2步已合入本地主线**：`isarch@1205968e`，父gitlink同步。只使用永久兼容的 `[[pma_regions]]`，atomic／backing只记录；九段旧编码逐字段一致，44项定向、fmt、独立release和真实配置目录查询全部通过。审查修正本次通用枚举夹具的模型名残留及过时注释，指定工作树已清理；第3–6步、AMO／SC／非对齐模型缺口未实施，无长实验、不push。此前候选／namespace说明限合入前版本，用户已取消namespace。[本轮命令、证据和边界](../agents/fuzz_strategy_20261112/exp/pma-target/impl-merge-1-result.md)。

**全符号超时攻坚（2026-11-16，本轮交付／完整性能待复验）**：独立56bae3f2分支提交11bc6c2b，终态Unknown／SMT超时转为丢弃、计数和partial；提交见证复用及符号改绑失效已修。最终55项定向回归、6/6份Machine／PMP OFF字节读写完整judge通过，限这六份输入。审查修补前的冻结候选LOAD6556.210秒RSS超过32GiB、STORE3984.245秒scope OOM，均143且无DAG；增大预算实验撤回，默认8192。最终改绑修补后未重跑整Clause，不签性能PASS；PMP长区域和内存组成仍待处理。本任务28项请求全退出并确认，不push、不merge。[结果与版本边界](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/result.md)。

**2026-11-15 普通非对齐候选（限定验收完成）**：父仓库 `775031d4`／Sail `1c44b505`／Isla `83b66fd8`，严格IR、30/30 judge与策略单测通过；不合并、不push，未验证范围及既有全符号启动问题见[交付](../agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-result.md)。


**普通非对齐合入（2026-11-15）**：Sail `bddb0d29`／Isla `8799be8e`；逆序提前翻译回归已修，新严格IR（110.904秒、164份模型输入逐文件一致）、32/32完整judge、策略单测及fmt通过。旧全符号目录查询问题未修；T1／超时攻坚采用新模型需重生成IR，消融第一阶段仍冻结旧缓存。不push。[合入、证据与边界](../agents/fuzz_strategy_20261112/exp/pma-target/impl-misalign-merge-result.md)。


- 2026-11-16 64GiB长期复验更新：用户已在本机运行约9小时并停止，末次RSS峰值19.42／34.26GiB，热点和内存快照已只读补取；当前不重跑基线。原调度等待取消仍仅指mem-run历史回合。[最新分析](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)、[旧回合边界](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/mem-run-result.md)。

- 2026-11-16 全符号短探针下一步：优先评估通用的失败入口短预算试探＋定期完整重试，尚未实施。undo双T16／15m／外限20m探针约13分钟收尾，12分钟预算失败仍约93—95%，STORE后段RSS增长加快；旧T32及不同负载不作版本加速比，不签性能接纳。两项已取消确认，未提交、无遗留；本轮无judge／长跑。[实测与建议](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


- 2026-11-16 全符号性能目标仍开放：A／B／C／D均未整体过门，全部任务退出确认；D43项有限验证通过但LOAD合并比例下降，STORE仅优于undo，不judge、不延长、不提交。下一步优先找能覆盖主要热点的实际重复查询／区域工作。以后12m起步，有希望才30／60m，含停止宽限的单次总外限≤2h。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-16 全符号配置二分已完成：同9b/旧IR的9项STORE T16短测全部退出，实际外限20m、每批≤3；PMP启用组能独立重现约97%预算失败，非对齐放大内存/收敛成本。双关588.621s complete；PMA misaligned字段未见改善证据。70项差异及数据见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 顶部；不改源码、不提交，缓存A/B/C/D暂停。

- 2026-11-16 通用查询去重已保留为独立提交53a83324（9b基线）：最终16项有限回归、关闭合并诊断6/6 judge通过；代表985→800查询，未合主线。当前待分段稳定后整合及全域非退化／叠加复验，旧LOAD 5m比例下降与主线前置变更继续单列。[交付与边界](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter-dedup-result.md)。


- 2026-11-16 通用分段与去重已完成本轮有限交付：纯分段6c22584f、叠加e37858ba，15／32项定向与各6/6完整judge通过；T32程序2m／外限3m短测，STORE热点21次成功分段、7512步查询900→732；STORE合并比例/RSS非退化未通过。保留提交，不合生产主线；下一步核对固定工作量与继续前沿成本，按30s/1—2m→5m阶梯，不改配置/模型。11项新增任务全退出确认。[当前状态](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)、[提交与数据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。此前A—E/配置二分及去重待叠加条目为历史边界。

<!-- judge-cost-current -->
**judge 成本优化（2026-11-16，有限验收完成）**：独立96c41a82候选，4项回归与64＋32逐字段对拍通过；初始认证8.81×、固定mutant批18.21×。真实LOAD25.6分钟76个完整硬件观察（70 agree、6分歧），20个取消基础设施失败排除；旧30分钟32个。全部10项退出，无遗留；不提交、不合并，不外推全域或反馈排名。[实施、证据与遗留](../agents/fuzz_strategy_20261112/exp/ablation/raw/judge-cost/result.md)。

- 2026-11-17 全符号合并单线：独立fef41037，30秒T32曲线显示翻译仅占0.262%、Z3主导，不做A；整函数重复性前缀不足，不做B。通用事件过滤配置化及诊断保留，10项定向/fmt/release、6/6 judge通过；基础配置未改，无在途，完整DAG目标未达。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 求解器定位任务1收尾：独立62de535c修复dump枚举名字冲突并加有界导出，5项回放/fmt/release通过；T32/30秒捕获第2/4/6/8轮，离线每批≤1分钟。公式增长与进程状态共同影响，收窄/切片/命名前缀/策略均未压平，未改生产策略，无本路在途；完整慢因及完整DAG仍未解决。PMP开启judge由另一会话负责。[证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 进程内差距定位：独立69a12005，T1/4/8/32短测＋10项同Context配对确认原RegionQuery增量/搜索状态可放大约4倍，但fresh有慢反例，不改生产策略；6项回归/fmt/release通过，7项均退出。完整DAG及13倍精确分摊仍未完成。[当前状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)／[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 fresh A/B收尾：独立a8051515，native全量fresh未改善，改做迭代边界前缀固化（默认关闭）；10项定向/fmt/release、6/6 PMP OFF judge通过。LOAD同第9轮34.76→19.54秒，STORE仍退化，未默认启用或签全域非退化；11项已退出，性能最长1分钟，无本路在途。[状态](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)／[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 见证求值：独立26f76c97默认关闭；影子6–9轮成本覆盖均≥80%、误报SAT为0。限定回归/fmt/release与6份PMP OFF完整judge通过；5份PMP ON已接纳输入期望后态一致，但两项探索Timeout，非完整差分。T32/30秒同二进制根成功合并／终态未降，2分钟LOAD19／STORE20轮、完整64轮仍0，性能门槛未过；不默认启用。16项已退出、无本路在途，未合主线/未push。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 局部补全诊断：独立c9aa36f6默认关闭；原生SAT本已刷新见证。T32/30秒STORE两个热点490个SAT全部固定旧赋值冲突，A=0、未知0，停止“固定旧值只补新变量”方向，未做执行快路及无候选的1分钟A/B。14/11/10项套件、fmt/release、6份PMP OFF完整judge通过；5份PMP ON有限后态一致，整体探索仍Timeout。4项已退出、无本路在途，未push/未合主线。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 可选布尔证明预算：独立1d0f0f62默认关闭；首版分支类型复用范围错误已由红测修补，BranchFeasibility不继承预算，r1排除。修补版T32/30秒同二进制额度1048576：LOAD12→12轮、STORE15→12，第10轮下游分支查询约2.4→7–8次、总SMT更高，停止不升1分钟。有限回归及6份PMP OFF judge通过，5份PMP ON期望后态一致但探索Timeout；11项已退出。未push/未合主线。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。

- 2026-11-17 最佳组合阶梯：源码不变1d0f0f62，冻结26f76c97仅见证快路开，T32。STORE5/10分钟最大26/32轮，LOAD10分钟33轮，未观察完整64收尾；RSS峰值4.11/4.97/5.43GiB。单调用64轮SMT外推线性约STORE107/LOAD90min、幂律169/172min，非实测；单成功路径PMP1–18次，完整clause路径与重试因子未闭合。不能签clause≤2h，放弃2分钟代理门槛。3项已退出，无新优化／源码提交／push。[报告](/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 出口统一验证：独立26f候选保持默认关闭，T32同二进制30秒LOAD/STORE吞吐48→16／32→14，查询回退区域外，无完整轮次改善；6/6旧judge通过，但PMP五份短测未完成，语义门未过。区域回归仅复现基线同3失败，未新增失败；7任务已退出，不提交、不合入，clause≤2h仍待解决。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 断言义务收尾：修好本分支3项回归（96c41a82均通过），最终区域107/107、查询去重11项及6份旧judge通过；T32短测推进到64轮展开但未完成出口提交，五份PMP输入仍未完成验证。12项任务已退出，保留默认关闭候选；未push/合入，后续选项见报告。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 义务域修订停止：4份补采检查在入口/前序/类型域下cfg=0x10、A=NA4反例仍SAT，固定模型复核通过；加回自身成功条件才UNSAT。按停止条件停STORE30秒，T32终态/分钟32→14，目标完整提交0；107区域/14查询义务/2诊断回归通过，2探针均退出，默认关闭未提交。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)。


2026-11-17 常量假断言死臂收尾：指定segment-dedup树HEAD1d0f0f62+未提交前置/修补，两处复用带完整守卫的死臂事务；T1–T4、111区域（5忽略）/14查询义务/fmt/release通过。30秒T32/4090的STORE吞吐24→48、LOAD48→72个终态/分钟，但完整64轮提交均0、RSS上涨，按简报不升级；pmp2开启侧judge未完成，双方后态一致及目标下游耗时未验证。9任务已退出，无本路在途，不提交/合并/push。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


<!-- pmp-small-count-20261117 -->
2026-11-17 PMP条目数0/2/4诊断收尾（仅诊断，count=N）：24项T32/4090探索至120s均未完整，count=0的LOAD/STORE仍有pt_walk预算失败；1份可读partial、1份缓存碎片，35样本读回成功。四项resident比较0份，一项缺pmpaddr_n panic134，语义未验证。29项退出全确认、OOM0；最大返回SMT77.582s/RSS峰5.536GiB。未升5/10分钟，未改源码/基础配置，不提交；完成曲线、每路径PMP调用分布和64条目目标仍开放。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md)、[状态](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


2026-11-17 纯函数摘要原型：步骤 1–3 限定通过，真实闭包与人工五项读集一致；2／3／4 轮完整返回关系、正常域与读取守卫差异均 UNSAT，写后重建及形状／枚举验证通过。24 项定向、真实 IR 1 项、区域 111 项（5 忽略）、去重／义务 14 项及 fmt 通过。指定 `516b4608` 独立树未提交，默认关闭、无在途；正式写入通知、真实 64 轮、下游查询与性能尚未实施，只留方案。[当前状态](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md)。


<!-- deadarm-2min-20261117 -->
2026-11-17 死臂候选2分钟对照收尾：516b4608仅加默认关闭诊断，1项只读/111区域（5忽略）/14去重义务/fmt/release通过。四项T32/4090、程序2m/包装130s/scheduler3m全退出；候选STORE/LOAD均52轮、完整64轮提交与出口开始均0，限时截在展开。单轮中位约0.43→3.8秒且check0；RSS约8GiB、末段约3.2GiB/min增长。目标下游无样本，不升5/10分钟；未提交，未动他路。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2-分钟对照)。

<!-- per-round-cost-20261117 -->
2026-11-17 每轮耗时归因收尾：f3cf4715仅默认关闭诊断，同二进制T32/4090的STORE关/开30s各一次；1项分账/111区域（5忽略）/14去重义务/fmt/release通过。native push/pop/assert占增长65.27%（16–25轮53.03%），CPU样本约73.2%循环栈经过Z3_solver_push→内部化/位爆破；保存点克隆仅3.19%，未归因时间10.95%。已按>=50%停止，不升档、不跑LOAD、不实施方案；2项退出、无OOM，不提交，未动他路。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#每轮耗时归因)。

<!-- lazy-z3-scope-current -->
2026-11-17 延迟Z3作用域收尾：独立a286b00c默认关闭候选，T1–T5/区域116（5忽略）/去重义务14及fmt/release通过；额外事务1项基线同失败。30秒斜率STORE/LOAD下降43.5%/42.0%，2分钟64轮提交30/29、基线0/0；RSS10.38/10.51GiB、下游22–26秒及终态下降仍待处理。PMP两输入judge未完成，完整DAG未验收。10项均退出、OOM0，无在途，不提交/合并/push。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域)。


<!-- lazy-pmp2-judge-current -->
2026-11-17 延迟Z3作用域PMP=2补验：96549e16/原冻结程序，--timeout为逐路径预算；放宽墙钟至5分钟后双方均进入resident。关闭侧sample0未接纳、sample1接纳一次，147个后态寄存器及内存/返回与历史普通模型一致；开启侧恢复1923路径后32GiB scope OOM，成对语义未验收，按停止条件不升10分钟。6项全退出/无在途，源码与基础配置未改、无Git写操作。[证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟-z3-作用域-pmp2-judge)。


<!-- whole-clause-20261117-current -->
2026-11-17 整条clause定位已收尾：冻结lazy-scope/完整配置/T32/4090，两线各32次64轮提交，PMP后PMA范围查询中位STORE65.634s/LOAD47.492s。STORE226.083s触32GiB scope OOM，LOAD数据够后取消195.651s；正常终态0/0、无DAG，pt_walk本窗口未重现。2项全退出，无在途，不提交；剩余PMA查询与内存问题、全clause验收。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#整条-clause-运行)。


<!-- store-64g-20261117-current -->
2026-11-17 STORE 64GiB 本机已收尾：最新 brief 改派 `public-Super-Server`，T32／7200s程序／7500s外限，实际一次STORE在scope 181.767s触64GiB OOM、scheduler 188.841s退出137。32次PMP64提交、正常0／SailException9、无DAG；PMA已返回查询占T32时间容量33.35%，更多推进至pmaCheck／phys_access_check仍未完整。两项启动失败未进入STORE；三请求全退出、无在途，任务资源覆盖清除，源码／基础配置未改、不提交。旧4090预检章节保留；剩余内存归因、PMA后续与完整clause验收。[报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#store-64gib-整条运行本机)。

<!-- no-budget-20261117-current -->
2026-11-17 区域预算候选的真实热点收益/完整DAG仍待验证：TOML/CLI及-1关闭实现完成，118区域/14去重义务及有限检查通过；同二进制T32/PMP=0/4090的30秒与2分钟StepBudget均0，未重现热点，不签性能收益。8请求执行退出确认、OOM0/在途0，不提交/合并/push。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域预算可配置-1-关闭)。

<!-- no-smt-current -->
2026-11-18 无 SMT 候选实验已按内存停止条件收尾：96549e16独立树未提交，两个单变量开关及全关／第三种均默认关闭；8定向、118区域（5忽略）、18去重义务、双格式缓存1与摘要2及fmt/release通过。T32本机64GiB：全关LOAD115.489s零check仍scope OOM，无完整DAG；第三种仅30s，长档未测。26请求中22执行、4启动前取消，全退出无残留。剩余关系／状态内存、动态切片形状与a+b缺声明问题；完整clause目标仍开放。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-生成-dag)。


## 2026-11-18 分段去重线开关迁移

16项TOML／CLI迁移及默认对照、有限回归已完成；PMP=2本机310秒仍在探索，sample0／1及后态一致未复验，Git整合留Claude。单次任务已退出无遗留，不签整体合入PASS。[结果与选项](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#分段去重线环境变量改配置)。


<!-- lazy-judge-signoff-20261118 -->
2026-11-18 延迟作用域语义签收未完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧仅一次T32本机96GiB；逐路径30s/包装310s/外限360s，实际311.451s返回124，仍在探索、2853条已保留路径，0份judge。scope峰5.340GiB、采样RSS峰5.307GiB、OOM0；未进入resident，不能证明大内存解决历史OOM。只读确认全部恢复solver同时保留，已描述按路径/有界批次判完释放方案，未实施。已退出无遗留，不改源码/基础配置，无Git写操作。 [结果与选项](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟作用域语义签收)。

<!-- lazy-judge-signoff-attempt2-15m -->
2026-11-18 延迟作用域语义签收第二次完成：原冻结程序/96549e16、PMP=2完整两输入，开启侧本机T32/96GiB仅一次；逐路径30s、包装900s、scheduler外限1000s。403.234s退出1，探索332.617s保存2810路径，恢复17.845s、judge25.547s；sample0未接纳，sample1接纳一次且guard_unique/post_unique为真，148前态/147后态寄存器、前后内存与返回逐字段同关闭侧及历史模型。scope峰68.816GiB、RSS采样峰68.586GiB、OOM0。有限两输入签收PASS；探索partial/394路径超时/3模型异常，全域等价与完整DAG未验证。本任务已退出无残留，不改源码/基础配置，无Git写操作，首次报告保留。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#延迟作用域语义签收第二次15-分钟窗口)。


<!-- nosmt-memory-attribution-20261118 -->
2026-11-18 无 SMT 内存归因完成：bf1ef7a2／原 isarch-final，本机 T32／64GiB；精确60s开销过大后用100s存活分配采样。91.63s RSS32.959GiB，Rust31.002／Z3约0.579GiB，记录载荷深复制24.569GiB；返回前沿记录随折叠序号二次增长，64轮后下游继续复制。最小方向是共享不可变历史与读取载荷（未实施）。未取64GiB时刻堆快照、未验证STORE／完整DAG／judge；4请求全退出、无scope OOM或遗留，不改源码／配置，不做Git写操作。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-内存归因)。

<!-- resident-batch-current -->
2026-11-18 resident judge 分批恢复候选收尾：指定 caa1b084 独立树，默认批大小=T、flag/TOML；3新TDD、118区域／14去重义务／7转储／60配置／3 CLI、release/fmt通过，exec原76＋7缺IR失败保持。本机T32／96GiB，4260路径134批、8520次bind，solver峰32、scope峰7.355GiB（历史68.816）；接纳报告及全部Sample字段同历史。守卫记录编号不同导致历史整行字节FAIL，按最保守停止，不签整体严格验收、不投4090；1项实际模型执行已退出无残留，不提交／合并／push。 下一步为同批真实路径严格对照。[结果与未验证项](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#resident-judge-分批恢复)。


<!-- shared-history-judge-signoff-20261118 -->
2026-11-18 共享合并历史两输入有限语义签收PASS：冻结isarch-final，本机T32／190GiB、逐路径30s／包装900s／外限1000s，518.199s退出1；探索386.879s保存3935路径、judge59.763s。sample0未接纳、sample1唯一接纳，148前态／147后态寄存器、内存及返回逐字段同关闭侧和历史模型；scope峰111.471GiB／OOM0。探索partial／222路径超时，完整DAG与全域等价未验证；实际judge仅一次，前置127启动失败原证据保留，所有请求退出无遗留，不改源码／基础配置、不提交。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#共享合并历史语义签收)。


## 欠账验证（isarch@fe2c9e08）

2026-11-18，当前fe2c9e08的PMP=2两输入与4090／62GiB以内judge均通过有限语义签收：本机3618路径、scope峰5.112GiB；4090 2847路径、scope峰4.706GiB，solver峰均32、OOM均0。sample0未接纳、sample1唯一接纳且前后状态／内存／返回同参照。两项均已退出；探索仍partial，完整DAG／全域未验收，不改源码或Git。共享controller继续服务另一会话任务。 [结果与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#欠账验证isarchfe2c9e08)。


<!-- ast-simplify-20261118 -->
2026-11-18 表达式化简与共享评估完成：fe2c9e08／T32／4090，LOAD和STORE各120秒取得8份PMA慢查询，选5份离线；约572万展开节点已共享为3683–3696个DAG节点。三种通用化简均仅少65次树节点出现、DAG反增2，内部化计数完全相同；完整重放无稳定收益，按brief不实施生产开关、不做候选在线A/B或合并签收。6项实际请求全退出、OOM0；controller继续服务他路。源码未改，无Git写操作，完整DAG与未化简assumptions收益未验证。 [证据与未验证项](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#表达式化简与共享)。


<!-- nosmt-mem-signoff-20261118 -->
2026-11-18 共享终态保存历史6ff879d5通过有限签收：本机T32／96GiB、程序900s／外限1000s，2911路径／91批／5822次bind全部完成；sample0=0、sample1唯一接纳，148前态／147后态寄存器、内存／终态／返回及按序守卫赋值均同fe2c9e08本机参照。scope峰4.763GiB、OOM0；现有非空记录缓存回归实际1项通过、DTO记录1→1。探索partial／376路径超时，不签完整DAG／全域；5请求（含2次启动127及一次0项筛选）全部退出，无遗留，不改源码／基础配置、无Git写操作。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#共享终态保存历史语义签收)。



<!-- config-layout-20261118 -->
2026-11-18 配置统一迁移候选已实现并完成限定回归；默认ITYPE两侧48945字节一致。待Claude按仓库边界应用树外scheduler／78份Sail配置／根术语迁移补丁后整合；实际旧配置尚未改，新二进制会拒绝它们，不能记全仓迁移完成。整组exec短测未完成。[报告与补丁](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#配置统一迁移)。


<!-- flat-merge-20261118-final -->
2026-11-18 平铺队列候选完成：fe2c9e08独立树＋未提交增量，新增开关位于execution_limits顶层（recursive默认，ordered_events=false默认）。区域127/5忽略、去重义务14、共享历史4、配置/CLI各1及fmt/release通过；4090六项T32/30s全部按窗口退出，OOM0，无本任务遗留。flat更早产出正常终态，但跳过有环区域且查询成本增加，不签算法提速／完整DAG／全域语义，不建议合并、不做judge。 当前仍缺平铺循环／死臂清理、同支持域对照和真实两输入签收。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺队列合并angr-式)。


<!-- nosmt-merge-newconfig-20261118 -->
2026-11-18 无SMT与内存修复配置整合完成：任务分支perf/nosmt-memory-20261118@fc7cc763合入isarch@ae8db4b3；四字段仅在solver，限定回归、默认ITYPE48,945字节一致、30秒LOAD零check／72个uncertified异常候选通过。LOAD退出124、无manifest／完整DAG，新版本PMP=2未验；三项全退出无遗留，已提交任务分支、未push或合入主线。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-与内存修复并入新配置结构)。

<!-- region-newbase-20261118 -->
2026-11-18 区域合并利用率第二轮完成：任务分支d9491ef9合入固定isarch@fc7cc763并迁字段，保留预算缺省关闭。无SMT/T32/本机八项120秒四组合均退出；16层侧每项576次深度回退，不限侧归零，但不兼容集中同一构造子解包，正常候选吞吐未提高。最大区域/采样事务深度34/66，RSS峰3.917–4.206GiB，栈溢出/OOM/遗留均0；数据足够停2分钟档，5/10分钟及预算热点未验。未合回isarch、未push，完整DAG/语义仍开放。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域合并利用率第二轮)。


<!-- ctor-unpack-20261118 -->
2026-11-18 构造子解包回退收尾：fc7cc763独立候选，80份普通SMT回放UNSAT；受测v1五分钟LOAD/STORE正常终态均下降，保持默认关闭。最终v2补守卫冻结，18项有限验证和release/fmt/diff通过；v2性能、真实根出口签收及完整DAG/judge待验。15请求全退出，无本路在途，不提交/合入/push。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#构造子解包回退)。

<!-- baseline-regress-20261118 -->
2026-11-18 基线回归核对完成：4090/T32、逐路径120秒/包装130秒/外限150秒，fe2c9e08与fc7cc763的LOAD均32次PMP64提交、最远64；scope峰8.151/8.059GiB、OOM0。旧32与平铺递归0统一重算仍成立，但平铺的逐路径预算为30秒且使用候选构建；本轮未复现主线归零，不触发提交二分。两项124全退出、无遗留；完整DAG/STORE/全域未验，无源码或Git修改。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基线回归核对)。


<!-- region-defaults-signoff-20261118 -->
2026-11-18 区域默认值两输入有限签收PASS：d9491ef9／本机T32／PMP2，新默认省略深度和步数预算，对照16/8192；程序900秒/外限1000秒、96GiB，两个defer候选关闭、不开no_smt。新/旧3025/1567路径均判完，sample0未接纳、sample1唯一接纳，148前态/147后态寄存器、内存/终态/返回及99个按序守卫赋值同owed参照；scope峰4.940/3.952GiB、OOM0。两侧最大区域12、预算回退0，未验证越过旧边界路径、完整DAG或全域；探索partial。4请求全退出（含2次启动127），无本任务残留；不改源码/现用配置/模型，无Git写操作。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域默认值语义签收)。


<!-- pma-search-20261118 -->
2026-11-18 PMA查询搜索拆解离线完成：五份fe2c9e08导出／Z3 d6c9b4fbb；通用数据ITE相等判断展开＋掩码恒等式有效证明43次UNSAT，完整组合check2.261–3.340秒，双代表同期6.768→2.063／4.587→2.259秒。成本关联累积匹配条件、128位比较与枚举数据ITE；五份目标相同，不能误作连续不同目标。另以同前缀互斥目标证实复用可获收益但方向相关；跨前缀混用无稳定收益。不实施在线、不跑isarch、不改源码／基础配置，无Git写操作，全部收尾；线上收益、完整DAG与judge待后续。[证据与实现方向](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pma-查询搜索成本拆解)。


<!-- flat-merge3-design-stop-20261118 -->
2026-11-18 平铺第三轮（授权选项 B 前的历史阶段）：复用审计和共享核心方案已交付；仅合入固定上游为f0f916bf，未重构／补死臂。19去重、5历史、56配置及fmt通过，区域两次栈溢出、集成夹具编译失败；新性能／judge未执行，请求0。不合回isarch、不push。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#平铺合并第三轮)。

<!-- unify-smt-nosmt-20261118 -->


### 有/无Z3统一候选的剩余边界（2026-11-18）

独立树完成105处审计及20处D下沉；候选帧所有权D一处和普遍结构优先范围仍开放，不合入。区域122/5忽略、去重义务21/共享5/配置66等通过；默认样本字节一致，无SMT30秒零check且全uncertified，SMT120秒PMP64提交32同基线。5执行全退出/OOM0，无在途；完整DAG、STORE、新版PMP2未验。[实施/验证及选择理由](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#有无-z3-逻辑统一)。


<!-- fold-const-20261118 -->
2026-11-18 条件恒值折叠完成：指定树实现，统一有/无SMT结构判定，默认false；TDD、区域/义务/共享历史/配置回归、release/fmt通过。30/120/300秒无SMT及4090两分钟SMT共16项全退出、OOM0。已定位解包叶子开启侧归零，五分钟正常候选速率下降，保持默认关闭，条件性PMP=2 judge跳过；完整DAG/全域语义未验，不提交/合入。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#条件恒值折叠)。

<!-- progress-metric-20261118 -->
2026-11-18 进展指标重定已收尾。30 个五分钟请求均 124、无排空，PMP2 无 SMT 基线 1202.03 秒仍有 7527 项。基线与两支候选完整探索时间仍未验证，逐终态恢复标记只在平铺第二轮数据可用。现用队列排空和结束摘要作主门，结合窗口队列与根区域完成性。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#进展指标重定)。

2026-11-18 区域测试并行隔离在 `fix/test-global-isolation-20261118` 验证完成，待 Claude 提交和合并。两处开启诊断的区域测试改为单用例子进程，八线程五轮、单线程一轮各通过 124 项，指定回归通过。[复现与验证](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域测试并行隔离)。


<!-- flat-merge3-option-b-current -->
平铺与递归统一版在 `exp/flat-merge-20261118@b0e89796` 完成本轮验收，可由用户合入。串行与 8 线程区域测试各 161 项通过，ITYPE 双组织者与旧档逐字节一致，PMP=2 两份 judge 均通过有限签收。受测上游为 `94250843`，与验收结束时的 `80e794c8` 试算合并无冲突。 [并入最新 isarch](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#flat-merge3-isarch-sync)。
<!-- /flat-merge3-option-b-current -->

<!-- arm-error-leaf-20261118 -->
2026-11-18 臂内执行错误叶子完成限定交付。候选默认关闭，WIP `847ed6a1` 已在指定分支合并 `isarch@ef5e571b` 至 `07aa32fa`，合并后限定回归和 release 通过。合并前五分钟 STORE 正常终态 281.21→212.31/分钟，性能门未过，未调度 PMP=2 judge。24 个请求退出确认，候选未并回主线。 合并后性能、实模型出口义务、完整 DAG 与全域等价待验。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#臂内执行错误叶子)。


独立分支 `2edce019` 已完成限定验收，尚未合入。六处 P1 和显式 SEW P2 已还原，`assert_nfields` 因四条段访存的负长度 panic 保留。最终 IR 的五个目标共 9 组样本逐字段一致，3 项原生单测及严格 VVTYPE 绑定通过。LOAD/STORE 自由符号短窗仍退化，无 SMT 早退。107 个执行已确认退出，另 3 个在启动前取消。[报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-模型符号写法还原)

异常抛出和 match 失败过滤已在 `isarch@41321334` 上移植为独立分支 `5b3620c3`，默认 ITYPE 字节对照及 PMP=2 两输入签收通过，可由用户合入。原 IR 的下一个阻塞为 `translateAddr` 根 pc 13 下的 `SmtError::NoSmt`，原 IR 源码位置为 `sys/vmem.sail:390:15`，无 SMT 下的符号值枚举待后续处理。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#基于最新-isarch-的可合入分支)


2026-11-18 Sail 内层合并端到端。测试分支 `80e794c8` 已并入 `94250843`，可合入 isarch。B64、B129 各 17 通过、10 XFAIL，旧 282 项结果逐项一致，Rust 172 通过。外层按兼容性分组仍待实现。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#并入最新-isarch-与-xfail)

## 汇合点按兼容性分组合并

Isla `fe38bdc8` 完成汇合点跨臂分组。递归和平铺的 S1–S6 路径数均为 2、1、3、2、2、2，54 项 Sail property 通过。串行区域测试 162 项通过、5 项忽略，PMP=2 LOAD／STORE judge 均通过有限签收。 候选留在 `perf/group-merge-20261119`。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#汇合点按兼容性分组合并)。

## 求解器超时与 live 常驻判定

Isla `2731b181` 已同步 `fe38bdc8`，修复路径缓存夹具编译。区域、Sail property、PMP=2 live judge 通过限定验收。Isla 及 scheduler `85b8c7f3` 待合入。 [结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-同步汇合点分组合并)


## 有限域枚举同步

候选 `6cdce385` 已同步 `isarch@2731b181`，取消隐式候选数量上限，配置拒绝旧字段。65 候选零实际 SMT 查询，串行区域及还原 IR 的无 SMT LOAD／STORE 30 秒冒烟通过。候选待合入。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-同步-isarch-并取消有限域上限)

**三个性能候选本机收尾（2026-11-19）**。Isla `perf/load-dag-20261119` 完成本机收尾，三个开关默认关闭。裁剪 `e61362f6` 守卫 99/95 归一化等价，建议合入。错误叶子 `17d6e2a4`、具体值合并 `3cfd1551` 通过限定 PMP=2 judge，保留独立候选。PMP=64 的两分钟具体值对照正常终态均为 28。 组合 PMP=2 固定指令场景 `finished`，全符号 LOAD 完整 DAG 仍待验证。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#三个候选收尾)

## translateAddr 独立调查

逐实例统计已完成。以 `isarch@963cf729` 为基线，本机 T32 五分钟窗口的 50 次 PMP 循环结束均交付一帧。仍在途的 16 次 `translateAddr@102` 各执行 81,469–92,718 步。优先处理消费指令内重试及不同位宽合并，再处理页表返回载荷的初始化状态。全符号 LOAD 完整 DAG 待验。 [统计与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/translate-stats.md)

全符号 LOAD 的 `translateAddr@13` 已定位到外层区域里的重复 PMP 检查。守卫复用将五分钟峰值 RSS 从 10.03 降至 3.48 GiB，增量撤销将同档结束的区域尝试从 35,556 增至 61,821。候选 `9582d6c9` 的 PMP=2 两输入签收通过。十分钟仍有 245 个区域在途，`translateAddr@13` 结束数为 0，全符号 DAG 待验。下一处采样热点为有限域反复扫描前缀。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#全符号-load-的在途区域与循环守卫)

`2a8cfa62` 延后查询时剪去恒假分支。定向判定与值合并 27 项通过。全符号 LOAD 本机 T32 的 120 秒同配置复测，`union_payload` 159→90。10 分钟档 `translateAddr@13` 根成功 0/67，已结束的根均为 `state_effect`。完整 DAG 和两小时预算未验收，候选留在 `perf/translateaddr-20261119`。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#load-120-秒探针的载荷拒绝)

`perf/state-effect-20261119` 基于 `4b893284` 完成三个独立提交。调用效应延后默认关，开启后的首个内层拒绝为 `satp_mode_width_forwards@11`。最终版 `56ae7c0f` 隔离短测命中 82 次零扩展有限域候选，原位置报错为 0。累计候选的 10 分钟探针根成功 24、峰值 RSS 17.952 GiB，`translateAddr@13` 无结束记录。PMP=2 两输入有限签收通过，完整 LOAD DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#调用效应与零扩展位宽)


<!-- nosmt-long2-20261119 -->
**2026-11-19 无 SMT 合入后串行长跑（已收尾，完整 DAG 未达成）**：Isla `4bb6a77b` release，原 IR、全符号，本机 T32，各项程序／外限 7200／7800 秒。LOAD／STORE 均到限且未生成 DAG，保留 363／361 个未认证正常终态，退出时仍有 867／49 项排队。两项实际 SMT 查询均为零，进程均已退出。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#无-smt-长跑合入后)

**2026-11-19 按需求解重测收尾**。Isla `9971520e` 基于 `adfd96bc`，两种模式各通过 269 项区域串行库测试。PMP=2 两输入判定一致，按需延长整进程窗口后完成。10 分钟 LOAD 峰值 RSS 10.38→11.13 GiB，根成功 299→281。建议保留实验分支，缺省增量。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#最新-isarch-的按需求解重测)

**2026-11-19 Sail 符号写法还原复验**。本机 T32、Isla `dc9e5396`，原模型 `d877550e` 和还原模型 `2edce019` 的 8 次短测均到限，翻译结束为 0。还原版越过旧位宽错误，两版各通过 9 份样本。旧 PMP=2 配方与 Sail 类型冲突，合法 16 条／2 条可用的定向 judge 与历史一致，全符号合法配置到限。建议由用户合入 Sail 分支。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#sail-符号写法还原分支复验)


**2026-11-19 具体值合并缺省开启**。Isla `perf/concrete-default-on-20261119@203da29d` 缺省开启具体值合并。区域 269 项、B64／B129 property 54 项、场景 42 项通过。PMP=2 两输入有限签收通过。原 IR 本机 T32 两分钟，`satp_mode_width_forwards` 状态不兼容 45→0，切片枚举拒绝改由有限域重试。完整 LOAD DAG 待验。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/concrete-default-on-20261119/result.md)


Isla `fix/region-read-event-20261119@24ab6001` 已完成区域分组寄存器读事件修复，串行区域 230 项通过，相对基线无新增失败。本机 T32、逐路径 450 秒的 PMP=2 固定 LOAD 两输入有限签收通过。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#区域分组保留寄存器读事件)


**2026-11-19 第二批路径合并缺省开启**。Isla `perf/defaults-batch2-20261119@17fb3953`，四项独立提交。区域 269 项、B64／B129 property 54 项通过，场景新增失败 0。PMP=2 两输入有限签收通过。原 IR 两档 LOAD 退出 124，完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#第二批路径合并缺省开启2026-11-19)

**2026-11-19 PMP 检查区域开销分账与优化**。Isla `perf/pmpcheck-cost-20261119@508ee68e` 的两个通用提交使 41,104／42,705 步的 PMP 检查 CPU 中位数下降 36%／59%。串行区域和有限域 285 项、嵌套 property 54 项通过，场景无新增失败。PMP=2 两输入签收通过。候选留在独立分支，全符号 LOAD 的完整 DAG 待验。 [分账和对照](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmpcheck-cost.md)

**2026-11-19 PMP 检查开销第二轮**。Isla `perf/pmpcheck-cost2-20261119@8f275f81` 已交付三项独立优化。原 IR 本机 T32 相邻只计时窗口中，42,705 步组的线程 CPU 中位数由 11.05 降至 8.38 秒，细分的最大单项仍为 Z3 化简。全量场景无新增失败，PMP=2 两输入签收与既有结果一致。全符号 LOAD 完整 DAG 待验。 [结果与分账](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#pmp-检查开销第二轮)


## 不同位宽的位向量与联合载荷合并

Isla `perf/union-width-20261119@ba5c8309` 已交付不同位宽的位向量与联合载荷合并。A9、A17、E4、F1、F2 在 B64／B129 及递归／平铺模式均合成 1 条。PMP=2 两输入与 `5c84a41c` 签收一致，2,174 条路径的签名和次数相同。全符号 LOAD 两档观察各有 6 个 `translateAddr@13` 根成功，完整 DAG 待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#不同位宽的位向量与联合载荷合并)


**2026-11-19 切片端点的有限域组合枚举**。Isla `perf/slice-endpoints-20261119@a0f5d447` 已交付。E4 与 G1–G3 在 B64／B129 均合为 1 条，PMP=2 两输入签收通过。原 IR 无 SMT 两档的 `pt_walk` 第 88 行枚举终止为 0，下一处为 `read_mem` 的请求长度，完整翻译仍待验。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#切片端点的有限域组合枚举)
## 探索限制最终核查

5 组默认遗漏在独立分支修复，Isla 实现为 `c652949e`。配置、串行区域、nested_merge_ property 及调度资源策略通过。 [证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#2026-11-19-探索限制最终核查)

## 旧审计分支处置

Isla `chore/old-branches-20261119@4a51c5c3` 交付逐根诊断与掩码切片、查询资源统计、线性化三策略、见证随机化。串行区域、有限域、嵌套 property 和全量场景无新增失败。PMP=2 基线与候选共同比较 2,174 条路径，接纳结果和唯一守卫、后态一致。 [决定表](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/old-branches-decisions.md)


## Z3 直接链接与全量测试清理

Isla `fix/z3-link-tests-20261119@49c1c05e` 基于 `92945c96`，构建时核验并直接链接官方 Z3 5.4。Rust 工作区 1,645 项通过、0 失败、20 项原有忽略。区域与有限域串行 261 项、嵌套 property 54 项通过，420 格场景判定与基线一致。PMP=2 本机 T32 逐路径 600 秒，分阶段判完 2,174 条路径。样例接纳 0／1，守卫与后态唯一并和既有签收一致。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md#z3-直接链接与全量测试清理)

## 缺失样例前态寄存器（2026-11-22）

`.worktree/isla-sample-missing-pre-20261122` 已实现“缺失即无约束”：删除普通 judge、带 judge 输出检查和快档分类的完整前态键集预检，保留显式字段绑定与完整 SMT 见证具体化。`cargo test -p isla-lib samples` 为 31 passed、0 failed、1 ignored，release 构建通过。long11 B-retry 的单个输入确实缺少 `mip`，已使用含修复的 `isarch@fbc2250a` 实际回放；缓存读回／校验后被 scheduler 实际 32 GiB RSS 限额终止，`report.json` 缺失、judge 输出为 0，不能确认接纳。v2 调用点探针已完成，`other` 占互斥调用点时间 99.8445%，但没有结构相等命中证据。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md) · [调用点](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-translate-cache.md)

2026-11-24 P-G B 臂入口候选已测得 0.352 ms 热入口中位，T64／600 秒缺省门槛通过成功根、CPU 和 RSS 三项。独立工作树未提交。完整 property 套件有 4 个基线也失败的执行项，完整 LOAD DAG 未签收。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-entry-1ms.md)

2026-11-25 P-G B 臂入口复验完成。合入 isarch `32028a56` 后，候选 `727f2544` 的同线程热入口中位为 0.318 ms，同批大冷入口改善 2.19 倍。T64／600 秒关闭和缺省开启各 47 个成功根，CPU 和峰值 RSS 为关闭的 1.019、1.278 倍。门槛 150 认领 227 次但少 1 个翻译根，沿用 200。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-pg-entry-1ms.md#合入-isarch-32028a56-后复验)

### 2026-11-25 有限域两处化简仍高于 5 万次

候选 `8bfefb88`（已合入 isarch）已完成 Rust、Sail I1–I6、MRET 和本机同窗对照。后段两处 145,815 次，其中联合收窄 80,027 次、定义投影 65,788 次。后续优化须保留引用计数反例的结构判定。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-finite-domain-calls.md)

寄存器向量写日志 `1335a546` 已完成验证并合入 isarch（OV2）。局部读开销下降，第二对查询未达三分之一目标。600 秒同窗内，STORE 成功根 51 → 58，LOAD 33 → 33。 [报告](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-overlay-register.md)

OV2 写日志下标比较已交付私有候选 `4150a70f`。固定 LD 两次达到 8.66 秒门槛，长窗 LOAD／STORE 成功根 33／59；历史 14 秒回归未稳定复现。[结果](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ov2-z3-slow.md)

### 2026-11-26 主线 LOAD 长根

`35e64943`（已合入 isarch `e80727c4`）完成全部回归和本机一小时对照。task 275、278 到 100 万步的根内耗时分别改善 1.7、1.9 倍。三个根尚未完成，后续热点为具体位宽的唯一值证明。 [报告与证据](../agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-load-long-root.md)

**2026-11-28 继续帧汇合选边与守卫公因子**。私有分支 `perf/merge-select-20261128` 提交 `e3933650`、`e23fd022`。固定 SD (4,2) 的第二段首读使用首段实际写版本，L6／L7 读时已定引用均为 0。L7 守卫与 SD 逐段 PMP 的 1.5 倍门槛仍未达，SD 第三、第四段写侧待验。 [报告](../agents/path_merge_calibration_20261128/result-merge-select-impl.md)

**2026-11-29 MRET 冒烟报错已定位。** `5a800d56` 默认配置验收通过。旧报错由定向 STORE TOML 用于自由前态触发，补齐两项前态约束后新旧 IR 均完成。 [结果](../agents/path_merge_calibration_20261128/result-mret-hypervisor.md)


**2026-11-29 循环拆片的出口配对**。私有候选 `130832f3` 的 L15 通过，原有 1248 格逐格一致。冻结 SD 在首段译址到限，后续段 PMP、跨段 RAM 版本和 `@298` 汇合待验。冻结 LOAD 在 `@94` 拆片，首段到限未完成。 [议题状态](../agents/path_merge_calibration_20261128/status.md)

冻结 SD 在 4090 上以 T32 同时对照 `5a800d56` 与 `130832f3`，首笔 PTE 从首段入口用时 68.23／62.30 秒。前 20 次分支查询位置和次序一致，未复现挂起修复引入的数量级变慢。 [对照](../agents/path_merge_calibration_20261128/result-loop-split-slowdown.md)

**2026-11-29 L14 递归控制量拆片**。私有候选 `9287f43d` 通过新增查询对照和全矩阵，SD 短档前两笔 PTE 为 15.72／21.98 秒，无分支可行性 SMT 查询。SD 1200 秒窗推进至 `n=2` 第二段首笔 PTE，后续段写侧 PMP 和整组 `@298` 待验。LOAD 600 秒窗首片于 374.84 秒到达 `@277`，整组汇合待验。 [复验](../agents/path_merge_calibration_20261128/result-l14-query-regression.md)

**2026-11-29 循环片间并行。** 三项事务红测确认现有单臂交付和内层回滚需扩展。保存点完整性已在私有候选 `715c8496` 修复，两项回归先红后绿，全矩阵 1,260 格逐格一致。多前沿事件归属和交付、`LoopSlice` 调度及 SD 600／630 秒对照待实施。 [保存点修复](../agents/path_merge_calibration_20261128/result-savepoint-rollback.md) · [实施方案](../agents/path_merge_calibration_20261128/result-slice-parallel.md)

**2026-11-29 带守卫的具体递归层级。** 私有候选 `c3306a2b` 让冻结 SD 首片恢复 5 笔 PTE，L14 及矩阵复验通过。首片写侧 PMP 超出约 80 秒目标，额外时间主要在最后一次 PTE 到 `pt_walk` 返回之间。SD `n=2` 第二段写侧 PMP、整组 `@298` 汇合待证。 [实测与证据](../agents/path_merge_calibration_20261128/result-recursion-guarded-keep.md)

**2026-11-29 页表递归返回阶段。** Isla 私有候选 `63df97b2` 消除布尔有限域证明的逐条共享守卫化简，冻结 SD 短档写侧 PMP 回到约 79 秒。`n=2` 第二段返回 76.52 秒，已完成两段和单片 `@298` 并进入 `n=4`。第二段写侧 PMP 仍是首段的 3.13 倍，整组 `@298` 到限待证。LOAD 首段 114.49 秒，1,260 格逐格一致。 [复验](../agents/path_merge_calibration_20261128/result-ptwalk-return.md)

**2026-11-29 LOAD 首段前缀交付查询。** 4090 对照确认该查询在 `63df97b2` 已存在。私有候选 `7cc8ae47` 复用共享位向量值，`n=2` 首段于 347.28 秒读出 RAM 并进入第二段，首段目标查询归零。第二段读侧 PMP 到限，本机两段比值 2.57，第二段 RAM 读取及整组 `@277` 待证。SD 第二段于 883.80 秒写入，与 877.49 秒基点同量级。路径合并全矩阵、库测试及 Python 通过。 [结果](../agents/path_merge_calibration_20261128/result-load-native3.md)

**2026-11-29 跨片断言与跨段成功守卫。** 私有候选 `9b7ba5af` 已通过三项定向红绿测和全矩阵。冻结 SD `n=2` 写侧 PMP 比值为 3.14，`n=4` 首段译址和写侧 PMP 比值为 2.61、1.64，参照 `n=2` 首段。1.5 倍门槛未达。`n=4` 后续段与整组 `@298` 到限缺测。 [定位与复验](../agents/path_merge_calibration_20261128/result-segment-carry3.md)

**2026-11-29 历史化简代价。** 冻结 SD `n=4` 首段化简估计 83.2% 来自前片，主要经义务前缀扫描消费。私有候选 `4fc6865b` 略过互斥断言后，`n=4` 首段译址 234.44 → 126.92 秒。修后同片写侧 PMP 比值 3.14，`n=4` 首段译址／PMP 相对 `n=1` 为 2.74／2.04。SD 到限在 `n=4` 第二段，LOAD 到限缺实际第二段读宽，两个整组出口缺测。1,260 格逐格一致。 [分账、修复与复验](../agents/path_merge_calibration_20261128/result-history-cost4.md)

冻结 SD／LOAD 两项正式 DAG 在私有提交 `174c3f1e` 完整交付。后段普通断言读取已固定，R10 仍待解决：第八段译址为首段 2.13／2.25 倍，LOAD 总时长增加 361 秒。[分段与出口证据](../agents/path_merge_calibration_20261128/result-seg-growth54.md)

**2026-12-01 汇合点探针与逐场景判据。** 私有分支基于 isarch `44d18864` 完成两份提交，190 个场景全部审计。2,280 格为 2,124 PASS、128 XFAIL、28 个与基线逐格一致的 FAIL。4 个场景登记新的汇合形状差距，表读场景恢复 32 个输入且 12 格全过。 [审计与差距](../agents/path_merge_calibration_20261128/result-join-probes59.md)
