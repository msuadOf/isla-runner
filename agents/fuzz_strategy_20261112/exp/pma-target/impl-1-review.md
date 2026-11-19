# 第1、2步本次改动自查

范围仅为独立工作树相对 `a9c1181a` 的本轮增量；不复审历史实现。

- PMA 的五类类型、别名、解析／区间校验、IR编码和符号size注入均进入 `src/isarch/target/riscv/pma.rs`；`platform.rs` 管装载和生命周期，`mod.rs` 承接已有 RISCV／RV32／RV64，原路径 re-export。没有迁移整个页表／CSR／内存模型。
- 通用配置只移除 PMA 字段并增加 `LoadedConfig`／`from_file_with_merged`；原 `from_file` 复用同一次includes装载，哈希输入方式不变。共享CLI结构增加merged配置，其他工具只增加忽略字段的解构适配。
- 普通配置仍在架构初始化前写defaults；符号表仍在setup_pre_state后、首次SAT与checkpoint前写执行寄存器。发现并修正新生命周期接口不能假定只调用一次：每个clause／hint批更新本批绑定，回归覆盖连续两次初始化。
- IR缺字段和错误枚举类型的定向测试先失败，随后加报错；现有正常地图逐值对照旧编码，不改变别名或低端属性。
- samples、isa-state和缓存均接通 `model_bindings`；兼容适配只在cache读写边界把完整输出键换回旧region名。Manifest字段和schema没有改动。恢复未知／缺失／重复绑定拒绝；旧配置同名region仍按配置中的次数校验，不新增名称唯一性要求。
- 原通用执行器的PMA形状枚举合并回归依赖已迁出的类型，改为直接构造相同IR值，继续测试局部变量／let／寄存器、事务回滚与checkpoint重放；该文件不再解析RISC-V配置。首次定向运行还暴露旧夹具的 `Jump(true)` 已被现行常量剪边折叠，测试无法进入两臂合并；只将夹具接到实际符号条件，不改生产合并逻辑。
- atomic/backing仅保存元数据，不编码，不施加探索约束或过滤testcase；没有修改Sail／IR／基础配置、禁区或调用前置条件。

后续用户决定复查：配置仅使用 `[[pma_regions]]`，解析器不再遍历其他表；删除命名空间／双写逻辑及其专用测试，保留元数据编码等价、九段旧编码、includes、ARM和符号生命周期测试。LoadedConfig、Target方法签名、缓存格式及其他迁移结构保持不变。禁区不再规划调用前置条件接口，本轮不实施。

验证结果以 [交付报告](impl-1-result.md) 为准。未发现需用户决定的本轮阻塞；RV32 solve-state仍沿用既有不支持状态，模型atomic／cacheable／coherent语义缺口及后续禁区工作不在本轮。
