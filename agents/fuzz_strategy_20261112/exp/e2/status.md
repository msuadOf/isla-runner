# E2 状态

2026-11-12：实验执行中，最终结论以 `result.md` 为准。

- 已定位 x1 固定值来自 CLI；移除 `--prestate x1=...` 后无需改 Rust。组 B 通过现有 `symbolic_registers.x1.pin_mask/pin_value` 限制低 12 位。
- 已完成两组各 15 个随机初值的导出。每轮保留 60 个 4KB 候选类，以共同自由 x1 场景的 judge 身份配对；首轮两组 60 候选的交集仅 24 类，扩大候选以寻找另外 6 类。
- 旧 Python 回放入口完成 48 次配对探针；最终主批次切到现有 Rust L1。主批次使用 judge 重新计算的完整样本；L1 拒绝 `truncated=true` 的原始 class_cap=1 导出，不篡改原标记。
- Rust L1 校准：初始化静态 76 条、6 个内存初始化字、每额外循环 5 条、启动段 6 条，因此 `W=76+5×(6−1)+6=107`。实际计数触发点和被测指令异常由 commit trace 核对。
- 实时入口：`raw/export-progress.json`、`raw/judge-all/`、`raw/judge-baseline400/`、`raw/main-progress.json`。最终非零 PERF 向量位于 `raw/emu-l1/`。
- 当前求解进程合计最多 8 个工作线程；emu 最多 4 个。准备期两个探针继承过 `-T 4` / 枚举 4，该组合存在总求解线程超限风险，必须在最终报告披露，不能声称全程严格符合。
- 执行截止设为当日 18:30，给总计 3 小时上限前的停止与报告预留时间；同一步 30 分钟无进展停止。

脚本只调用已有导出、judge、ELF 构建和 emu 接口，未改 Rust 主线、历史 Python 实现、T1、scheduler 或 Git 状态。调查、日志、脚本和结果仅写本目录。
