# 未确认clause清单与直接修复评估

**核对时主基线314/347，未确认恰为33项：9项seg线已认领、5项fflags线已认领、19项无人认领。** 本线只接手可复用现有数学查表原语的VISG；其余18项浮点暂未找到已有证据支持的直接修法，不改其他两线候选，也不盲目替换NaN／异常分类。核对阶段未改生产代码或主progress。

核对时间：2026-11-13T15:40:47+08:00。成员资格以[主progress](../../.worktree/integration-run-20261110/progress.json)及同时刻final-status逐项对齐，快照与处理数据保存在[unconfirmed-evidence.json](../../.worktree/int-vector-r84/unconfirmed-audit/unconfirmed-evidence.json)。主状态为24 timeout、7 interrupted、2 error；7个取消项不等于从未执行。33项都能找到历史实际运行记录，最近批次的未派发／取消不冒充一次新实跑。

“最近实跑”包含未并入的独立候选，**不是给当前基线改签结果**；表中主状态仍保留基线口径。多数无人认领浮点及VISG最后只用过R75的1145秒外限，约1145–1150秒的实际监督时长不能写成已给满2h。峰值没有记录时明确缺失，最后一次RSS不冒充峰值；内存触32GiB只给可证下界，不把32GiB门槛当精确峰值。

2026-11-14续验更新：18项原无人浮点已入共享队列作当前集成基线复测；fflags线同时跟进R7适用范围。基线结果不改署R7，尚未签收或改主确认数。其余专线认领不变，详见[fflags报告](fflags-isla-report.md)。

## 全部33项

