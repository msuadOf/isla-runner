# 反馈引导 fuzz 消融：执行计划

目标：依照 [brief.md](brief.md)，比较 B0、B1、B2、T 对留出信号覆盖与 R-XS-001 检出的作用。每臂每子句 2000 个 mutant，至少两个随机初值；没有完整数据时不判断哪臂更好。

## 范围与边界

- 起点为根仓 master `cef87a61`、Isla `4c3557c4`。独立工作树为 `.worktree/isla-ablation-20261114`；构建目标目录须单独设置，未提交、不合并。
- 唯一生产开发面为 `src/isarch/fuzz/`。前置任务在其他工作树的未提交实现先只读核对，不整体覆盖或迁入历史分支。
- 只使用第3d块 3c LOAD／STORE 双格式缓存；不固定 x1、satp 等，不修改原缓存、IR、Sail 模型或标准行为。
- 不动 T1、genmerge／timing 工作树、scheduler 实现、emu 或其他会话内容；长任务只向现有 daemon 追加，等待其结果。
- 原始及处理后证据在本目录 `raw/`；现有工作区修改全部保留。

## 热点文件

- `isla/src/isarch/fuzz/{campaign,feedback,classifier,corpus,options,difftest}.rs`。
- 既有独立候选的 `value_features.rs`、Rust testcase／差分执行模块及其测试。
- `exp/fullsym-diag/impl-3d-evidence/` 的 provenance、manifest、有限导出与 judge 结果。
- `exp/perturb/counter-response.csv` 与计数器源码语义记录。

## 步骤

1. **前置审计**：核对缓存来源与完整性、前置候选实际完成状态、Sail／NEMU 非对齐设置、全符号输入与 Rust testcase／DUT 可恢复前态是否相容。涉及输入范围或平台方案变更时，遵照 brief 停止，交付具体选项与推荐；不自行过滤类或修改样本。
2. **初始 corpus**：前置问题解决后，从原缓存用 Rust 导出，每个可达守卫类一个 corpus entry。核对 `path_cap` 没有截断类集合，给足 scheduler 外限，记录加载／导出／judge 分段时间并用 `--check-samples` 认证。
3. **实现分块**：整合已完成的原生 Rust 反馈；增加 PERF 读取及纯脉冲签名／留出评估；增加 entry 评分与 k 个 A/B 连发、等维随机对照。每块先写相关失败测试，修后仅跑相关测试和 fmt，记录简短结果。
4. **冻结实验定义**：T 从已响应的 LSU／DCache／Sbuffer 等纯脉冲候选选择；评估信号来自不同源，排除反馈集合；B2 维度等于 T。固定随机初值、初始 corpus、平台、emu 和预算。
5. **正式运行**：四臂 × LOAD／STORE × 两随机初值，共 16 组、32000 个 mutant；修复版执行，未修版测已知问题。所有长任务经 scheduler，单机执行一次，不抢 T1，不留脱离进程。
6. **结果与审阅**：记录曲线、首次检出、独立确认分歧、corpus 增长和两初值方差；复核本轮改动有无致命问题，同步摘要，交付未提交结果。

## 验证与未决问题

验证按前置审计、代码完成、真实运行分开记录；旧任务 PASS 不移作本轮 PASS。若在步骤1停止，不启动耗时导出或实现四臂，也不把历史60／66份前缀当完整 corpus。

首先要查明：全符号缓存里的指令宽度、分页模式、特权级和 CSR 状态是否都能在当前 XiangShan／NEMU 上恢复；非对齐开关是否与冻结缓存语义冲突；Rust 前置改动能否在允许目录内复用。具体证据与裁决入口见 [status.md](status.md)。
