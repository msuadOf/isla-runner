
# 区域预算可配置（-1 关闭）

**配置与实现已完成，默认仍为8192，`-1` 同时关闭普通区域共享预算和循环独立/逐轮预算。合成IR验证了长区域在默认预算下拒绝、关闭后合并且返回关系/输入覆盖与逐路径枚举等价。真实LOAD短档没有重现预算耗尽，不能据本轮终态数差异宣称性能收益。**

2026-11-17，执行 [简报](brief-no-budget.md)。指定 `.worktree/isla-no-budget-20261117`，分支 `fix/fullsym-no-budget-20261117`，基线 `96549e1687435cb2c6ca8a6f6780cc01c8348b7f` 加本轮未提交差异。未修改模型、IR、基础配置、其它工作树，未commit/merge/push。[计划及选择理由](raw/no-budget-20261117/plan.md)、[代码差异](raw/no-budget-20261117/source.patch)、[本次审查](raw/no-budget-20261117/review.md)。

## 配置入口与预算站点

```toml
[execution_limits]
path_merging = true
region_step_budget = -1
```

对应 `--region-step-budget=-1`，CLI覆盖TOML。缺省8192；正整数为有限预算；0、其他负数、非整数及超出类型范围的输入明确报错。没有预算环境变量。内部测试用的 `TaskState::with_region_step_budget(0)` 保留原拒绝行为，不作为用户配置入口。

下表源码路径均相对指定Isla工作树；完整工作树路径见上文。

| 站点 | 本轮处理 |
| --- | --- |
| `isla-lib/src/config.rs:1570`、`:1849`、`:2181` | DTO字段、共用校验与TOML读取；无效值不回退。 |
| `src/isarch_main.rs:432`、`:593`、`:636` | CLI声明、读取校验、最后覆盖TOML；`enabled=false` 与CLI预算冲突时报错。 |
| `isla-lib/src/executor/execution_limits.rs:122`、`:149`、`:273`；`executor/task.rs:112` | 运行时默认Some(8192)，-1转为None；TaskState读取策略，保留原内部显式有限预算接口与调用顺序。 |
| `isla-lib/src/executor/region_merge.rs:761`、`:765`、`:766` | 根区域/可按轮折叠区域创建独立计数器，普通嵌套区域继承同一Arc；无限时均为None，不用最大整数冒充无限。 |
| 同文件`:237` | 只有Some计数器才扣步或返回StepBudget；None直接继续正常推演。 |
| 同文件`:250`、`:255`、`:770` | 逐轮预算仅有限时登记、在实际回边续配；无限时不扣步也不续配。 |
| 同文件`:1833`、`:1914`、`:1945` | 有限时仍按剩余预算记录步数并判断近耗尽切段；无限时不触发预算切段，`steps_since_budget_renewal=null`、`step_budget_unlimited=true`，不伪报0步或耗尽。 |
| `isla-lib/src/executor.rs:2003`；`executor/stats/region_progress.rs:252`、`:285` | 实际步数继续由原独立计数器统计；仅真实StepBudget拒绝写入exhausted，无限时保持null。注释改为“步数含嵌套区域”。 |

不改变其它合并拒绝、证明义务、最大合并深度或路径限时。关闭步数预算不保证区域终止；实验仍由原限时收尾，没有新增workaround。用法同步到指定工作树README与[CLI说明](../../../../../.worktree/isla-no-budget-20261117/specs/isarch-cli.md)。

## TDD、验证与构建

先运行配置失败测试，原实现对8192配置返回错误；接入配置结构后，长区域测试仍因运行时未采用32768而失败，均保留原日志。再接入全部预算站点，获得最终绿测。

- 长区域每臂10000条赋值，总推演超过8192：缺省与显式8192均为一次StepBudget拒绝/两条普通路径；32768及-1均成功合成一条带合并记录的路径。Z3分别验证返回关系与全输入覆盖等价。
- 独立循环每轮追加10000条赋值：默认触发StepBudget；-1无预算拒绝并成功合并，结果/覆盖与普通枚举等价。
- 最终区域套件 **118通过、0失败、5忽略**（既有116 + 新增2）；查询去重/义务 **14通过**；配置 **1通过**；CLI非法输入 **6项均退出1**；fmt、diff检查和release构建通过。没有为本轮新增测试禁用项。
- 初轮默认线程栈运行溢出；使用项目既有 `RUST_MIN_STACK=67108864` 后重跑。并行运行时既有诊断测试的started/finished断言受其它测试影响，最终用 `--test-threads=1` 全套通过，未修改该测试。首版新增循环夹具没有触发目标预算，已改用既有可按轮折叠夹具再拉长单轮。原失败保留，不改署PASS。

在指定工作树执行：

```sh
export RUST_MIN_STACK=67108864

# LIBRARY_PATH设置为既有official Z3库目录，实际值见provenance.json
export LD_LIBRARY_PATH="$LIBRARY_PATH"
export CARGO_TARGET_DIR=target-no-budget
cargo test -p isla-lib execution_limits_region_step_budget_values
cargo test -p isla-lib region_merge_tests -- --test-threads=1
target-no-budget/debug/deps/isla_lib-36d87c5a4a773f4c smt::dedup::tests --test-threads=1
cargo fmt
cargo fmt --check
git diff --check
cargo build --release --bin isarch
```

