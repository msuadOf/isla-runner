# 普通非对齐访问实施计划

2026-11-15，任务为主工作区 `brief-misalign.md`。在已准备的 `.worktree/misalign-20261115` 实施，根仓起点 `30f1c50e`、Sail `12ce9bba`、Isla `56bae3f2`，三个仓均使用 `feat/misalign-20261115`。主工作区既有改动保留；不依赖原子分支，不合并、不推送。

## 目标与范围

普通 load/store 拆分前检查原始访问的区域非对齐策略；从页表遍历与 TLB 传递 PBMT，NC 选择 4/6、IO 选择 5/7。保持现有 `translateAddr` 接口供其他访问使用，不改 LR/AMO/SC、reservation、Rust fuzz 或平台权限。

热点文件为 Sail `model/sys/mem.sail`、`vmem.sail`、`vmem_utils.sail`；新增模型测试。Isla 仅在验收确有需要时改测试或入口，不预设生产代码变动。

## 步骤与验证

1. 先添加模型回归并确认旧实现缺口。
2. 实现原始访问检查与 PBMT 传播；核对跨页、TLB、权限与错误虚拟地址。
3. 严格检查并通过 scheduler append_queue 生成新 V128 SYMBOLIC IR，记录来源。
4. DRAM 成功、设备 5/7、PBMT NC 4/6、IO 5/7，各 load/store 取 2–3 份新样本并 judge。定向配置只是验收夹具，不替换全符号主配置。
5. 只审本次增量、提交任务分支，写 `impl-misalign-result.md` 并同步状态。

实施与验证分开记录；未完成的检查不写 PASS。长任务由既有 scheduler 决定节点；本回合持续轮询，不留脱离会话的任务。单步 30 分钟无进展停止汇报。

## 本轮收尾

上述五步已完成，实施与限定验收见[报告](impl-misalign-result.md)。新增 Rust 定向夹具和具名翻译结构；30/30 judge、区域策略单测通过。未验证范围单列，任务分支已提交，不合并、不推送。
