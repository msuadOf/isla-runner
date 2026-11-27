# LOAD 符号长度具体化的重复调用实测

**结论**　1,800 秒 LOAD 窗口中，按同一有限域索引内的 `(sym, site, 世代)` 估计，负缓存可省 **0／129 次入口调用（0.00%）**，暂不值得为这个键实现负缓存。

## 实测

| LOAD 窗口 | 调用范围 | 总调用 | 延后早退 | 其中域为 `Bounded` | 到达认证检查 | 不同键 | 可省调用上界（总调用减不同键） | 纯早退键的候选命中 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 秒 | 全部入口 | 100 | 39 | 37 | 5 | 100 | 0 | 0（0.00%） |
| 600 秒 | `sym_bits::concrete_length` | 40 | 18 | 16 | 0 | 40 | 0 | 0（0.00%） |
| 600 秒 | `read_mem_byte_count` | 32 | 12 | 12 | 0 | 32 | 0 | 0（0.00%） |
| 1,800 秒 | 全部入口 | 129 | 49 | 47 | 5 | 129 | 0 | 0（0.00%） |
| 1,800 秒 | `sym_bits::concrete_length` | 57 | 25 | 23 | 0 | 57 | 0 | 0（0.00%） |
| 1,800 秒 | `read_mem_byte_count` | 35 | 12 | 12 | 0 | 35 | 0 | 0（0.00%） |

- 600 秒全入口还有 56 次走其他返回路径。忽略索引身份和世代后有 20 个 `(sym, site)` 组，相同号码表面上重问 80 次。延后早退覆盖 39 个完整键，其中 0 个完整键同时出现其他结果。 [计数与完整次数分布](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load600/census.json)
- 1,800 秒全入口还有 75 次走其他返回路径。忽略索引身份和世代后有 26 个 `(sym, site)` 组，相同号码表面上重问 103 次。延后早退覆盖 49 个完整键，其中 0 个完整键同时出现其他结果。 [计数与完整次数分布](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load1800/census.json)

历史 3,600 秒剖析中，393,267 次／1,367.3 秒来自三根中以 `proven_symbolic_i128_in_scope` 帧归因的 **Z3 原生操作抽样外推**。这份探针直接计量具体化入口，一次入口可能包含候选枚举和多次下层化简。因此，393,267 不能用作负缓存分母。两个候选窗口用同一采样器和归因规则，三个长根分别有约 42,151 和 213,988 次 Z3 操作落在该栈帧下，整场直接计数则分别是 100 和 129 次入口。 [历史成本](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/../exit3600/costs.json) · [600 秒原生操作成本](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load600/costs.json) · [1,800 秒原生操作成本](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load1800/costs.json)

按历史 `costs.json` 三根各站点中位数再取中位，`project_finite_definition` 下单次 Z3 操作约 0.264 ms，`other` 约 8.475 ms，`AnchorProjection::project_assertion` 约 12.499 ms。以最常见站点的 0.264 ms 换算，0 次候选命中对应 0 秒。按另两个站点的中位数换算也为 0 秒。分站点中位数仅用于量级估计。

## 重复组

### 600 秒窗口

按 `(sym, site)` 排名前 20，仅列调用至少两次的组。

| 符号 | Sail 源位置 | 调用 | 延后早退 |
| ---: | --- | ---: | ---: |
| 608 | `concurrency_interface/read_write_v1.sail:182:20–182:60` | 22 | 9 |
| 47563 | `sys/vmem_utils.sail:193:10–193:68` | 14 | 6 |
| 40642 | `sys/vmem_utils.sail:193:10–193:68` | 10 | 4 |
| 672 | `concurrency_interface/read_write_v1.sail:182:20–182:60` | 8 | 3 |
| 47627 | `sys/vmem_utils.sail:193:10–193:68` | 7 | 3 |
| 47471 | `prelude/prelude.sail:90:29–90:51` | 6 | 2 |
| 94376 | `sys/vmem_utils.sail:193:10–193:68` | 5 | 2 |
| 47535 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94287 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94293 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94363 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94452 | `sys/vmem_utils.sail:193:10–193:68` | 3 | 2 |
| 377 | `concurrency_interface/read_write_v1.sail:182:20–182:60` | 2 | 0 |
| 397 | `prelude/prelude.sail:93:21–93:34` | 2 | 0 |
| 597 | `sys/vmem_utils.sail:87:27–87:63` | 2 | 2 |
| 628 | `prelude/prelude.sail:93:21–93:34` | 2 | 0 |
| 40575 | `prelude/prelude.sail:90:29–90:51` | 2 | 0 |


