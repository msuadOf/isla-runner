# 有限域联合候选收窄与定义投影

**功能验收通过，5 万次目标未达。** 本机 T64、同一 LOAD 热点窗口（第 420–1420 秒），联合收窄与定义投影合计从 **320,414 降至 145,815**，减少 **54.5%**，还差 **95,815 次**。全站点化简减少 10.1%。前 600 秒的成功根均为 33 个，CPU 从 2,783.59 增至 2,844.45 秒。候选在私有分支 `perf/finite-domain-calls-20261125`，基点 `e6e97435`，最终提交 `8bfefb88`。[简报](brief-finite-domain-calls.md) · [最终同窗数据][pair]

## 同窗结果

| 本机 T64，冻结 RV64D LOAD | 基线 | 候选 |
| --- | ---: | ---: |
| 0–600 秒，`Z3_simplify` | 1,053,028 | 1,042,867 |
| 0–600 秒，`Z3_simplify_ex` / `Z3_substitute` | 0 / 4,136 | 0 / 3,991 |
| 0–600 秒，进程 CPU 秒 | 2,783.59 | 2,844.45 |
| 600 秒时累计开始 / 成功 / 部分提交的根 | 38 / 33 / 2 | 38 / 33 / 2 |
| 420–1420 秒，联合收窄 | 156,030 | 80,027 |
| 420–1420 秒，定义投影，两遍合计 | 164,384 | 65,788 |
| 420–1420 秒，两处合计 | 320,414 | 145,815 |
| 420–1420 秒，全站点 `Z3_simplify` | 501,075 | 450,677 |
| 420–1420 秒，进程 CPU 秒（端点采样上下界） | 3,012.46–3,019.46 | 2,996.50–3,002.50 |
| 420–1420 秒，新增成功根 / 部分提交 | 0 / 0 | 0 / 0 |
| 420–1420 秒，采样峰值 RSS（GiB） | 8.89 | 10.45 |

同一轮长任务同时覆盖两个窗口。两端均使用同版 Z3 `d6c9b4fbb`、默认 tactic、T64 不限核，计时前将二进制、库、冻结 IR 和配置放进内存盘，运行日志先写内存盘，结束后保存到 `/data1`。程序 1425 秒、scheduler 外限 1460 秒。前 600 秒用 C API 计数，在 600.000111 和 600.000126 秒取样；热点窗口在原生 API 调用前计数，基线与候选分别落在 C 计数器的 500,688–501,769 和 450,268–451,266 区间。两场监控器均记录达到程序预算，子进程经 TERM 后以 KILL 收尾；两项 scheduler 作业最终都记录外限 124、退出已确认。计数快照、600 秒端点和根记录均在收尾前落盘。未生成完整 LOAD DAG。[调度结果][sched] [汇总][pair] · [基线运行][stbase] · [候选运行][stcert] · [基线退出][stbaseexit] · [候选退出][stcertexit]

两个热点合计少了 174,599 次，其他站点合计从 180,661 增至 304,862 次，所以整窗少了 50,398 次。固定墙钟、共享机负载和各根内部推进量都会影响计数。600 秒的全进程调用下降 0.96%，CPU 增加 2.19%；后段 RSS 上升 1.56 GiB。现有数据未显示整条 LOAD 提速。候选后段的 80,027 个收窄输入中，根指纹重复 0 次。65,788 次定义投影中有 58,877 次根指纹重复；符号可产生不同投影的反例限制了这些命中的直接复用。复制旧报告 485,919 次作为本次基线会高估收益。[最终站点][stcert]

## 两处调用的来源

旧报告的 T32 实验在第 420–1420 秒有 262,324 次联合收窄、209,693 次定义投影取位向量、13,902 次随后的布尔探测，共 485,919 次。此次保留同一个冻结 RV64D IR、B-retry 配置、默认 tactic、逐路径 3600 秒，以及 `--symbolic-scalar-resolver=true`，按简报在本机改用 T64、不限核。绝对次数受该窗内推进到哪些根影响。[旧窗口](result-first-read-simplify.md) · [本次命令][baseargv]