| clause | 类别 | 基线状态 | 最近已结束实跑 | 秒 | 同次内存证据 | 已知原因／观测边界 | 认领与在办状态 |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| F_BIN_RM_TYPE_D | 标量双精度浮点 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1148.940 | 峰值未记录；末次0.024 GiB | 旧版F64求解未完成；atomic库已接纳，不能继续沿用“全局锁”旧归因，当前基线未重测此项 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FVFMATYPE | 向量浮点运算 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1145.720 | 峰值未记录；末次20.847 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 1059:2 - 1062:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FVFMTYPE | 向量浮点运算 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1147.804 | 峰值未记录；末次12.786 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_vm_insts.sail 110:2 - 112:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FVFTYPE | 向量浮点运算 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1146.819 | 峰值未记录；末次18.812 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 960:2 - 964:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FVVMATYPE | 向量浮点运算 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1148.429 | 峰值未记录；末次16.895 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 127:2 - 131:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FVVMTYPE | 向量浮点运算 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1145.453 | 峰值未记录；末次12.307 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_vm_insts.sail 37:2 - 40:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FVVTYPE | 向量浮点运算 | 超时 | 错误；[证据](../../.worktree/isla-fflagscond-20261112/runs/FVVTYPE/scheduler/results.jsonl) | 337.830 | 10.176 GiB（独立监督器getrusage(RUSAGE_CHILDREN).ru_maxrss） | fflags条件比较的真实60秒SMT超时，fdext_regs.sail:523；fflags R7在验证通用延迟条件合并 | fflags线（已有） |
| FWFTYPE | 向量加宽浮点 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1146.475 | 峰值未记录；末次0.013 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 1278:2 - 1281:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FWVFMATYPE | 向量加宽浮点 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1149.119 | 峰值未记录；末次0.023 GiB | 旧拒绝观测has_back_edge/step_budget/retry_operand；热点0:0 - 0:0；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FWVVMATYPE | 向量加宽浮点 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1145.870 | 峰值未记录；末次24.514 GiB | 旧拒绝观测has_back_edge/step_budget/retry_operand；热点interrupt_regs.sail 102:41 - 102:51；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FWVVTYPE | 向量加宽浮点 | 超时 | 错误；[证据](../../.worktree/isla-fflagscond-20261112/runs/FWVVTYPE/scheduler/results.jsonl) | 237.170 | 7.237 GiB（独立监督器getrusage(RUSAGE_CHILDREN).ru_maxrss） | fflags条件比较的真实60秒SMT超时，fdext_regs.sail:523；fflags R7在验证通用延迟条件合并 | fflags线（已有） |
| FWVFTYPE | 向量加宽浮点 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1147.453 | 峰值未记录；末次22.747 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 1137:2 - 1139:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| FWVTYPE | 向量加宽浮点 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1148.015 | 峰值未记录；末次17.093 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 349:2 - 352:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| RFVVTYPE | 浮点归约 | 取消/中断 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1146.448 | 峰值未记录；末次11.290 GiB | 旧拒绝观测has_back_edge/incompatible_state/retry_operand；热点vext_utils_insts.sail 438:11 - 450:5；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| RFWVVTYPE | 加宽浮点归约 | 错误 | 错误；[证据](../../.worktree/isla-fflagscond-20261112/runs/RFWVVTYPE/result.json) | 730.420 | 9.740 GiB（VmHWM／time记录） | fflags条件比较的真实60秒SMT超时，fdext_regs.sail:523；fflags R7在验证通用延迟条件合并 | fflags线（已有） |
| VFNCVTBF16_F_F_W | BF16窄化转换 | 取消/中断 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1145.217 | 峰值未记录；末次4.881 GiB | 旧拒绝观测has_back_edge/retry_operand；热点zvfbfmin_insts.sail 27:2 - 29:35；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| VFNUNARY0 | 向量窄化浮点转换 | 取消/中断 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1149.889 | 峰值未记录；末次0.017 GiB | 旧拒绝观测has_back_edge/incompatible_state/retry_operand；热点vext_fp_utils_insts.sail 408:2 - 409:28；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| VFUNARY0 | 向量浮点转换 | 取消/中断 | 超时；[证据](../../.worktree/isla-fflagscond-20261112/runs/VFUNARY0/scheduler/results.jsonl) | 7201.735 | 28.701 GiB（独立监督器getrusage(RUSAGE_CHILDREN).ru_maxrss） | fflags初版满2h未完成；另有异常算法候选在523行失败，版本不同，不能混为同一次 | fflags线（已有） |
| VFUNARY1 | 向量浮点一元/近似 | 错误 | 错误；[证据](../../.worktree/isla-fflagscond-20261112/runs/VFUNARY1/result.json) | 576.682 | 11.637 GiB（VmHWM／time记录） | fflags条件比较的真实60秒SMT超时，fdext_regs.sail:523；fflags R7在验证通用延迟条件合并 | fflags线（已有） |
| VFWCVTBF16_F_F_V | BF16加宽转换 | 取消/中断 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1145.465 | 峰值未记录；末次17.370 GiB | 旧热点bf16_to_f32的NaN/Inf分类，incompatible_state15383；非已证实的普通乘法降宽问题 | 共享当前基线复测；fflags线跟进R7适用范围 |
| VFWMACCBF16_VF | BF16融合乘加 | 取消/中断 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1149.413 | 峰值未记录；末次0.024 GiB | 旧拒绝观测has_back_edge/incompatible_state/retry_operand；热点zfbfmin_utils.sail 21:9 - 22:45；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| VFWMACCBF16_VV | BF16融合乘加 | 取消/中断 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1147.122 | 峰值未记录；末次19.100 GiB | 旧拒绝观测has_back_edge/incompatible_state/retry_operand；热点zfbfmin_utils.sail 21:9 - 22:45；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| VFWUNARY0 | 向量加宽浮点转换 | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1149.854 | 峰值未记录；末次0.023 GiB | 旧拒绝观测has_back_edge/retry_operand；热点vext_fp_insts.sail 564:4 - 630:5；拒绝次数不是墙钟根因 | 共享当前基线复测；fflags线跟进R7适用范围 |
| VISG | 整数滑移/gather | 超时 | 超时；[证据](../../.worktree/integration-run-20261110/remote-round75-atomic-bulk-20261111-184536/results.jsonl) | 1147.484 | 峰值未记录；末次13.644 GiB | 旧热点vext_arith_insts.sail:1321，动态整数下标转%i64再取元素；incompatible_state372。可复用5位全域lookup_bits | 核对时无人；本线拟接手 |
| VLRETYPE | 整寄存器加载 | 超时 | 超时；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r12-load-available-1/results.jsonl) | 7201.459 | 峰值未记录；末次7.971 GiB | R12满2h未完成；访存union载荷/出口临时槽问题由seg继续定位 | seg线（已有）；RUNNING |
| VLSEGFFTYPE | 段加载/首故障 | 超时 | 内存终止；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-load-available-1/results.jsonl) | 174.326 | ≥32 GiB触线；峰值上界未记录 | 最近RSS32GiB保护终止；seg后续R13/R14处理类型域与死亡临时槽，非本线直接进位转换问题 | seg线（已有） |
| VLSEGTYPE | 段加载 | 超时 | 内存终止；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-load-available-1/results.jsonl) | 174.443 | ≥32 GiB触线；峰值上界未记录 | 最近RSS32GiB保护终止；seg后续R13/R14处理类型域与死亡临时槽，非本线直接进位转换问题 | seg线（已有） |
| VLSSEGTYPE | 步长段加载 | 超时 | 内存终止；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-load-available-1/results.jsonl) | 164.881 | ≥32 GiB触线；峰值上界未记录 | 最近RSS32GiB保护终止；seg后续R13/R14处理类型域与死亡临时槽，非本线直接进位转换问题 | seg线（已有） |
| VLXSEGTYPE | 索引段加载 | 超时 | 超时；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r13-load-available-1/results.jsonl) | 7201.049 | 峰值未记录；末次8.259 GiB | R13仍满2h；union_payload拒绝集中vmem_read_addr:153；R14处理出口死亡临时槽 | seg线（已有） |
| VSRETYPE | 整寄存器存储 | 超时 | 错误；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r12-store-available-1/results.jsonl) | 1372.306 | 峰值未记录；末次4.840 GiB | R12真实60秒SMT超时，vext_mem_insts.sail:615:11–15；R8曾局部PASS，未在统一基线接纳 | seg线（已有）；RUNNING |
| VSSEGTYPE | 段存储 | 超时 | 内存终止；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-store-t4-available-1/results.jsonl) | 25.893 | ≥32 GiB触线；峰值上界未记录 | 最近RSS32GiB保护终止；seg后续R13/R14处理类型域与死亡临时槽，非本线直接进位转换问题 | seg线（已有） |
| VSSSEGTYPE | 步长段存储 | 超时 | 内存终止；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-store-t4-available-1/results.jsonl) | 25.946 | ≥32 GiB触线；峰值上界未记录 | 最近RSS32GiB保护终止；seg后续R13/R14处理类型域与死亡临时槽，非本线直接进位转换问题 | seg线（已有） |
| VSXSEGTYPE | 索引段存储 | 超时 | 内存终止；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r7-store-t4-available-1/results.jsonl) | 96.311 | ≥32 GiB触线；峰值上界未记录 | 最近RSS32GiB保护终止；seg后续R13/R14处理类型域与死亡临时槽，非本线直接进位转换问题 | seg线（已有） |