按 `(sym, site, 世代)` 排名前 20，世代包含索引身份。

同世代没有重复组。


### 1,800 秒窗口

按 `(sym, site)` 排名前 20，仅列调用至少两次的组。

| 符号 | Sail 源位置 | 调用 | 延后早退 |
| ---: | --- | ---: | ---: |
| 608 | `concurrency_interface/read_write_v1.sail:182:20–182:60` | 24 | 9 |
| 47563 | `sys/vmem_utils.sail:193:10–193:68` | 14 | 6 |
| 40642 | `sys/vmem_utils.sail:193:10–193:68` | 10 | 4 |
| 672 | `concurrency_interface/read_write_v1.sail:182:20–182:60` | 9 | 3 |
| 47627 | `sys/vmem_utils.sail:193:10–193:68` | 7 | 3 |
| 94396 | `sys/vmem_utils.sail:193:10–193:68` | 7 | 3 |
| 47471 | `prelude/prelude.sail:90:29–90:51` | 6 | 2 |
| 94376 | `sys/vmem_utils.sail:193:10–193:68` | 5 | 2 |
| 141232 | `sys/vmem_utils.sail:193:10–193:68` | 5 | 3 |
| 47535 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94287 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94293 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94363 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 94452 | `sys/vmem_utils.sail:193:10–193:68` | 3 | 1 |
| 141143 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 141185 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 141227 | `prelude/prelude.sail:90:29–90:51` | 3 | 1 |
| 141274 | `sys/vmem_utils.sail:193:10–193:68` | 3 | 2 |
| 141316 | `sys/vmem_utils.sail:193:10–193:68` | 3 | 1 |
| 377 | `concurrency_interface/read_write_v1.sail:182:20–182:60` | 2 | 0 |


按 `(sym, site, 世代)` 排名前 20，世代包含索引身份。

同世代没有重复组。


## 缓存键与失效边界

- 将候选负缓存放在求解器自己的 `PrefixIndex` 中。最小定位键是 `(Sym, SourceLoc, domains 世代)`，跨索引汇总时再带索引身份。探针在每个索引首次被观察时分配唯一身份、设世代为 0，之后沿 `domains` 现有清空入口递增。断言追加、布尔符号绑定、守卫增删、后缀回退或加守卫重写、绑定回退或重绑都会覆盖相应的清空路径。索引重建时换身份，因此相同断言数或相同符号号不会把两个前缀并在一起。
- 实现缓存时还要绑定延后查询状态、`persist` 和已暂存模型状态，并在活动保存点或其操作数上界替换时失效。操作数上界随臂和 Sail 源位置查找，`set_operand_bound` 在现有代码里可单独改动它。只在已确认与查询模式一致的延后早退分支存负结果，并核对已有有限域、证明或诊断登记是否仍须执行。
- `arm_facts` 已增量处理断言与守卫后缀。有限域上界是 Rust 的 `Exp<Sym>`，负结果本身无需保留 Z3 AST。既有 `symbol_upper_bounds` 可按定义位置和证明断言边界保留候选，读取时会用活动前缀剪枝。直接跳过剪枝前需要重新证明相同的有效条件；`project_finite_definition` 的现有常量投影仍受 `varies()` 等条件保护。

## 计数口径

按 Sail `SourceLoc` 全范围作为 `site`。Rust 调用点用于单独查看 `sym_bits::concrete_length` 和 `read_mem_byte_count`，主汇总保留全部 `proven_symbolic_i128_in_scope` 入口。早退计数只记延后查询分支的 `Ok(None)`，另列其中返回前域为 `Bounded` 的次数。认证计数记录进入已有前缀可行性检查或唯一性检查的次数。区域事务自身的出口认证与一次入口调用没有一一对应关系。