| 最终 T64 基线第 420–1420 秒 | API 调用 | 输入等于输出 | 重复根指纹 | 已见的定义符号 | 抽样的重复直接子式 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 联合收窄 | 156,030 | 0 | 1（0.00064%） | — | 7,053 / 16,426（42.9%） |
| 定义投影，两遍合计 | 164,384 | 12,931（7.9%） | 147,442（89.7%） | 152,909（93.0%） | 14,629 / 20,016（73.1%） |

探针在调用 `Z3_simplify` 前归入窗口，返回后比较输入与输出指针。关窗后等待已计入的调用返回，再写一次快照。根指纹用 Context 序号及 Z3 的 32 位结构哈希统计，可能碰撞；每 19 次采集一个根的所有直接子节点，以同样口径计算子式重复。生产缓存使用表达式相等比较。定义符号重复率按原生调用计，同一投影的第二遍也会计入。两处之外的调用计入总数。此前直接在共享盘运行的一次基线，在同一后段记录到 165,038 次目标调用，其中联合收窄的直接子式重复率为 42.4%。该场包装器收尾退出 137，窗口内全站点 336,180 次已经落盘，C API 采样范围为 326,899–337,319。[最终基线抽样][stbase] · [共享盘早期快照][base] · [独立计数][basemon]

## 对剪枝的约束

- 联合收窄用同一组实际代入项复用子图。自底向上保留原始代入 AST，并在旁边记录已证明的布尔值。一个析取含已证真的项时可直接得到 `true`。含未知项且没有吸收元时，仍检查原生残余，二次化简继续在原位置执行。
- 多个候选的残余同时送入未解释函数包装，有时会改变 `Some(true)`。实测单独化简一个低三位比较得到 `true`，同时构造另外两个引用其内层 ITE 的约束后，在批量包装里同一位置得到符号等式。通用批处理原型因此未采用。[独立复现][batch]
- 同一定义、赋值和 AST 也不足以缓存一次未知结果。两层条件的四个 8 位叶子为 `0x15、0x25、0x35、0x45`，低三位相同。两个内层 ITE 有额外引用时，原生化简单次仍为切片；释放这两个引用后，同一切片变成 `#b101`。无条件缓存会在第二次错误地返回未知，Rust 红测经真实投影入口复现。现行实现只缓存能从常量或已定分支直接算出的值，或用两种具体赋值证明必然变化的残余。其他输入保留逐步原生判定。有界重写及重放走原入口。[原生复现][pin] · [Rust 红测][pinred] · [绿测][green]
- 定义缓存用定义符号和实际代入后的表达式区分候选。守卫和断言变化可继续复用；回滚包含绑定的后缀或发生重绑时清空。每个符号只保留最近八项，探测至多 64 个节点，达到水位时继续原生投影。配置面无新增字段。

## 阶段记录

第一版仅看浅层析取，每个符号只留当前查询的上一次投影。两项红测在基线都仍调用一次原生化简，第一版降至零。其 T64 冷启动 600 秒有 26,806 次目标调用，基线 21,272 次；双方均开始 38 个根、成功 33 个、部分提交 2 个。深层析取、交替候选和引用状态反例使后续版本改变了缓存规则。最终语义包含全部四个提交，单独摘取早期缓存提交会遗漏引用状态修复。[首轮红测][red] · [第一版对照][early] · [深层析取红测][deepred] · [交替候选红测][prefixred]

| 私有提交 | 内容 |
| --- | --- |
| `b65a4d0b` | 在查询内复用相同代入表达式，去掉位向量残余的第二次布尔探测 |
| `1bc39fff` | 对浅层析取复用已知真值 |
| `869bf352` | 把真值传递移入共享子图重建，保留原始代入结构 |
| `8bfefb88` | 缓存只接纳可独立证明的结果，增加跨查询复用、回滚与引用计数回归 |

## 功能验证与运行异常

