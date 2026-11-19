# 简报：Sail 符号写法还原分支在最新 isarch 上复验

## 背景
Sail-RISC-V 分支 `fix/sail-revert-symbolic-patterns-20261118`（`2edce019`，仓库 `sail-riscv/`）把此前为符号执行而改的六处写法（LOAD/STORE 共用一次泛型访存、LR/SC 泛型访存、AMO 在 execute 内用依赖宽度、STORE_FP 泛型切片、向量加密复用现有 SEW 守卫等）还原成泛型/上游写法，原则是不改 Sail 标准行为，也不为绕开 Isla 的能力缺口而改模型。上次结论（result.md "Sail 模型符号写法还原"一章）：IR 的 9 组定向样本逐字段一致，3 项原生单测通过；但在旧 Isla 上全符号 LOAD/STORE 60 秒短档仍退化，无 SMT 仍缺少所需具体值。当时建议"等有限域枚举合入后补无 SMT 复验"。有限域枚举（无隐式上限）及一系列合并能力改进现已合入 isla `isarch`，该复验一直没做。**这是用户要求推进的事项。**

## 任务
1. Sail 分支只读使用，不要在 `sail-riscv` 里改动、提交或移动该分支。基于 `specs/ir-workflow.md` 的流程，用 isla 当前 `isarch` 头的工具链，从 `2edce019` 生成还原版 IR（输出放数据盘，写明版本与生成命令；不要把 `.ir` 提交进 git）。
2. 工作树 `.worktree/isla-sail-revert-recheck-20261119`（分支 `exp/sail-revert-recheck-20261119`，基于 isla 当前 `isarch`），仅放脚本与记录。
3. 复验对照（本机 T32，全符号前态，同一二进制、同一 `-T`，原 IR 与还原版 IR 各一次）：LOAD 与 STORE 各 120 秒、5 分钟；记录区域根成功数、`translateAddr@13` 结束数、在途区域、RSS、拒绝分布（`union_payload`、`incompatible_state`、`state_effect` 等）、是否仍缺具体值（无 SMT 下的 `concrete_required` 一类）。配置沿用最近 LOAD 探针（无 SMT、有限域枚举开、延后调用效应检查开）。
4. 语义：对还原版 IR 做 PMP=2 judge（逐路径 450 秒以上）与既有签收对照；两份 IR 的定向样本在 `--check-samples` 下一致。
5. 结论写入 result.md 新章节：还原版相对原版在合并能力和耗时上的差异；是否还有"因为写法还原才暴露的 Isla 能力缺口"，列出缺口与对应拒绝原因；给出是否建议合入 Sail 分支的意见（决定权在用户，不合并）。

## 规矩
中文；本机运行，不用 scheduler，不用 flock；本机另有长跑任务，不要碰其进程与文件；Z3 用官方 5.4；git 写操作只在 isla 工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
