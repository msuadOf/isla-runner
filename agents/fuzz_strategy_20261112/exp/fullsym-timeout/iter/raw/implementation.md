# undo候选实现与验证边界

## 版本及文件

起点9b182bddc5eac4027ea9e239a12a821ce2d9296d，独立分支 `fix/fullsym-timeout-iter-undo-20261116`，工作树 `.worktree/isla-timeout-iter-undo`。源码只改该树 `isla-lib/src/smt.rs`、`isla-lib/src/smt/transaction.rs`，README同步内存统计说明。最终补丁见 `undo.patch`，不提交／合并／push。

## 实现

已有保存点／事件缓冲已经提供完整事务边界，不另建区域结果缓存或查询缓存。常量声明与定义复用 `insert_decl`；位向量定义与显式标记复用 `insert_sail_bitvector`。函数声明单一入口直接记日志，不额外封装。

全局 `binding_undo` 的每项持有旧常量绑定、旧函数声明，或新增位向量标记。新增符号用None，回滚时删除；旧符号用原值，回滚时恢复。每层保存点只记录日志起点，逆序撤销后截回起点。内层提交保留日志，父层仍可回滚；根提交清空日志并释放旧对象引用。

沿用Ast／FuncDecl原有引用计数，不保存无所有权的AST裸指针。模型缓存的保存／恢复与重定义失效条件不变；枚举全局注册、next_var不回退、臂断言包装、完整事件重放及smtperf性能图均保持原行为。区域预算仍8192。

## 统计

当前三张live表capacity仍计入；撤销向量capacity只计一次；逐层改报 `binding_undo_entries`。内层提交后，其条目归仍能回滚的父层。Z3对象内部占用仍不在Rust容器payload中，统计不是RSS。

不承诺所有输入都降低容器占用：回滚保留live表与撤销向量容量，单层大量新定义可能提高峰值保留。必须用完整配置短探针确认；热点约96%在SMT，也限制了该候选可影响的成本范围。

## TDD与有限验证

- `tests-red.log`：旧实现上资源增长回归失败，新增403008字节；同轮嵌套改绑回归通过。
- `tests-green.log`：候选两项新增回归通过；无改写前缀的两层新增容器payload≤16384字节，不是进程RSS测量。
- `tests-transaction.log`：首次并行过滤组，8过／28因历史SMT初始化依赖失败。保留失败，不修历史测试。
- `tests-transaction-serial.log`：同过滤组串行36/36通过，包含新增两项；初始化先于旧测试，覆盖提交／回滚、旧符号改绑、嵌套死臂、模型缓存、属性、事件及枚举。
- `tests-memory-savepoints.log`：1/1通过，不额外执行SMT查询。
- `tests-region-budget.log`：1/1通过，既有低预算／拒绝位置差分。
- 最终fmt、diff检查、release与help均退出0；release295.22秒，保留编译警告。

完整命令、耗时、退出码见 `validation-summary.json`；构建环境使用官方Z3 d6c9b4fbb的lib目录，目标目录独立为 `.worktree/isla-timeout-iter-undo/target-iter-undo`。首次冷编译缓存已移入同树 `target-iter-undo-cold`，没有留在根目录，也不影响其他工作树。

本轮尚未用该候选做完整模型judge或全符号性能接纳；定向单测不替代六份judge与120分钟长跑。
