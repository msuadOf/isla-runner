# PMA 与禁区：只读调查计划

2026-11-15。任务依据：[brief.md](brief.md)。

- 目标：核对当前 Isla／Sail／香山 PMA，提出 RISC-V target 承载方式、完整属性配置、CLINT 禁区与 testcase 接纳规则。
- 范围：只读当前主检出；只写本目录设计、计划、状态，以及议题／全仓摘要和已确认发现。不改 Sail、IR、Isla 源码、生产配置、T1 或其他工作树；不提交。
- 热点：`isla/isla-lib/src/config.rs`、`isla/src/isarch/target.rs`、`isarch_main.rs`、`memory_builder.rs`、`memory_model.rs`、`path_cache.rs`、Rust `fuzz/`，以及 Sail `sys/pma.sail`、`sys/mem.sail`、`sys/platform.sail`。
- 步骤：读入口和既有物理地址实测 → 对照当前源码和行号 → 分清硬件属性、模型能力和测试范围 → 比较三种禁区方案及缓存兼容 → 写分步 TDD 计划与待定项 → 文档自查。
- 验证：静态源码核对、引用链接和示例区间／TOML 语法检查；不跑 cargo、isarch、scheduler 或 DUT。后续实施的测试命令写在设计里，本轮不执行。
- 未决：是否保留 Sail CLINT MMIO 分支；通用参数约束入口的最小接口；模型尚未实现的 atomic／uncache 等行为如何分期。均给推荐，不在本轮实现。

完成情况见 [status.md](status.md)，交付见 [design.md](design.md)。
