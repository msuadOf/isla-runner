# 简报：有限域判定反复扫描前缀（全符号 LOAD 的 translateAddr@13 热点）

## 背景
上一轮 `load-inflight`（已合入 isarch，指针 354eb426）把 10 分钟探针里 `translateAddr@13` 的停滞定位到：15 个实例各执行约 15 万步，实际 SMT 查询为 0，后续 GDB 栈里 8/15 个线程在**有限域判定**：从全部事务事件和已发布执行迹重建定义表，并对候选值逐个代入断言。详见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 12700 行附近"load-inflight"相关章节与 `.worktree/isla-load-inflight-20261119/artifacts/profile-savepoint/gdb.log`。已知 10 分钟档 `translateAddr@13` 结束数仍为 0，245 个区域在途，RSS 5.4 GiB。

## 目标
让有限域判定（`isla-lib/src/smt/finite_domain.rs` 及其调用处，含 `.../transaction.rs`）不再每次重扫整个前缀，使 `translateAddr@13` 的实例能走完并结束。

## 技术路径（候选，先实测再定）
1. 工作树 `.worktree/isla-fd-prefix-20261119`，分支 `perf/fd-prefix-20261119`，基于 isla 当前 `isarch` 头。
2. 先做 120 秒、5 分钟探针（本机 T32，原 IR，全符号 LOAD，沿用上一轮探针配置）复现热点，用栈采样（gdb/perf 均可）确认耗时分布，写进 result.md 新章节。
3. 修复候选：让同一个分叉两侧共享有限域前缀（定义表、已枚举的候选）；必要时做增量索引（按新增事件增量更新，而不是每次从全部事件重建）。不得改变语义：候选集合、守卫、错误行为与现有测试一致；不加探索限额；不特判 RISC-V 或函数名；SMT 与无 SMT 共用同一逻辑。
4. 先写红灯回归（嵌套提交、回滚、改绑、守卫、分叉两侧共享前缀），再修到绿。区域串行测试与有限域测试全部通过（Z3 用官方 5.4，若链接到系统 4.13，对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设）。
5. 修后复测同档探针（120 秒、5 分钟、10 分钟），对比 `translateAddr@13` 结束数、在途区域数、RSS；PMP=2 judge 做语义签收（沿用 load-inflight 的做法，逐路径限时放到 450 秒以上，与长跑并行时要留余量）。
6. 若 `translateAddr@13` 开始结束，继续看下一处阻塞并写进报告；不启动两小时验收，除非 10 分钟探针已显示明显收敛。

## 规矩
中文；本机运行，不用 scheduler，不用 flock（本机另有无 SMT 长跑 `nosmt-long2` 在跑，不要碰它的进程和文件）；git 只在工作树分支提交；不留后台进程，回合内等到探针结束；单步 30 分钟无进展就停下写报告。汇报先结论后例子，附证据链接。
