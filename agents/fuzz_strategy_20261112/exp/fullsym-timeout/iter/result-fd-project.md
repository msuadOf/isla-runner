# 有限域投影的断言复用

**达到 400 秒机制目标。** 全符号 LOAD 的第四次 PMP 扫描首条折叠由 550.95 秒提前到 272.23 秒，提前约 279 秒。到 400 秒，候选的七个长根都进入第四次扫描，基线为零。两版仍各有七个在途长根、31 个已完成根。候选推进了更多区域，峰值 RSS 也由 17.82 增至 32.73 GiB。整条 LOAD 的 DAG 仍未完成。 [基线分账](artifacts-fd-project/baseline-details.json) · [候选分账](artifacts-fd-project/candidate-details.json)

## 探针配置

同一冻结 LOAD、B-retry、T64、逐路径 3600 秒，程序限时 400 秒，调度外限 480 秒，单项 RSS 限额 64 GiB。节点为 `public-Super-Server`。本轮用采样包装器一次收齐进度、栈和退出证据。父仓 `c9752a57` 的 Isla gitlink 是本工作树的起点 `610f50f1`，历史基线使用 `ebd92a44`。两版复用同一份冻结 IR、场景、Z3 和观察器，场景采用原有深度与候选集合。本轮直接用指定工作树编出带符号的 release，与历史采样保持相同的 5 秒 GDB 间隔。源码和报告留在独立分支工作树，提交与合并按简报交由 Claude。两份历史基线中，600 秒常规探针可定位第四次折叠的时间；400 秒带 GDB 的历史探针也仅出现前三次扫描，末次快照同为 84 个在途、31,394 个已结束区域。 [实参](artifacts-fd-project/load-400/argv.txt) · [调度条目](artifacts-fd-project/load-400/batch.json) · [资源策略](artifacts-fd-project/load-400/scheduler-resource-policy.json) · [历史采样](../isla-ptwalk-bound-20261123/artifacts/stall-sample-load-400-t64-20261123/raw.log)

## 同线程数的 LOAD 对照

| 指标 | 历史基线 | 投影优化 |
| --- | ---: | ---: |
| 第四次扫描首条折叠，程序诊断秒 | 550.953–550.958 | 272.225–272.230 |
| 400 秒内有第四次折叠的扫描实例 | 0 | 7 |
| 最后完整快照的长根数（已在途至少 60 秒） | 7 | 7 |
| 完成根数（均成功） | 31 | 31 |
| 已结束区域数 | 31,394 | 41,488 |
| 快照中在途区域峰值 | 84 | 112 |
| 最后完整快照在途区域数 | 84 | 105 |
| 400 秒内观测到的峰值 RSS，GiB | 17.82 | 32.73 |

