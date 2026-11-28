# 区域出口延后义务重放

## 结论

SD (2,4) 重放降至 **5.93 秒**，加上依赖锥计算共 **6.13 秒**，达到 12 秒目标。相对简报的 119.61 秒，重放快约 **20 倍**。同一 4090 节点上的本轮基线重放用 **211.75 秒**。候选对 230 条义务返回 `Unsat`。SD (4,2) 的 562 条义务也返回 `Unsat`，重放 **4.71 秒**，根在 **656.54 秒**交付。SD (2,4) 在随后的提交阶段到限。 [本轮基线](../../.worktree/isla-obligation-replay-20261128/artifacts/baseline-sd2/summary.json) · [历史基线](result-segment-growth.md)

## 测量

沿用 SD task 273 的固定入口 `execute@881 → vmem_write@22 → vmem_write_addr@106`、原分段约束、冻结 IR、配置和 Z3 运行库。首档使用 `-T 64`、300 秒根内窗口、900 秒程序限时和 960 秒调度外限。该档到限时停在第二段的写侧 PMP，目标出口尚未到达。进根前一组 145 条义务中，入口重放 0.019 秒、区域后缀重放 12.70 秒。用同一个未优化探针在 900 秒验收档补采目标出口。 [冻结来源](../../.worktree/isla-s1-effect-defer-20261128/artifacts/split-segments/provenance.sha256) · [短档末窗](../../.worktree/isla-obligation-replay-20261128/artifacts/measure-sd2/raw.log#L48466)

SD (2,4) 的 230 条义务在未优化探针上实测如下。第一列事件只计重放中的 SMT 事件。第二列从反例 `bad` 沿定义追溯，第三列把完整入口断言和输入事实也加入依赖。两段计时合计 211.75 秒。 [依赖锥和分段计时](../../.worktree/isla-obligation-replay-20261128/artifacts/baseline-sd2/summary.json)

| 部分 | SMT 事件 | `bad` 依赖 | 加入断言和输入事实 | 重放秒 |
| --- | ---: | ---: | ---: | ---: |
| 区域定义与输入事实 | 61,558 | 48,022（78.01%） | 48,057（78.07%） | 193.99 |
| 区域入口历史 | 46,108 | 33,308（72.24%） | 34,606（75.05%） | 17.76 |

## 实现

采用依赖锥切片，并复用臂入口的重放方式。复用 `coi_query_slicing` 的工作队列，从反例与入口断言沿定义追溯，每发现相交的输入事实就扩展到它引用的符号，直至闭包。随后按事件的逆时间顺序标记定义，保留每个引用首次遇到的绑定、全部入口断言，以及所需的声明。选中的事件按原顺序重放。 [闭包函数](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/smt/coi.rs#L80) · [切片](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/smt/dependencies.rs#L26) · [事件顺序](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/smt/dependencies.rs#L83)

切片后的独立求解器用 `from_arm_checkpoint` 重建等价绑定，推迟中间定义的化简。区域的正常结果断言供后续交付认证使用，早于某条义务且适用的断言仍由该义务自己的前缀表达式带入。切片返回 `Unsat` 就足以证明完整公式也不可满足。切片返回 `Sat` 且省略过输入事实时，用完整公式确认，覆盖省略事实自身矛盾的情况。 [义务查询](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/smt/deferred_assertions.rs#L435) · [恢复方式](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/smt.rs#L3974)

依赖锥保留了约四分之三的事件，因此同时减少每个事件的重放工作。活动臂内也会检查祖先的较早义务，调用方当前求解器此时可能带有更窄的臂守卫，也会在常规查询中加入事务缓冲断言。使用独立求解器可以直接保持原检查的前提。实测耗时是切片和臂入口重放的合并收益。 [活动臂调用](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/executor/region_merge/prefix_commit.rs#L159) · [原生臂守卫](../../.worktree/isla-obligation-replay-20261128/isla-lib/src/smt/transaction.rs#L245)

## 测试

- 基线先跑红测。旧实现分别重放 388 和 11 个事件，未满足 4 和 9 个事件的断言。候选专项 4 项通过，包括 Sat／Unsat 与全量重放一致、输入事实沿别名传递到不动点，以及与目标无关的事实自身矛盾。 [红测](../../.worktree/isla-obligation-replay-20261128/artifacts/test-red.log) · [绿测](../../.worktree/isla-obligation-replay-20261128/artifacts/test-green-r2.log)
- `cargo fmt`、`git diff --check`、`cargo test --locked -p isla-lib -j 12 -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过。库单元测试 1,510 项通过、27 项忽略。集成及文档测试通过。按简报跳过基点已知失败的整数窄化测试。 [全库日志](../../.worktree/isla-obligation-replay-20261128/artifacts/test-library.log)

- 从父仓运行 `make -C .worktree/isla-obligation-replay-20261128 test-path-merge`，覆盖通用缺省、长跑配置、B64 与 B129。88 场景、1,056 格逐格对照 `6bcca963`，状态、形状和诊断差异均为 0。两边均为 1,024 PASS、16 XFAIL、12 TODO、4 FAIL，命令退出 2 对应 H5 两种位宽的长跑 recursive 和 flat 格触及原有 30 秒外限。 [矩阵](../../.worktree/isla-obligation-replay-20261128/artifacts/matrix/scenarios.md) · [逐格对照](../../.worktree/isla-obligation-replay-20261128/artifacts/matrix/comparison.json)

## 冻结 SD 验收

各档均用 `-T 64`、900 秒根内及程序限时、960 秒调度外限。程序限时从进程开始计，包含进根前的工作。调度器按 4090、本机、preston 的优先级自动分配，两个 (2,4) 档同在 4090，(4,2) 候选由调度器分到 preston。共享机负载会影响计时。 [输入和运行参数](../../.worktree/isla-obligation-replay-20261128/artifacts/scheduler-accept/queue.json)

| 形状、版本 | 义务 | 实际重放事件（后缀＋入口） | 切片／重放秒 | 检查秒与结果 | 根交付墙钟 | 进程墙钟／退出码 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| (2,4) 本轮基线 | 230 | 61,558＋46,108 | —／211.75 | 进入原生检查，程序到限时仍未返回 | 未交付 | 903.55／124 |
| (2,4) 候选 | 230 | 48,057＋34,606 | 0.20／5.93 | 27.10，`Unsat` | 交付阶段到限 | 902.94／124 |
| (4,2) 历史基线 | 562 | 155,061＋入口未计 | —／到限未结束 | 未进入检查 | 未交付 | 1,323.25／124 |
| (4,2) 候选 | 562 | 137,208＋34,605 | 0.12／4.71 | 60.55，`Unsat` | **656.54 秒，已交付** | 818.93／0 |

本轮两个候选的未切片后缀分别为 61,557 和 177,751 个事件。上表的检查秒含目标表达式翻译与原生 Z3 检查，两个候选的原生检查分别用 12.32 和 40.70 秒。历史 (4,2) 采用 1,000 秒根内窗和较早探针，保留作完成性参照。 [基线 (2,4)](../../.worktree/isla-obligation-replay-20261128/artifacts/baseline-sd2/summary.json) · [候选 (2,4)](../../.worktree/isla-obligation-replay-20261128/artifacts/candidate-sd2/summary.json) · [候选 (4,2)](../../.worktree/isla-obligation-replay-20261128/artifacts/candidate-sd4/summary.json) · [历史 (4,2)](result-segment-growth.md)

(2,4) 候选通过义务检查及正常出口可行性检查，进程第 621.72 秒进入提交，程序到限时仍在该阶段。末次采样显示提交中的原生查询已运行 137.91 秒。(4,2) 正常出口检查也返回 `Sat`，提交阶段用 239.97 秒。 [候选 (2,4) 提交入口](../../.worktree/isla-obligation-replay-20261128/artifacts/candidate-sd2/raw.log#L50835) · [候选 (4,2) 提交结束](../../.worktree/isla-obligation-replay-20261128/artifacts/candidate-sd4/raw.log#L96055)

调度器首次在工作区的状态目录未及时就绪，换到临时内存目录后继续。所有已派发任务均有确认退出记录，两个有效批次的控制器均退出 0。 [探针调度](../../.worktree/isla-obligation-replay-20261128/artifacts/scheduler-measure-r2/ended.json) · [验收调度](../../.worktree/isla-obligation-replay-20261128/artifacts/scheduler-accept/results.jsonl) · [验收结束](../../.worktree/isla-obligation-replay-20261128/artifacts/scheduler-accept/ended.json)

## 提交

- 生产基点为 `6bcca963`。实现提交 `22d12efe` 位于 `perf/obligation-replay-20261128`。
- 未优化测量探针 `223670b1` 和候选验收探针 `f60c50d1` 共用固定根探针基点 `70ca16fd`。候选验收的四个修改文件与生产提交逐字节一致。