在办状态来自已有本地state／progress文件的一次只读快照。seg明确覆盖9个段／整寄存器目标；VLRETYPE、VSRETYPE当时在途，表内时间仍为最近已结束实验，不能拿在途RSS拼到旧实验。fflags明确五目标为RFWVVTYPE、VFUNARY1、FVVTYPE、FWVVTYPE、VFUNARY0；其R7先完成714份回归后再追加五目标，不能把初版progress的“已结束不采用”误作当前无人处理。[seg最新报告](seg-fix-results.md)；[fflags当前计划](../../.worktree/isla-fflagscond-20261112/round7/resume.md)。

## 核对时无人认领的19项

`F_BIN_RM_TYPE_D`, `FVFMATYPE`, `FVFMTYPE`, `FVFTYPE`, `FVVMATYPE`, `FVVMTYPE`, `FWFTYPE`, `FWVFMATYPE`, `FWVVMATYPE`, `FWVFTYPE`, `FWVTYPE`, `RFVVTYPE`, `VFNCVTBF16_F_F_W`, `VFNUNARY0`, `VFWCVTBF16_F_F_V`, `VFWMACCBF16_VF`, `VFWMACCBF16_VV`, `VFWUNARY0`, `VISG`。

- **VISG：本线接手。** 立即数只有5位、共32个值；当前源码把滑移／gather元素选择经过Sail整数索引，热点IR含`%i64`下标及`plain_vector_access`。现有`lookup_bits`已支持任意同宽符号表项、32项全域查表，不限于常量密码表。因此只在独立模型候选中，把同一立即数对应的32个数据结果组成表后选取；普通Sail实现、非法判断、mask、vl/vstart、寄存器别名与写回保持。先证明全部32立即数、任意源／旧目的向量及有效边界等价，严格编译后用现行集成二进制远端复验。未通过前不改主确认。
- **其余18项浮点：本次不直接改。** 普通整数乘法降宽已经在当前核心中，不等于能缩小Z3内部FP乘除约束；NaN／flags／窄化、BF16融合运算具有架构分类与舍入含义，不能照搬进位0／1改写，也不能仅凭has_back_edge／incompatible_state数量删分类或新增分叉。需要各自实际慢query或全路径资源证据。BF16加宽转换有明确分类合并热点，但现有证据尚不支持在本批直接删除NaN／Inf架构分类。

