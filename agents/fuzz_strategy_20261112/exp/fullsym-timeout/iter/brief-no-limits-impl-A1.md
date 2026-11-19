# 实施 A1：枚举与样本输出里的隐式上限一律改为缺省不限

## 背景（用户 2026-11-18，三令五申"不要限制"）
探索类限制一律缺省不设；只保留时间/内存等外层硬限制。10 个只读审计已完成，报告在 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/`（area-03-config.md、area-05-isarch.md、area-09-hardcoded-caps.md、area-10-docs-tests.md 与本任务相关；area-04 不涉及）。**先读这四份审计的「建议的改动清单」与逐项表，以其文件:行号为起点，但以当前源码为准，行号对不上要重新定位。**
本任务只处理**枚举（merge enumeration）、样本输出与预测**这一组；其它限制由并行的 A2（执行器核心/无 SMT 预算/DAG 入口缺省合并）与 workaround 目录删除任务处理，**不要碰** `isla-lib/src/executor/execution_limits.rs`、`executor.rs`、`symbolic_length.rs`、`smt/`、`src/isarch_main.rs` 里与 path_merge/默认合并相关的部分、`src/property.rs`。

## 工作树
`.worktree/isla-nolim-enum-20261118`，分支 `fix/no-limits-enum-20261118`（基于 isla isarch@0bc1af75）。只改此树；git 提交在本分支内完成，不 push，不合入。

## 要做（详细）
1. **`class_cap`、`path_cap` 缺省改为不限**（审计 area-03 第 3 项、area-09 第 2 项）：`isla/isla-lib/src/config.rs` 约 :1608–1648、:2018–2029、:1610/:1611/:1640 处，缺省现在是有限值（审计称启用枚举后继承 `1024/65536`；difftest smoke 的 `export.toml` 还写了 `path_cap=1000000`）。改成 `Option<…>`（缺省 `None`＝不限，显式正数＝上限）。同步修改使用处：`executor/merge_enumeration.rs`（约 :425–434、:608–621、:683–691、:795–814）、`executor/merge_parallel.rs`（约 :59–90、:123–131、:317–341）的串行枚举、并行分区、原子停止判定与 `predict` 的有限计数分支；完整类目录采用"无配额"语义。`isla/src/isarch/fuzz/classifier.rs:92–110` 的 `class_cap=1`（初始 corpus 每个守卫类取一个 corpus entry）是**显式**设置，保留。`sample_stride=1` 缺省保持。
2. **删除单 binary 输出的隐式 25 GB 预算**（area-03 第 2 项、area-09 第 3 项）：`config.rs:2031–2036` 在只配置一个 binary 样本输出时自动补 250 亿字节。删除该注入；`isla/src/isarch/samples.rs:143–149`、`executor/sample_outputs.rs:103–146`、`executor/sample_budget.rs:115–143` 让后端支持**不限字节**的流式落盘；显式配置了限额时仍要携带停止原因、截断统计和"正常结束"标记。
3. **去掉"写入 3600 秒无进展自动停止"**（area-03/05）：`sample_outputs.rs:114–135` 缺省只记录进度（日志/统计），**不再因写停滞而截断**；保留显式 `.stop` 文件机制与资源超时（时间属外层硬限制，保留）；区分停止原因的统计保留。`isla/src/isarch/exec.rs:917–940、2394–2397` 的终值查询独立期限：只有显式配置才加，缺省沿用请求级与路径级时间限制。
4. **预测改精确缺省**（area-09 第 4 项）：`config.rs:1646–1648、1994–2007` 与 `executor/merge_predict.rs:125–152、229–311、354–363`：缺省执行精确计数，显式选择近似时才用有限探测；精确数以字符串输出，浮点统计字段可缺席；`config.rs:1998、2007` 的转换溢出改成**解析报错**（不要静默截断）；保留 `executor/merge_glue.rs:258–266` 诊断用的 256。
5. **`executor/samples.rs:764–769`**：让 `None` 直接读到 EOF（不再有隐含上限）。
6. **代表与 judge 口径**（area-09 第 5 项，仅限所说位置 `isla/src/isarch/exec.rs:2187–2207、2306–2309、2430–2435`）：明确代表和完整见证的输出口径；保留 `case_limit`、`case_quota`、`--pc-limit` 未设限与 `sample_stride=1` 的缺省。
7. **同步测试与文档**（area-10）：修改依赖旧缺省的测试夹具（`config.rs` 约 :2839、:2877、:2885、:2925，`executor/tests/merge_enumeration_reference.rs` :75、:112，`region_merge_tests.rs` :2730、:2820、:4312、:4417 附近）：同步参考枚举对"省略即不限"的解释，保留显式小额度、精确边界与截断对照；单 binary 省略预算断言 `None`，显式 `25000000000` 仍断言生效；初始 corpus 用例仍能产生首个代表。文档：`isla/README.md:5、:783、:524`、`isla/specs/isarch-cli.md:397、:534` 里写着 `1024/65536/1` 与 25 GB 的段落改成"缺省不限；显式设置才限"，历史归档段落加版本注记不改原文。
8. 新增测试（TDD，先红后绿）：缺省枚举越过旧的类上限与路径上限（构造比 `1024`/`65536` 多的类/路径的小夹具或用参数化的小上限对照"省略 vs 显式小额度"证明语义）、串行/并行/流式输出覆盖相同、单 binary 无隐式字节预算、显式限额正确标记截断、写停滞不再自动停止（用可注入的时钟/假后端）。

## 验证与规则
`cargo fmt`；`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib` 中受影响的模块（`merge_enumeration`、`merge_parallel`、`merge_predict`、`sample_outputs`、`sample_budget`、`config::tests`）和 `cargo test --bin isarch` 受影响部分通过；区域测试（`region_merge`、`nested_merge_failure`）串行通过；release 构建；`isarch` 默认小样本（ITYPE/0x00000013）与基线逐字节一致（沿用 raw/nosmt-2h-20261118/default-comparison.json 写法，同 T32，4090 或本机小跑）。默认值变化清单（旧→新）写进报告。有/无 Z3 共用逻辑；Isla 保持模型通用；不用环境变量；防御性编程不写 fallback；中文；先检索复用已有抽象。实验只做必要的小跑，走 scheduler（本机/4090，不指定 preston），不得 nohup/setsid/&；单步 30 分钟无进展停下汇报。
**报告用绝对路径**追加到 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节「去除限制 A1：枚举与样本输出」（写前重读、局部编辑），原始数据放 `.../iter/raw/no-limits-impl-A1-20261118/`；不要写进 isla 工作树的 `agents/` 里的 result.md。
