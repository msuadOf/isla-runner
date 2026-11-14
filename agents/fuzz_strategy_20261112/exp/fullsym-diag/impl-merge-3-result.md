# 第3步：通用合并已审查、提交并合入主线

**已合并。Isla主线 `isarch` 为 `4c3557c443dd6d537d39429a8045fb1179a9e47d`，父仓库gitlink随本报告更新。** 候选提交为 `58ba6f9745ee9e760476a8ae5d9cbccc97c0e95b`。本轮未发现阻止合并的语义问题；处理了10个文件的主线冲突，补正文档遗漏的周期快照与信号收尾规则。111项定向测试、格式检查及release构建通过。

**保留 `.worktree/isla-genmerge-20261114/` 和其中原 `target/release/isarch`。** 3e仍可使用原二进制，清理由Claude等3e结束后进行。未push，未动T1、模型或其他既有worktree。尚未证明跨版本全输入域等价；第3d的基线STORE交叉judge超时限制仍保留。

## 审查范围与处理

只审第1／2／3a／3b／3c块独立增量及本轮合流，不重审历史提交。候选中的v13继承实现一并提交，不把它计作四块新功能。

- 诊断默认off。关闭时仅检查开关，不创建诊断路径、计数或记录，不取诊断锁，不注册诊断信号处理器；诊断与原统计均关闭时不创建报告线程。观察性测试比较查询数、SMT／事件轨迹、拒绝次数和结果。
- 符号下标联合值向量先检查整组结构／sort，再复用现有条件标签及载荷ITE。越界、错误解包、无法表示时的索引重试和事务回滚均保留，并有正反测试。
- 活跃性与区域图复用完整异常图证明的常量事实，同步剪边。未知条件、异常出口、回边、return、取地址和入口已有槽继续保守处理。
- 两种读取模式的共同读取条件用 `Solver::define_const` 共享。定义沿现有事务提交／回滚，不新增自由输入或输入约束；连续8次汇合的资源回归同时检查守卫与返回语义。
- 新增unwrap／expect针对内部JSON、尝试栈、读取序列、线程及信号接口不变量，符合子目录AGENTS.md要求；未发现吞错或补造值。
- 扫描五份独立补丁的新增行，RISC-V／CSR／PMP／PMA／TLB／CLINT等专用名称命中0。历史源码和真实模型实验日志保留原文，不把它们误计为新增通用特例。
- `isla/specs/isarch-cli.md` 已说明 `--merge-diagnostics off|summary|detail`、默认关闭、有界采样、15秒累计快照、完整组编号及SIGINT／SIGTERM尽力补写。原说明只写了结束时输出，本轮补齐。

## 主线前进与冲突

候选起点 `31a36d2f`；执行时正式主线为 `c3e5ab71`，已增加原语及整数向量基线相关三个提交。

先将候选的71件源码／文档变更（含v13）提交为 `58ba6f97`；再把 `isarch@c3e5ab71` 合进候选，形成 `4c3557c4`，最后正式 `isarch` 仅快进到该提交。没有替换主线整棵树，也没有重写已有主线历史。相对原主线最终51件文件变化。

冲突共10件：`executor.rs`、`executor/region_merge.rs`、`executor/tests/region_global_state_tests.rs`、`executor/tests/region_merge_tests.rs`、`primop.rs`、`smt.rs`、`smt/arithmetic.rs`、`smt/query.rs`、`smt/query_tests.rs`、`smt/z3_timeout.rs`，均在 `isla/isla-lib/src/` 内。

处理方式：保留两组测试注册；保留候选诊断、共同读取条件共享及v13查询上下文；保留主线扩展位宽乘除法、数学原语、依赖处理与全部回归。`arithmetic.rs` 最终与合入前主线相同。格式化仅整理测试模块顺序。没有修改原语优化的语义来消解冲突。

提交使用用户原git身份；两个Isla提交和父仓库提交均有要求的 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。

## 本轮验证

受测源码就是 `4c3557c4` 的最终代码树；文档与格式整理不改变受测生产代码。构建目标统一为根目录 `.tmp/generic-merge-3/target`，没有向原target写入。官方Z3使用既有 `z3-official-d6c9b4fbb`。

在 `.worktree/isla-genmerge-20261114/` 执行：

```sh
export CARGO_TARGET_DIR="$PWD/../../.tmp/generic-merge-3/target"
export RUSTFLAGS="-L native=$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
cargo fmt --all --check
cargo test -p isla-lib --lib --no-run --features smt-thread-interrupt -j 8 --message-format=json
cargo build --release --features smt-thread-interrupt -j 8
```

从cargo的JSON输出定位测试程序，直接原生执行，使用同一Z3的 `LD_LIBRARY_PATH`、`RUST_MIN_STACK=67108864` 和 `--test-threads=1`；未使用显式loader，子进程可正常取得测试程序路径。

| 检查 | 结果 |
| --- | --- |
| `cargo fmt --all --check` | PASS |
| 测试程序编译 | PASS，98.685秒 |
| `union_vector_tests` | 7通过 |
| `merge_diagnostics_tests` | 5通过 |
| `constant_liveness_tests` | 5通过 |
| `region_merge_tests` | 94通过、5按原标记忽略，106.983秒 |
| `region_global_state_tests.rs` | 实际注册名为 `global_state_tests`，23项已全部包含在上述94项内；按文件名过滤的单次0项不计作通过 |
| release全部默认构建目标，启用 `smt-thread-interrupt` | PASS，234.431秒；保留编译警告，未扩范围清理 |
| `git diff --check`／暂存检查 | PASS |

合计111项不同测试通过。忽略项是原有四项依赖外部IR的验证及一项万类压力测试，未新增忽略；没有跑全库、`make solve`、两小时实验或新增语义抽样。以上PASS限本轮命令；第3d是合流前冻结候选的历史实验，不转署为合流后实测。

本地构建／测试日志与冲突处理表保留在 `.tmp/generic-merge-3/`。原二进制的inode、大小与mtime_ns前后相同；此检查只确认没有覆盖文件，不作为样本语义有效性的门槛。

## 第3d结果同步与限制

本轮只读取并同步 [第3d报告](impl-3d-result.md)，没有重跑：

| 场景 | 结果 |
| --- | --- |
| 3c全符号LOAD | 2759.081秒，45.98分钟，4090，complete，各错误／超时／未完成计数0，新代表3/3 judge通过 |
| 3c全符号STORE | 1028.869秒，17.15分钟，preston，complete，各错误／超时／未完成计数0，新代表3/3 judge通过 |
| 3a全符号LOAD | 5822.697秒，本机，触发32GiB RSS保护，143退出，无DAG |
| 3a全符号STORE | 5024.726秒，本机，complete；相同三份输入的交叉judge在1503.198秒外限未完成 |

不同节点不能相除得纯版本加速比；有限自检也不证明两版全域等价。基线交叉抽查已返回的两份记录缺新代表的mip字段，原差异和未完成状态仍保留。3c剩余region_escaped、step_budget及其他效应保护继续保留，不为降低拒绝数而放宽。

已同步 `STATUS.md`、`specs/TODOs.md`、`docs/RESULTS.md`、`agents/findings.md`、议题摘要与入口。本轮文档提交只包含自己的增量，保留这些共享文件中原有未提交内容；其他未提交文件和未跟踪实验资产没有顺带提交。
