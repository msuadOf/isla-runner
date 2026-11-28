# H5 长跑超时与 E5 符号断言修复结果

H5 和 E5 在 B64、B129 的长跑递归和平铺策略下均交付 1 条路径。完整矩阵的 1,056 格里，只有 H5 的四个长跑格变化，由 FAIL 转为 PASS。两套 Cargo 测试、格式检查和 MRET 均通过。300 秒同窗短测已回收，STORE 性能验收未通过，LOAD 基点未能在外限内发布完整统计。基点为 `a2cecf68`，任务分支为 `perf/h5-e5-fix-20261128`。 [逐格对照](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-comparison.json)

| 项目 | 改动 | 提交 |
| --- | --- | --- |
| A | 迭代遍历 `Ite` 的条件与两臂。候选值仍用于判定完整谓词。H5 形状单测排除第 4 次候选回边，真实 H5 仍需 B。 | `4e6a457e` |
| B | 结构与有限域层均未排除候选时，复用 `back_edge_predecessors` 识别继续侧，在延后作用域内走即时分支的同一求解入口。普通前向分支维持延后。 | `4f3a473d` |
| C | 延后布尔证明先做有限域判定。尚为符号值的悲观断言冻结到达前缀和守卫，由区域出口认证反例是否不可满足。死臂保留义务所引用的定义并撤销执行效果。E5 删除局部覆盖。 | `20b62254` |

## 全矩阵

| 版本 | PASS | XFAIL | TODO | FAIL |
| --- | ---: | ---: | ---: | ---: |
| 基点 | 1,016 | 24 | 12 | 4 |
| 候选 | 1,020 | 24 | 12 | 0 |

- 从工作树内的临时上层目录运行 `make -C isla test-path-merge`，其 `isla` 链接指向任务工作树。候选退出 0。B15、C15、I8 各 8 个 XFAIL，D2 有 12 个 TODO，状态与路径数均与基点一致。 [基点矩阵](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-baseline/results.json) · [候选矩阵](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-final/results.json) · [命令日志](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-final.log)
- H5 的四个长跑合并格各调用原生 Z3 4 次。E5 去掉覆盖后四格各调用 3 次，原覆盖版本各调用 7 次。H5 和 E5 的 off 分别仍交付 3 条和 5 条。 [候选矩阵](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/matrix-final/results.json)

## STORE／LOAD 300 秒

本机 scheduler 将每条指令的基点和候选放在同一个预约内并行启动，各运行 `-T 64`，程序限时 300 秒，调度外限 360 秒。STORE 和 LOAD 依次派发。两侧使用相同的冻结 IR、配置和原有逐查询计时，基点 release 二进制沿用 S1 冻结的 `a2cecf68` 制品。 [批次](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/batch.json) · [校验值](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/provenance.sha256) · [调度日志](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/scheduler.log)

| 指令 | 成功根 | 未完成路径 | 已发布正常终态 | 原生 Z3 检查 | 原生查询累计秒 | 新增回边检查／累计秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| STORE | 50 → 22 | 6 → 4 | 2 → 0 | 91 → 80 | 1,209.665 → 1,131.289 | 24／988.544 |
| LOAD | 33 → 21 | 无终值 → 5 | 未发布 → 0 | 98（周期）→ 109 | 662.270（周期）→ 1,424.807 | 30／1,225.702 |

- STORE 的两侧启动相差 2.8 毫秒，分别在 302.750、301.751 秒退出 124。成功根减少 28，已发布正常终态减少 2。全量原生查询减少 11 次，累计少 78.375 秒。两组结果均发布了部分缓存。
- LOAD 的两侧启动相差 1.6 毫秒。候选在 302.296 秒退出 124，发布部分缓存。基点在 360 秒外限收到 TERM，包装进程收尾时用 SIGKILL 结束仍运行的求解器，墙钟 372.490 秒。基点日志记录 4 条正常终态，未发布缓存清单或未完成路径统计。表中基点原生查询是最后一次周期快照，无法计算最终全量差值。按程序到限前双方都具备的逐查询日志，原生查询为 98 → 104，累计 662.270 → 1,250.714 秒，多 6 次、588.444 秒。
- 两条指令的新增回边查询都落在 `pmpCheck@80` 的 `PMP_NoMatch` 继续侧，对应 `pmp/pmp_control.sail:123`。STORE 和 LOAD 最慢的一条分别为 87.754 秒和 94.322 秒。新增回边列统计到限前记录到的已返回调用。累计秒是各工作线程的查询墙钟之和。两项作业均确认执行并已回收。 [短测逐项统计](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/comparison.json) · [调度终态](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/short-300/scheduler/queue-status.json)

## 回归与验收

- A 的两项测试先红后绿。真实 H5 的比较对象收集只得到无候选上界的 `v50`，未得到循环索引 `i`。原诊断的 `Known([])` 使用的是守卫已进入后调用的 `compute_finite_domain(i)`。B 因此负责排除真实场景的不可达回边。 [A 红测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/a-red-assertions.log) · [A 绿测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/a-green-final.log) · [A 观测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/a-probe.log)
- B 的定向回归使用仅有不等式约束的 8 位循环上界。首次绿测受夹具自身的后跳计数一致性约束干扰，改用区域步数和分叉预算约束夹具后，递归和平铺均在真实上界停止并交付 1 条，返回值对四个输入均等于上界。 [B 红测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/b-red.log) · [B 绿测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/b-green-budget.log)
- C 的测试覆盖有限域判定真、假和不确定，悲观断言的出口认证，以及后续死亡的臂仍保留先前反例。全量测试首轮暴露一条旧平铺夹具的断言结果槽位未声明。C 使这条指令在推演内正常返回，夹具补上声明后原有的反例、拒绝和记录检查均通过。乐观断言继续使用原有原语。 [C 红测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/c-red.log) · [死臂红测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/c-dead-red.log) · [C 绿测](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/c-green-final.log)
- `cargo fmt --check` 和 `git diff --check` 通过。`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16` 共通过 1,561 项，27 项既有忽略、3 项由命令过滤。`cargo test -p isla -- --test-threads=8` 共通过 372 项。 `make -o build-isarch solve-MRET -j 8 THREADS=8` 退出 0，生成 2 条用例。 [isla-lib](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/isla-lib-final.log) · [isla](../../.worktree/isla-h5-e5-fix-20261128/artifacts/h5-e5-fix/isla.log) · [MRET](../../.worktree/isla-h5-e5-fix-20261128/output/log/MRET.log)

