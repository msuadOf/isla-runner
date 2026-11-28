# T3 testcase 与差分执行审查及移植

**建议合入 T3。** `feat/rust-testcase-port-20261128@3d40c6e6` 通过定向测试和 release 构建。本机与 4090 各 5 份实机对照，10 次均为 `agree / both`，与原候选逐字段一致。实测基点是开工时的 `isarch@9b21fb84`。与收尾时的 `77c628e2` 已做无冲突合并预演，未在预演树上再跑实机。

## 审查发现与修复

| 问题 | 位置 | 修复 |
| --- | --- | --- |
| 代码窗和物理内存范围写死；PTE 遍历与窄规则各维护一份扩展判定 | `testcase/sample.rs`、`testcase.rs`、`difftest/observe.rs` | 链接脚本和 S 态取指映射使用 `harness.reserved`，可重放内存来自 `regions`。两处共用 PTE 判定，读取配置中的非叶限制、Svnapot、Svpbmt、Svrsw60t59b 和 Svadu。R-XS-001 的叶 PPN 位宽可由平台声明，历史配置默认 36 位。 |
| STORE 的数据寄存器缺失时，汇编仍能生成，并会使用机器中的原有值 | `testcase/sample.rs::prepare` | 要求具体的 STORE 源寄存器和异常 LOAD 的原目的寄存器。只允许成功 STORE 的写后字节省略前态。校验样本终态类型、CSR 配置和可重放 PMP；汇编写入已校验的 `menvcfg`。 |
| 真 S 态正常执行后用 `ecall` 返回，判定会把 cause 9 当成被测指令的异常 | `difftest/observe.rs::observe_run` | 只有预期正常且 `mepc` 指向固定返回点时，才将 cause 9 还原为被测指令正常完成。独立 NEMU 的成功退出还须与预期 cause 一致。 |
| scheduler 默认并发会让多个 controller 争用同一节点；原候选只看独立取消位 | `fuzz/options.rs`、`fuzz/difftest.rs`、`difftest/host.rs` | scheduler 固定并发 1，本机仍可并发 4。原生执行接入主线统一停止信号。scheduler 先用 stop 文件请求清理，再核对执行确认和未决 attempt。本机 scheduler 直接使用主控完整日志，4090 用既有 fetch。 |
| scheduler 在排队阶段可确认取消，结果没有日志计数 | `difftest/host.rs` | 允许尚未启动、退出 130 且已确认的取消行，仍核对未决 attempt。测试覆盖未分配节点和已分配但未启动两种状态。 |
| 运行限时可能留下半条追踪；同时出现 L2TLB 框架错误和失败桩时可能报成语义分歧 | `difftest/native.rs`、`difftest/classify.rs`、`difftest/nemu_observer.c` | 只为可做语义判定的结果读取独立 NEMU 追踪。L2TLB 框架错误优先于失败桩。观察器在信号中断时重试 `waitpid`，并检查必需的 NEMU 符号。 |
| 用公共 `RiscvPte::ppn()` 替换原过滤掩码后，历史夹具中 6 条 R-XS-001 漏过滤 | `testcase/sample.rs::pte_ppn`、`difftest/observe.rs` | 公共工具的掩码只保留 40 位。重放从标准 PTE 的第 53 至 10 位取得完整 44 位 PPN。该修复限定在 testcase 与差分判断，主线调用方继续使用既有接口。 |

内存初始化继续使用代码窗内的地址和值表。启动代码在机器态循环写入样本地址，ELF 不在高物理地址布置初始化段。原候选探针在 `0x501e4000000` 的独立 ELF 数据段上遇到初始化超时。保留链接后的出口检查，失败出口与 GOOD 出口使用不同的退出值。

生产入口默认使用 Rust。本机执行失败有明确的基础设施结果。历史 Python worker 由调用方用 `--difftest-backend python` 显式选择。旧样本展示指令仅用于没有结构化指令的历史协议。结构化指令损坏当场报错。平台锁只核对描述的一致性，旧样本能否使用仍由模型认证决定。

## 保全与迁移

原工作树 `.worktree/isla-testcase-20261112` 的代码、夹具和文档已保存。原有 `codex-*.log`、`probe/` 和忽略的运行产物仍在原目录。原工作树没有随机填值改动。随机填值实现在独立的 `.worktree/isla-randfill-20261112`，其中还混有变异与反馈改动。这次移植以原 T3 工作树为边界，避免将那棵工作树的变更带入。基点已有的 `--witness-randomization` 随主线保留，它和独立工作树的随机填值导出入口是两个实现。原随机填值报告仍可作为其独立版本的证据。 [随机填值报告](../../.worktree/isla-randfill-20261112/agents/rust_testcase_20261112/report-codex-randfill.md)

| 内容 | 原候选提交 | 移植提交 |
| --- | --- | --- |
| 汇编与 ELF 构建 | `c6879838` | `e574d259` |
| 原生 emu 调度和三方判定 | `918b54bb` | `392920d9` |
| 测试与夹具 | `31694378` | `bd0a9c9f` |
| 历史实施报告 | `f2bd434b` | `e508f158` |
| 平台、前态与访存校验 | — | `cba3c242` |
| 三方判定与 scheduler 退出确认 | — | `e72afcf5` |
| 完整 PPN | — | `92a1f230` |
| 兼容未派发任务的取消结果 | — | `3d40c6e6` |

