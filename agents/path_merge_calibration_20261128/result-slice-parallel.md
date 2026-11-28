# 循环拆片的片间并行

**片间并行未启用，SD 四片墙钟对照未取得。** 基线的跨线程接口只能交付一个逻辑臂，内层回滚还会留下已撤销的逻辑臂关系和认证记录。三个小测试复现了这些问题。要满足 B2，必须先扩展区域事务的回滚和汇合交付协议，因此本轮依简报的大改动停止条件交付方案和可复现的红测。 [任务简报](brief-slice-parallel.md) · [原实施方案](plan-loop-split-parallel-astra.md) · [红测补丁](slice-parallel-transaction-probes.md)

## 基点与阻塞

Isla 工作树为 `.worktree/isla-slice-parallel-20261129`，私有分支为 `perf/slice-parallel-20261129`，基点为 `9287f43dd504e3695cee8de6c3faa56ea8e8526c`。探针跑完即撤回，源码工作树干净，本轮无新源码提交。

| 探针 | 基线实际结果 | 对并行交付的影响 |
| --- | --- | --- |
| 同一片有两个前沿。共同前缀读寄存器，两个互斥分支各自写同址 11／22，再记录周期和读取。 | 对两个到达臂调用 `export_arm_suffix` 均无法导出。单臂接口遇到另一个臂的非 SMT 事件便返回 `None`。 | 两个前沿需要共享一份事件后缀并各自投影。现有 `import_arm_suffix` 会把整个后缀挂在一个逻辑臂上，失去各前沿对写入和周期的归属。 |
| 父保存点已有两个逻辑臂。子保存点临时把其中一臂的周期经新臂接到另一个臂上，再回滚子保存点。 | 回滚后后者的错误快照仍计 1 个周期，预期 0。 | 回滚截断了后缀事件。已存在逻辑臂上的 `sources` 关系仍能使撤销的汇合影响后续失败点投影。 |
| 子保存点导入远端出口标记与阻塞计数并提交，再回滚仍在活动根事务内的祖先保存点。 | 远端符号 1 的定义已撤回，出口集合仍为 `{0,1}`，预期 `{0}`。阻塞记录仍有 `remote=1`，预期仅 `parent=1`。 | 导入写入的认证状态与 SMT 声明分开维护。保存点目前只恢复义务与类型域事实的长度，B2 需要让标记和诊断也随祖先撤销。 |

