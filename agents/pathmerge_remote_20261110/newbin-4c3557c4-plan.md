# 新版 isarch 33 项复跑计划（2026-11-14）

目标：按 baseline-314 的无 workaround 口径，用 4c3557c4 的 release／smt-thread-interrupt 二进制重跑全部 33 项，每项内部和外层均 120m；完整退出且错误、panic、未完成路径为零才通过。

范围：只准备冻结资产、command_task、daemon 追加队列、逐项核对及报告。不改 Isla、Sail-RISC-V、scheduler 源码，不作 Git 写操作，不启停 daemon，不取消 T2。

输入：18 浮点沿 float18 的 integration-v1 IR／baseline-fd 配置；5 fflags 沿 round10 的 round2 IR／fd-lazy 配置；9 seg 沿 R23 任务引用的 R20 fields IR／原 difftest 配置（T16）；VISG 沿共享旧任务的 lookup-v1 IR／原语 difftest 配置。仅替换 isarch，沿用 atomic Z3；全部输入和依赖复制到数据盘稳定目录 t1-newbin，保留来源清单，不重新计算哈希。没有不兼容证据时不生成新 IR。

步骤：核对旧 queue-status、results 与手工历史；冻结输入和配置；生成 33 个唯一 n4c-CLAUSE-r1 任务，默认 RSS 32GiB；schema／依赖和禁用参数检查后，通过 append_queue 追加；用现有 status 与 queue-status 在当前会话观察，逐项收取结果并审核完整 JSON、退出证据及原始日志。全部结束，或连续 30 分钟无进展且没有运行项后出最终报告。

排队：优先保留用户点名的 FVVTYPE、FWVVTYPE、VFUNARY0、VFUNARY1；历史核对发现它们实际已有 R7 手工超时／SMT 错误，不再称从未运行。其余曾超时／失败项在中间；FVVMTYPE、VFNUNARY0、VFWCVTBF16_F_F_V、VFWUNARY0 和 daemon 中曾 finished 的 seg 代表放最后。其他 seg 也已有 R15 手工 2h 记录，不能误称从未运行；没有找到完全从未运行的 clause。

目录适配：已有 daemon 的 workspace 固定为仓库根，prepare_entry 明确拒绝仓库外 cwd。稳定 case／任务文件仍放 t1-newbin；实际执行暂存在仓库 scheduler/runtime/newbin-4c3557c4/cases，结束后收回稳定 case。执行暂存不在 worktree，输入不引用 worktree。不修改或重启 daemon 来变更 workspace。

验证与证据：新报告 newbin-4c3557c4-report.md 汇总每项退出码、运行时间、完整性及首个错误；失败不加 workaround。command_task 的 finished 仅表示监督结束，不能等同 T1 通过。退出 124、RSS 终止、基础设施 UNKNOWN 分开记录，不把缺少 summary 的任务写成通过。

待决：如新版本出现真实执行错误，仅记录证据；如 daemon 因基础设施原因自行退出，不擅自重启。

执行更新：新版实际拒绝 fflags 的 execution_limits.lazy_region_conditions（约1秒退出1，模型未执行）。原输入保留；兼容配置只移除此旧求解优化键，五项以 r2 唯一ID补排，其余不变。全部输入仍位于稳定目录。当前实际模型结果见 [逐项报告](newbin-4c3557c4-report.md)。

本批收尾（2026-11-14 22:31）：外部reload CLI明确取消剩余16项，7个实际运行项已退出、9项实际未执行。最终0通过／17失败（16实际SMT超时＋1scope OOM）／0外层超时／7中断／9未运行；全部38个attempt均有最终结果、退出状态确认。未重排已被明确取消的16项，是否恢复需要澄清取消意图；候选名单已保存于稳定目录evidence/unresolved-16.json，尚无新任务入队。
