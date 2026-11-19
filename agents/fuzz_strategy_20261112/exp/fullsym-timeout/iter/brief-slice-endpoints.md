# 简报：无 SMT 下切片端点（含乘加表达式）的有限域枚举——`pt_walk` 的 `vpn[(level+1)*size-1 .. level*size]`

## 问题（已定位）
最新 isarch + union-width 的全符号 LOAD 探针（`agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` "不同位宽的位向量与联合载荷合并"，产物 `.worktree/isla-union-width-20261119/artifacts/probe-120/`）：`translateAddr@13` 的 33 个根以 `smt_error` 结束，**实际 SMT 查询 0、仅 699 步**，每个都是无 SMT 终止：`{"kind":"no_smt_terminated_path","reason":"symbolic_value_enumeration","source":{"file":73,"line1":88,...}}`，对应 Sail `sail-riscv/model/sys/vmem.sail:88`：
```
let 'vpn_i_size = if 'v == 32 then 10 else 9;
let vpn_i = vpn[(level + 1) * vpn_i_size - 1 .. level * vpn_i_size];
```
`level` 是页表层号（有限域，`initial_level` 为 1..4，递归递减）、`vpn_i_size` 是 9 或 10，所以两个切片端点都是**符号整数的乘加表达式**，各自取值域有限（约 4×2 个候选）。枚举摘要：calls 379、structural_candidates 297、model_candidates 0、solver_checks 0——说明有结构候选的能枚举，但这类"由两个有限域变量算术组合出的端点"没有候选。场景 `isla/test/path-merge/scenarios/E4-vpn-index.sail`（期望 1 条，实测 2 条，XFAIL）是它的最简复现：高低端点来自同一个符号选择，枚举入口没有端点安全界，9 位与 10 位各留一条（`result.md` "具体消费者的指令内候选汇合" 一节）。

## 目标
无 SMT 与有 SMT 共用同一逻辑下，让有限域识别/枚举能处理"由有限域整数经 `+ - *`（及比较、`if` 选择）派生出的整数表达式"，并在位向量切片、位宽参数、`zero_extend`、下标等需要具体整数的消费者处枚举候选，使 `translateAddr@13` 不再因 `symbolic_value_enumeration` 终止；E4 转 ready（期望 1 条）。通用实现：不特判 RISC-V/函数名/PC/页表；不加探索限额（无隐式候选数量上限）；不使用环境变量。

## 技术路径
1. 读：`isla-lib/src/smt/finite_domain.rs`（`Known`/`Bounded`/`Unknown`、结构识别、前缀索引——注意已合入的增量前缀索引 `138b8650`、`const_binding.rs`）、`isla-lib/src/executor/symbolic_length.rs`（`eval_operands`、`fork_retry_operand`、`fork_symbolic_value`）、`executor/concrete_values.rs`（指令内候选汇合，`perf/consumer-no-split-20261119`）、`executor/merge_enumeration/`、`smt/no_smt.rs`（`structural_bool`、无 SMT 枚举错误出口 `symbolic_value_enumeration`）、`primop.rs` 的切片/`subrange_bits`/`vector_subrange`。找出：为什么由 `level`（有限域）和 `vpn_i_size`（`if` 选择）构成的 `(level + 1) * size - 1` 识别为非有限域；表达式是 `Exp` 树还是已定义的 `DefineConst` 链，识别在哪里止步。
2. 设计：在有限域识别中加入对整数/位向量算术（`add`/`sub`/`mul`、`zero_extend` 后的算术、`ite`/`if` 选择、常量）的**组合规则**：各操作数是 `Known`/`Bounded` 有限域时，结果的候选集是操作数候选的笛卡尔像（去重），且**保持每个候选与其前缀约束/守卫的对应**（候选不能脱离前缀独立使用：每项仍须受原前缀约束；`Bounded` 是包含所有可能值的上界，`Unknown` 仍保留原模型/未认证出口）。候选数乘积爆炸时也**不加上限**，但要用共享表示（把像集按操作数分层表示，或惰性按需展开）避免无谓展开；写明设计取舍。
3. 红灯测试先行（新增测试文件，勿堆进已有大文件）：`(level+1)*size-1` 形态：level∈{1,2,3,4}、size∈{9,10}，切片高低端点枚举出 8 个 (hi,lo) 候选并对每个候选分别执行后在指令结束处合回（同宽的合并）；无 SMT 下实际 SMT 查询为 0；有 SMT 与无 SMT 结果一致；前缀约束排除的候选不枚举；Unknown 不被误当有限域；含 `if` 选择与常量；候选与守卫对应、守卫两两互斥且覆盖。
4. 场景：`E4-vpn-index.sail` 转 ready（若仍 2 条，写明剩余障碍并保持 XFAIL）；新增必要的 F/G 组最简场景（只乘加端点、`if` 选择大小、层号递减循环里的下标）写进 `isla/test/path-merge/README.md` 索引，期望按"能合并就合并"写。
5. Z3 用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设；先记基线失败清单，只报新增失败）。区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、场景全量 `--bitvector both` 通过。
6. 语义签收：PMP=2 judge（逐路径 450–600 秒，T32，本机），与既有签收一致（样例 0 接纳 0 次，样例 1 唯一接纳，守卫与后态唯一）。
7. 观察数据（不作合入依据）：本机 T32 原 IR 全符号 LOAD 120 秒、5 分钟：`symbolic_value_enumeration` 终止数、`smt_error`、`translateAddr@13` 根结束/成功、区域根成功、RSS，并找出下一处阻塞。

## 规矩
工作树 `.worktree/isla-slice-endpoints-20261119`，分支 `perf/slice-endpoints-20261119`，基于 isla 当前 `isarch` 头；中文；遵循 `isla/CLAUDE.md`（防御性编程，不要 fallback；新代码放合适文件；复用已有抽象；`cargo fmt`）；本机运行，不用 scheduler，不用 flock（本机另有无 SMT 长跑 `nosmt-long3`，不要碰其进程与文件）；git 写操作只在工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子，结果写入 result.md 新章节并给链接。
