# 有限取值域的符号量：需要具体值的消费者处，先按已知域枚举，不依赖 Z3

## 背景与用户的设计思路（2026-11-18）
输入字段（例如 `LOAD` 的 `width`）的取值域，已经能通过符号执行编码映射 `encdec_forwards` 求出（`src/isarch/encoding.rs`；Sail 映射的 `when` 守卫与 `width_enc` 把非法值剔除），例如 `width ∈ {1,2,4,8}`。后续需要**具体值**的消费者（例如宽度依赖的位向量长度）收到这个符号量时，应该能按这几个已知取值拆分，而不是报错或依赖 Z3 现算。用户的要求："一些 Isla 内置函数原本只接收具体值，把它扩展成可以接收一个被约束在几个具体取值上的符号值。"

现状：`isla-lib/src/executor/symbolic_length.rs` 已有 `retry_symbolic_length` / `fork_symbolic_value`（:396 起）：当原语返回 `ExecError::SymbolicLength` / `IntegerConversion` / `RetryCondition`（`executor.rs` :704、:1985 附近）时，用 **Z3 模型**取一个候选位向量值 `candidate`，断言并检查 `sym == candidate`（SAT）与 `sym != candidate`（是否还有余量），然后 `fork_retry_operand` 分叉（区域内走 `region_merge::feasible`），如此逐值枚举直到穷尽。缺口：(1) **无 SMT 模式下无法枚举**（需要 Z3 模型和 sat 检查）；(2) 有 SMT 时每个候选都要一次模型求解 + 两次 `check_sat`，而域其实在路径前缀里已经是显式的有限集合。要补的是：**先用结构化的已知有限域枚举（不问求解器）；已知域取不到时才回到现有的 Z3 枚举**。这正是"有/无 Z3 共用一套逻辑"准则（isla/agents/guides.md）里的分层判定：结构层 → 可选 Z3 层，无 SMT 时 Z3 层返回 Unknown。

## 工作树
`.worktree/isla-finite-domain-20261118`，分支 `perf/finite-domain-enum-20261118`（基于 isarch@966486b7）。只改此树。

## 要做（详细）
1. **只读梳理（先写一页）**：`symbolic_length.rs` 全文（555 行）与调用点（`executor.rs` :325/:346/:414/:503/:524/:568/:601/:704/:1436/:1985–2106/:2416–2517）；`smt.rs` 里 `Solver` 的断言/事务/检查点/事件记录（`smt/transaction.rs`）：路径上已发布断言与事件如何保存，回滚时如何恢复；`isarch` 怎样把编码映射得到的取值域作为初始约束放进求解器（`src/isarch/exec.rs`、`encoding.rs`、`initial_constraints_tests.rs`）。回答：路径前缀里"x 属于有限集合"的约束以什么形式出现（`or(= x c1)(= x c2)…`？`x == c`？枚举/ite 形式？`not(= x c)` 的排除？）。
2. **设计"已知有限域"提取（结构层）**：从当前路径已发布断言（和缓冲断言、活动守卫）里，**用结构分析**（不问求解器）为符号 `sym` 提取候选集合 `D(sym)`：识别 `sym == c`、`or(sym == c1, …)`（含嵌套 or/and 的合取交集）、`not(sym == c)`（从候选集合中排除）、`ite` 形式的等价；结果是 `Known(Vec<常量>)` 或 `Unknown`（识别不了、含非常量、域过大超过 `finite_domain_max`，默认 64）。要求：**回滚安全**——直接从当前事务可见的断言计算，或把域信息存进随事务保存/恢复的结构；**不得缓存跨回滚过期的结果**。放在新文件（例如 `isla-lib/src/smt/finite_domain.rs`），先检索并复用已有的 AST 遍历/`structural_bool`（`smt/no_smt.rs:45–51`）等工具，不要另起一套表达式遍历。
3. **接入枚举（共用逻辑）**：在 `fork_symbolic_value` 里先取 `D(sym)`：
   - `Known(vals)`：对每个候选直接生成 `sym == c` 分叉（用既有的 `fork_retry_operand`/事务/区域语义，**不再问求解器取模型、也不为每个候选再 `check_sat` 判可满足**，由域本身保证非空）。有 SMT 与无 SMT 共用这条路径。
   - `Unknown`：沿用现有 Z3 模型枚举（有 SMT 时）；无 SMT 时返回"无法确定"，按现有错误处理（遵守统一后的 `Option<SmtResult>`/分层判定：`None` 表示未查询/未认证，不能伪装成已解出）。
   不得写 `if no_smt {一套} else {另一套}`；差别只在判定层（结构域 vs Z3）。
