# P-G 入口重放修复停在步骤 1

**步骤 1 通过了定向语义检查，LOAD 性能未达标。** 192 条定义的夹具中，四条重放断言逐项与原断言双向蕴含，化简调用从 196 次降到 4 次。保留的候选在本机 T64、LOAD 120 秒的 B 臂入口重放 CPU 中位数为 **144.85 ms**，距 **30 ms** 门槛还差 **114.85 ms**。额外试验省掉旧断言化简后为 **121.22 ms**，仍差 **91.22 ms**。按简报的顺序验收要求，工作停在步骤 1，P-G 缺省关闭。 [简报](brief-pg-fix.md) · [历史审查](result-pg-overhead-review.md)

## 步骤 1

独立工作树从 Isla `isarch@d861e248` 创建，分支为 `perf/pg-overhead-20261124`。B 臂入口读取已翻译的旧绑定，跳过首次读取时的化简。绑定保留原有待化简标记，臂执行后的首次读取和新增定义继续走原规则。旧断言仍先化简再交给 Z3。对 AST 等价改写，节点的运算符类型只查一次，并使用 `Z3_is_app` 跳过数值类型检查。三个既有改写规则保留。计时和两个试验环境开关只在诊断源码副本中。 [候选补丁][patch] · [诊断补丁][instrument]

红测先用原实现运行，同一长定义链的原执行和重放各化简 196 次，逐条等价检查通过，计数断言失败。绿测为 196／4 次，四条断言的差异均为 UNSAT，且重放后新增的 `3 + 4` 定义在第一次取值时仍化简为 7。六项既有 AST 改写测试、有限域前缀与改绑回归均通过。区域臂测试组串行复跑为 25 通过、1 忽略。默认测试线程的一次组跑为 24 通过、1 失败、1 忽略，失败项 `region_arm_rejects_suspended_frame_before_clone` 依赖其他测试先初始化 SMT，未修改的 `d861e248` 单独运行此项也得到同一初始化错误。产品 `isarch` release 构建和格式检查通过。 [产品构建][build] · [红测][red] · [绿测][green] · [改写测试][rewrite-tests] · [有限域回归][finite-test] · [区域臂串行][arm-test] · [区域臂并行测试日志][arm-first] · [基线独立复现][arm-baseline]

### LOAD 120 秒

本机 `public-Super-Server` 前台顺序跑，`-T 64`，各轮均显式开启 `arms_as_tasks`，沿用冻结 RV64D IR、B-retry、默认 tactic 和 3,600 秒逐路径限时。每轮程序运行窗口 120 秒，外限 140 秒。Rust 1.93.1、官方 Z3 5.4.0。CPU 中位数使用完成配对的 B 臂，正文扣除同线程帮做的子臂。入口事件数包含非 SMT 事件，历史审查只按调度编号抽样。前三轮有一段与定向测试重编译重叠。各轮动态进入的前缀长度不同，对照另列相同事件数区间。诊断副本分别用 `PG_PROBE_RAW_ASSERTS=1` 跳过旧断言化简和 `PG_PROBE_ORIGINAL_BINDINGS=1` 恢复旧绑定化简。 [运行器][runner] · [汇总程序][summary] · [按事件数分组][bands]

| 版本或诊断变体 | 认领／配对完整臂 | 入口事件中位数 | Context／重放／正文 CPU 中位数（ms） | uptime 一分钟负载前／后 |
| --- | ---: | ---: | ---: | ---: |
| 历史审查 `33d18fcc` | 6,393／6,360 | 4,132（抽样） | 2.83／196.44／2.90 | 40.40／53.04 |
| `d861e248` 仅跳过旧绑定化简 | 4,192／4,155 | 5,270 | 3.40／239.66／3.73 | 36.29／40.61 |
| 保留候选，再省掉重复的运算符类型检查 | 7,111／7,071 | 8,054 | 2.79／144.85／4.54 | 42.74／46.61 |
| 诊断试验，再跳过旧断言化简 | 8,672／8,637 | 9,618 | 3.21／121.22／4.83 | 42.31／47.00 |
| 同版对照，保留较快的类型检查，恢复旧绑定化简 | 5,052／5,017 | 6,085 | 2.57／257.10／3.26 | 34.37／52.87 |

保留候选相对历史的入口中位数下降 26.3%，相对同版对照下降 43.7%。以 4,000–7,999 个事件的入口为例，同版对照与保留候选各有 2,085 个完成臂，中位数从 **249.20 ms 降到 87.12 ms**。各轮均收到 TERM 并在外限内退出，未见 panic 或栈溢出，各完成 31 个根，均未完成翻译根。120 秒的整进程 CPU 依运行顺序为 1,529.56、1,617.00、1,529.90、1,527.33 秒。 [仅跳过旧绑定][raw] · [保留候选][candidate] · [旧断言试验][assert] · [同版对照][matched]

仅跳过旧绑定化简时，短采样的 1,166 条栈中有 641 条经过 `rewrite::apply`，其中可见 `Z3_get_ast_kind` 经数值类型查询访问全局符号表。省掉这类查询后，诊断试验仍能采到大量 AST 引用计数和节点构造。保留候选继续按原方式化简旧断言，因为省略它也未跨过性能门槛，且提高了观察到的 B 正文 CPU 中位数。该做法保留了更小的行为变化范围。 [初次采样][profile-first] · [旧断言试验采样][profile-assert]

## 步骤 2 和总验收

步骤 2 的线程复用、增量重放以及对应红测未开始。可比较的入口事件中位数为步骤 1 候选的 8,054，步骤 2 尚无数据。现有区域臂回归覆盖取消和 T2 帮忙活性，结果只适用于本轮步骤 1 的代码。后续可继续优化完整重放并复测 30 ms 门槛，或在调整实施顺序后验证线程私有的前缀复用。

600 秒同机开关对照、整库、Sail I1–I5 的两组验收和 `make solve-MRET` 均未开始。没有本轮 600 秒根数或 CPU 比值。候选保留在独立 Isla 工作树，未提交、未合并。 [作用域与验收顺序](brief-pg-fix.md)

[patch]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1.patch
[build]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-product-build.log
[instrument]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-diagnostic.patch
[red]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-red.log
[green]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-rewrite-checkpoint.log
[rewrite-tests]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-rewrite-tests.log
[finite-test]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-finite-replay.log
[arm-test]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-arm-tests-serial.log
[arm-first]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-arm-tests.log
[arm-baseline]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-arm-baseline-isolated.log
[runner]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/run-probe.py
[summary]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/summarize-timing.py
[bands]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/step1-event-bands.json
[raw]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-120/
[candidate]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-rewrite-120/
[assert]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-raw-asserts-120/
[matched]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-original-bindings-120/
[profile-first]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-120/perf-script.txt
[profile-assert]: ../../../../../.worktree/isla-pg-fix-20261124/artifacts/load-step1-raw-asserts-120/perf-script.txt
