# PMA 第1、2步合入审查

只审 `.worktree/isla-pma-target-20261115` 相对 `a9c1181a` 的迁移增量，不复审历史提交。候选与合入前 `isarch` 起点一致。

未发现阻止合入的运行行为问题。本轮直接修正一处迁移清理遗漏：已改动的通用枚举合并测试仍使用 PMA 的 record／union／枚举名，现改为 `nested_enum_tests.rs` 的通用夹具。保留原来两种三成员枚举、九个布尔字段、嵌套 record／union、局部变量／let／寄存器三个入口、事务回滚、checkpoint 重放及两臂模型回读，未修改生产合并逻辑。另修迁入测试中默认 size 闭区间、测试位置和符号绑定返回键的过时注释，迁入的页表常量注释改为中文。

## 已核对的行为与边界

- 旧 parser 的别名底座、明细覆盖顺序、默认 size 闭区间、降序排列、溢出和重叠检查保留；新增 atomic／backing 只记录元数据。真实九段配置逐字段对照迁移前冻结值；ram／rom／mmio／hole 的全部编码字段单独覆盖。rom 不可执行、mmio coherent=true、低端 no_fault 不变。
- 具体 PMA 仍在 initialize_architecture 前写 defaults；含符号 size 的整表仍在 setup_pre_state 后、首次 SAT 与 checkpoint 前赋执行寄存器。每个 clause／hint 批覆盖本批绑定，不累积旧 solver 的符号。测试核对上下界端点、checkpoint 分支及最终输出值。
- Target 不再暴露 PMA 类型；LoadedConfig 返回同一次 includes 装载的原始合并表，from_file 继续复用，哈希输入方式保留。ARM 拒绝根 PMA 表；RV32 solve-state 仍为原有不支持状态。
- cache schema／Manifest 字段不变，兼容边界在完整输出键与历史 pma_sizes region 名间转换；未知、缺失、超额绑定明确失败。内部不变量采用 assert／expect／panic，没有静默 fallback。配置或 IR 形状不兼容返回明确错误。
- isla-lib 不再含 PMA 区域配置类型、别名语义、区域解析和编码。本批通用枚举夹具不再含模型专用名字。历史 value_hints 的 pma_boundary_pm1 token 和缓存槽仍为兼容接口；通用层不因此解释 PMA 属性。未改动的历史执行器合成 IR 测试、PMP／CSR 等其他架构内容不扩展审查。
- PMA_Region、PMA 属性字段及枚举成员的编码只在 riscv target 内；CLI 调 target，samples 使用完整通用标量键。根表检测和缓存／既有 value_hints 的兼容键按本轮要求保留，不宣称仓库全局的 PMA 字符串命中为零。
- 无 Sail、IR、基础配置、fuzz 策略改动。模型侧 AMO 无 atomic_support、SC 写回丢 StoreConditional、普通非对齐先拆分再查 PMA 的缺口未修，atomic/backing 不施加额外过滤。

## 验证范围

本轮仅 fmt、44项定向、独立 target 的一次 release isarch 构建和一次真实配置 list-instructions 启动；没有全库、长探索或性能实验。逐条命令、退出码及耗时见同目录 verification.json，测试计数见各日志。夹具只改命名与注释，不新增生产行为，不重复实施阶段的 TDD。