## VISG后续结果

准备中；当前33项和314/347为修改前快照，尚未宣称VISG修复或通过。后续只追加实测、接纳与最新主进度，不静默删掉初始33项。

### 2026-11-13 VISG候选已冻结、远端等待

模型本地分支`codex/visg-lookup-r85`，最终提交`17fa16e89b3d95109ca1df73767a0532f4b71929`，直接继承已接纳模型`12ce9bba`。仅改`vext_arith_insts.sail`的数据选择，Isla二进制不变；新增纯helper用32项`lookup_bits`覆盖全部5位立即数。滑移up／down、gather的任意抽象元素数组、有效边界、mask及全部立即数对照均UNSAT，另证全部表项访问安全；普通Sail仍用原表达式。[证明摘要](../../.worktree/int-vector-r84/visg-lookup-v1/proof-summary.json)。

SYMBOLIC严格IR生成85.081秒、普通Sail严格检查26.251秒，均退出0；原2047函数保留，仅新增helper。保留三次开发期类型／语法检查失败，不将其当作isarch运行错误。候选源码与增量见[source.json](../../.worktree/int-vector-r84/visg-lookup-v1/source.json)及[补丁](../../.worktree/int-vector-r84/visg-lookup-v1/visg-lookup.patch)。

现有driver PID3120877保持运行，`run_remote.py --watch-queue`、queue-depth1；先VISG，再复验原30目标及7组888旧输入，共38任务。只用4090／preston，T32／default／path-merging／7200秒／默认单次SMT60秒，单任务32GiB scope，无新增执行限制。本地文件事件常驻，未重复启动driver或远端任务；两个节点当时均被其他controller持有，等待自动释放，不碰他人锁／在途任务。尚无本候选实际求解结果，主确认仍314/347，CURRENT保持父基线。

### 20:22节点等待核对

候选从16:19排队至20:22，仍为WAITING、预约0、实际执行0项；两个节点由seg R14 load／R15 store占用，本线driver3120877正常。此段超过4小时是节点锁等待，不算VISG执行超时／性能失败，也不把其他线的失败记到本线。保留[等待证据](../../.worktree/int-vector-r84/visg-lookup-v1/node-wait-20261113-2022.json)，不调整其他线任务或锁。

## 21:09补充：当前仍为33项，VISG已由本线接手

**当前主确认314/347，33项成员未变；seg9项、fflags5项、本线VISG1项，仍无人认领18项浮点。** 初始表保留15:40快照，以下三项最新实跑替换初始表中的“最近结果”；其余项本次未取得更新的已结束实跑。

| clause | 最新已结束实跑 | 秒 | 同次内存证据 | 说明 |
| --- | --- | ---: | --- | --- |
| VLXSEGTYPE | 超时；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r14-load-available-1/results.jsonl) | 7201.283 | 末次8.081GiB；峰值未记录 | error_count=0，满2h仍未完整；由seg继续处理 |
| VLRETYPE | 超时；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r14-load-available-1/results.jsonl) | 7201.459 | 末次8.668GiB；峰值未记录 | error_count=0，满2h仍未完整；由seg继续处理 |
| VSRETYPE | 超时；[证据](../../.worktree/seg-fix-20261112/seg-evidence/remote-r15-store-available-1/results.jsonl) | 7200.376 | 末次8.146GiB；峰值未记录 | error_count=0，满2h仍未完整；由seg继续处理 |

