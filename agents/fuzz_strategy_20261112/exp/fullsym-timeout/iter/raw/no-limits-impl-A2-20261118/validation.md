# A2 验证记录

受测 Isla 为 `b8b3a026e80f48e558f58c4f0bdd9b1a6e178489`，基线为 `0bc1af75`。Rust 与 Cargo 均为 1.93.1。release 运行库为官方 Z3 5.4.0（`d6c9b4fbb`）。同一 Z3 用于基线和候选的 Rust 测试。全库用 `RUST_MIN_STACK=67108864`。

- [全库测试](lib-final.log)与[基线](baseline-lib-tests.log)的 23 个失败项[逐项相同](lib-failure-comparison.json)。候选比基线增加 5 项通过。
- [区域串行](region-serial-final.log)和[区域八线程](region-8-final.log)各 163 项通过，含 13 项嵌套汇合失败，既有 5 项忽略。
- [去重、共享历史、配置及执行限额](supporting-lib-final.log)共 129 项通过。[isarch 有限域、入口配置和路径缓存](supporting-isarch-lib.log)共 21 项通过，[关闭合并 CLI](supporting-isarch-cli.log)1 项通过。[库缓存](direct-cache.log)16 项通过。
- [线程中断](interrupt.log)1 项通过，验证中断携带调用实际使用的限时。直接建置无单次限时由全库的 `direct_timeout_error_panics` 覆盖。格式检查、Git 空白检查和[三个命令的 release 构建](release-final.log)通过。
- [测试脚本](run-tests.sh)和[定向验证脚本](run-focused-tests.sh)记录命令。首次使用多个位置过滤词时 Cargo 拒绝参数，随后把过滤词传给 libtest，执行结果以定向验证日志为准。
- [调度时限](budgets.md)、[ITYPE 逐字段对照](itype-comparison.json)、[PMP=2 逐字段对照](judge-comparison.json)、[调度退出证据](scheduler-exits.json)。首个本机任务缺少输入链接，包装层退出 127，补齐链接后重新排队并通过。三个有效任务都已确认退出。报告中的 RSS 来自 `time -v`，本机 scope 属于共享会话。
