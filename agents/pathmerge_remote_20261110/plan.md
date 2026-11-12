# 三节点 path merge 实测计划

目标：347 个 clause 在 2h 内 finished 或有语义依据的 not-applicable；不加 execution limit 或 workaround。

范围：scheduler 通用命令入口、结果摘要／日志／资源保护；独立 Isla 集成树与 Sail-RISC-V 模型树；实测目录及项目 remote-run skill。主子模块工作区保留，Git 写操作由 Claude 负责，仅执行用户显式授权的模型 worktree 创建。

步骤：先保留并核对已有改动和第 12 轮证据，恢复模型；TDD 实现 scheduler 通用入口；三节点 C_ADD 验收 Z3/loader/IR；核查 AMO 1424→1336；代表样本语义回归；只派尚未确认项，发现问题全停、修复、重编后续跑。

验证：scheduler 全套原 86 项及新增测试；cargo fmt、isla-lib／顶层测试不得新增失败；远端真实短 clause；每 5 分钟检查快照。/data1 低于 80GiB 或本实测缓存总量超过 150GiB 停止派发。

热点：scheduler/native/{inputs,controller,worker,local}.py、scheduler/scripts/run_remote.py、integration-run-20261110/driver.py；模型和 Isla 热点按实测诊断决定。

未决：AMO 数量变化的语义来源，V 浮点运行期合并瓶颈，CPOP/CPOPW 性能。连续三次修复无效或两小时无进展则记录卡点并交还决定。


## 2026-11-11 独占交接与现行阶段

旧会话停止，当前IR历史复验121/121完成。三节点通用入口、惰性工具解析及短／代表回归已经验收；不再等待其他会话。当前按剩余226项推进，先计数、访存和标量，再V。资源静态扣除8/2/12，实际规则容许4+1+1个T32。

数量变化按全旧具体行为成员检查判断，自动流程已接入驱动。模型类型非法旧项必须保存来源和类型依据，不能用数量变化直接宣告语义缺失，也不能跳过合法失败样本。未决集中CPOP/CPOPW性能、LOAD_FP完整完成、V运行期合并瓶颈。现行脚本／证据／下一步见status和实测rounds，不覆盖历史记录。

## 2026-11-11 第31轮阶段修订

前述LOAD_FP／CPOP/CPOPW已实机完成，历史121项成员复验全部完成；当前215/347。MUL嵌套部分映射、CPOP有界计数、同长度向量逐元素严格合并已各自通过TDD、完整测试及7项／29旧行为回归。IR保持round2不变。第31轮继续132未确认项，MASKTYPEI主要拒绝已消失但整条尚未确认；重点是V与双精度求解／RSS／合并趋势。具体入口与证据以status.md及实测rounds为准，前面的未决列表仅描述原计划阶段。
