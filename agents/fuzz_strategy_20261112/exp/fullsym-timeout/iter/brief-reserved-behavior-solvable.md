# 查清：保留 reserved_behavior 终态，前态能否求出、后态能否求出、能否得到合法可构造的 testcase

## 背景
Sail 模型里 `reserved_behavior(msg)`（`sail-riscv/model/prelude/errors.sail:22-24`，`throw Error_reserved_behavior`）共 9 处调用（`grep -rn 'reserved_behavior(' sail-riscv/model --include=*.sail`），例如：fext_insts.sail:58（动态舍入 fcsr.FRM 保留值，另有配置 Fcsr_RM_Illegal 变成非法指令）、pmp_regs.sail:111（pmpcfg R=0,W=1，另有 PMP_ClearPermissions）、sys_regs.sail:389（xenvcfg.CBIE=0b10）、sys_regs.sail:472（xtvec MODE 保留）、dext_insts.sail:224（RV32Zdinx 奇数寄存器）、zaamo_insts.sail:36（AMOCAS 奇数寄存器）等。
isarch 现状（isla/src/isarch/exec.rs:1926-1941、2025-2044）：带异常状态的完成路径会存成 `SailException` 终态进 DAG/样本，而 `ExecError::AssertionFailure` 路径被丢弃（exec.rs:2778）。
用户的原则：手册明确规定为非法指令的保留行为，应表现为非法指令（可被差分测试发现硬件漏检）；手册说未定义的，去掉并用 assert 处理。现在要弄清：**如果保留 reserved_behavior 终态，能不能产出可用的 testcase**。

## 要查清（每项给文件:行号/命令证据）
对 9 处调用逐处回答，表格呈现：
1. **手册规定**：该保留行为在特权/非特权手册里是非法指令、WARL（合法化）、还是未定义/UNSPECIFIED？给手册提交号与行号（官方 riscv-isa-manual，只读取，不下载进工作区）；香山对该情形的实际行为（difftest-xiangshan 源码，行号）。
2. **模型配置**：该处是否由 platform_config 选项控制（如 Fcsr_RM_Fatal/Fcsr_RM_Illegal、PMP_Fatal/PMP_ClearPermissions、Xtvec_Fatal 等）；当前基础配置（isla/configs/riscv64_xiangshan_fullsym.toml 与模型配置）取的是哪个选项？选另一个选项会怎样？
3. **前态能否求出**：该终态路径的路径条件是否可满足？能否从已有产物里找到该终态的具体前态见证（样本 jsonl/paths.json），或在小实验里求出？注意"前态可满足"还要区分：该前态是否是真实机器可达的合法状态（经 CSR 写入/指令构造得到），还是只有全符号前态才可能出现。
4. **后态能否求出**：`SailException` 终态的"后态"是什么——寄存器/内存状态是抛出时刻的中间状态？返回值槽是什么（Poison 被异常值替换，exec.rs:1926-1941）？样本里 post 字段是否有定义？这个后态能否和 DUT（香山 emu）/NEMU 比较？Sail 在 fatal 终止时对应的"期望行为"是什么？
5. **能否构造 testcase**：对每处判断三种情况：（a）手册规定非法指令 → 期望 DUT 触发非法指令异常，该终态是否带有足以生成这个期望的后态（还是模型直接 fatal，没有异常后态）；（b）WARL → 应该合法化后继续，模型选 Fatal 时就没有后态；（c）未定义 → 无期望值，不能作为 testcase。给出能否由现有 Rust testcase 生成链（isla/src/isarch/fuzz/ 与 testcase 汇编生成）构造出可执行 testcase 的结论和依据。
6. **小实验（可选，需要时才做）**：挑 1–2 处最可能被 LOAD/STORE/FP 路径触发的（如 FRM 保留值+FP 指令 clause），用 scheduler 提交 30 秒起步的 isarch 小实验，取得终态样本，确认前态/后态字段。预算：程序 30 秒/外限 1 分钟起，不够再 2 分钟；T32；`nodes:["public-4090server"]`；不指定 preston；每次提交前写明程序限时与外限。不为此改源码/配置/模型。
7. **结论与建议**：对每处给出：保留（改配置成非法指令，使其有后态）/ 去掉（改成 assert）/ 合法化（WARL）；说明是否需要改 Sail 模型、改配置、或不需要改动。

## 规则
- 只读调查：不改源码、配置、模型，不 git 提交；只新建报告文件。不跑 cargo build；如需运行，使用现有冻结二进制，经 scheduler。
- 不留脱离进程；小实验在本回合内轮询 scheduler 直到出结果、写入报告才结束回合；不得 nohup/setsid/&。
- 报告写入 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/reserved-behavior-solvable.md（新文件）；中文；先结论（逐处一句话），再表格和证据，再未验证项；不过度测试。
- 术语：fuzzing 语境写 corpus / corpus entry。
