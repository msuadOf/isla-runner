33 项当前：0 通过、17 失败、0 超时、0 未知，7 中断、9 未运行；0 项仍待终态。

更新：2026-11-14T22:41:39+08:00。此表按每个 clause 的当前有效任务计数；启动不兼容的旧 attempt 另列。

| clause | 结果 | 退出码 | 秒 | 节点 | 完整性／首个错误 |
| --- | --- | ---: | ---: | --- | --- |
| FVFMATYPE | 失败 | 143 | 207.582 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| FVFMTYPE | 失败 | 143 | 336.527 | preston | 本任务 RSS scope OOM |
| FVFTYPE | 失败 | 143 | 168.542 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| FVVMATYPE | 失败 | 143 | 141.361 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/softfloat_symbolic_f64.sail 12:3 - 12:80 |
| FVVMTYPE | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| FVVTYPE | 失败 | 143 | 152.629 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| FWFTYPE | 失败 | 143 | 162.149 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:2 - 527:3 |
| FWVFMATYPE | 失败 | 143 | 257.503 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| FWVFTYPE | 失败 | 143 | 236.961 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/V/vext_fp_insts.sail 1159:2 - 1167:3 |
| FWVTYPE | 失败 | 143 | 236.949 | public-4090server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| FWVVMATYPE | 失败 | 143 | 252.192 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| FWVVTYPE | 失败 | 143 | 161.346 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| F_BIN_RM_TYPE_D | 失败 | 143 | 76.366 | public-4090server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| RFVVTYPE | 失败 | 143 | 1449.939 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/V/vext_fp_red_insts.sail 60:7 - 60:21 |
| RFWVVTYPE | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VFNCVTBF16_F_F_W | 中断 | 143 | 4026.419 | public-4090server | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VFNUNARY0 | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VFUNARY0 | 中断 | 143 | 5683.429 | preston | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VFUNARY1 | 失败 | 143 | 242.312 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:6 - 523:23 |
| VFWCVTBF16_F_F_V | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VFWMACCBF16_VF | 失败 | 143 | 1227.048 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/FD/fdext_regs.sail 523:2 - 527:3 |
| VFWMACCBF16_VV | 失败 | 143 | 748.440 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/bfloat16/zfbfmin_utils.sail 16:15 - 16:46 |
| VFWUNARY0 | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VISG | 中断 | 143 | 1841.014 | public-Super-Server | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VLRETYPE | 中断 | 143 | 1839.494 | public-4090server | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VLSEGFFTYPE | 中断 | 143 | 1802.648 | public-Super-Server | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VLSEGTYPE | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VLSSEGTYPE | 中断 | 143 | 1540.131 | public-Super-Server | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VLXSEGTYPE | 失败 | 143 | 856.564 | public-Super-Server | 实际 SMT 超时（默认60秒）；extensions/V/vext_control.sail 429:14 - 429:34 |
| VSRETYPE | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VSSEGTYPE | 中断 | 143 | 623.711 | public-Super-Server | 其他会话通过 reload CLI 提前取消，未给满120m；无完整摘要 |
| VSSSEGTYPE | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |
| VSXSEGTYPE | 未运行 | 130 | — | None | 其他会话通过 reload CLI 取消排队，实际启动0次 |

需要决定的事：22:31:51–52，其他会话通过 reload CLI 明确取消本批剩余16项（7项在运行、9项排队）。当前没有本批活跃任务，实际退出均已确认；16项未完成验收。是否恢复这16项，须先澄清该取消是否为用户有意调整，避免反向覆盖其他会话的明确操作。

执行配置与证据：

