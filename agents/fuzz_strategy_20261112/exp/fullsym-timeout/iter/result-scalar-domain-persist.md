# 标量候选上界跨内层合并复用

**两轮夹具中，第二轮求域的联合枚举从 1 次降为 0 次，两组逐项得到同样的候选。** 首轮 RAM 臂的四值义务随守卫提交，兄弟臂仍可取 16 字节。候选代码基于 Isla `ee7db87e`，保留在独立工作树，缺省开启。 [红测][red] · [定向回归][green]

## 核实

- 源码中 `defer_scalar_range` 先冻结原前缀下的反例，再在当前臂暂时加入范围和成员约束。首轮内层提交把断言改写为 `¬g₁ ∨ c`，保存点上的 `OperandBound` 随保存点移除。析取两侧只有 `c` 能提供有限集合，所以普通上界查询不能从该断言推出四值上界。夹具在第一轮同一前缀独立验证义务为 UNSAT，随后实际提交并在独立首轮和次轮守卫下再次消费同一符号。 [范围义务][scalar] · [提交包装][guard] · [夹具][fixture]
- 历史 `33d18fcc` 的五个长根各对同一根内读长符号两次输出 65 个候选、36 个越界、拟保留 4 个。阶段 1 的完整读长前缀回放各自排除了这四值之外的取值。本轮从首份回放另外抽取了读长定义和输入宽度类型域，去掉 RAM、翻译、PMP 等其余断言。读长定义单独允许四值之外的解，加入输入宽度类型域后可满足性检查为 UNSAT。模型早期前缀因此已有一条可独立验证的四值上界依据。带上拆分乘积断言时前缀本身仍可满足。 [阶段 1 回放](result-stage1.md#五个真实读请求的越界证明) · [本轮回放脚本][replay] · [五条查询结果][replay-log]
- Carbon 给出的约 2,800 秒对应 `checked_mem_read@13` 臂内推演最后一段。根日志从位置更新到最终拒绝历时这么久，CPU 采样在实际第二轮读长前就结束了。夹具确认重复枚举的机制，历史记录无法确定这 2,800 秒中有多少由 `combined_values` 消耗。原生 Z3 可满足性查询的历史分账为零。 [长根分账](result-vmem-read-roots-analysis.md) · [CPU 采样窗](result-load-read-length-profile.md)
- 冻结 RV64D IR 的 `zis_aligned_vaddr` 使用 `zrem_positive_round_zzero` 和整数零比较，`zsplit_misaligned` 把它与 `zallowed_misaligned` 汇合。运行时 `smt_ctz` 递归比较低半块是否为零，并在末端比较单比特。简报中的低位提取谓词配逐比特链与这一形状不符，本轮省去位掩码剪枝。 [冻结 IR 对齐函数][alignment] · [拆分][split] · [ctz 原语][ctz]

## 实现

初次多值求域走原入口。额外上界只读取目标定义之前的普通断言，并要求定义早于当前内层保存点。选择图在这一步忽略活动守卫和从汇合臂导入的窄化，因此循环前已经成立的约束可复用，首轮 RAM 臂的范围义务仍由原有出口认证处理。上界筛选只对尚未处理的普通断言和当前活动守卫做单锚点排除。普通排除记录首条排除断言的位置，回退越过该位置即恢复候选。回退或守卫包装越过证明前缀时丢弃该上界，重绑时清空。缓存满或额外遍历预算用尽时继续使用原求域入口。 [标量入口][scalar] · [前缀索引][prefix] · [值图][graph]

读取字节数的原语和需要范围的消费重试共用这一上界入口。普通求值及已有精确域仍走原入口。可在 TOML 的 `[execution_limits.path_merge]` 中设 `scalar_domain_persist = false`，或传 `--scalar-domain-persist=false`。 [内存读取原语][primop] · [开关][cli]

与 `isla-incr-rewrite-20261124` 的交叉点是 `prefix_index.rs` 的候选排除、回退和缓存失效，以及 `arithmetic.rs` 的选择图构造及使用。该工作树的 `rewrites.rs` 改写优化与本轮分支独立，本轮沿用现有单锚点判假逻辑。合并时应核对普通断言排除记录的失效水位与 AST 引用持有方。

## 验证

两轮夹具在首轮共 1 次联合枚举，开启和关闭时均如此。原先第二轮再枚举 1 次，候选开启后为 0。两个消费点共 0 次原生 Z3 可满足性查询，义务认证和逐值语义核对单独执行。回退和守卫包装都能恢复暂时排除的 16 字节，兄弟臂五个值均有 SAT 见证。 [红测][red] · [定向回归][green]

<!-- 验收结果 -->

## LOAD 对照

同一 `ee7db87e` 加本轮修改的 release 二进制，开关为唯一运行参数差异。复用冻结 RV64D 与 `scenario-B-retry.toml`，本机 `public-Super-Server`、`taskset -c 32-63`、`-T 32`。这组是独立 NUMA 节点的 32 个物理核，启动时另一场已有 LOAD 占用 0–31。每场程序墙钟限时 2400 秒，外限 2460 秒，保留原命令单路径活跃限时 3600 秒。先关闭后开启，逐场收尾后再启动下一场。 [包装器][runner] · [基线参数][baseline-argv]

<!-- LOAD 结果 -->

[red]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/two-round-red.log
[green]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/two-round-green.log
[fixture]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/tests.rs#L1318
[scalar]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/scalar.rs
[guard]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/transaction.rs#L813
[prefix]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/prefix_index.rs
[graph]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/smt/finite_domain/arithmetic.rs
[ctz]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/primop.rs#L5136
[primop]: ../../../../../.worktree/isla-scalar-persist-20261124/isla-lib/src/primop.rs#L4840
[cli]: ../../../../../.worktree/isla-scalar-persist-20261124/src/isarch/region_options.rs
[replay]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/replay-split-prefix.py
[replay-log]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/split-prefix.log
[alignment]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir#L53552
[split]: ../../../../../.worktree/isla-load2h-20261124/artifacts/load2h-defchain/rv64d.ir#L58249
[runner]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/run-load-pair.py
[baseline-argv]: ../../../../../.worktree/isla-scalar-persist-20261124/artifacts/load-baseline/argv.json
