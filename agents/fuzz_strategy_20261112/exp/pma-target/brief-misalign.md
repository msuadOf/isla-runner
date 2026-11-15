# 非对齐对齐香山：并入全符号主线（不单独分支）

先读 `.claude/skills/use-codex/SKILL.md`、`exp/pma-target/semantics.md`、`misalign-std-result.md`、`sc-order-result.md`、`isla/AGENTS.md`。中文，白话。

## 决定（用户 2026-11-15）
非对齐属于全符号主线，直接在主线上做，不另开分支；原子相关改动仍在 `feat/atomic-20261115`，不要依赖或混入它。

## 目标（先对标准，再对香山）
1. 普通 load/store：拆分前先按**原始访问**检查区域 `misaligned` 策略（Sail 现先拆分后查 PMA，区域策略看不到原访问）。
2. Svpbmt：PBMT=NC/IO 传到物理属性检查，对齐香山（NC→4/6，IO→5/7）。
3. 保持 `riscv64_xiangshan_fullsym.toml` 非对齐开启、设备段 access_fault。
4. 不改 LR/AMO（已与标准、香山一致）；SC 非对齐属原子分支，不在此做。
不改 Sail 已实现的标准行为；标准允许的多种合规行为里选香山的。

## 范围与流程
新工作树 `.worktree/misalign-20261115`（父仓库 master 起，含 sail-riscv、isla 子模块各自分支）；改 Sail 后需按 `specs/ir-workflow.md` 重新生成严格 IR（长任务走 scheduler 或后台，不超 2 分钟前台）。验证够用即可：非对齐 DRAM 成功、设备区 5/7、PBMT NC/IO 的 4/6 与 5/7，各 2~3 份样本 judge。不 push、不 merge；提交到分支，交付 `exp/pma-target/impl-misalign-result.md`（顶部白话结论，含未验证项）。

## 硬性规则（use-codex 规矩）
- 不得留下脱离会话的进程（nohup、setsid、&、自写排队/等待脚本）。长任务交给 scheduler 的 append_queue 提交，在本回合内轮询状态直到出结果、写入报告后才结束回合；确实等不了，在最终消息写明还有哪些进程在跑、结果写到哪。
- 节点往哪台派全交给 scheduler，不自己写调度逻辑。
- 输出放数据盘；git 写操作（提交到本任务分支除外）不做；单步 30 分钟无进展就停下汇报；汇报先结论后例子，白话。