- 二进制：用户指定 4c3557c4 release，feature 为 smt-thread-interrupt；依赖沿用原 atomic Z3。二进制、四组 IR／配置、依赖库、任务文件、case 和收取证据均已复制到数据盘稳定目录 t1-newbin，精确来源见该目录 manifest.json。未重生成 IR、未以哈希作为有效性门槛。
- 18 浮点沿 integration-v1 IR／baseline-fd；5 fflags 沿 round2 IR／fd 配置；9 seg 沿 R23 任务引用的 R20 fields IR／difftest 配置；VISG 沿 lookup-v1 IR／原语 difftest 配置。seg 保持 T16，其余 T32；内外均 120m、单次 SMT 默认 60 秒、RSS 默认 32GiB；没有资源放宽。
- fflags 原配置含新版不接受的 execution_limits.lazy_region_conditions，五项原配置任务均退出 1、约 1–2 秒，尚未执行模型。原配置保留；另建兼容配置仅移除此求解优化键，五项以 n4c-CLAUSE-r2 补排。RFW 的 r1 也已自然给出同类启动拒绝；这五次不计为模型性能失败。
- 所有 clause 均有更早的实际运行记录，文件所称四项“从没跑过”与 R7 手工 results 不符；七个 seg 也有 R15 两小时记录。保留用户点名四项最高优先级 300，其他失败／超时 200，已出结果的四浮点及两个 seg 代表为 100。
- 现有 daemon workspace 固定为仓库根，不能接受仓库外 cwd。任务和稳定 case 在 t1-newbin；执行仅暂存 scheduler/runtime/newbin-4c3557c4/cases，完成后单次收取日志、输出和缓存 manifest 到稳定 case。收取器不调度、不等待、不启动 isarch。
- command_task 的 finished 不代表 T1 通过。最终评分核对 results.jsonl、退出监督证据、原始日志，以及缓存 manifest 的 completeness／errors 摘要（或实际输出摘要）；错误、超时、未完成、遗漏、pending、sampled 必须为 0。合并尝试拒绝中的 smt_error 不当作实际路径执行错误。
- 本轮没有修改 Isla、Sail-RISC-V、scheduler 源码，没有 Git 写操作、起停 daemon 或取消 T2。原 T1 任务在本轮开始前已结束／取消；新任务使用唯一 ID。

已经结束且存在错误或非零退出的任务日志：

- `n4c-FVVTYPE-r1`：[scheduler/runtime/daemon/run/clients/b76c0e0825504db6923428e3c4c06e60/console.log](../../scheduler/runtime/daemon/run/clients/b76c0e0825504db6923428e3c4c06e60/console.log)

  ```text
  ./inputs/riscv64_difftest_fd-lazy.toml: Key lazy_region_conditions is not allowed in [execution_limits]
  ```

