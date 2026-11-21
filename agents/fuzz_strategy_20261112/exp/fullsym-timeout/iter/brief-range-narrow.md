# 实现 D：延后区域内符号窄化的范围义务（消除 core/regs.sail:280:24 的零义务回退）

## 背景（查因 B 已证实，见 result.md "smt-long3 查因 B" §2）
`get_X` 在 `r≠0` 臂计算 `r-1`：冻结 IR 先做 128 位减法，再用 `%i→%i64` 窄化。操作数符号时窄化原语询问是否存在超出 i64 的反例（`isla-lib/src/primop.rs:430`）。开 `defer_exit_check`、`defer_range_proofs` 缺省 false 时，`smt.rs:3246` 附近的 `check_sat_with_strategy` 记录一次 `range_proof` 后直接返回 `Unknown`，`is_sat()?` 转成 `ExecError::Z3Unknown`，区域在 `region_engine.rs:184–190` 回滚并登记 `SolverUnknown`，退回普通路径（LOAD 7、STORE 12 次）。全程没有实际 Z3 查询。目标：这类窄化在延后区域内不再回退，同时保留真越界的错误域。

## 路径（两件，按顺序，先写红测）
1. **结构范围快速判定（通用，不绑模型/函数名）**：在窄化/范围判定入口，对表达式做保守的位宽区间分析：若操作数是 `zero_extend`/`bvsub` 等且由小位宽（如 5 位）符号经有限运算得到，结构上可证明落在 i64 内（例如 `zext(x:5位) - 1` ∈ [-1,30]），直接判"无越界"，不查 Z3、不登记义务。区间分析覆盖：常量、`zero_extend`/`sign_extend`、`extract`、加/减常量、与同宽另一个已知区间的加减；无法证明时走原路径。放在已有的类似位置（先 `rg` 现有的结构化简/范围推断，如 `slice_endpoints`、`union-width` 的有限域位宽上界代码，优先复用）。
2. **义务登记兜底**：结构不能证明时，延后区域内不再直接 `Unknown`，而是复用已有的范围义务接口登记义务（"启用 `defer_range_proofs` 的分支"），到出口统一证明；真越界仍必须回滚拒绝。**先核对为什么 `defer_range_proofs` 缺省 false**（`rg defer_range_proofs`、`git log -S`、`result.md`），若是因为有已知问题则保留默认并只在 (1) 无法证明时报告，不改默认。按用户原则（能合并的都要合并、缺省开启不看短测）若核实无负面语义问题，则缺省开启，并写出核实依据。

## 验收
- TDD：红测先失败（`get_X` 型 `zext(5位)-1` 窄化在延后区域内回退），覆盖：结构可证（零查询）、不可证需登记义务（出口证明）、真越界仍被拒（回滚）、无 SMT 路径行为一致（SMT/no-SMT 共享逻辑）、递归与平铺。
- `cargo fmt`；库测试全过（当前 1223）；`test/path-merge/run_scenarios.py --bitvector both` 全场景无新增 FAIL。
- 120 秒 LOAD 全符号窗口（smt-long3 同配方：还原版 IR `.worktree/isla-smt-long3-20261121/artifacts/rv64d.ir`、`scenario.toml`、`-T 32`）对比：`get_X@16` 臂内回退次数（原 7）、正常终态数、RSS。PMP=2 judge 语义签收（沿用既有口径，见 result.md "错误叶认证开销"章节的签收方法）。
- 不要具体化前态、不改 Sail、不放宽任何限制。

## 工作方式
独立 worktree `.worktree/isla-range-narrow-20261121`，分支 `perf/range-narrow-20261121`（基于当前 isla `isarch`，已含枚举计数修复）。只改 isla-lib/src 相关文件，测试放对应 tests 模块；注释中文；不要为未用变量加下划线；防御性编程不留 fallback。git 在分支内提交；不 push、不合入（Claude 合）。报告写 `/data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 新章节"范围义务的延后证明"，先结论后例子。
## 规矩
中文；实验走 scheduler 或本机 -T 32、预算由小到大；不留脱离会话进程；本机还有别的任务，别碰；单步 30 分钟无进展停下。
