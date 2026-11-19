# 构造子解包回退：弄清 "No possible value for constructor" 为什么出现，再决定怎么处理

## 背景（用户 2026-11-18 要求"去做"）
无 SMT 长测里，区域 `incompatible_state` 回退的绝大部分（LOAD 4528/4557、STORE 4870/4878 叶子）是"执行臂出错"，主要位置 `exceptionType_bits_forwards`／`exceptionType_to_str`（Sail `core/types.sail:265/299`，对应 IR 位置见 raw/region-util-20261118/source-map.json），原始日志对应 LOAD 801、STORE 952 条 `Type error: No possible value for constructor`（raw/nosmt-2h-20261118/source-distributions.md）。我对它的**假设**：defer／无 SMT 下不对分支可行性做检查，区域里不可行的 match 臂也被执行，那条臂假设"值是构造子 A"，却对一个已知是构造子 B 的值取 A 的载荷，于是报错并让整个区域作废；普通（非 defer）模式会先发现该臂不可行并剪掉。这只是假设，**必须用真实轨迹确认或推翻**。上一轮的"构造子检查延后"候选（`defer_ctor_checks`）在短测里没有走到解包位置，没有收益数据。

## 工作树
`.worktree/isla-ctor-unpack-20261118`，分支 `perf/ctor-unpack-20261118`（基于最新 isarch，含无 SMT 开关与内存修复，新配置结构）。只改此树。

## 步骤
1. **复现与取证（先只读，30 秒/1–2 分钟起）**：用无 SMT（`[execution_limits.solver] no_smt = true`，沿用 raw/nosmt-mem-20261118 的 LOAD 任务写法）短跑，开诊断，捕获几次真实的 "No possible value for constructor"：每次记录 IR 位置与 Sail 源码行、出错值的构造子、该臂的路径条件（它假设了什么）、值在进入该臂时实际是什么、同一条件下普通模式（非 defer、非 no_smt）是否会剪掉该臂。写一份最小复现（合成小 IR 或单元测试，参照 region_merge_tests.rs 写法）：if 条件符号、臂内解包与条件矛盾的构造子。
2. **判定**：假设成立与否；各出现位置里有几类（不可行臂解包 / 真的合不起来 / 其它）与占比。
3. **方案（有结论后才做，TDD）**：若假设成立，评估通用方案：不可行臂里遇到构造子解包不匹配时，不让整个区域作废，而是把该臂标成"需证不可行"的死臂并带到出口义务（已有死臂机制与 `defer_ctor_checks` 候选可参考，不得放宽任何检查，不得用自身成功条件当证明；Unknown 仍拒绝）。方案放 `[execution_limits.path_merge]` 下新开关（默认关），Isla 通用，不得含 RISC-V/模型名/函数名/位置特判；先 5 分钟无 SMT LOAD/STORE A/B：`incompatible_state` 数、区域成功率、终态/分钟、RSS。若假设不成立，如实报告真实原因，不做方案。
4. 报告：根因、证据、占比、方案与数据、风险；不合入。

## 规则
- 只改本工作树；防御性编程不写 fallback；中文；不用环境变量。
- 实验走 scheduler（本机优先；不指定 preston），本回合内轮询到结果再结束；不得 nohup/setsid/& 或自写排队脚本；带 `--continue-on-timeout --continue-on-error`；提交前写明程序限时与外限；其它 Codex 任务在跑，由 scheduler 调度，不自行改 -T；预算由小到大；不过度测试。
- 报告追加到 iter/result.md 新章节「构造子解包回退」，原始数据 raw/ctor-unpack-20261118/；先结论后证据，写清未验证项。
- 停止判据：单步 30 分钟无进展；RSS 撑爆。
- 术语：fuzzing 语境写 corpus / corpus entry。
