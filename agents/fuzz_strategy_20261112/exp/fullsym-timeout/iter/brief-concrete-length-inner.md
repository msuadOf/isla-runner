# 简报：LOAD 长根末段，量每次具体化入口内部花在哪（只测量，不做优化）

## 背景

主线 `isarch@e80727c4` 跑 2 小时 LOAD：33 个成功根，3 个长根（task 274、275、278，`vmem_read_addr@149`）到限仍在途。历史 3600 秒剖析显示，末段约 1367 秒（末段的 45.5%）落在 `concrete_length → proven_symbolic_i128_in_scope` 下面。上一轮探针（[result-concrete-length-probe.md](result-concrete-length-probe.md)，先完整读）已证明：入口很少，600 秒 100 次、1800 秒 129 次，同世代重复 0 次，负缓存没用。所以成本在**少数几次入口的内部**。

这一轮只回答：哪几次入口占了大头，每次内部的时间花在哪一步。不做优化，方案等数据出来后由 Claude 定。

## 工作树与代码位置

- 工作树：`.worktree/isla-load-long-20261126`，私有分支 `probe/concrete-length-20261127`，在观测补丁 `7370912b` 上继续加计数（基线 `e80727c4`）。
- 入口：`isla-lib/src/primop/sym_bits.rs:7` `concrete_length`；`isla-lib/src/primop.rs:1446` `proven_symbolic_i128_in_scope`。
- 内部：`isla-lib/src/smt/finite_domain.rs:822` `project_finite_values`，`:658` `project_finite_definition`；`AnchorProjection::project_assertion`；`Solver::combined_values`／`Rewrites::narrow`。
- 复用 `7370912b` 已有的计数通道：求解器释放后用无锁队列移交，进程结束前发一条 JSON 摘要。不要新开环境变量开关，沿用它现有的启用方式（路径合并诊断）。

## 要记的东西（每次入口一条记录）

1. 入口墙钟（单调时钟，入口到返回）、线程、所属根（task 号与根入口位置）、sym、Sail 源位置、返回路径（早退／认证／其他）。
2. 候选数：入口时的候选个数、最终保留数、被判掉数（按“纯 Rust 候选求值判掉”“Z3 判掉”“未判定”分开）。
3. 内部分解：`project_finite_definition` 调用次数与累计墙钟、展开的定义个数（去重后的 sym 个数与累计次数）、`project_assertion` 次数与累计墙钟、`Z3_simplify`／`Z3_substitute` 次数与累计墙钟、原生 Z3 check 次数与累计墙钟、其余时间。
4. 定义链规模：被投影的定义链节点数（去重 AST 节点）。

计时开销要小，不得改变行为（同一输入下逐根结果、拒绝原因和发布路径签名与 `7370912b` 一致）。

## 实验

- 交给 scheduler，本机 `public-Super-Server`、`-T 64`，复用上一轮探针的输入（同一冻结 IR、`scenario`、参数）。先 600 秒一场（`--program-timeout 600`，外限 690 秒）；若 600 秒内长根末段入口的累计时间不足以排出前几名，再跑 1800 秒一场（外限 1890 秒）。逐路径限时与整场限时相同，不用 `--on-path-timeout dead`。数据够就提前取消，不等满。
- 不需要跑整库回归；加一个小单测证明新计数字段在一次已知调用下被正确填写即可（TDD：先红后绿）。`cargo fmt`。

## 报告

写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-concrete-length-inner.md`，先结论后例子：
1. 入口墙钟分布（直方图或分位数），前 10 次入口的明细表（sym、site、根、墙钟、候选数、内部分解）。
2. 前几名入口的时间里，定义展开、断言投影、Z3 化简、Z3 check、其他各占多少。
3. 被判掉的候选里，有多少本可以只靠纯 Rust 求值与当前活动守卫判掉（给数字，说明判定方法）。
4. 能让这几次入口降一个数量级的切入点有哪些，各自依据什么数字（只列事实与估算，不实现）。

## 规则

中文；遵循 `isla/AGENTS.md`；在私有分支阶段性成果后提交，中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程（不用 nohup、setsid、&），长任务交 scheduler 并在本回合内轮询到结果、写进报告后才结束回合；节点调度交给 scheduler；磁盘卡住的命令直接重试；单步 30 分钟无进展就停下写进报告；总时长上限 4 小时，到点先交报告。
