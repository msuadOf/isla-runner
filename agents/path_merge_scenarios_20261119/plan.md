# Path merge 场景测试实施计划

在 Isla `isarch@4bb6a77b` 的独立工作树搭建可逐个审核的 Sail 场景测试。每个场景的 Sail 和 TOML 元数据放在同一文件。复用 property 的 Sail 编译、三种执行配置、路径计数与 SMT 守卫检查。补充 property 测试程序的访存观测导出，比较关闭合并、平铺和递归的可完成输入及其返回值、寄存器和访存结果。

先建立 A–D 四组的代表场景及语义反例，再实现测试入口、单项结果和 Markdown 审阅表。用官方 Z3、debug、`-T 2` 本机验证，记录 PASS、XFAIL、TODO 及一次 XPASS 负向检查。按简报只在 Isla 测试工作树分支提交。后续填充入口见 [FILL_GUIDE.md](FILL_GUIDE.md)。
