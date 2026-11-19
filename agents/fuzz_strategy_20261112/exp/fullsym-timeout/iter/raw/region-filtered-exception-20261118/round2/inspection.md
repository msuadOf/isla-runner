# 第二轮只读核对

原 IR `satp_mode_width_forwards` pc 21 是字面量 `exit match`。`ir_parser.lalrpop` 直接解析为 `Instr::Exit(ExitCause::MatchFailure, SourceLoc)`。普通 `exit` 解析为 `ExitCause::Explicit`，断言还有单独的退出类型。可以按 IR 枚举精确识别。

普通执行走 `executor.rs` 的 `Instr::Exit`，当前给出 `ExecError::MatchFailure`，因此不产生正常终态。isarch 探索计入 errors，译码回环视为守卫拒绝。区域执行先经过 `branch_decision`，推演模式返回 `SpeculativeRejectReason::Exit`，还未到达普通异常分支。CFG 给 match 失败同样连虚拟出口，并把静态终止调用视为终止节点。纯粹只会到达 match 失败的被调函数则更早在区域预检被拒绝。

计划在执行器 `Instr::Exit` 分派前精确识别已启用的 match 失败，走和 throw 共用的诊断、计数与 `Run::Dead` 返回。区域复用原事务处理。加入终止调用准入证明，只有每个已知终止路径都落在启用的丢弃出口时才放行。普通 exit 和断言保持原处理。用原 IR 对照验证首发位置与计数，另外对关、开各执行完整的 PMP=2 两输入 resident judge 并和历史签收比较。
