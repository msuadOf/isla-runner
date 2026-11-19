# 变异字段权重实施计划

按 [brief-mutweights.md](brief-mutweights.md) 执行，代码仅在 `.worktree/isla-ablation-judge`，不提交、不合并，保留继承改动。

1. 统计 r5 的实际字段变化，核对 Rust 取点实现。
2. TDD：TOML、通用模式匹配、按字段族权重无放回抽样、固定随机流统计测试。
3. 策略放在 Rust isarch fuzz；通用 lib 只增加按字段名保持／放开字段的求解接口，不包含架构名。A 生效，B 保持原定义。未提供配置及 legacy 配置都走旧接口，核对同输入／同随机流的真实 mutant 一致。
4. 配置放开 k 个族，每族一个叶字段，k 从配置数组等概率选；未选字段及活动状态保持父值，选中字段必须变化。不可满足的子集明确跳过，不放宽约束、不称整类耗尽。
5. 提供四份配置；格式化、限定单测、release 构建；仅审本次增量。
6. 派生 r5 模板，三个配置、同 corpus／随机初值／T32／4090，程序限时先300秒、外限360秒。初始认证与硬件基线单列；不足以获得 mutant 时最多逐级扩到600／1200秒，报告真实分母与限制。scheduler 全部退出再结束。

热点：fuzz 的 mutator、options、generation、campaign、ablation，通用 sample_mutation 的最小接口，以及示例和本报告。原始证据在 `raw/mut-weights/`。

## 本轮结束

2026-11-18：实现、限定6＋14项测试、fmt／release及六组B0短测完成；894个有效mutant，旧默认兼容通过。共同97例下LOAD新签名率为13.4%／7.2%／5.2%，STORE为11.3%／3.1%／7.2%（default／uniform／privilege-heavy）；不替换默认。全部退出，按brief未提交／合并。程序／外限按300／360、600／660、1200／1260秒递增，调度调整及范围限制见 [最终结果](result-mutweights.md)。