VSRETYPE现应记最新外限超时，不能继续把较早R12的SMT错误当最新结果。R14／R15均为未并入候选，未改变主基线确认。

本线VISG还没有实际启动。driver3120877／进度记录器3120916保持，原队列和输入不变；只把本地文件观察器接续为明确脱离交互会话的进程，并补上结束后的自动收尾，未重启driver或isarch。新启动观察器2531799、结果观察器2487428、自动收尾2467136；均为本地管理进程，不运行本机isarch。系统Python支持pidfd事件，原环境缺接口的观察器失败单独保存在existing-observer-conda-error.log，属于管理环境问题，执行失败0。

自动收尾脚本[automatic_closure.py](../../.worktree/int-vector-r84/visg-lookup-v1/automatic_closure.py)只等本地退出事件：31目标＋7组888旧输入全部通过后，一次扫描完整日志、审计退出，再执行已有保护的本地接纳；CURRENT被其他线切换则拒绝覆盖，失败只报告不接纳。结束后追加本报告、rounds、RESULTS，并局部更新本线T1状态。脚本语法及隔离报告演练已验证未派发不当失败、不误报接纳、保留其他线文本；[演练记录](../../.worktree/int-vector-r84/visg-lookup-v1/automatic-closure-dry-run.json)。当前没有接纳记录，也没有新增确认。

## 2026-11-14 三节点共用热队列：18浮点给满2h复测

**主确认仍314/347；新共用队列已启动，结果尚待实际执行。** 本轮18项均核对为未确认，只用当前已接纳二进制／IR，配置沿用启用F/D的初态合法域。原生default、path-merging、T32、每项7200秒、默认单次SMT60秒，不加执行次数限制或模型绕过。诊断只增加超时SMT输出。源码与输入冻结见[source.json](../../.worktree/t1-shared-20261114/source.json)。

共享入口为[queue.json](../../.worktree/t1-shared-20261114/queue.json)，发现指针为`.worktree/integration-run-20261110/shared-queue.json`；共67条：18项当前基线浮点、VISG原38项、fflags R7的6项714旧输入回归及5目标。fflags优先级100、VISG80、本线18项50；R7仍先完成714份旧输入全部接纳／后态一致，才放行其五目标。本线不修改fflags源码，不把其未并入候选结果计为基线确认。各条目固定id/cwd/argv，别的生产者按queue.json.lock约定做原子追加，勿另开controller抢同一节点；新实验必须使用新id。

本轮复用第81轮“单项独立run_remote”隔离办法：共用队列按优先级一次派一项，每项内部都是`run_remote.py --watch-queue`；单项真实求解错误留证后接续下一项，避免取消另一个已在运行的clause。此选择使本批实际求解串行；三节点选择仍由原生调度器按4090→本机→preston、预留核数、动态空闲和max_jobs完成，不自行分配机器或改调度器默认规则。内存沿用已提交单任务32GiB RSS／可用scope，不设全机20GiB停批；磁盘全停门槛10GiB，缓存总量门槛保留。

旧VISG driver的节点筛选不含本机，冻结代码还是80GiB门槛；已在其实际执行0、预约0时保留取消／退出证据，迁移相同38份输入而不重复执行。旧run退出143、controller0，所有旧观察器已结束；不删除任何旧证据。新队列使用当前fbd1c045／fdfbf6ca。67条命令描述及不接纳未完成路径／后态不一致的小检查已通过；未重复整库测试。

当前三节点仍分别被已有controller持有，首项fflags R7 VCPOP_V在原生准入等待；未手动抢锁或停别人的任务。共用驱动PID1545002，入口[driver.py](../../.worktree/t1-shared-20261114/driver.py)，实际逐项结果写`results.jsonl`，每项完整原生日志与资源证据在items/<id>/scheduler及progress-evidence.json。只订阅本地文件事件；每项结束后一次读取完整日志，准确映射IR文件表，分别标注fdext_regs.sail:523和其他慢点。峰值RSS若没采到就留空，不当成0。当前基线的完整通过项才同步主progress；R7候选与VISG候选须各自验收后再决定并入。

### 首项实际启动

