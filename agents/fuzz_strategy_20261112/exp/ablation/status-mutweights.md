# 变异字段权重状态

2026-11-18：实现、限定6＋14项测试、fmt／release及六组B0短测完成；894个有效mutant，旧默认兼容通过。共同97例下LOAD新签名率为13.4%／7.2%／5.2%，STORE为11.3%／3.1%／7.2%（default／uniform／privilege-heavy）；不替换默认。全部退出，按brief未提交／合并。

候选等待Claude统一审查／合并。代码仅在指定judge工作树，旧默认保持；四份配置与完整数据见 [结果](result-mutweights.md)，实施过程见 [计划](plan-mutweights.md)，退出证据见 [cleanup.json](raw/mut-weights/cleanup.json)。
