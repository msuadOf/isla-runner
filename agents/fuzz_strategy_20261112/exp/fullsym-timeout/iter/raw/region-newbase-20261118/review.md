# 本轮局部审查

仅审相对固定 isarch@fc7cc763 的接线与保留区域利用率增量。三个字段在外部 DTO `PathMergeConfig`、运行时 `RegionOptions::from_config` 和 CLI 覆盖三处一致；旧表与顶层位置拒绝，CLI事务式校验不污染原配置。诊断仍归 diagnostics，四个无 SMT 字段仍归 solver。`DEFAULT_REGION_STEP_BUDGET=None`，配置缺省和TaskState缺省同为关闭；显式8192仍有效。README与CLI规范迁移到新路径。

保留默认关闭的范围／构造子义务候选，没有本轮构造子修复或模型特判。无 SMT 的假定安全／未认证标记、共享终态载荷和分批judge均继承新基线，没有将旧PASS改署新版本。

新增配置用例先发现合并时缺失三个快照测试字段，补齐后通过；CLI遍历用例发现新字段被测试夹具误归diagnostics，修正用例分组，6项通过。初次未限定lib的cargo test也编译了旧缓存集成夹具，出现Arc类型不匹配；该文件相对新基线无改动，本轮记录后不扩张修复范围。初次直接运行使用系统Z3 4.13.3低于要求，使用官方5.4重跑后区域利用率5、无SMT11、诊断6全部通过。cargo被LD_PRELOAD影响的CLI尝试没有执行测试，后续正常cargo运行6项通过。

release与fmt通过；相对新基线的 `git diff isarch --check` 通过。合并父版自带两份历史.patch中的空格上下文触发全量cached diff whitespace警告，保留历史补丁原样，未算本轮新增格式缺陷。生产源码冻结后仅改过CLI测试分组，不影响已构建二进制。

没有发现本轮接线阻止实验的致命问题；不签完整DAG、性能收益或全域等价。未做PMP=2 judge（本轮不提议合入isarch）。
