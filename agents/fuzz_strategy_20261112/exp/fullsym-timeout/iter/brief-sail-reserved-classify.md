# Sail 模型分级修改：保留值/保留行为/WARL 缺口（新工作树，不重生成 IR）

## 目标与原因（用户 2026-11-17 决定）
用户原则：**手册明确规定的行为都用 Sail 描述；保留值——手册明确为非法指令的表现为非法指令；手册说未定义的去掉并用 assert 处理；WARL 写入保留值要合法化且与标准一致。** 现在模型里 `internal_error`/`reserved_behavior` 混用，分类不鲜明，不利于符号执行。要在**新开的 Sail 工作树**里对这些内容分级修改，让分类鲜明。

输入（必读，别重新调查）：[reserved-values-audit.md](reserved-values-audit.md)、[reserved-behavior-solvable.md](reserved-behavior-solvable.md)（逐处手册规定、香山行为、结论与已确认的 WARL 差异）。

## 工作树
`.worktree/sail-reserved-classify-20261117`，分支 `fix/sail-reserved-classify-20261117`，基于 `sail-riscv@bddb0d29`（已建好，是 sail-riscv 子仓库的工作树）。**不要碰** `sail-riscv/` 主检出、`isla/`、其它工作树、IR 生成产物（不重新生成 IR，不替换任何冻结输入）。

## 分两步
### 第一步（必须做）：定稿分类清单
对下列每一处，写表（文件:行号｜当前写法｜手册规定（提交号+行号，沿用报告里的引用）｜应属哪一级｜改法）。分级定义：
- **A 非法指令**：手册明确规定为非法指令（或香山平台选择并有手册依据）→ 模型应抛 `Illegal_Instruction` 类的架构异常（可被差分测试发现硬件漏检），不是 `internal_error`/`reserved_behavior`。
- **B 未定义/不可达前态**：手册说未定义，或只有绕过写入端的前态才可达 → 用 `assert` 表达"该前态不属于被测域"（乐观断言失败路径被 isarch 丢弃）。
- **C WARL 合法化**：写入端合法化（保持旧值/清零/忽略），与手册一致。
- **D 真缺陷/未实现**：保留 `not_implemented` 并说明。
覆盖：`reserved_behavior` 6 处调用；LOAD/STORE 相关 `internal_error`（报告 A4 清单：satp.MODE `sys/vmem.sail:205,209,214`、misa.MXL/mstatus.SXL/UXL `core/types.sail:57-61`、MPP `core/types.sail:72-78`、cur_privilege 虚拟态、mtvec/stvec.MODE `exceptions/sys_exceptions.sail:19-31`、pmpcfg.A、TLB PTE 回写等）。

### 第二步：实现下面这些**明确无争议**的修改（其余只出清单，不改）
1. `sys/vmem.sail:214` satp 保留 MODE 的 `internal_error` → B 级（用 assert 表达前态域外；注释写清手册依据：写入不支持的 MODE 整次无效，保留值读不出来）。保持 `legalize_satp`（`core/sys_regs.sail:746`）原样。
2. `medeleg` 位 16：`legalize_medeleg`（`core/interrupt_regs.sail:89-91`）补屏蔽位 16（手册 machine.adoc 1316-1320 要求位 11、16 只读零）。
3. `mstatus.SPELP`（`core/sys_regs.sail:213,223`）：无 S 扩展时只读零。
4. 无 F 且无 S 的配置下 FS 的写入（报告第 238 行附近）：若修改点清晰且小则改，否则只列清单。
其余分级修改若改动面大（例如把 `reserved_behavior` 的 6 处改成 A/B 级），**只出清单并写明建议改法和影响**，不实施，等用户确认。

## 验证
- 先写/确认测试：能在仓库现有 Sail 测试体系里加最小测试就加（沿用已有测试目录/写法）；不能就写清验证方式。
- 必须通过 Sail 类型检查/编译（沿用仓库现有构建方式，在工作树内构建，输出放工作树的 build 目录或数据盘，不污染主检出；构建并行度合理，不占满机器）。
- 不跑 isarch、不重生成 IR；IR 重生成留给后续单独任务。

## 规则
- 只改自己的工作树；git 写操作由 Claude 做，你不提交不 push；不改 Sail 标准行为（不动已实现的标准行为；Sail 缺失的标准行为按标准补上；有配置选项的按香山取值）。
- 中文；术语 corpus / corpus entry；不过度测试，到停止点就停。
- 结果写到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/sail-reserved-classify.md（新文件）：先结论，再分类表，再改动 diff 摘要（文件:行号）与验证，再未验证项与待用户确认项。