移植从 `a38c5e02` 跨过主线 407 个提交。代码冲突在 `difftest.rs`，保留 `CampaignCancellation` 对主线进程停止信号的复用，再接入 Rust 执行器。README、发现记录、结果与待办保有主线内容，同时收入原候选的历史记录。README 和命令文档明确标注已废弃的 PPN 偏好开关。工作树为 `.worktree/isla-testcase-port-20261128`。验证期间主线先到 `381ea4c4`，后到 `77c628e2`。后者与 T3 同时改了 README、命令说明和 `isarch_main.rs`，CLI 变更分别涉及合并配置和差分参数。用 `git merge-tree --write-tree 77c628e2 3d40c6e6` 预演，退出 0，树为 `5e9a726b`。保持受测分支的原基点，便于核对测试与构建。

## 验证

在移植工作树上运行，Rust 1.93.1、GCC 14.2.0、官方 Z3 `d6c9b4fbb`。release 链接到 `libz3.so.5.4`。本轮使用冻结的认证样本，直接复用它们的前后态；未重新生成 IR 或执行全量模型探索。

| 检查 | 结果 |
| --- | --- |
| `cargo fmt`、`cargo fmt --check`、`git diff --check 9b21fb84` | 通过 |
| `cargo test --locked --lib -j 16 fuzz:: -- --skip i128_to_i64 --nocapture` | 47 通过、0 失败、1 项实机测试默认忽略，随后显式运行。已知基点失败项 `i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 在 isla-lib，定向 fuzz 测试范围未覆盖它。 |
| `tests/testcase_fixtures/` | 20/20 语义金标准一致，20/20 ELF 编译与出口检查通过。另含真 S 态取指映射及非法出口反例。 |
| `tests/difftest_fixtures/` | 256/256 历史执行结果逐字段一致，198 份 agree、55 份 R-XS-001、3 份超时。8/8 历史取消结果一致。 |
| `cargo build --locked --release -j 16`、`isarch --help` | 通过，已有编译告警保留。 |

[定向测试日志][fuzz-tests] · [release 构建日志][release] · [CLI 帮助][cli]

修复前的测试复现了缺失 STORE 源寄存器和真 S 态退出 cause 误判。加入平台配置后，历史夹具又检出 6 份超宽 PPN 漏过滤。保留了失败记录，最终 55 份已知分歧全部恢复原分类。进程回收测试在共享机负载下曾超出原先的测试子进程启动窗口，已延长该用例的等待时间，取消、超时和进程回收断言均保留。 [初次失败日志][red] · [PPN 回归失败日志][green]

### 实机对照

取原交付实机结果的前 5 份输入，覆盖 Sv39 和 Sv48 的 LOAD、STORE，均使用 MPRV 入口。本机使用 `difftest-xiangshan/xiangshan/build/emu`，XiangShan `3f20ac89e`，原 clang、`EMU_THREADS=4` 构建。4090 使用同版的自带 glibc 运行包。观察器由本轮 C 源码重新编译，NEMU 使用既有库。每例 `-C 100000`、scheduler 预约 4 核、emu 限时 30 秒。

| 夹具 | 场景 | 三方 cause | 本机用时 | 4090 用时 |
| --- | --- | ---: | ---: | ---: |
| `016.json` | Sv39 LOAD | 5 / 5 / 5 | 13.514 秒 | 12.928 秒 |
| `030.json` | Sv39 STORE | 15 / 15 / 15 | 3.740 秒 | 11.072 秒 |
| `078.json` | Sv48 LOAD | 13 / 13 / 13 | 3.346 秒 | 9.612 秒 |
| `067.json` | Sv48 STORE | 15 / 15 / 15 | 2.818 秒 | 9.771 秒 |
| `001.json` | Sv39 LOAD | 13 / 13 / 13 | 3.344 秒 | 10.724 秒 |

本机通过 `cargo test --locked --lib -j 16 live_scheduler_local_and_4090_five_samples_match_original -- --ignored --nocapture` 运行 5 个单例 scheduler 任务，测试总计 157.99 秒。每次调用在 90 秒请求停止，最多等到 150 秒收尾。4090 的单例尝试先遇到节点锁，释放后又遇到主控启动时限。相关尝试均未启动 emu。4090 正式验收改为 `run_remote.py --node public-4090server --queue-depth 1 --timeout 30s --batch batch.json`，主控目录置于内存盘，串行派发同样 5 份输入。Fuzz 代码仍使用其单例 scheduler 调用。验收从节点取回完整日志和 NEMU 追踪，用移植版 Rust 分类和三方判定代码计算结果。

10 次执行的分类、agree、三方 cause、一致方向和 mismatch 字段同原候选。5 个本机主控和 4090 批次的入口及 controller 均退出 0，预约归零，未确认 attempt 为 0。批量主控退出与五个 job／attempt 的对应关系已保存在输出目录。 [本机逐例结果][local] · [4090 逐例结果][remote] · [批次退出证据][scheduler] · [原候选实机参照][original]

本轮实机范围是 5 个 MPRV 输入和两台节点。真 S 态修复由定向回归覆盖。未扩大规模，未运行全量 `make solve`。isarch 主线由并行会话推进，本任务仅在两条 T3 私有分支提交；`STATUS.md`、Sail 模型和共享调度配置留在各自工作区。

[fuzz-tests]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/verified-tests.log
[release]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/verified-release.log
[cli]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/cli-help.log
[red]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/red.log
[green]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/green.log
[local]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/live-results-public-Super-Server.json
[remote]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/batch-4090/verified-results.json
[scheduler]: ../../.worktree/isla-testcase-port-20261128/output/testcase-review-port/batch-4090/controller/
[original]: ../../.worktree/isla-testcase-20261112/probe/l2l3-scheduler/live-results.json