可迁移使用方式以CLI说明为准。受测Z3为既有official d6c9b4fbb/5.4，构建环境与Rust/Cargo版本见 [provenance](raw/no-budget-20261117/provenance.json)。冻结本工作树新release程序到本轮inputs，两侧任务引用同一个冻结程序；没有重新生成IR，也不以哈希作为语义有效门槛。

日志：[配置红测](raw/no-budget-20261117/tdd-config-red.log)、[区域红测](raw/no-budget-20261117/tdd-region-red.log)、[最终区域套件](raw/no-budget-20261117/region-tests-serial.log)、[14项去重/义务](raw/no-budget-20261117/dedup-obligations-final.log)、[配置绿测](raw/no-budget-20261117/config-green.log)、[CLI拒绝](raw/no-budget-20261117/cli-invalid.json)、[最终release构建](raw/no-budget-20261117/build-release-final.log)。

## LOAD、PMP=0 的scheduler对照

复用整条clause任务模板的全部开关与T32，配置取PMP条目数0的冻结n0副本：defer、见证快路、lazy scope及诊断全开。仅改程序/外部限时、预算参数和本轮资产路径；逐项断言其余argv及environment相同，见 [任务审计](raw/no-budget-20261117/task-audit.json)。配置副本只覆盖sys_pmp_count=0，未具体化其它前态。

程序逐路径预算与整进程墙钟均先30秒，TERM后最多5秒，scheduler外限45秒；双方没有预算耗尽，按简报再跑120秒，TERM后最多5秒，scheduler外限135秒。所有正式比较均为同一4090、同一冻结二进制和T32，沿用32GiB默认scope限制。

| 程序时限 / 预算 | StepBudget（全部/根） | pt_walk根成功 / 作废 | 全部已结束根成功 | 采样RSS峰 GiB | 终态：正常 + 模型异常 |
| --- | --- | --- | --- | --- | --- |
| 30s / 默认8192 | 0 / 0 | 79 / 134 | 889 | 2.241 | 397 + 13 |
| 30s / -1 | 0 / 0 | 111 / 168 | 1077 | 2.261 | 487 + 10 |
| 120s / 默认8192 | 0 / 0 | 246 / 367 | 2477 | 5.342 | 919 + 13 |
| 120s / -1 | 0 / 0 | 193 / 261 | 1971 | 5.170 | 709 + 13 |

指标取最后完整的merge_timing快照：StepBudget同时核对inclusive及root，表中作废为所有非success的已结束根尝试。`pt_walk` 包含该函数不同pc起点的根区域，**不表示整次页表遍历成功返回**；逐站点及所有拒绝标签见 [机器汇总](raw/no-budget-20261117/comparison.json)。终态分正常与模型异常，异常未过滤，也没有在本轮judge认证。RSS是程序周期采样峰值，不能当作连续监控精确峰值。

两分钟默认侧的pt_walk作废为solver_unknown=299、region_escaped=68；-1侧为202、59。各侧最后完整快照中StepBudget均为0，真实预算热点未重现。已输出的region_progress步数最大均为898、exhausted非null均为0；该日志只输出满足步数/回边条件的根尝试，不用它代替完整计时计数。pt_walk@157的已结束根记录未在本轮快照中出现，不能把其它pc成功当成该热点已完成。

30秒正常终态397→487，两分钟919→709，变化方向不同；共享负载和并行探索顺序没有冻结，且默认侧未发生预算耗尽，不能归因为预算开关的收益或退化。本机额外30秒默认档为根成功1480、pt_walk成功167/作废217、RSS3.853GiB、正常613+异常13，仅作调度恢复后的独立观察。所有有效短档都是包装墙钟124结束（包装按模板映射scheduler退出0），不是clause完整完成；尚在途的根尝试/慢查询没有完整返回耗时，不把其缺席当作已成功或已作废。

## 调度异常、退出与未验证项

- 共享daemon初次-1派到本机时缺少本轮启动脚本，退出127，isarch未启动；补齐显式输入链接后重跑。随后共享daemon因另一队列项的任务JSON路径不存在而退出125，本轮r2随失联取消；local-result确认已取消、execution_confirmed=true，本轮旧队列项已单独标记cancel以免重启重放，未改他人队列项。
- 后续仍用既有scheduler的独立前台批次。30秒另多跑一次本机默认档，结果单列，不作跨节点性能比较。第一次120秒等待节点owner锁时请求取消，恰逢准入而实跑7.89秒后取消，排除正式比较。最终120秒按根规则允许的队列nodes形式固定4090串行，原因和全部任务ID见计划；不解除锁、不重启共享daemon、不改基础配置。
- 全部8个请求的执行退出均已确认：5个有效短档、1个未启动程序的127、1个7.89秒取消、1个daemon失联取消。所有带监督器证据的请求remaining_group_cleanup=false，scope OOM=0；失联r2的主控快照仍为COLLECTING，但local-result确认取消且proxy已不存在。没有把该旧快照写成SUCCEEDED，无本轮在途。见 [退出审计](raw/no-budget-20261117/exit-audit.json)。
- 未验证完整LOAD/STORE DAG、真实StepBudget热点消除、全域性能/非退化、真实样本judge、DUT差分、`make solve`/MRET及其它预算值在真实模型上的长期行为。两分钟内已结束尝试未触及目标预算瓶颈，按小实验范围到此停，不再升5/10分钟，不外推更长窗口。合成IR的正确性证据与真实模型性能结论分开；没有签整体PASS。
