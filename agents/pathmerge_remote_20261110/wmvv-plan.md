# WMVVTYPE 慢查询修复计划

目标：WMVVTYPE 在原生 default、path merging、T32 下完整结束，单项不超过 7200 秒，无执行次数限制、workaround、重试列表、PPN 绕过或固定 x1；保留 Sail 标准语义及 Isla 通用性。

范围：独立 Isla 工作树 `.worktree/wmvv-20261112`，继承集成 R9 源码；热点为 `isla-lib/src/smt/arithmetic.rs`、`smt.rs` 和针对性测试。模型、IR、配置与冻结二进制只读。不提交继承的他人修改，不更新 gitlink、不推送。

步骤：读取第80轮原始 SMT dump 与对应 IR，确认实际慢运算；先补通用表达式回归，再做不依赖路径前提的恒等优化；运行针对性测试与构建；仅通过 scheduler 在 public-4090server 验收同一输入，必要时使用 preston。每一版同一实验只在一台机器执行一次。

验证：小位宽全域等价证明、128位真实表达式的转换范围化简、负控；原有相关回归；最终整条 clause 的退出状态、未完成路径、错误、耗时、资源和版本。只评审本次增量的致命问题，不扩大测试范围。

输出：[结果报告](wmvv-results.md)，并更新专题摘要、T1 中本条任务、TODOs 和 RESULTS。旧失败不改写为成功。待确认点：原始 dump 是否为乘积转换范围证明，以及修复后是否出现下一处瓶颈。
