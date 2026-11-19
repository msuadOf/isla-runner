# 第3c块实施计划

目标：实测定位第3b E-cfg LOAD资源增长，用通用修复保留正确性。
范围：只改当前独立工作树；保留继承增量，不提交、不合并，不动T1。
步骤：24GiB cgroup、零swap、外限300秒复现；30–60秒多次gdb栈与RSS／周期统计；定位接纳区域和结构成本；合成测试先红后绿；格式、相关测试、一次release；E-cfg完整性与双向judge通过才跑全符号LOAD／STORE。
热点：executor/region_merge.rs、SMT事务／表达式、区域活跃性、既有区域测试。
未决：栈采样可用性、具体增长结构、修复是否足以在预算内完成。
证据：本目录；结论：根仓agents/fuzz_strategy_20261112/exp/fullsym-diag/impl-3c-result.md。
