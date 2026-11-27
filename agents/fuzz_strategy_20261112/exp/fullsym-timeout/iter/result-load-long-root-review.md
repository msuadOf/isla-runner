# LOAD 长根优化审查

**可以合入 `perf/load-long-root-20261126@e80727c4`。** 原三个提交中，`0de37342` 新增的选择图入口可在深定义链上耗尽线程栈，修复已追加到分支。独立析取项见证和区域出口检查通过审查。 [原实测报告](result-load-long-root.md)

## 1. 选择图证明整数可表示性（`0de37342`）

- **候选超集可靠。** 对当前前缀的任意一个 SMT 模型，沿定义取值。普通断言和活动臂守卫提供的有限域包含各模型的输入值。复用同一输入的多个引用共享赋值。未知 ITE 守卫可取真和假，求值只进入对应的值臂。增量图只在已有事实推出守卫时固定选择，合并值臂的摘要要求选择式匹配且祖先守卫都成立。忽略输入之间的其余相关性只会增加组合。空候选意味着该输入的当前约束已经排空。 [域上界推导][domain] · [选择图构建与求值][arithmetic]
- **遍历和缓存可靠。** `visit` 按栈逐个取有限域常量，穷尽当前输入后回退到上一个输入。此入口按图重算候选，缓存的联合投影结果只供 `combined_values` 使用。增量图按活动守卫、断言和符号绑定版本管理。构图失败、值无法化简为位向量常量或当前值越界时，快速证明返回 `false`。第 512 个组合可以正常完成证明，第 513 个组合使回调和 `visit` 一同返回 `false`。之后由原有限域推导或已启用的区域出口检查继续处理。 [选择图与枚举][arithmetic] · [前缀版本][prefix] · [窄化分流][scalar]
- **符号与位宽解释可靠。** 快速证明和 `Known`／`Bounded` 分支共用 `signed(value)` 和 `i64::try_from`。候选保留原位宽，按二进制补码解释。宽于 128 位的字面量在该入口无法证成。 [窄化分流][scalar]
- **可靠性问题已修。** 令自由的 128 位 `x` 经 5000 层逐次加一，最后断言结果等于 7。原有限域入口可从该等式直接得到常量。新增入口先递归建图，在 256 KiB 线程栈上触发 SIGABRT。调用栈定位在 `Graph::build_definition`，进程会在完成范围检查前终止。 [失败日志][red] · [调用栈][stack]

## 2. 独立析取项见证（`50b10cac`）

- **极性可靠。** 期望为真时只向 OR 的子项传播，期望为假时只向 AND 的子项传播，NOT 翻转期望值。期望真时的 AND、期望假时的 OR，以及 ITE 等其他运算均须作为整项求值。例如 `¬(g ∧ x = 1)` 可以沿 NOT、AND 取 `g = false`。遇到锚点本身会停止沿该分支搜索。 [见证搜索][projection] · [回归用例][branch-tests]
- **锚点依赖可靠。** 调用先从该断言根执行 `contains_anchor`。它按 AST 节点身份匹配锚点，后序遍历应用节点，将任一子节点受影响的上层节点登记到 `affected`。带绑定器的子树由 Z3 检查代入，见证搜索只沿应用节点向下走。断言撤回后依赖索引按前缀失效，活动臂使用独立索引。 [依赖索引][projection] · [前缀失效与分层][prefix]
- **具体赋值可靠。** `has_witness` 对单个叶子分别尝试把自由布尔常量统一取假或真，把自由位向量常量统一取全零或全一。同一自由常量各处得到相同赋值。求值只读该 AST，支持的操作按位宽求值。预算每次取值扣减，耗尽、位宽过宽或操作不受支持时，求值返回未决。已取得的吸收元等局部结果可以直接证明所需极性。搜索遇到 `stopping()` 时返回 `false`。 [单项求值][ground] · [见证搜索][projection]
- **使用范围可靠。** `excludes_branch_candidate` 只在单条断言做锚点替换后得到恒假时排除候选。独立见证足以让该残余式存在一个赋值，其他断言和活动守卫仍各自处理。若锚点是 `x + y`，独立项 `x = 0 ∧ y = 0` 的见证可能与额外条件 `x + y = 1` 冲突。调用点只用它跳过该条残余式的恒假检查，整体路径及锚点原关系仍通过原有认证入口处理。 [候选排除与标量上界][prefix] · [分支消费者][domain]

## 3. 延迟到区域出口的范围检查（`35e64943`）