- `n4c-FVVTYPE-r2`：[scheduler/runtime/daemon/run/clients/cfe5c37da3024bd9a7a99c5f3a329fa2/console.log](../../scheduler/runtime/daemon/run/clients/cfe5c37da3024bd9a7a99c5f3a329fa2/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 72.182050795s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 72.182050795s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-FWVVTYPE-r1`：[scheduler/runtime/daemon/run/clients/fb8d226aca3e456487a8590f77854b8e/console.log](../../scheduler/runtime/daemon/run/clients/fb8d226aca3e456487a8590f77854b8e/console.log)

  ```text
  ./inputs/riscv64_difftest_fd-lazy.toml: Key lazy_region_conditions is not allowed in [execution_limits]
  ```

- `n4c-FWVVTYPE-r2`：[scheduler/runtime/daemon/run/clients/3bd58e990c974929842ed3fc0ee8ea40/console.log](../../scheduler/runtime/daemon/run/clients/3bd58e990c974929842ed3fc0ee8ea40/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 60.081273362s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.081273362s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-VFUNARY0-r1`：[scheduler/runtime/daemon/run/clients/16d7d51ab15044198561b11c09c50e75/console.log](../../scheduler/runtime/daemon/run/clients/16d7d51ab15044198561b11c09c50e75/console.log)

  ```text
  ./inputs/riscv64_difftest_fd-lazy.toml: Key lazy_region_conditions is not allowed in [execution_limits]
  ```

- `n4c-VFUNARY1-r1`：[scheduler/runtime/daemon/run/clients/d951be68dd2f478b99dc26b56c20d3ae/console.log](../../scheduler/runtime/daemon/run/clients/d951be68dd2f478b99dc26b56c20d3ae/console.log)

  ```text
  ./inputs/riscv64_difftest_fd-lazy.toml: Key lazy_region_conditions is not allowed in [execution_limits]
  ```

- `n4c-VFUNARY1-r2`：[scheduler/runtime/daemon/run/clients/6e51076cd86a46ad91c1b907d65488a3/console.log](../../scheduler/runtime/daemon/run/clients/6e51076cd86a46ad91c1b907d65488a3/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 60.42799094s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.42799094s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-FVFMATYPE-r1`：[scheduler/runtime/daemon/run/clients/0236e5f02c16422aacda1e5f49cf603c/console.log](../../scheduler/runtime/daemon/run/clients/0236e5f02c16422aacda1e5f49cf603c/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 62.866778328s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 62.866778328s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-FVFMTYPE-r1`：[scheduler/runtime/daemon/run/jobs/84158009d213404eab8b16967b8a2e65/stream.log](../../scheduler/runtime/daemon/run/jobs/84158009d213404eab8b16967b8a2e65/stream.log)

  ```text
  本任务 RSS scope OOM
  ```

- `n4c-FVFTYPE-r1`：[scheduler/runtime/daemon/run/clients/0eeb6421bd5243bf8ca282eff06149eb/console.log](../../scheduler/runtime/daemon/run/clients/0eeb6421bd5243bf8ca282eff06149eb/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 68.190004035s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 68.190004035s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-FVVMATYPE-r1`：[scheduler/runtime/daemon/run/clients/a9cd99b7742642ceb247b37e64a0b5c2/console.log](../../scheduler/runtime/daemon/run/clients/a9cd99b7742642ceb247b37e64a0b5c2/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 53, line1: 12, char1: 3, line2: 12, char2: 80 } after 60s (operation wall 60.076547503s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 53, line1: 12, char1: 3, line2: 12, char2: 80 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.076547503s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/softfloat_symbolic_f64.sail 12:3 - 12:80]
  ```

- `n4c-FWFTYPE-r1`：[scheduler/runtime/daemon/run/clients/4d80359aa1c7426db0d584b0a323330e/console.log](../../scheduler/runtime/daemon/run/clients/4d80359aa1c7426db0d584b0a323330e/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 2, line2: 527, char2: 3 } after 60s (operation wall 60.088479355s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 2, line2: 527, char2: 3 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.088479355s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:2 - 527:3]
  ```

- `n4c-FWVFMATYPE-r1`：[scheduler/runtime/daemon/run/clients/521aafc630f84aa0a360cddb9ea563d4/console.log](../../scheduler/runtime/daemon/run/clients/521aafc630f84aa0a360cddb9ea563d4/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 61.247986683s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 61.247986683s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-FWVFTYPE-r1`：[scheduler/runtime/daemon/run/clients/1bd5a499831c4b81aa31a3afe7dc3a99/console.log](../../scheduler/runtime/daemon/run/clients/1bd5a499831c4b81aa31a3afe7dc3a99/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 92, line1: 1159, char1: 2, line2: 1167, char2: 3 } after 60s (operation wall 60.143926827s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 92, line1: 1159, char1: 2, line2: 1167, char2: 3 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.143926827s, dump: TimeoutSmtDump { materialized: true } })))[extensions/V/vext_fp_insts.sail 1159:2 - 1167:3]
  ```

- `n4c-FWVTYPE-r1`：[scheduler/runtime/daemon/run/jobs/21db23a747f2479b907d8aa2af79db96/stream.log](../../scheduler/runtime/daemon/run/jobs/21db23a747f2479b907d8aa2af79db96/stream.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 60.196787208s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.196787208s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-FWVVMATYPE-r1`：[scheduler/runtime/daemon/run/clients/bef08f874d124dd3b3ed468f54193f03/console.log](../../scheduler/runtime/daemon/run/clients/bef08f874d124dd3b3ed468f54193f03/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 60.569125879s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.569125879s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-F_BIN_RM_TYPE_D-r1`：[scheduler/runtime/daemon/run/jobs/4e27ec79edcc456dbd1804f8d7c17fa1/stream.log](../../scheduler/runtime/daemon/run/jobs/4e27ec79edcc456dbd1804f8d7c17fa1/stream.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 } after 60s (operation wall 61.658475303s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 6, line2: 523, char2: 23 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 61.658475303s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:6 - 523:23]
  ```

- `n4c-RFVVTYPE-r1`：[scheduler/runtime/daemon/run/clients/af6f04be947f4e01ae8d7a951d60259f/console.log](../../scheduler/runtime/daemon/run/clients/af6f04be947f4e01ae8d7a951d60259f/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 98, line1: 60, char1: 7, line2: 60, char2: 21 } after 60s (operation wall 60.187971106s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 98, line1: 60, char1: 7, line2: 60, char2: 21 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.187971106s, dump: TimeoutSmtDump { materialized: true } })))[extensions/V/vext_fp_red_insts.sail 60:7 - 60:21]
  ```

- `n4c-RFWVVTYPE-r1`：[scheduler/runtime/daemon/run/jobs/2275224cb81c4d6b97779c1deb740151/stream.log](../../scheduler/runtime/daemon/run/jobs/2275224cb81c4d6b97779c1deb740151/stream.log)

  ```text
  ./inputs/riscv64_difftest_fd-lazy.toml: Key lazy_region_conditions is not allowed in [execution_limits]
  ```

- `n4c-VFWMACCBF16_VF-r1`：[scheduler/runtime/daemon/run/clients/62ab2fc78a614bd8bfb5766eafea62fb/console.log](../../scheduler/runtime/daemon/run/clients/62ab2fc78a614bd8bfb5766eafea62fb/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 49, line1: 523, char1: 2, line2: 527, char2: 3 } after 60s (operation wall 60.377091195s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 49, line1: 523, char1: 2, line2: 527, char2: 3 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 60.377091195s, dump: TimeoutSmtDump { materialized: true } })))[extensions/FD/fdext_regs.sail 523:2 - 527:3]
  ```

