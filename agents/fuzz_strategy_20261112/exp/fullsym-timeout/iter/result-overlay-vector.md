# 符号下标向量的写日志实验

基线为 Isla `4a98d3cecea996abc680cdb16e31c5007211cb03`。在 64 个相同整数槽的独立夹具中，旧实现做一次符号读产生 63 个 `DefineConst`，连续写产生 256 个，两臂汇合产生 64 个，汇合后读取又产生 126 个。独立公式验证了所有范围内的读写下标和两种守卫取值。旧实现通过语义检查，在要求均匀读零定义的断言处如期失败。[基线日志][red]

## 原语、汇合及出口

用 64 槽整数向量做一条公共符号写，再对左右臂分别做具体写和符号写。严格汇合后用符号下标读取。四阶段的定义数从 `[63, 256, 64, 126]` 降到 `[0, 0, 1, 5]`，共 509 → 6，降幅 84.8 倍。夹具将实际 SMT 事件交给独立 Z3 进程，范围前提为 SAT，候选与逐输入预期不相等为 UNSAT。非均匀向量的 40 次写入覆盖第 33 项触发的折叠。另有嵌套符号读取、不同位宽下标和不兼容载荷的回归。[严格基线][red-strict] · [候选夹具][cost] · [测试源码][union]

普通向量第一次遇到可合并的符号写时保存共享基值和按时间排序的日志。读取优先匹配最近的写，未命中再查基值。非均匀基值仍按原槽选取，已判定均匀的基值只查一个槽。两臂共用相同基值时，合并保留日志的公共前缀，把各臂条件加到不同的后缀。超过 32 项时逐槽求出等价值。不同基值及不兼容载荷沿用旧的严格合并或下标重试语义。[核心实现][core]

第一版候选的 LOAD 短窗从 7,559 降到 3,238，约 2.33 倍。这里已补计严格区域汇合的 22 个定义。3,200 个定义延后到了稠密展开，其中五份寄存器写产生 2,944 个，两次读取足迹产生 256 个。把出口漏掉会错误地报告已超过 10 倍。该窗口仅在 `lookup_TLB` 的符号读及 `add_to_TLB` 的符号写观察到 64 槽向量；旧基值首轮只有一种槽值，后续各槽的符号定义不同。这个来源结果仅适用于本次 LD／SD 窗口。[补计后的探针][events] · [旧实现同窗][baseline-window]

位置探针把五次写进一步分开。一次正常区域发布用 128 个定义，其余四次各用 704 个，调用来自 `advance_arm` 在错误叶认证之前生成快照。四份写日志按值两两相同，但位于四个不同的逻辑臂。后一份生成时，前一错误叶的 704 个定义已经回滚。在这里直接复用上一个错误叶的符号编号会引用已不存在的定义。[逐次身份与作用域记录][identity]

## 测量口径

- 正式测试使用本机 `-T 64` 和冻结的 RV64D IR。全配置 LOAD 和 STORE 各运行 600 秒，外限 645 秒。旧版 LOAD 成功根 31、拒绝根 7，STORE 成功根 22、拒绝根 4。两场均触及收尾外限，没有发布 manifest。计数来自已写入日志的根记录。[基线 LOAD][bl] · [基线 STORE][bs]
- 短窗为程序 90 秒、外限 115 秒。固定 Sv39、U/S 和单条 LD 或 SD，PMP 条目和可用条目均为 0，关闭平台 PMP。附加的 `ztranslate@5` 探针分别检查命中与未命中条件，记录两个原生查询的耗时之和。长窗使用原场景。[运行脚本][runner]
- 采用通用写日志以保存标量、结构体和各构造子的原有载荷。阈值折叠会恢复普通向量，后续写入可重新开始记录。此次未引入 SMT 数组，结构体和带标签联合通过现有的字段和构造子选择语义处理。

[red]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/validation/red-run.log
[bl]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/probe/baseline-long-LOAD/
[bs]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/probe/baseline-long-STORE/
[runner]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/probe/run.py

[red-strict]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/validation/red-strict.log
[cost]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/validation/cost-final.log
[union]: ../../../../../.worktree/isla-overlay-vector-20261125/isla-lib/src/executor/tests/union_vector_tests.rs
[core]: ../../../../../.worktree/isla-overlay-vector-20261125/isla-lib/src/primop_util/overlay_vector.rs
[events]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/probe/events-short-LOAD/window.json
[baseline-window]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/probe/baseline90-short-LOAD/window.json

[identity]: ../../../../../.worktree/isla-overlay-vector-20261125/artifacts/probe/identity-short-LOAD/raw.log