4. **开关**：`[execution_limits.path_merge] finite_domain_enumeration`（bool，CLI `--finite-domain-enumeration=true/false`），**先默认关闭**用于 A/B；上限 `finite_domain_max`（正整数，默认 64）。新开关放 `[execution_limits.path_merge]`，不用环境变量，不兼容旧位置。
5. **TDD（先写失败测试）**：参照 `isla-lib/src/executor/tests/region_merge_tests.rs`、`symbolic_ctor_unwrap_tests.rs` 的小 IR 写法：(a) `x` 被断言为 `x==1 ∨ x==2 ∨ x==4 ∨ x==8`，随后一个只接收具体长度的原语消费它 → 枚举出 4 个具体路径，每条路径下 `x` 为对应常量，结果与 Z3 枚举版本语义一致（逐路径比对返回值/守卫）；(b) 含 `not(x==2)` 的排除；(c) 域超过 `finite_domain_max` 时回到 Z3 枚举（有 SMT）；(d) 无 SMT 且域已知 → 成功；无 SMT 且域未知 → 报"无法确定"而不是 panic 或假装成功；(e) 区域内（`frame.region_execution.is_some()`）与区域外各一个用例；(f) 回滚后再枚举，域不残留；(g) 默认关闭时行为与现状逐字节一致。先写红测，再实现；`cargo fmt`；区域/去重义务/共享历史/配置测试（`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1`）通过。
6. **真实对照（先小后大）**：用 isarch 默认 IR（`exp/cache/inputs/rv64d.ir`）和已有的 LOAD 任务写法（`raw/ctor-unpack-20261118`/`raw/whole-clause-20261117` 的 task JSON），开关关/开：统计 `fork_symbolic_value` 触发次数、候选数、枚举阶段用掉的真实 SMT 查询数（应下降）、终态/区域根结果分布；有 SMT defer＋lazy 2 分钟（4090，逐路径超时 ≥120 秒）与无 SMT 30 秒→2 分钟（本机）。若 Sail 模型还原任务（`.worktree/sail-revert-patterns-20261118`）已产出还原后的 IR（`raw/sail-revert-20261118/`），再用它跑一次，因为还原后的 `LOAD` 等会真正触发该机制；没有就在报告里注明。
7. 报告：设计、结构提取覆盖的约束形态、测试结果、对照数据、剩余限制；不合入。

## 规则
- 只改本工作树；有/无 Z3 共用逻辑；Isla 保持模型通用（不得含 RISC-V/模型名/函数名/位置特判）；防御性编程不写 fallback；中文；不用环境变量；先检索复用已有抽象。
- 实验走 scheduler（本机优先、4090 辅助且注意 62.46 GiB；不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，由 scheduler 调度，不自行改 -T；预算由小到大（30 秒/2 分钟起，不超过 5 分钟）；不过度测试。
- **报告用绝对路径**写入 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md`（新章节「有限域符号量枚举」，写前重读、局部编辑），原始数据放 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/finite-domain-20261118/`；不要写进 isla 工作树里的 `agents/` 下的 result.md。
- 停止判据：单步 30 分钟无进展；设计要求改变现有枚举语义（先报告）。
- 术语：fuzzing 语境写 corpus / corpus entry。

## 新证据（整 clause 合并任务，result.md「合并限制全关后的整 clause 合并」，2026-11-18）：这个任务正对着两个实测阻塞
1. **无 SMT 下推演没有利用前态有限域排除无效臂**：`effectivePrivilege` 用 `privLevel_bits(m[MPP], 0b0)`（`core/types.sail:78:22` 的 `internal_error` 兜底臂，IR `privLevel_bits_forwards` pc 126/133）。输入约束允许 MPP 为 `00/01/11`，错误臂本应不可达，但无 SMT 的结构判定只读表达式自身，没用 MPP 的有限域排除该臂，于是推演执行到 `internal_error` 并拒绝，**LOAD 24/24、STORE 4/4 根尝试都首发死在这里**。请评估：在 `fork_symbolic_value` 之外，**有限域信息也应供结构层的恒值判定使用**——当 `x` 的已知域为 `D(x)`，条件 `x == c` 对所有 c∉D(x) 可判恒假、`x ∈ D(x)` 的穷尽 match 的兜底臂可判不可达（这样 `privLevel_bits` 的 `internal_error` 臂在不问求解器的情况下被剪掉）。把这一条做成同一个"已知有限域"结构层的第二个消费者，开关仍在 `finite_domain_enumeration`（或同组新开关），默认关闭，写测试。
2. **还原宽度写法的试验 IR 在无 SMT 下卡在需要具体值的位置**：LOAD 卡在 `zeros` 需要具体长度（`prelude/prelude.sail:93:21`），STORE 卡在 `subrange_internal` 需要具体范围（`extensions/I/base_insts.sail:322:13`），程序以退出码 1 提前结束——正是"需要具体值的消费者收到有限取值域的符号量"。你的有限域枚举要覆盖这两个消费者：用 `raw/sail-revert-20261118/trial/rv64d.ir`（试验 IR，来源见 `raw/sail-revert-20261118/trial/provenance.txt`；整合分支二进制在 `.worktree/isla-merge-all-20261118/`）在无 SMT 下复现并确认开关打开后这两处不再提前失败。

## 下一步（2026-11-19）：去掉隐式 64 上限并并入最新 isarch，使其可合入
用户反复要求："有限域大小上限 64"这类隐式限制立刻去掉，缺省不限。请：1. 在你的工作树 `git merge isarch`（当前含统一版、分组合并、A1/A2、poison 槽、过滤、超时 dead）；2. 删除 `finite_domain_max` 的隐式缺省 64（及任何其他隐式数量上限）：缺省不限，配置项如保留则必须是显式可选，放 `[execution_limits.path_merge]` 或其对应位置，不加环境变量；无界枚举要靠结构判定或 Z3 模型的可终止性保证，不得硬编码数量截断（枚举本身在值域为 2^n 时的处理：只对结构上能确定有限小集合的值走枚举，其余保持原行为，这是判定分层，不是限制）；3. 有/无 Z3 共用逻辑；4. 测试：枚举、配置（旧字段报错）、区域串行；还原 IR 的无 SMT 冒烟；5. 报告提交号，不合入 isarch。中文、cargo fmt、单步 30 分钟无进展停下。