还需调整失败前沿的快照。当前普通远端臂排除事务中的 RAM 写，错误交付另拒绝带写入、有序或重复寄存器读的前缀。现有错误导入给每笔寄存器读填序号 0，失去读写交错所需的信息。正常域死亡会撤回非 SMT 效果，因此只传正常后缀也无法恢复写后失败时已经发生的写。 [远端准入及错误导入](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge/parallel_arms.rs#L196) · [单臂导出](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/transaction.rs#L635) · [回滚](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/transaction.rs#L315) · [逻辑臂关系](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/logical_arm.rs#L141) · [导入认证状态](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/deferred_assertions.rs#L140)

## B2 事务实施方案

1. **先恢复保存点的完整性。** 在 `smt/transaction.rs` 和 `smt/logical_arm.rs` 给逻辑臂分配、有序读取标记及既有臂的 `sources` 变更加回滚水位。先撤销既有臂上的后加连接，再丢弃本层新增的臂。子保存点提交后，祖先仍能撤销这些变更。为 `smt/deferred_assertions.rs` 的出口标记和阻塞记录记录插入或旧值，回滚恢复旧集合及首条阻塞位置，并让前缀缓存按恢复后的标记重新扫描。保留符号编号只增的规则。先让两个回滚红测变绿，再接入跨线程导入。
2. **给一次交付保留一份有归属的事件流。** 沿用现有 `ArmSuffixEvent` 的周期和读取序号。给分片包增加局部逻辑臂编号、父臂和合并来源。导出根保存点后的原始事件一次，保留顺序、归属、守卫、SMT 类型和汇合定义标记，以及仍能被读取投影复用的已丢弃读位置。各合法到达帧引用自己的逻辑臂、完整守卫和 RAM 版本。导入时将 worker 局部编号映射到新建的组织者逻辑臂，复用 `group_events` 和现有读取投影生成各前沿的迹。普通分支继续走单帧接口。
3. **用独立失败前缀冻结错误。** 在 `region_engine.rs` 排除正常域之前，把失败位置的逻辑臂、活动条件、内存版本与有序事件投影一并冻结。失败前缀可复用正常流共享的定义，也要保留随后被撤回的专属定义和写入。组织者用同一套符号映射重放失败前缀并重新生成 RAM 事件序号，在摄入该片正常域的排除断言前冻结失败点。错误仍进入本层 `ArmErrorSink`，直到合法的根提交才发布。死亡片仍交付已冻结的错误和存活义务。 [失败冻结](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_engine.rs#L71) · [根交付](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge/delivery.rs#L5)
4. **按片隔离导入，沿串行规则完成汇合。** 组织者先核对入口身份、续体、区域、RAM 和共同初值，再开保存点分配该片的新符号范围。保留入口编号，按本地创建顺序重命名后缀、失败快照、所有到达帧和延迟义务。RAM 写只放行已通过旧 preflight 的可回滚版本化写入，导入原 `Select／Store` 定义与事件，交由现有状态汇合选择版本。worker 的内层事件最终带父条件、片条件和事件自身条件，分别核对 SMT 断言内已带的条件与事件投影的守卫。导入失败时同时撤销导入事件、义务、臂关系、暂存帧与错误。用原 `finish_arrivals`／`JoinPlan` 处理两个外层桶和桶内逻辑顺序，保留独立的断言、出口及错误认证。 [RAM 事务入口](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/frame.rs#L668) · [汇合入口](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_engine.rs#L377) · [断言导入](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/smt/deferred_assertions.rs#L101)

## B1 调度接入与验证方案

- 只给 `ConsumerRetry::LoopControl` 转发 `ScheduledErrors`，让组织者保留同一有序二分树。四片逻辑路径依次是 `0、10、110、111`。复用有限候选的认证和选边事实，逐位域继续按原串行算法按需展开。活动子臂用带祖先条件的入口快照，根在消费者保存点打开前冻结。跨 solver 守卫使用入口已定义的符号。冷站点按原成本比先本地采样首片，再重判本批其余片；将已证明为共同初值的新增绑定及其定义补入入口快照，无法证明时本地执行。首片的私有后态留在首片。 [消费者入口](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge.rs#L2582) · [拆分与重试](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge/loop_control.rs#L295) · [检查点入口](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_arm.rs#L285)
- 每个单值片使用独立的 `JoinCell`，复用 worker 名额、`ArmQueue` 与 `ArmReplay`。远端保持和本地相同的消费者语义、停止条件和剩余时限。用逻辑顺序收取结果，线程占满、预算或 Force 阻止调度时走串行。遇到需要切点的片，在其逻辑位置本地重跑。首个切点保留较早前沿，撤销后序包，把未开始的兄弟入口与互补守卫交给既有切点认证。批作用域先取消所有格、唤醒并撤回队列项，再等待已认领者退场。已导入的片仍受祖先保存点管理。 [普通 worker 调度](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_merge/parallel_arms.rs#L459) · [既有取消协议](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/region_arm.rs#L128)
- 先用小 IR 穷举输入。比较 T1／T2／T4 的返回、异常、寄存器、写后读、RAM 版本与交错事件。用确定性 hook 覆盖逆序完成、名额耗尽、冷／热站点、惰性初值提升、真实重名、合法切点、普通挂起及排队／认领／已交付／已导入四处撤销。沿用 C11、C17 与 L 组场景，给 L2、L4、L5、L10、L12、L13、L15 的多线程定向档显式启用已有的 `arms_as_tasks`，核实实际领取与有序导入，再跑上层全矩阵。覆盖写后错误、可捕获异常，以及后继条件排除正常输入仍可见的先前断言错误。以逐输入观察量为验收依据。 [方案测试清单](plan-loop-split-parallel-astra.md#四给实施者的验收清单) · [现有线程测试](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/tests/region_arm_runtime_tests.rs#L560)

先补事务协议再接调度，是因为只接 B1 会算出无法交付的远端片。仅放行无写、单到达的片可以作为后续分阶段实现，但无法验证真实 SD 和简报要求的错误前沿。保留当前执行路径，避免把 worker 开始计算误当作成功交付。

## 真实 SD

冻结场景的 `[execution_limits.path_merge]` 未设 `arms_as_tasks`，缺省为 `false`，`-T 32` 只提供线程数。`--path-merging` 开启的是区域合并。若复用现有并行准入，验收使用一份临时场景副本，两侧同设已有 `arms_as_tasks = true`。保留原 IR、指令 `0x0020b023` 和前态约束，保留缺省成本准入，在报告中记下这项调度配置差异。基线仍使用 `9287f43d`，候选与基线同排 `public-4090server`、`-T 32`、程序 600 秒／外限 630 秒。按实际领取、首段写侧 PMP 及导入记账，取得对照后取消。 [冻结配置](../../.worktree/isla-loop-split-20261128/artifacts/sd-120/scenario.toml#L288) · [配置缺省](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/config/path_merge.rs#L303) · [调度准入](../../.worktree/isla-slice-parallel-20261129/isla-lib/src/executor/execution_limits.rs#L191)

本轮没有可交付的并行版本，未提交 4090 作业，四片均无本轮墙钟数据。历史 `9287f43d` 的 1200 秒串行档仅记录到 `n=1` 和 `n=2` 的首段写侧 PMP，分别为探针起点后 284.164–302.438 秒和 939.368–964.299 秒。该档没有 `n=4/8` 数据。 [历史逐段记录](result-l14-query-regression.md#sd-长档与-load)

## 验证

- 在 `9287f43d` 临时应用 [探针补丁](slice-parallel-transaction-probes.md)，使用 Rust 1.93.1、Z3 5.4.0 `d6c9b4fbb` 执行 `cargo test --locked -p isla-lib --lib slice_parallel_probe -- --nocapture`，退出 101，三项均在预期断言处变红。探针使用手工构造的事务事件，无 Sail IR。两项验证回滚，一项验证当前导出限制。
- 撤回探针后，`cargo test --locked -p isla-lib -- --skip i128_to_i64` 通过，单测 1,542 项通过、27 项忽略，集成测试 52 项及文档测试 3 项通过。再用同一单测二进制补跑同名的两项现有正常测试，均通过，合计单测 1,544 项通过、仅已知失败的 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 未运行。
- `python3 -m unittest discover -s test/path-merge` 22 项通过。撤回探针后运行 `cargo fmt --all`、`cargo fmt --all --check`、`git diff --check`，均通过。
- 并行绿测、L 组多线程语义对照和候选全矩阵随事务实施待验。同一基点历史全矩阵 1,260 格逐格一致，适用于基线。 [历史矩阵](result-l14-query-regression.md#回归与交付)
