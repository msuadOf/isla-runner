# 简报：被调函数写寄存器、不同次数循环、捕获异常，以及 arm_error_leaf（审计 Top 9、Top 10；场景 B8、B10、B12、B11）

## 问题与依据
- `merge-principle-audit.md` 第 6 节 Top 9（循环继续、根多组、带守卫出口）、Top 10（调用返回、错误及未决前沿），第 7 节语义边界；`total-merge-design.md` §5、§8 阶段 4 与 6。
- 场景（`isla/test/path-merge/scenarios/`）当前 XFAIL（2 条，期望 1）：`B8-write-call`（臂内调用写寄存器的函数，审计 §2 被调函数状态写 `CalleeStateWrite`）、`B10-unequal-loops`（两臂有界循环执行不同次数，递归模式在 pc=12 报 `HasBackEdge`，`LoopHistoryMismatch`）、`B12-caught-exception`（臂内异常被调用方捕获后与正常臂汇合）。`B11-assert-leaf`：失败断言必须是独立的错误终态（不能吞掉），正常兄弟合成 1 条；目前观测只覆盖正常出口。
- `arm_error_leaf`（`executor/region_engine.rs::advance_arm`、`region_merge.rs` 根验证）缺省仍为 `false`：审计建议"以保留错误叶为缺省目标"，但单改这个 bool 不够，要让正常与失败同时交付，再让即时与延后模式共用。

## 目标
1. **B8**：区域内被调函数写普通全局寄存器（带臂守卫的条件写）不再因 `CalleeStateWrite` 拒绝，汇合后寄存器按守卫选择，写事件按组投影；仍拒绝直接不可撤销效应与未实现 extern。
2. **B10**：循环两臂不同轮数退出后合并（循环续配、根多组交付、带守卫出口：一个区域事务可交多个带目标的出口，下一个循环头收同一实例的继续组，已返回成员不等待未终止成员；交付 k 个继续帧对应 k−1 个入队任务；跨轮寄存器写；显式小预算触发续配时唯一交付）。
3. **B12**：被调用方捕获臂内异常后与正常臂汇合（异常终止区域与正常出口在调用方的延续上合并，返回目的槽不混用）。
4. **arm_error_leaf**：正常与失败同时交付：失败臂冻结自己的守卫与迹，作为独立错误叶保留（可达错误不被过滤，Unknown 保留为未认证，只有证明不可达或用户显式选择过滤才移除）；即时与延后模式共用；评估并（若数据支持原则）将缺省改为 `true`；写进 `isla/specs/isarch-cli.md`。B11 达到"1 个正常出口 + 独立错误终态"，并补运行器对错误终态的观测。
验收：B8/B10/B12 达到 1 条；B11 通过；其余已有场景不退化；PMP=2 judge 与既有签收一致；原 IR 全符号 LOAD 120 秒、5 分钟的观察数据（区域根成功、`translateAddr@13` 结束/成功、拒绝分布）。

## 技术路径
先读 `executor/region_merge.rs`（`execute_loop_region`、`take_loop_continuation`、`advance_region_arm`）、`executor/region_engine/dependencies.rs`（`LoopDependencies`）、`region_engine.rs`（`finish_arrivals`、`finish_region`）、`executor.rs`（Call/End/异常/`run_loop_inner`）、`executor/region_summary.rs`、`executor/model_exception.rs`；红灯测试先行（新增测试文件，如 `region_loop_exit_tests.rs`、`region_callee_write_tests.rs`、`region_exception_catch_tests.rs`）。注意：同一波有其他任务在改 `region_summary.rs`/`region_merge.rs` 的内存部分（memory-writes）与 `finish_arrivals`（joinplan），合入时由我处理冲突，你只在自己范围内改并尽量局部化。

## 通用规矩
中文；遵循 `isla/CLAUDE.md`（防御性编程，不要 fallback，不变量违反直接 panic；不要过度封装；新代码放合适文件，测试放新增测试文件不要堆进已有大文件；复用已有抽象；`cargo fmt`）；工作树与分支如下，基于 isla 当前 `isarch` 头；git 写操作只在该工作树分支，每个逻辑步骤单独提交；本机运行，不用 scheduler，不用 flock（本机同时有其他任务在各自工作树里，不要碰它们的进程与文件，注意 CPU 竞争对时间指标的影响并注明）；Z3 用官方 5.4（`LD_LIBRARY_PATH`/`LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`；构建后用 `ldd` 核对确实链到 `libz3.so.5.4`，若链到系统 4.13 只对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设）；先在改动前的二进制上记失败基线，只报新增失败；不留后台进程，实验在本回合内等到结束；单步 30 分钟无进展就停下写报告。用户原则：所有能 path merge 的都要 merge，能合并就合并，有问题想办法合并，改动面大没问题；通用实现，不特判 RISC-V/函数名/PC/类型名；不加探索限额；不使用环境变量做配置；SMT 与无 SMT 共用逻辑。语义签收：PMP=2 judge（逐路径 600 秒，T32，本机，沿用最近 result.md 章节的命令与冻结输入），样例 0 接纳 0 次、样例 1 唯一接纳、守卫与后态唯一，与既有签收一致。回归：区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、`isla/test/path-merge/run_scenarios.py --bitvector both` 全量。汇报先结论后例子，结果写入 result.md 新章节并给链接，列出需要用户拍板的取舍。

工作树 `.worktree/isla-loops-calls-20261119`，分支 `perf/loops-calls-20261119`。