R7 VCPOP_V已在本机运行，预约T32，ISLA_STATS=1。只读/proc映射确认实际R7 ELF、原R9 IR、冻结的fflags-int配置及atomic libz3.so.5.4.0.0；[运行映射证据](../../.worktree/t1-shared-20261114/first-runtime-maps.json)。18项基线浮点尚未完成，不新增主确认；首项是R7旧样本回归，不冒充18项的数据。

### R7旧输入回归首项完整通过

VCPOP_V：finished，34条，1208.693909秒，5秒采样峰值RSS6.006GiB；34份旧输入全部接纳且后态一致，错误／执行及SMT超时／未完成／遗漏／pending／sampled计数全部0。完整本机日志328行，未记录慢SMT或错误事件；不据此推断所有查询均小于阈值。R7回归当前1/6、旧输入34/714，其五目标仍待其余回归；18项基线浮点和VISG尚无结果，不新增主确认。[实际结果](../../.worktree/t1-shared-20261114/items/fflags-regression-VCPOP_V/collected.json)。

### R7旧输入回归6/6通过、714全部接纳

六项均完整finished，无错误／执行或SMT超时／未完成／遗漏／pending／sampled；共714旧输入全部接纳且后态一致，已放行RFWVVTYPE、VFUNARY1、FVVTYPE、FWVVTYPE、VFUNARY0。仍是R7未并入候选的限定验收，不新增主确认。

| 回归 | 生成数 | 秒 | 采样峰值RSS GiB | 旧输入 |
| --- | ---: | ---: | ---: | ---: |
| VCPOP_V | 34 | 1208.694 | 6.006 | 34 |
| F_BIN_RM_TYPE_S | 28 | 125.572 | 3.282 | 24 |
| F_UN_RM_FF_TYPE_D | 20 | 99.042 | 2.528 | 0 |
| FLI_S | 16 | 52.837 | 2.033 | 8 |
| VMTYPE | 645 | 540.044 | 8.486 | 645 |
| VSETVLI | 3 | 50.698 | 0.874 | 3 |

F_BIN_RM_TYPE_S生成28条、旧24输入全接纳；FLI_S生成16条、旧8输入全接纳，未用见证数相等作为门槛。R7冻结二进制未包含SLOW_SMT成功查询计时，不能把其空slow列表当作“没有慢查询”；有超时则保留原始错误／SMT输出定位。18项当前基线和VISG二进制具有SLOW_SMT日志，将按实际IR还原其位置。[R7共享验收摘要](../../.worktree/t1-shared-20261114/fflags-r7-summary.json)；[日志能力边界](../../.worktree/t1-shared-20261114/logging-capabilities.json)。

### R7首个五目标结果：RFWVVTYPE在新位置失败

**RFWVVTYPE未完成，R7不能据六项回归通过就并入。** 本机398.151467秒后真实SMT错误，采样峰值RSS16.470GiB；CheckSatAssuming单次默认60秒，日志wall60.029335秒，位置`core/ieee_fp_exceptions.sail:336:2–350:61`，不是`fdext_regs.sail:523`。error_count1、未形成完整summary；外层143是监测到真实执行错误后的定向结束，不是7200秒墙钟超时。超时SMT已实际生成到该case的output/timeout-smt。

原生单项隔离后已接续VFUNARY1，未取消其他clause；本轮基础设施错误0。该结果属于R7候选，不冒充18项当前基线的数据；待18项各自实跑后，再判断是否也落在此新位置或523行。原始错误与完整日志证据见[该项目结果](../../.worktree/t1-shared-20261114/items/fflags-target-RFWVVTYPE/collected.json)。

### R7第二目标：VFUNARY1仍在523行失败

VFUNARY1：1722.175397秒、采样峰值RSS12.640GiB，CheckSatAssuming真实单次60秒超时（日志wall60.005227秒），位置`extensions/FD/fdext_regs.sail:523:2–527:3`；未形成完整summary。R7既有RFWVVTYPE的ieee_add64_exceptions有限值分支新点，也保留这一原523行瓶颈，不能称已整体绕过。未全停，已继续FVVTYPE；18基线浮点和VISG还没有本轮结果。[实际错误](../../.worktree/t1-shared-20261114/items/fflags-target-VFUNARY1/collected.json)。

### R7 FVVTYPE在途重复分析开销

