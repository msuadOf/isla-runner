# 只读核查：satp 保留值终态为何进 DAG；NA4 在 grain=10 下写不进去是否为建模/配置问题

只读调查：不改源码/配置/模型，不跑 cargo build，不提交 scheduler 任务；只允许新建本报告文件（路径见末尾）。预计 40 分钟内完成。不留脱离进程，中文，先结论后证据，写明未验证项。

## 用户的原则（原话要点，必须作为判据）
手册明确规定的行为都要用 Sail 描述出来：
1. 正常行为（含地址翻译、能正常退休的指令行为）都要有。
2. 允许出现的异常（页表错误、非页表异常、保存异常等）都是正常行为，要体现。
3. 对保留值：手册明确规定为非法指令的，应表现为非法指令；手册说未定义（可能被触发但不保证行为）的，应去掉，用 assert 处理（即该前态不属于被测域，被过滤）。

## 问题 A：satp 保留值（MODE=1/2）终态
背景：PMP 条目数 0/2/4 诊断（raw/pmp-small-count-20261117/，result.md "PMP 条目数 0/2/4 诊断"）的部分 DAG 里有 4 份样本终态为 `Error_internal_error: sys/vmem.sail:214: invalid translation mode in satp`，SATP.MODE 为 1 或 2。Sail 来源：`sail-riscv/model/sys/vmem.sail:200-215`（None 分支 internal_error，注释称不会发生）；写入端 `vmem.sail:183`（write_CSR 经 legalize_satp）。
要查清（每条给文件:行号/命令证据）：
1. 这 4 份样本在哪些任务/文件里，路径是什么（clause、条目数、基线或候选二进制）；终态是怎样产生的：Sail 的 internal_error 是被 isarch 当作"模型异常终态"保留进 DAG 的吗？对比：普通模式（非区域合并）与区域合并两条路径对 internal_error/assert 失败/ExecError 的处理差异（isarch/exec.rs、isarch_main.rs、isla-lib executor 相关行号）。乐观断言的失败路径被丢弃（exec.rs 约 2777），internal_error 走什么路径？
2. 手册（特权架构，satp MODE 是 WARL，写入不支持的 MODE 时整个写入无效）对 satp 保留值的规定：对照 sail-riscv 的 `legalize_satp`、`satpMode_of_bits`（vmem.sail）与 XiangShan 的实现（difftest-xiangshan 下 CSR satp 相关 Scala：写入时怎么处理不支持的 MODE；注意 XiangShan 只支持 Sv39 一类，MODE=0/8）。按用户原则它属于哪一类（非法指令/未定义→assert/其他）。
3. 其它同类"全符号前态绕过写入端合法化、模型内部用 internal_error 或 assert 兜底"的位置：全模型里 grep `internal_error`、`assert(`、`unreachable`，列出可能被全符号前态触发的（按 CSR/寄存器字段分组，只列出与 LOAD/STORE 路径相关的，不求穷尽）。
4. 给出最小修正方案（只描述，不实施）：让这类终态在 isarch 里被过滤/丢弃，须通用（不得含 RISC-V/模型名/函数名/位置特判）。例如把"模型 internal_error 终态"按配置视为与断言失败同类（可配置）。说明利弊与是否影响其他 clause。

## 问题 B：NA4 在 grain=10 时写不进去
用户认为香山支持 NA4，质疑 Sail 在 grain=10 时写不进 NA4 是建模/配置问题。已核实：香山 PMParameters.scala:35 PlatformGrain=12、PMPOffBits=2 → G=10；Sail 配置 sys_pmp_grain=10；pmpWriteCfg（sail-riscv/model/pmp/pmp_regs.sail:99-132）在 grain≠0 时把 NA4 写成 OFF。
要查清：
1. 特权架构手册对 NA4 的规定：G≥1 时 NA4 不可选（写入 A=NA4 的行为属 WARL，具体是保留/忽略/OFF？），与 Sail 的做法是否一致。
2. 香山 PMP.scala（backend/fu/PMP.scala，约 :33、:108 及 CSR 写入处）对 NA4 与 grain 的实际处理：硬件在 G=10 时写入 A=NA4 会变成什么？读回什么？匹配时如何？与 Sail 一致吗？
3. 若香山和 Sail 行为一致（G≥1 时 NA4 不可写），则这不是建模问题，写出证据；若不一致，列出差异的位置和影响（哪个模型要改，是否属于"Sail 缺失的标准行为"）。
4. emu 构建是否有覆盖 PlatformGrain 的参数（difftest-xiangshan 的构建配置/Makefile/Config），给出命令证据；之前"未验证"的项。

## 规则
- 不改任何现有文件；报告写入 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/reserved-values-audit.md（新文件）。
- 术语：fuzzing 语境写 corpus / corpus entry。
- 汇报：先结论（A、B 各自一句话），再证据，再未验证项。
