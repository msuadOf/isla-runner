# 缓存独立启动 fuzz：状态

2026-11-13：用户指定E-cfg场景的缓存生成与全部验收已完成，无在途任务，未Git提交。源码／程序／全部证据保留。

- LOAD／STORE双格式缓存各148路径、582／584类，探索903.652／535.402秒，均在7200秒硬限内。
- 现场／缓存／judge完整类身份逐项一致；初始corpus582/582、584/584全部认证，各50/50 mutant接纳并认证。缓存读回无新探索，整项3272.035／2384.947秒，均退出0。
- public-4090server完成一次复用corpus的LOAD加载／完整judge／1个认证mutant：717.895秒、582类一致、582份corpus认证、所有实际退出码0，主控退出、预约0。首次冗余bootstrap已主动取消（5464.637秒、143、非超时、退出已确认），不算PASS；两次尝试的输入和输出均保留用户批准目录。

范围：原E-cfg／IR，satp固定、GPR符号化、固定LOAD/STORE形态、class_cap=1／path_cap=4。两缓存均保留68条来源排除内容区错误、manifest partial，不称完整Sv39覆盖。首次串行corpus生成成本已记录；全开7.5小时未收敛及2h超时的记录保留为局限，不再重跑。本机输出全在/data1。

入口：[最终报告](result.md)、[结构化汇总](inputs/ecfg-final-summary.json)、[E-cfg边界](inputs/config-audit-ecfg.md)、[全开历史](result-full-open.md)、[计划与决策](plan.md)、[原始brief](brief.md)。