FVVTYPE仍在实际运行，不能用error0当完整通过。一次本地日志快照发现encdec_backwards同一branch_pc=102的LAZY_REGION_ANALYSIS多次持续数秒、eligible=false；这是单独记录的资格分析计时线索，未把它算成“523行SMT超时”。计时可能跨线程重叠，累计调用秒数不等于整体墙钟，也不据此断定唯一根因。[快照统计](../../.worktree/t1-shared-20261114/r7-fvv-analysis-snapshot.json)。18项当前基线没有启用R7 lazy条件选项，后续不能套用该候选的开销作为其未完成归因。

### R7第三目标：FVVTYPE给满2h仍未完成

**FVVTYPE为纯外限超时，未出现执行错误，也未形成完整summary。** 监督时长7203.152秒、退出124、timed_out=true，5秒采样峰值RSS22.653GiB；完整日志4599行未见执行错误或panic。最后快照合并241802尝试／197249成功／44533拒绝，fork33060；这些是停止前快照，不能冒充完整路径数。已自动接续FWVVTYPE，未因本项超时取消后续任务，基础设施错误仍0。

退出后完整日志确认encdec_backwards／branch_pc102／eligible=false共2998次资格分析，调用计时合计13526.071秒、最大40.180秒；跨线程／嵌套可重叠，不能当作整体墙钟或唯一根因。此项没有可定位的执行SMT超时，不标成523行错误；该R7分析线索留给fflags线，18基线未启用R7选项，仍待各自实测。[实际结果](../../.worktree/t1-shared-20261114/items/fflags-target-FVVTYPE/collected.json)、[退出后分析汇总](../../.worktree/t1-shared-20261114/r7-fvv-ended-analysis.json)。

### R7第四目标：FWVVTYPE给满2h仍未完成；共享队列扩至70项

FWVVTYPE为纯外限超时：7201.846秒、退出124、timed_out=true，采样峰值RSS12.429GiB，error_count0、summary缺失；不记为523行执行错误。未触基础设施全停，已自动接续最后目标VFUNARY0。[实际结果](../../.worktree/t1-shared-20261114/items/fflags-target-FWVVTYPE/collected.json)。

seg线按热队列约定追加3项R17 CPU观测任务（VLSEGTYPE、VSSEGTYPE、VLRETYPE，priority90），原67项保持，实际共70项；它们排在R7后、VISG前，由seg线解释其观测结果，本线不改其任务。入口是原生command_task，调度器支持；共享driver的额外SLOW_SMT扫描只适用于isarch argv项，seg原生日志另由其拥有者收集。主progress的shared_queue_details已记录实际70和该边界；运行中旧driver的阶段total仍固定67，不能把它当实际热队列长度，收尾时按实测统一修正。

### 基础设施计数口径补充（已结束10项）

先前“基础设施错误0”指**导致停批的基础设施结果为0**，不表示没有节点等待事件。按10项已结束原生run的完整本地事件文件汇总：5844事件，其中5763次其他controller持锁的预检等待、78次CPU资源回退、3次节点恢复；其他预检错误0、未决attempt0。它们与2项真实执行SMT错误、2项外限超时分开统计，不把持锁等待记为clause失败。[完整计数](../../.worktree/t1-shared-20261114/aggregate-infrastructure.json)。

### R7五目标全部结束：0/5完整，不能并入

**R7旧输入714全过，但五目标为2执行SMT错误、3纯外限超时，不能接纳R7。** 最后VFUNARY0：7203.328秒、退出124、timed_out=true，采样峰值RSS22.897GiB；error_count0、summary缺失，不能标成523行SMT错误。其完整日志未见执行错误；空成功慢查询列表是该二进制不提供计时的能力边界。已接续seg线三项priority90观测；随后VISG80、18基线浮点50。18项尚无已结束结果，主确认314不变。

[R7五目标完整结果](../../.worktree/t1-shared-20261114/fflags-r7-summary.json)、[VFUNARY0证据](../../.worktree/t1-shared-20261114/items/fflags-target-VFUNARY0/collected.json)。此前单项隔离有效，未因任何求解错误或外限取消其他clause；本段不冒称18项基线已完成复测。

新增seg R17三项声明T16，属于CPU观测，不作本线T1签收；原67项仍为T32、每项7200秒。当前VLSEGTYPE观测已实际启动，后续按原优先级接续，不手动抢节点或取消任务。