- **出口检查可靠。** 快速证明未决后，窄化原语生成「原 128 位值等于低 64 位的符号扩展」的条件。延迟事务先把此前断言、活动臂守卫和该条件的否定冻结为反例，再将该条件加入推演中的正常路径。推演可以继续使用低 64 位，候选帧在区域认证前保留在事务内。最外层义务所有者先调用 `check_deferred_assertions`，Unsat 才可继续认证并交付正常结果，Sat 拒绝候选并回滚，未决或错误走既有拒绝路径。认证前缀另查保存点之后的义务，嵌套臂沿用父作用域，远端臂将义务同执行后缀一起导入。 [窄化原语][primop] · [反例冻结与查询][deferred] · [区域交付][region] · [前缀认证][prefix-commit]
- **启用条件可靠。** 快速证明未决时，符号有定义、活动延迟作用域、SMT 开启、`defer_range_proofs` 开启四项同时成立，才跳过 `resolve_scalar`。其中任一项缺失便执行原解析。运行时状态决定是否存在义务集合，配置决定范围证明能否进入该集合，登记义务的 `range_check_handled` 使用同一配置。 [窄化分流][scalar] · [范围证明入口][smt] · [义务作用域][deferred]
- **测试确实验证了出口。** `uncertain_narrowing_checks_the_original_domain_at_region_exit` 调用真实窄化原语，允许 `i64::MAX × 4` 时得到 Sat，增加约束排除该值后得到 Unsat。两个分支均在 `assert_region_exit(false)` 之后调用 `check_deferred_assertions`。Sat 分支验证正常出口为空也无法掩盖此前的溢出。 [出口回归][tests] · [库测试日志][lib]

## 4. 通用约束

**可靠。** 三处按表达式、位宽与当前约束工作，范围分流沿用现有配置。512 个组合、见证求值的 64 步和修复中的深度检查均只给可选证明计预算。域大小与符号探索仍由原执行流程处理。Git 核验确认补丁仅涉及 `isla-lib/src/smt/finite_domain/` 下两个文件，`isarch` 和父仓库的 Isla gitlink 均仍指向 `f0d13cf2`。 [选择图证明][arithmetic] · [见证求值][ground]

## 修复与验证

- `e80727c4`（避免整数窄化的可选选择图证明耗尽线程栈）在递归建图前用显式栈检查源定义。复用现有表达式计数，用单条引用链上各定义的节点数作为栈深保守估计。超过 128 时只放弃本次快速证明，按现有逻辑继续处理。采用保守上界是为了覆盖符号定义链及单个定义里的嵌套表达式，并保持补丁局限在新增入口。已补真实窄化原语的深定义链回归，修复前复现崩溃，修复后通过。 [代码][arithmetic] · [回归][tests]
- 本机使用简报的 release 库测试命令（`-j16`、8 个测试线程），1473 通过、27 忽略，过滤 1 项已知失败。`cargo fmt --all -- --check`、`git diff --check` 及三个 release 二进制构建通过。 [库测试][lib] · [构建][build]
- 选择 10 个涉及整数窄化、符号长度和连续乘积的 Sail 场景，以 B64、B129 两种位宽以及 off、recursive、flat 三种模式复跑。使用 Sail 0.20.1 和 Z3 5.4.0.0（`d6c9b4fbb`）。相对 `f0d13cf2`，60 格和 60 份路径 JSON 全部一致。56 格通过，I8 的 4 格仍是基点已有的叶数失败，期望 2 条、实际 4 条。 [场景清单与运行命令][suite-script] · [逐格和路径比对][compare] · [I8 日志][i8]
- 用同一冻结 `rv64d.ir` 和 `configs/riscv64_difftest.toml` 执行 `make -f scripts/run.mk -o build-isarch solve-MRET`，64 线程、默认 tactic，程序限时 60 秒、外限 75 秒。IR 的 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。MRET 退出码 0，输出 2 条、0 错误，与基点完整 JSON 一致。 [运行命令][suite-script] · [MRET 输出][mret]

## 未覆盖

本轮的复跑范围是上述 60 格及 MRET。486 格 Sail、484 份路径 JSON、33 个成功根和长根到 100 万 IR 步的耗时属于 `35e64943` 的历史实测。追加修复后的长根耗时和完整 LOAD DAG 尚未验证。 [原实测报告](result-load-long-root.md)

[arithmetic]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/arithmetic.rs
[domain]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain.rs
[prefix]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/prefix_index.rs
[scalar]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/scalar.rs
[projection]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/projection.rs
[ground]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/ground.rs
[branch-tests]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/branch_tests.rs
[primop]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/primop.rs
[smt]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt.rs
[deferred]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/deferred_assertions.rs
[region]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/executor/region_merge.rs
[prefix-commit]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/executor/region_merge/prefix_commit.rs
[tests]: ../../../../../.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain/tests.rs
[red]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-stack-red.log
[stack]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-stack-backtrace.log
[lib]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-lib.log
[build]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-build.log
[suite-script]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-suite/run.py
[compare]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-suite/candidate/compare.json
[i8]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-suite/candidate/I8-sequential-top-level-product.log
[mret]: ../../../../../.worktree/isla-load-long-20261126/artifacts/review-suite/candidate/mret/output/rv64_zMRET.json
