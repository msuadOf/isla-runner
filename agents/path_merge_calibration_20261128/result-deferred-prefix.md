# 延后义务前缀增量化结果

基线为 `isarch@c21020be`。候选在私有分支 `perf/deferred-prefix-20261128`，由 `e21cdc94` 和 `761fc14f` 两次提交组成。

## 实现与测试

- 延后义务从上次扫描的事件位置继续。每个纳入前缀的断言只接一层合取，引用前一个前缀符号。变量检查与表达式节点统计共用迭代遍历。断言保持追加且出口标记集合稳定时，扫描及前缀节点构造的工作量与新增事件数、义务数和新增断言表达式的总大小成线性关系。
- 兄弟臂提交加守卫时，重算从发生改写的位置起的前缀。回滚同时考虑断言位置和前缀定义位置。事务入口变化时重建认证入口，纯非 SMT 事件移除时调整位置。出口标记集合增长和符号重新绑定均触发重新判定。
- 远端臂交付共享起点。接收端在起点补上本地前序断言，各义务仍保留各自的执行边界和完整守卫。全库回归继续逐项核对发布事件、守卫、合并记录及可达结果，对认证内部定义引起的编号差异做统一重编号。
- 先运行红测。基线在 256 KiB 栈上记录 1,024 条初始断言与 128 条义务时因栈溢出退出（`SIGABRT`）。候选同一测试通过。按该夹具的表达式形状计算，前缀定义由 278,528 节点减至 3,454 节点。独立测试用 Z3 逐项检查前缀双向蕴含，并覆盖出口标记变化、保存点回滚、入口跨越、提交、符号改绑和远端臂导入。见[红测](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/red.log)、[库回归](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/isla-lib-final.log)。
- `cargo fmt --check` 通过。 `cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=8` 的单元测试 1,483 通过、0 失败、27 忽略、3 过滤，集成测试和文档测试均通过。见[库回归](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/isla-lib-final.log)。
- `cargo test -p isla -- --test-threads=8` 通过，主库 306 项通过。首次缺少工作树根目录的 `rv64d.ir`，7 项编码夹具因此失败。将指定冻结 IR 链接到该位置后全套通过。 `make -j 4 solve-MRET` 退出 0，使用 64 个求解线程，2.97 秒完成探索并生成 2 条用例。见[isla 日志](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/isla-final.log)、[MRET 日志](../../.worktree/isla-deferred-prefix-20261128/output/log/MRET.log)。
- 按用户的后续要求统一使用 `TMPDIR=/data1/baiyifan/tmp-codex`。一次编译遇到 `/data1` 配额写入错误，清理本任务创建的 Cargo 目标并关闭调试符号后完成两种构建。`dev` 构建仍为 `opt-level=0`。所有 Cargo 目标和实验产物均在 `/data1`。

## H5 场景

实际运行器位于 `isla-pm-phase0-20261128@5326e560`，支持 `default` 和 `long` 两种配置。它固定传入 `--scenario-stats`，而基线分支没有该参数。首次按简报直接传入候选二进制时在参数解析阶段退出。复测在隔离工作树中把第 0 阶段现有的场景诊断接口叠到候选源码上，仅用于两种位向量的 debug 二进制，兼容接口仅存在于验证构建。见[首次运行](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5.log)、[兼容构建](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5-build-final.log)。

前缀递归移除后，长跑 H5 首先暴露出 `defer_assertion → define_const → translate_exp` 对循环守卫左侧合取的递归。 `761fc14f` 逐层迭代翻译左侧合取及析取，保留原 AST 的结合方式及操作数次序。回归在 256 KiB 栈上覆盖含 128 层合取的守卫，Z3 认证通过。见[调用栈](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5-gdb-full.log)、[库回归](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/isla-lib-final.log)。

| 位向量 | 配置 | off | recursive | flat |
| --- | --- | --- | --- | --- |
| B64 | default | 通过，3 条 | 通过，1 条 | 通过，1 条 |
| B129 | default | 通过，3 条 | 通过，1 条 | 通过，1 条 |
| B64 | long | 通过，3 条 | 30 秒及 180 秒均超时 | 30 秒及 180 秒均超时 |
| B129 | long | 通过，3 条 | 30 秒及 180 秒均超时 | 30 秒及 180 秒均超时 |

