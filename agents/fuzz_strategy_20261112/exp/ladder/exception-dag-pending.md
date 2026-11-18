# 原待决记录（用户现已授权并实施）

2026-11-13后续用户已授权。schema3的Normal／SailException标签、双编码、旧schema拒绝及judge／corpus认证已实现，限定红绿测试通过；真实全符号验收待节点排队。以下保留原方案与当时未实施状态，现行结果见 [result.md](result.md) 后续追加节。

# 待决：全部原始位模式与 Sail 显式模型异常的 DAG 契约

## 已核实的问题

全符号 MODE、mstatus 和 Privilege 允许 Sail 明确拒绝的输入。4090 的合并／普通分叉两种运行均实际返回：

- `core/types.sail:78: Invalid privilege level or virtual mode`
- `core/types.sail:61: architecture(0b00) is invalid`
- 普通分叉另外观察到 `sys/vmem.sail:214: invalid translation mode in satp`、`sys/vmem.sail:209: RV128 not supported`。

这些是模型 `internal_error` 抛出的 Sail 异常，不是 SMT 超时、merge 拒绝或硬件页故障。`arbitrary` 只返回不能被消费的 Poison，并不提供合法架构后态。旧日志显示 current_exception=None 是诊断误读寄存器表；实际异常在 frame 的 lets，已修复并有红绿测试。

## 当前行为与边界

本轮保持全部符号、继续独立测完整探索成本，但保留 `unfinished-paths/errors` 与 partial。当前 ResidentPath/SamplePath 及 schema2 没有区分“正常指令后态”和“模型异常终态”的字段，Poison／错误只保留诊断与摘要，不能宣称缓存已覆盖全部输入。

不能通过恢复 mstatus SXL/UXL=10、去掉 satp 的非法 MODE、缩窄特权级、隐藏异常日志或把 Poison 当正常退休来签收；这些做法会改变用户要求或现有正确性口径。本轮未实施。

## 建议的可审查契约（尚未实施）

若全符号 DAG 要覆盖所有原始位模式，建议新增通用终态类型：`Normal { result }`、`SailException { exception, throw_location }`、`ExecutorError { kind, location }`，并分别记录：

1. `exploration_complete`：任务队列确已耗尽，无外限取消或丢失任务。
2. `normal_paths`／`model_exception_paths`／`executor_error_paths`：每类均保存其原始路径公式、前态和 merge 守卫。
3. corpus 导出仅消费正常且可接纳的输入；异常终态只作诊断或单独的输入类别，绝不当合法退休后态。
4. unknown_extern、内部不变量错误、求解失败仍是执行失败，不自动改为可忽略模型异常。
5. 增加缓存版本／兼容检查及读回枚举、完整 judge 的对应分类验证。

这属于缓存与 judge 的共同语义契约，需要用户或架构决定后再实施。所有状态分类依赖 Isla 通用的 Run/ExecError 与 Sail 异常字段，不匹配模型函数名，不改 Sail 行为，也不限制执行次数。