- `n4c-VFWMACCBF16_VV-r1`：[scheduler/runtime/daemon/run/clients/7fec6bec09b648d4b21a90b0a8abee43/console.log](../../scheduler/runtime/daemon/run/clients/7fec6bec09b648d4b21a90b0a8abee43/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 115, line1: 16, char1: 15, line2: 16, char2: 46 } after 60s (operation wall 63.877945285s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 115, line1: 16, char1: 15, line2: 16, char2: 46 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 63.877945285s, dump: TimeoutSmtDump { materialized: true } })))[extensions/bfloat16/zfbfmin_utils.sail 16:15 - 16:46]
  ```

- `n4c-VLXSEGTYPE-r1`：[scheduler/runtime/daemon/run/clients/38ad72751120492da00454a271f4af51/console.log](../../scheduler/runtime/daemon/run/clients/38ad72751120492da00454a271f4af51/console.log)

  ```text
  [SYM_EXEC]: 执行错误: SMT timeout during CheckSatAssuming at SourceLoc { file: 56, line1: 429, char1: 14, line2: 429, char2: 34 } after 60s (operation wall 61.929235478s)(Smt(Timeout(SmtTimeout { source_loc: SourceLoc { file: 56, line1: 429, char1: 14, line2: 429, char2: 34 }, operation: CheckSatAssuming, limit: 60s, operation_wall: 61.929235478s, dump: TimeoutSmtDump { materialized: true } })))[extensions/V/vext_control.sail 429:14 - 429:34]
  ```

