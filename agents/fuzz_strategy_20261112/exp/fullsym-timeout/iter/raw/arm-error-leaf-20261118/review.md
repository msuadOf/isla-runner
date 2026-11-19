# 臂内执行错误叶子：本次增量审查

结论：错误终态与正常终态、Sail 异常已分开；judge 对错误叶子先判守卫，UNSAT 忽略，SAT 报错，Unknown 保留求解失败，不增加接纳计数。发现四处实际问题，其中两处由本次审查直接修复，两处交主 agent 同轮修复。兄弟臂寄存器事件的隔离仍需主 agent 在冻结前处理；该项完成前不签整体语义通过。

范围仅为 `fc7cc763` 到分支 `perf/arm-error-leaf-20261118` 的未提交候选增量。本审查主要检查 `src/isarch/`、samples、cache、resident，核心区域与事务文件只读并反馈。未审历史改动，未提交、未合入。

## 已直接修复

1. 新增的缓存 resident 恢复分支原本无法从 CLI 到达：`SampleOptions::validate()` 仍禁止所有缓存选项与 resident 并用。现允许缓存读回配合 resident，继续拒绝缓存写出配合 resident；补充 `resident_allows_cache_read_but_rejects_cache_write` 定向测试。此选择复用已有恢复分支，不扩展输出组合。
2. 失败叶子的 collector 原本提前返回，普通 `--check-samples` 完全不检查错误叶子。现 checker 存在时也构造错误路径，以显式启用 SMT 的独立 Context 重放该叶子的 checkpoint 后调用既有检查器。UNSAT 不接纳，SAT 报真实错误；禁止进入具体化回调。无 SMT 的普通正常叶子仍沿用既有检查能力，本轮未另建第二套 judge。

上述代码已对指定的两个 isarch 文件执行 `rustfmt --edition 2021 --config skip_children=true`，`git diff --check` 无输出。Cargo 验证由主 agent 统一运行，本审查未重复启动 Cargo。

## 已反馈并由主 agent 修复

1. 错误叶子与继续执行帧共享路径签名，缓存验证器会因签名重复 panic。主 agent 已在顶层发布时复用 `record_fork`、`advance_path_signature` 分配失败与继续前沿的不同签名。
2. 事务快照只保存事件及活动守卫，错误帧尚未拥有本层合并记录；另一臂的内存读取因此缺少活动守卫。主 agent 已增加 `arm_error_memory_guards`，按快照内访存顺序补充未发布事务的读取守卫，并由 `samples::path` 合入。

## 冻结前仍需处理的具体风险

`samples::path` 从整个 trace 顺序收集寄存器前态，用 `written` 集合排除写后读。失败快照含已执行兄弟臂的非 SMT 事件：若 then 臂先写懒初始化寄存器 r，else 失败臂读取 r，then 的 `WriteReg(r)` 会使 else 的原始值被误认为写后读，导致前态漏绑定；无关兄弟 `ReadReg` 也可能要求多余输入。这与内存守卫问题同源，但仅补 memory_guards 不会修复寄存器输入。

建议在失败快照构建时，把其事件守卫与完整活动到达守卫合取；结构恒假的非 SMT 事件直接移除，保留 SMT 定义与断言，并同步调整访存编号。对不能结构确定的记录不能按死事件删除。主 agent 已收到此问题及最小合成用例方向。

## 原则与关键边界核对

- 新增区域错误处理共用 `retain_arm_error`；没有新增按 `no_smt` 分成两套的合并/事件流程。模式区别集中在判定/认证接口，以及 DAG/摘要认证标记和真正 judge 的 Context 设置，符合追加原则。
- `arm_error_reachability` 先走已有 `structural_bool`。结构 false 调用既有死臂提交；未确定的错误先保存完整快照，再登记 `defer_assertion(false)`，随后撤去错误臂非 SMT 足迹及恢复周期。死亡义务在正常域排除条件产生前冻结，避免由自身排除条件证明自己不可达。
- 有 SMT 的根出口只在义务 UNSAT 且正常域出口检查通过后提交；义务 SAT/Unknown 走拒绝。子区域产生的失败任务由每层 `ArmErrorSink` 暂存，祖先拒绝不向外发布；未见新增提前发布路径。
- `Terminal::ExecutionError` 单独序列化；缓存 `execution_error_paths` 从 `normal_paths` 中扣除，且必须保留 uncertified。旧缓存缺少此计数字段可按零读取；旧终态枚举判别顺序保持，新增变体位于末尾。
- 样本具体化入口拒绝错误终态；快档 facts 对错误终态全为 false，classify 强制回到完整 judge。错误叶子的 SAT 不能通过快档成为正常样本。
- 普通缓存加载仍拒绝未认证候选，只有显式 judge 恢复入口允许读取；不以文件或二进制哈希作为语义有效性门槛。

## 验证状态

本审查完成代码阅读与格式检查，直接修复含一个配置组合测试。主 agent 的 Cargo 结果、运行实验与最终风险关闭记录由主报告统一补齐。未以源码审查代替实际 PMP 两输入 judge，也未声明完整 DAG、全域或长期性能通过。

## 主侧关闭记录

兄弟寄存器风险已修：形成失败快照前将非 SMT 事件的保存守卫与完整到达守卫合取，可确定互斥事件从该失败快照移除，访存编号按保留事件重算；无法确定的守卫/SMT关系保持。已加兄弟写不可遮蔽失败臂读取的合成回归。首轮真实运行另发现 Fork 元数据不变量，v2 走现有分叉接口；新增外层继续域回滚后保持早先错误的证明。对未能结构分离的复杂寄存器事件、真实模型全域以及超长窗口只列待验。