无索引的调用各占一个不同键。全调用重复次数等于总调用减不同键数。估计纯负结果的命中时，只为每个全部早退的同世代键扣掉首次，混合结果键不计入。未测更细的保存点、模式键、缓存容量和淘汰成本，因此这是本窗口的机会估计。计数只通过现有路径合并诊断启用，在求解器释放后用无锁队列移交，进程结束前发一条 JSON 摘要。

## 下一步

在观察到的重复组里，换了索引或世代就必须重新证明取值。优先在 `project_finite_values` 看能否用已有的纯 Rust 候选求值和活动守卫判假更早过滤候选，减少为必死候选展开 `project_finite_definition` 定义链的次数。同时分别统计每个入口展开的定义数和断言投影数，验证过滤是否削减实际化简成本。

## 行为核对与提交

探针提交 `7370912b8aff52d1df77c3ba33dc28c6a7b56774`，私有分支 `probe/concrete-length-20261127`，基线 `e80727c40e80c18105a0dba2253fc02ad28b8308`。候选 ELF Build ID 为 `7dad3cbbee465aa2ac6afd5d60340984783a2729`。构建使用单独的目标目录，保留冻结基线二进制。目标节点有既有 STORE 调度批次占有独占锁，因此等它自然结束后另开一批，避免批次的超时收尾波及在途任务。600 秒时全入口只有 100 次。为核对长根更晚阶段的重复度，复用原输入补跑 1,800 秒。

| 窗口 | 目标长根入场 | 成功根 | 部分提交前缀 | 到限在途根 | 与 `fix600` 的逐根差异 | 已认证正常终态 | 路径签名相同 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 600 秒 | `274`、`275`、`278` | 33 | 2 | 3 | 0 | 6 | 是 |
| 1,800 秒 | `274`、`275`、`278` | 33 | 2 | 3 | 0 | 6 | 是 |

逐根核对使用入口编码、调用栈和同位置出现顺序，并比较每个根的结果及拒绝原因。600 秒与 `fix600` 同窗对比通过。1,800 秒也保留相同的逐根结果和已发布路径签名。三个目标长根仍在途，终态计数仅用于辅助核对。两场均按程序限时收尾，scheduler 确认退出，测试进程已回收。

- 600 秒最后一次已登记的 IR 步数为 `274` 364,774、`275` 651,813、`278` 365,115，三个目标根均在途。
- 1,800 秒最后一次已登记的 IR 步数为 `274` 685,778、`275` 685,687、`278` 877,714，三个目标根均在途。

- 600 秒窗口由 scheduler 在 `public-Super-Server` 使用 64 线程执行，外限 690 秒。退出码 124，实际 605.266 秒，发布缓存于 604.102 秒。 [调度器结果](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load600/scheduler-run/results.jsonl) · [逐根对照](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load600/behavior.json) · [长根进度](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load600/root-progress.json)
- 1,800 秒窗口由 scheduler 在 `public-Super-Server` 使用 64 线程执行，外限 1,890 秒。退出码 124，实际 1805.289 秒，发布缓存于 1804.474 秒。 [调度器结果](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load1800/scheduler-run/results.jsonl) · [逐根对照](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load1800/behavior.json) · [长根进度](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/load1800/root-progress.json)

TDD 红测确认缺少 4 次计数时失败。同一事务内前三次调用共用世代，追加断言后第四次单独成组，绿测得到 2 个完整键和 2 次重复。简报指定的发布版库测试 1,474 项通过、27 项忽略、1 项按指令跳过。`cargo fmt --all -- --check`、`git diff --check` 与使用同一候选二进制的 `make solve-MRET` 冒烟验证通过。 [红测](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/red.log) · [库测试](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/lib.log) · [MRET](../../../../../.worktree/isla-load-long-20261126/artifacts/concrete-length-probe/smoke/output/log/MRET.log)