| 验证 | 结果 |
| --- | --- |
| 红绿测试 | 基线中重复投影与已决定的析取均多调用一次；16 层析取、跨查询交替赋值、嵌套 ITE 引用状态分别复现旧行为。最终有限域定向测试 73 通过、1 忽略，包含回滚后同一符号改绑、原生残余与随机联合替换对照。[定向回归][green] |
| 格式与 release 构建 | `cargo fmt --all`、`cargo fmt --all -- --check`、`git diff --check` 通过。`cargo build --offline --locked --release -j16 --features smt-thread-interrupt --bin isarch --bin isla-property` 成功。[构建日志][build] |
| isla-lib 全库 | 同源码 `cargo test --offline --locked --release -j16 -p isla-lib --lib` 生成的测试程序，在 `isla-lib/` 下以 `--test-threads=8 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 执行。1,456 通过、26 忽略、1 过滤。旧增量重写字段拒绝测试通过。[全库日志][lib] |
| Sail I1–I6 | Sail 0.20.1 `446fb477`，B64、T2，关闭 / 递归 / 平铺共 18 项全部通过。与已合入的首次读版本交付的 18 份路径 JSON 逐项比较，仅忽略列表中路径的排列，所有守卫和其余字段相同。[场景][sail] · [逐文件对照][sailcmp] |
| MRET | `make -f scripts/run.mk -o build-isarch solve-MRET THREADS=32 TASTIC=default SOLVE_TIMEOUT=30s OUTER_TIMEOUT=45s`，使用同一冻结 IR。内存盘重试退出 0，生成 2 条用例，诊断 0 条。[退出与命令日志][mretlog] · [用例][mret] |

初始 30 秒探针（程序 / 外限 35 / 70 秒）在窗口结束时已写完整快照，包装器硬停止后的等待到限，退出 1。120 秒诊断（125 / 160 秒）完成快照，但任务收尾退出 124。未通过引用计数反例的两场实验在启动前取消。共享盘上最终候选的 600 秒尝试仅获 1.60 CPU 秒，原生调用和成功根均为零；同期长窗候选也没有达到基线的热点阶段。这些数据保留为启动和收尾证据，性能表使用两侧统一预置后的同窗。[首次 600 秒候选退出][iocold] · [早期阶段记录][early]

全库与运行验收的首次合并任务在构建上耗时 12 分 48 秒，随后在测试中达到 900 秒程序限时。复用同一 release 构建后，全库与 Sail 通过；原地运行的 MRET 收尾退出 137。最后单独把同一二进制和 IR 预置到内存盘，以相同 30 / 45 秒预算通过。[原地 MRET][mretfirst] · [最终 MRET][mretlog]

两处剩余 145,815 次仍超过简报要求。通用批处理的三根反例，以及定义投影的单根反例，均会改变结构判定；扩大复用需要能保证相同字面量判定的新条件。此次交付保留已验证的局部收益；十倍降幅与整条 LOAD 加速均未验收。

[baseargv]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/late-base/argv.json
[base]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/late-base/sites.json
[basemon]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/late-base/monitor.jsonl
[batch]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/check-batch-pins.log
[pin]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/pin-literal.log
[pinred]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/pins-red.log
[green]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/cert-green.log
[red]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/red.log
[early]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/early-results.json
[deepred]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/deep-red.log
[prefixred]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/prefix-red.log
[pair]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final-pair.json
[stbase]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/staged-base/sites.json
[stcert]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/staged-cert/sites.json
[stbaseexit]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/staged-base/exit.json
[stcertexit]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/staged-cert/exit.json
[build]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/build.log
[lib]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/lib-retry.log
[sail]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/sail.log
[sailcmp]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/sail-compare.json
[mret]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/mret-staged/output/rv64_zMRET.json
[mretlog]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/mret-staged/make.log
[mretfirst]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/final/mret.log
[iocold]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/cert600/exit.json
[sched]: ../../../../../.worktree/isla-finite-domain-calls-20261125/artifacts/scheduler-summary.json
