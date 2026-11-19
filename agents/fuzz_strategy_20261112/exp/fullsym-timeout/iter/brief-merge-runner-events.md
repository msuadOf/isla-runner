# 简报：补 path merge 场景运行器的"逐事件守卫"观测能力（C8、C9、C10 等 TODO）

## 背景
`agents/path_merge_scenarios_20261119/review.md` 说明：C8–C10（真实访存读）、D6（逐组 ReadReg）等场景因运行器观测能力不足标为 TODO。property 的路径 JSON 只给整条路径的守卫（`guard_smtlib`）和全部访存记录，运行器要求未执行的读也有唯一数据，因而 Z3 给出 sat。合并后执行器其实保存了每笔读的生效守卫（`isla/isla-lib/src/executor/merge_record.rs` 的 `GuardedRegisterRead`/条件内存读；`isla/src/property/paths.rs` 是路径导出；运行器 `isla/test/path-merge/run_scenarios.py`；检查器 `isla/test/property/include/check_paths.rb`）。需要把逐事件守卫导出并让运行器按输入**投影**事件再比较。

## 任务
1. 工作树 `.worktree/isla-merge-runner-events-20261119`，分支 `test/merge-runner-events-20261119`，基于 isla 当前 `isarch` 头。
2. 在 `--dump-paths` 的 JSON 里为每笔访存读/寄存器读事件增加其生效守卫（SMT-LIB 文本，与现有 `guard_smtlib` 同一命名空间），并保持旧字段兼容（旧运行器仍可读）；若区域内存读用"条件并集"，导出其条件。
3. 运行器：按输入把合并路径的事件按守卫投影成"该输入下实际发生的事件序列"，与关闭合并时该输入下的事件序列逐一比较（读地址、读值、次序遵循场景声明：默认忽略寄存器读写次序，内存事件按声明）。D6：逐路径组的 `ReadReg` 计数投影。
4. 把 C8、C9、C10、D6 从 TODO 改成可运行场景，期望按"能合并就合并"原则（C10：x=1 恰一笔读，x=0 零笔读，合并成 1 条也要通过投影）；与实现不符的标 `xfail` 并写原因。TDD：先写运行器的自测（可用小夹具验证投影逻辑，包括故意改一个读守卫必须被检出）。
5. 输出场景汇总，入口退出 0；README 记录新增导出字段与运行器用法。

## 规矩
中文；改动限于 `isla/src/property/`、`isla/test/`（及必要的导出结构）；不改合并实现；`cargo fmt`；遵循 `isla/CLAUDE.md`。本机 debug、`-T 2`、官方 Z3 5.4；不用 scheduler，不用 flock；本机另有长跑任务，不要碰其进程与文件；不留后台进程；git 写操作只在工作树分支；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