### 热队列新增seg前缀复验：实际72项

seg线继续追加SEG_R18_MRET（priority89，含4份旧输入）与SEG_R18_VLSEGTYPE（priority88，依赖前者完整通过），均按其声明T16；原70项未改，队列现72项。两项由seg线验收，本线不把它们改署当前基线。主progress.shared_queue_details已同步实际组数；新增项按现有优先级排在VISG80及18浮点50之前，正在跑的R17观测不动。

## 2026-11-14 切换手工float18复测（按新规则）

**18项此前在共享队列均未实际启动，已从Claude备份恢复为手工待跑；主确认仍314/347。** 不再调用scheduler／共享driver／run_remote，不重启已在跑的SEG_R17观测。保持当前已接纳R84二进制、IR、原配置、default、path-merging、T32及每项timeout 120m；内存改按节点available低于2GiB停止我方任务，不沿用32GiB上限或80%旧说法。

准备目录[float18-manual-20261114](../../.worktree/float18-manual-20261114/source.json)，保留原共享队列全部证据。当前4090及本机由fflags占位，preston由seg占位；本机原先测得128核、load5约77、available约208GiB，原子mkdir时本机占位已由fflags取得，因此本线没有启动任何重复任务。后续每次放任务前重新核对余量并原子占位，PID／日志／预计结束逐项记录。

## 2026-11-14 float18已追加新共享daemon（master 6adba182）

**18项已正式追加，当前queued18；本线手工实跑仍0，主确认314/347。** 使用既有常驻daemon（PID2981475），没有启动／停止controller或daemon，没有改动fflags／seg手工任务和占位。旧共享队列、手工准备及全部已有产物保留。新id为`float18-<CLAUSE>-r1`，各项显式timeout120m，沿用当前R84基线、原FD配置、default、path-merging、T32、默认单次SMT60秒，无新增执行限制。

采用标准command_task携带原ELF、glibc及atomic Z3依赖：daemon本身没有LD_LIBRARY_PATH，原ELF也无RPATH；显式loader只解决依赖定位，原isarch参数仅把二进制／IR／配置改为对应输入的相对路径。没有改ELF或源码。原生command_task的finished须再读取实际`output/rv64_z<CLAUSE>.json`核对完整summary，不能仅凭包装任务退出0签收T1。内存／磁盘改由新daemon的单任务RSS与空间门槛管理，不再沿用手工阶段的占位或2GiB人工停止线。

[18项提交文件](../../.worktree/float18-daemon-20261114-r1/tasks.json)、[来源](../../.worktree/float18-daemon-20261114-r1/source.json)；共享状态`scheduler/runtime/daemon/run/queue-status.json`，逐项证据`jobs/<job>/result.json`及run/results.jsonl。继续在本回合用官方status轮询，不使用cron或自写等待脚本。

提交后发现通用入口校验要求绝对路径，首版相对loader入口导致整份队列重载拒绝，当时实际job0／isarch0。本线已改成绝对`/usr/bin/env`再执行对应相对loader，18份command_task均经现有validate检查通过；锁内刷新队列元数据保留其他线条目，daemon driver及controller均记录applied，现已有23个job。第一项按priority90为fflags RFWVVTYPE，float18 priority50仍queued18。没有新id、没有重复实际执行，源错误和修正保留在reload-events及[提交记录](../../.worktree/float18-daemon-20261114-r1/submission.json)。资源文件另有一次RSS配置拒绝，非本线修改，本线未改守护参数。

### 本回合末状态快照：float18已接受，queued18／实跑0

多次官方status检查后，daemon仍运行中，当前先执行fflags priority90的RFWVVTYPE；本线18项priority50全部queued，无结果、无完成确认，不将它们记成超时或错误。18个明确id及状态保存在[latest-status.json](../../.worktree/float18-daemon-20261114-r1/latest-status.json)，后续结果由同一daemon写入`scheduler/runtime/daemon/run/jobs/<job>/result.json`和`results.jsonl`，状态看`queue-status.json`。目前尚无本轮用时／峰值RSS／慢SMT数据，关于是否集中在523行的判断继续待实跑证据。主确认314/347，未改源码、未push、未改gitlink。没有本线手工进程或占位需要清理；他方手工任务及占位完整保留。