长跑 `recursive` 单独诊断时，旧版 release 和候选 debug 在累计 400 条义务的回边处，均记录 62,411 步和 0 次区域 SMT 查询。该点的全部定义表达式节点为 33,372,613 对 580,000，约减少 98.3%。这个数字包含义务以外的定义。旧版 release 在记录 463 条义务后再次栈溢出，候选 debug 的 120 秒诊断运行记录 493 条义务并由外限停止。场景模型的真实上界为 4 次写循环，延后模式仍在推演超出此边界的符号回边。可在后续专门核对有限域证明能否证伪回边，或核对只在回边恢复必要的可行性查询。见[30 秒矩阵](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5-final/results.json)、[180 秒矩阵](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5-180s/results.json)、[候选诊断](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5-progress.log)、[旧版诊断](../../.worktree/isla-deferred-prefix-20261128/artifacts/verification/h5-baseline-progress.log)。

## LOAD 与 STORE 实测

四场通过 scheduler 提交到本机 `public-Super-Server`。同一指令的两种构建并行，各用 `-T 64 --timeout 600s --program-timeout 600`，调度外限 690 秒。两种构建使用同版 Z3 `d6c9b4fbb` 和同一组 release 构建参数。冻结输入取自简报指定的 `merge2h-load` 和 `merge2h-store`，两组输入和配置哈希各自相同。调度先等待已有本机预约释放，再按 LOAD、STORE 的顺序派发。见[批次](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/window1/batch.json)、[输入和二进制哈希](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/window1/provenance.sha256)。

两种测量构建都记录实际登记的义务和构造的前缀定义节点，包含后来回滚的工作。基线还计入导入远端臂时补入各项前缀的节点。逐根对齐使用根入口路径签名、函数、分支位置、调用点序列及同址出现序号。发布签名读取各场缓存的清单。CPU 为进程用户态与内核态耗时之和，RSS 为进程峰值。测量日志和计数改动保存在实验目录。

| 指令 | 构建 | 累计义务 | 前缀定义节点 | 成功根 | CPU 秒 | 峰值 RSS GiB | 发布签名数 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LOAD | 基线 | 1,831 | 12,971,774 | 33 | 3,189.99 | 8.25 | 6 |
| LOAD | 候选 | 1,622 | 645,726 | 33 | 2,832.33 | 6.82 | 6 |
| STORE | 基线 | 710 | 1,534,924 | 63 | 3,050.42 | 5.85 | 7 |
| STORE | 候选 | 698 | 129,835 | 60 | 3,091.78 | 6.33 | 6 |

四场有效对照都在程序限时后写出缓存，实际墙钟 603.51 至 604.03 秒，程序退出码均为 124。STORE 首轮两侧都在打开阶段日志时遇到 `/data1` 配额错误，未计入上表。用 `cargo clean` 释放本任务的隔离构建缓存，保留二进制并核验哈希后，在新目录重跑。见[首轮基线日志](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/window1/store-baseline/raw.log)、[首轮候选日志](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/window1/store-candidate/raw.log)、[重跑调度结果](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/store_retry/scheduler/results.jsonl)。

- **LOAD** 的 38 个根入口完全对齐。35 个已收尾根的结果一致，其余 3 个根均未记录结束。相同工作量各登记 817 条义务，前缀定义节点由 1,912,556 降到 162,066，降幅 91.5%。全场 CPU 减少 11.2%，峰值 RSS 减少 17.3%。6 个发布签名完全一致。见[对照统计](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/window1/comparison.json)、[逐根明细](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/window1/load-roots.jsonl)。
- **STORE** 第一组有效对照有 64 个共同收尾根，逐根结果一致。相同工作量各登记 660 条义务，前缀定义节点由 1,528,389 降到 129,037，降幅 91.6%。基线独有 5 个根入口，候选独有 1 个，另有 1 个共享入口只在候选收尾。基线独有发布签名 `09d87183816ecc0f`、`bb9c252b00c764a8`，候选独有 `b1243f24ad25e6dd`。这组的完整签名集合不一致。见[对照统计](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/store_retry/comparison.json)、[逐根明细](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/store_retry/store-roots.jsonl)。

为排除两场相差约 10 秒起跑这一因素，另提交一组同步起跑的 STORE，沿用同一输入、二进制和三个限时参数。另一批任务持有本机排他调度锁，队列连续 30 分钟未能派发。按简报上限于 06:15 撤销本次两项排队请求，调度器已确认结束。本机锁空闲后可用新运行目录执行这组同步对照。当前 STORE 的完整逐根及签名一致性仍未通过。见[同步批次](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/store_sync/batch.json)、[本机预检](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/store_sync/scheduler/preflight.json)、[取消结果](../../.worktree/isla-deferred-prefix-20261128/artifacts/measurement/store_sync/scheduler/results.jsonl)。