## 遗留问题

本轮功能验收通过，性能验收未签收。STORE 同窗回退，LOAD 基点终态统计不齐且候选成功根减少 12。后续优化点是 `pmpCheck@80` 上先用现有前缀与守卫证明继续侧，减少对完整 SMT 查询的需求，再按相同窗口验证。三个功能提交位于本地私有分支，临时探针只保留在证据目录。按简报保留工作树的未跟踪 `rv64d.ir` 链接。没有更新 isarch 分支、父仓库状态文件或子模块指针，也没有推送。

## A+C 消融

**去掉 B 后，H5 和 E5 的四个长跑合并格仍各交付 1 条路径。** H5 的结果优于简报预期。A 单独使用时仍超时，加入 C 后的完整矩阵与上一轮 A＋B＋C 在状态和路径数上逐格一致。STORE 的正常终态恢复到同窗基点水平，成功根仍少 12。LOAD 重跑的成功根持平，候选少发布 1 条正常终态。两组短测仍有回退指标。

### 版本与功能验收

- 在独立工作树 `isla-h5-e5-ac-20261128` 的本地分支 `perf/h5-e5-ac-20261128` 从 `a2cecf68` 依次 cherry-pick A 和 C，得到 `6a96fd7f`、`df4dcb99`，两次均无冲突。与 `20b62254` 的差异和 B 的补丁指纹一致。原修复工作树保持原分支和版本。 [源码核对](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/source-provenance.txt)
- `make -C isla test-path-merge` 在指向独立工作树的本地父目录运行，退出 0。88 个场景、1,056 格共 1,020 PASS、24 XFAIL、12 TODO。与基点相比，只有 H5 长跑 B64／B129 的递归和平铺四格由 FAIL 转为 PASS。E5 去掉覆盖后仍各 1 条，原生检查由每格 7 次降为 3 次。H5 四格各 4 次。B15、C15、I8 的 XFAIL 和 D2 的 TODO 与基点一致。 [全矩阵](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/matrix/results.json) · [逐格对照](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/matrix-comparison.json)
- `cargo fmt --check` 通过。`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16` 通过 1,560 项，27 项既有忽略、3 项由命令过滤。 `cargo test -p isla -- --test-threads=8` 通过 372 项。 `make -o build-isarch solve-MRET -j 8 THREADS=8` 退出 0，生成 2 条用例。 [格式](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/fmt.log) · [isla-lib](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/isla-lib.log) · [isla](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/isla.log) · [MRET](../../.worktree/isla-h5-e5-ac-20261128/output/log/MRET.log)

### 300 秒同窗短测

沿用上一轮冻结的 `merge2h-store`、`merge2h-load` 输入、`a2cecf68` release 制品、原有诊断和 `-T 64`。每组基点和候选在本机 scheduler 同一预约内起跑。每次程序限时 300 秒。LOAD 首轮两侧均未在 360 秒外限内发布缓存，因此按简报用 420 秒外限重跑两侧。 [360 秒批次与校验值](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/short-360/provenance.sha256) · [420 秒批次与校验值](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/short-420/provenance.sha256)

| 指令和外限 | 成功根 | 未完成路径 | 已发布正常终态 | 原生 Z3 检查次数 | 原生查询累计秒 |
| --- | ---: | ---: | ---: | ---: | ---: |
| STORE，360 秒 | 47 → 35 | 6 → 4 | 1 → 1 | 82 → 68 | 1,054.958 → 950.216 |
| LOAD，360 秒 | 33 → 33 | 两侧无终值 | 两侧未发布 | 94 → 93（周期） | 658.023 → 695.646（周期） |
| LOAD，420 秒 | 33 → 33 | 6 → 5 | 1 → 0 | 97 → 92 | 1,081.338 → 981.289 |

- STORE 基点和候选起跑相差 0.619 毫秒，分别在 303.302、302.858 秒退出 124，均发布部分缓存。原生查询少 14 次，累计少 104.742 秒。相对各自同窗基点，上轮 A＋B＋C 的成功根少 28，本轮 A＋C 少 12。各窗口独立运行。 [360 秒统计](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/short-360/comparison.json)
- LOAD 首轮起跑相差 0.032 毫秒。两侧在 360 秒收到 TERM，约 372.6 秒退出。表中原生查询为各自最后一次周期快照。到程序限时前，两侧逐查询日志均记录 94 次，累计时间为 658.023 → 697.692 秒。 [360 秒调度结果](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/short-360/scheduler/queue-status.json)
- LOAD 重跑起跑相差 0.057 毫秒，两侧分别在 303.706、303.656 秒退出 124，均发布部分缓存。原生查询少 5 次，累计少 100.049 秒。两版各有 33 个成功根，正常终态由 1 条降为 0。三项 scheduler 作业均确认执行并已回收。 [420 秒统计](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/short-420/comparison.json) · [420 秒调度结果](../../.worktree/isla-h5-e5-ac-20261128/artifacts/h5-e5-ac/short-420/scheduler/queue-status.json)
