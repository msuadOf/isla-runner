# PMA 第1、2步实施计划

依据 [brief-impl-1.md](brief-impl-1.md)，仅实施原样迁移、单一配置入口及通用接口；用户后续决定覆盖初版简报的命名空间方案。

- 基线：Isla `isarch@a9c1181adf2259add982b36e7f271f98fc395940`，独立树 `.worktree/isla-pma-target-20261115`，构建 `.tmp/pma-target/target`。不提交、不合并、不push。
- 热点：`isla-lib/src/config.rs`、`src/opts.rs`、`src/isarch/target/riscv/`、CLI、exec、samples、path_cache、value_hints；其他工具仅适配共享配置结构。
- 先复制旧parser／编码／注入测试到新位置，记录缺模块失败；迁移实现，保留单一 `[[pma_regions]]`，补元数据有无的编码等价、includes／ARM／checkpoint与缓存兼容测试。
- 保留所有旧属性与size闭区间，保留输出键和cache schema；atomic/backing只记录，不改Sail／IR／基础配置，不实现禁区。
- 验证：PMA定向测试、相关装载／缓存／输出测试、九段真实配置逐值核对；fmt及一次release isarch构建，小启动smoke。只评审本次diff。
- 交付：[impl-1-result.md](impl-1-result.md)，同步摘要和可复用发现。

用户后续决定（2026-11-15）：取消命名空间及双写判断；`atomic`／`backing` 直接作为 `[[pma_regions]]` 的可选字段。后续禁区复用现有内存数组约束和配套配置，不再需要调用前置条件接口；本轮不实现禁区。首轮结果保留在 `impl-1-evidence/initial-namespace/`，本轮复验日志写 `.tmp/pma-target/single-table/`。