两个时间区间取首条折叠前后的程序诊断时钟。候选包装器按日志字节数另测得 272.818–273.319 秒，含启动偏移。冻结配置中前三次扫描的折叠深度依次为 5、11、17，第四次为 25，两版的第四次首条均为 `pmpCheck@80`。按全局日志，前三次扫描的最后一条折叠到第四次首条折叠之间，基线约 280 秒，候选约 133 秒。两端可能来自不同根。RSS 取窗口内的进程采样高水位，基线约每 5 秒采一次，候选约每 0.5 秒采一次。候选 400 秒时已经处理更多区域，RSS 差值不能单独归因于缓存。 [基线首条折叠](../isla-ptwalk-bound-20261123/artifacts-ptwalk-probe-20261123/load-600/B-retry/raw.log#L78056) · [候选首条折叠](artifacts-fd-project/load-400/raw.log#L74826) · [包装器时间及 RSS](artifacts-fd-project/load-400/sampling.jsonl)

### 七个长根各推进了多少步

同一 task 的两版路径签名相同。根号是该次进程的 `attempt`。在途步数取快照 18 到 25 的 `merge_inflight.steps` 差值，基线两端约 290.19／397.04 秒，候选约 291.32／398.32 秒。IR／控制步取第三次扫描结束后，同一 `segment` 首条 `pt_walk:73` 到 400 秒内末条 `PATH_ACCOUNT progress` 的 `totals.steps`／`control_steps` 差值。最后一列是末条分账已记录的 PMP 总回合数，三次完整扫描对应 192 回合。

| task | 根号 基线／候选 | 在途步增量 基线／候选 | 基线 IR／控制步增量 | 候选 IR／控制步增量 | 候选 PMP 回合 |
| ---: | ---: | ---: | --- | ---: | ---: |
| 274 | 7367／6080 | 0／43,436 | 仅一次打点 | 31,832／2,608 | 240 |
| 275 | 3050／3050 | 0／43,815 | 仅一次打点 | 33,785／2,767 | 243 |
| 276 | 19／29 | 0／38,020 | 2／0 | 38,340／3,138 | 250 |
| 277 | 7911／6991 | 11／39,681 | 仅一次打点 | 29,228／2,396 | 236 |
| 278 | 3063／3093 | 0／45,668 | 尚无 73 打点 | 32,483／2,661 | 241 |
| 279 | 31／26 | 0／34,040 | 仅一次打点 | 42,399／3,545 | 256 |
| 280 | 5989／6064 | 0／40,192 | 仅一次打点 | 28,577／2,343 | 235 |

例如 task 276 在基线的两次切片打点之间仅增加 2 个 IR 步、0 个控制步。候选从切片打点到末条分账增加 38,340 个 IR 步、3,138 个控制步，PMP 累计到 250 回合。基线 task 278 的末条分账还在 `pt_walk:69`。表中打点不足的格子无法给出精确差值。 [逐根基线记录](artifacts-fd-project/baseline-details.json) · [逐根候选记录](artifacts-fd-project/candidate-details.json) · [提取脚本](artifacts-fd-project/compare.py)

### 剩余开销

250–395 秒的 30 次 GDB 采样均成功，共 210 条活跃线程栈。原单锚点投影由历史 189/210 条降到本轮可明确归属的 26/210 条。第四次折叠出现后的 275–395 秒，175 条栈有 **116 条（66.3%）** 落在 `finite_domain_bool` 对分支候选逐条代入路径断言的闭包，14 条仍在 `project_finite_values`。其余包含 6 条上界搜索、2 条联合有限域、1 条内存诊断、36 条未能归属。这两个同墙钟窗口中程序所处阶段不同，比例描述采样位置。GDB 附加到退出累计 9.67 秒。 [GDB 栈](artifacts-fd-project/load-400/stack-365s.txt) · [逐帧符号化](artifacts-fd-project/load-400/symbolized.jsonl) · [分时段归属](artifacts-fd-project/load-400/projection-phases.json) · [分支断言代入](isla-lib/src/smt/finite_domain.rs#L333)

400.000 秒发 TERM，403.920 秒回收 isarch（退出状态 −15）。scheduler 在 404.213 秒确认任务结束，包装器返回 0，任务组清理完成。单场窗口内未发布完整 DAG。下一处有栈证据的热点是上述分支判定，适合单独核对其候选排除缓存。 [子进程退出](artifacts-fd-project/load-400/exit.json) · [scheduler 终态](artifacts-fd-project/load-400/scheduler-result.json) · [归属脚本](artifacts-fd-project/classify.py)

## 实现与等价性

旧投影保留在测试模块。现在从候选中选第一个与锚点不同的值，给每条路径断言做一次代入。如果返回原 AST，整组候选共享该断言的结构判定。若所有候选已等于锚点，这一轮可以直接使用原式，缓存里仍然保留该断言的依赖状态。无关恒假断言和互相矛盾的公共字面量都使值域为空。相关断言各自代入每个候选，并与公共字面量核对。字面量识别使用化简后的 AST。只有原来可认证的候选才计为精确，派生锚点继续检查绑定等式。 [投影](isla-lib/src/smt/finite_domain.rs) · [旧实现与对照夹具](isla-lib/src/smt/finite_domain/tests.rs)

原索引只保存断言在迹中的位置和分支候选。现在用已有位置索引追加翻译新断言和活动条件，按断言及锚点的 Z3 AST 指针记录依赖关系，按断言 AST 指针保存结构判定及化简后的残余式。每个求解器持有本 Context 的原生引用，回滚、改绑、条件改写或后缀重排走已有索引失效入口。普通追加只使分支候选失效。由检查点新建的求解器从空缓存开始。 [索引与引用释放](isla-lib/src/smt/finite_domain/prefix_index.rs) · [求解器构造](isla-lib/src/smt.rs) · [事务](isla-lib/src/smt/transaction.rs)

## 红绿测试与构建

| 计数夹具 | 修改前 | 修改后 |
| --- | --- | --- |
| 256 条无关断言、1 条相关断言、16 个候选 | 4,128 次代入，4,112 次结构判定 | 288 次代入，272 次结构判定 |
| 258 条断言、2 个候选，在同一锚点第二次调用 `finite_domain` | 258 次翻译，261 次代入，259 次结构判定 | 0 次翻译，4 次代入，2 次结构判定 |
| 缓存已建立，增加 1 条断言后再次取首个锚点的域 | — | 1 次翻译，5 次代入，3 次结构判定 |

两轮先运行 `cargo test -p isla-lib --lib projection_ -- --test-threads=1 --nocapture`。第一轮旧循环超出次数断言，第二轮首次和再次调用计数相同。实现后均通过。对照覆盖公共恒真、恒假、未定断言、正反字面量冲突、派生锚点、见证复用及 Known／Bounded／Unknown。另测新增断言、切换锚点、保存点位置复用、条件提交和不同 Context 重放。 [第一轮红测](artifacts-fd-project/step1-red.log) · [第一轮通过](artifacts-fd-project/step1-green.log) · [第二轮红测](artifacts-fd-project/step2-red.log) · [最终有限域验证](artifacts-fd-project/test-finite_domain.log)

在该工作树运行 `cargo fmt --all`、`cargo fmt --all -- --check`、`git diff --check` 和 `cargo build --release --bin isarch`，均成功。官方 Z3 使用基线的 `z3-official-d6c9b4fbb`。限定库回归均以 `cargo test -p isla-lib --lib <筛选词> -- --test-threads=1 --nocapture` 执行。各筛选词之间有交集。 [release 构建](artifacts-fd-project/release.log)

| 筛选词 | 通过 | 忽略 | 失败 |
| --- | ---: | ---: | ---: |
| [finite_domain](artifacts-fd-project/test-finite_domain.log) | 28 | 0 | 0 |
| [region](artifacts-fd-project/test-region.log) | 325 | 22 | 0 |
| [loop](artifacts-fd-project/test-loop.log) | 54 | 1 | 0 |
| [merge_diagnostics](artifacts-fd-project/test-merge_diagnostics.log) | 8 | 0 | 0 |
| [ptwalk_bound](artifacts-fd-project/test-ptwalk_bound.log) | 3 | 0 | 0 |
