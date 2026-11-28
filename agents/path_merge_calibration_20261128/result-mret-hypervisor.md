# MRET 冒烟的 Hypervisor 报错定位

## 结论

默认 `make solve-MRET` 在 Isla `5a800d56` 上通过，Make 和 isarch 均退出 0，JSON 为 `finished`，有 2 条用例、0 条错误、0 条未完成路径。上次冒烟用 `SOLVE_CONFIG` 指向为定向 STORE 准备的临时 TOML。它允许自由前态取虚拟特权级和保留的 `mstatus.MPP=2`。在该 TOML 补齐两项约束后，新旧两份 IR 都通过。 [上次随机填值报告](../rust_testcase_20261112/result-randfill-split.md) · [本轮逐项结果](../../.worktree/isla-mret-hyp-20261129/artifacts/acceptance-summary.json)

## 根因

- **Hypervisor 报错出在编码回环的译码阶段。** 旧 STORE TOML 为接受命令行固定前态，删除了 `cur_privilege` 和 `mstatus` 的符号域声明。把同一配置用于自由前态的 MRET 时，Isla 会为这两个寄存器生成自由符号值。译码回环进入 `ext_decode`，本次 IR 会先检查 LPAD 的 `currentlyEnabled(Ext_Zicfilp)` 守卫，再比较 LPAD 的操作码。当前特权级取 `VirtualSupervisor` 或 `VirtualUser` 时，`get_xLPE` 抛出 Sail 的 `Error_internal_error`，Isla 将该 `Poison` 记为回环执行错误。当前模型的 `hartSupports(Ext_H)` 固定为 `false`，两份 TOML 的 `misa` 默认值也都清除了 H 位。 [前态注入](../../isla/src/isarch/exec.rs#L1891) · [回环收集](../../isla/src/isarch/exec.rs#L309) · [LPAD 守卫](../../sail-riscv/model/extensions/cfi/zicfilp_insts.sail#L17) · [Sail 异常](../../sail-riscv/model/extensions/cfi/zicfilp_regs.sail#L31) · [H 支持声明](../../sail-riscv/model/core/extensions.sail#L69)
- **保留 MPP 值出在 MRET 执行阶段。** MRET 用 `privLevel_bits(mstatus[MPP], 0b0)` 计算返回后的特权级。MPP 的 `0b10` 没有对应特权级，映射走 `internal_error`。只修特权级白名单时，Make 仍退出 0，JSON 有 1 条未完成路径，状态为 `partial`。 [MRET 后态写入](../../sail-riscv/model/sys/sys_control.sail#L255) · [特权级映射](../../sail-riscv/model/core/types.sail#L72) · [单项对照 JSON](../../.worktree/isla-mret-hyp-20261129/artifacts/acceptance/legacy-enum-only/output/rv64_zMRET.json)

## 引入点

- Sail-RISC-V 的 `98ccb33a` 引入 VU／VS 枚举成员。`git log -S 'Hypervisor extension not supported'` 将本次错误定位到 `16fe433e`，该提交同时引入 LPAD 的译码守卫。沿父仓主线逐个查 Sail-RISC-V gitlink，首个快照 `9db5160c`（模型 `5f1a0de0`）已含该祖先，最新指针对应 `5c9ac9ac`（模型 `569a6306`）。旧实验 IR 与现行模型 IR 都按相同 TOML 分别失败和通过。
- Isla 的 `9a4f5c91` 启用当时的 RV64 前态合法域，已有 MRET 通过记录。`git log -S` 将默认 TOML 的特权级白名单定位到 `31a36d2f`，这次迁移也把 MPP 约束移入 TOML，并移除了 Rust 层的默认前态域。默认配置在迁移当时已通过，当前仍有两项约束。此次失败的直接引入点是上一轮随机填值验证把删过前态域的 STORE TOML 交给 MRET，命令随父仓报告 `d4377748` 留档。保持同一二进制和 IR，仅换 TOML 即可翻转验收结果。 [快速失败修复验收](../isarch_quick_failures_20261110/after-fix-20261110.md) · [迁移验收](../../isla/agents/config_initial_20261110/report.md#L33) · [默认 TOML](../../isla/configs/riscv64_difftest.toml#L162)

## 配置修正

普通冒烟直接使用 Make 的缺省 ISA 配置。要复跑同一个 STORE 平台，自由前态的 MRET 使用该平台 TOML 的独立副本，追加以下两项。已有 `[constraints].initial` 时，将新约束追加到该数组并保留其他条目。配置白名单后，特权级仍可取 M、S、U。此处保留定向 STORE 与自由 MRET 各自的输入约定，修正只在 MRET 使用的配置副本中生效。 [Make 的配置优先级](../../isla/scripts/run.mk#L148) · [实测修正配置第 293–297 行](../../.worktree/isla-mret-hyp-20261129/artifacts/randfill-mret.toml#L293)

```toml
[symbolic_registers.cur_privilege]
allowed = ["Machine", "Supervisor", "User"]

[constraints]
initial = ["not (= ((_ extract 12 11) mstatus.bits) #b10)"]
```

## 验证与版本

每行都在隔离工作树先执行 `rm -rf output/`，再运行 `make solve-MRET THREADS=64 SOLVE_TIMEOUT=60s OUTER_TIMEOUT=90s`。Make 缺省选用 `qfaufbv`。全部使用同一份从 `5a800d56` 编译的 release isarch，Rust 1.93.1，Z3 5.4.0 `d6c9b4fbb`。现行 IR 复用从 Sail-RISC-V `569a6306` 和插件 `c7b97415` 生成的 RV64D／VLEN128／ELEN64 IR，旧 IR 复用上次报错的冻结输入。仅对来源记录引用 SHA-256，分别为 `ec7258146f7d65c29c297307957741dcd665979c525b554d92f9341ef2d01328` 和 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`。 [现行 IR 生成记录](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/sail-revert-p2-20261121/candidate/provenance.txt) · [命令及 JSON 汇总](../../.worktree/isla-mret-hyp-20261129/artifacts/acceptance-summary.json)

| IR | ISA 配置 | Make / isarch 退出码 | JSON 状态 | 用例 | 错误 / 未完成路径 |
| --- | --- | --- | --- | ---: | ---: |
| 旧 | 原 STORE | 2 / 1 | partial | 3 | 1 / 1 |
| 旧 | 仅补特权白名单 | 0 / 0 | partial | 4 | 0 / 1 |
| 旧 | 仅补 MPP 约束 | 2 / 1 | partial | 1 | 1 / 0 |
| 旧 | 两项均补齐 | 0 / 0 | finished | 2 | 0 / 0 |
| 现行 | 原 STORE | 2 / 1 | partial | 3 | 1 / 1 |
| 现行 | 两项均补齐 | 0 / 0 | finished | 2 | 0 / 0 |
| 现行 | Make 默认配置 | 0 / 0 | finished | 2 | 0 / 0 |

两条默认用例分别是 `Retire_Success` 和 `Illegal_Instruction`，日志里的 MRET 机器码是 `0x30200073`。 [默认冒烟日志](../../.worktree/isla-mret-hyp-20261129/output/log/MRET.log) · [结果 JSON](../../.worktree/isla-mret-hyp-20261129/output/rv64_zMRET.json)

- `cargo test -j16 -p isla-lib -- --skip i128_to_i64` 退出 0。1,541 项单元测试、52 项集成测试和 3 项文档测试通过，27 项忽略，跳过模式命中 3 项。测试使用 Cargo 的 Z3 前缀配置及关闭测试调试信息和增量编译的构建参数。 [测试日志](../../.worktree/isla-mret-hyp-20261129/artifacts/lib-test.log)
- `cargo fmt`、`cargo fmt --check` 和 `git diff --check` 通过。路径合并整矩阵的触发条件是修改 Isla 源码，本轮只修正实验配置。
- release 构建与库测试由本机 scheduler 执行，外限分别为 8、12 分钟，均已确认退出。构建首轮遇到目标目录的悬空链接。预建目录后重跑成功。 [构建调度](../../.worktree/isla-mret-hyp-20261129/artifacts/build-scheduler-result.jsonl) · [库测试调度](../../.worktree/isla-mret-hyp-20261129/artifacts/test-scheduler-result.jsonl)
- Isla 私有分支 `perf/mret-hyp-20261129` 的受测提交为 `5a800d56`。父仓记录单独提交到同名私有分支。变更边界为实验配置副本和报告。
