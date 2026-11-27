# 简报：1.3 Force 预检缓存键修复 + 4.1 拒绝带产生点（sol high）

工作树：`.worktree/isla-force-provenance-20261128`，分支 `perf/force-provenance-20261128`，基点 isarch `630141d6`（已含延后义务前缀增量化 `761fc14f`、S2 片段回收 `9b8131ed`）。方案背景见 [plan.md](plan.md) 1.3、4.1 和 [Astra 评审](plan-review-astra.md) 对应两行。两项按顺序做，各自成一个（或几个）中文提交。做完这两项、写好报告就结束回合，不做额外工作；第 1.2 项（S1）会在第 0 阶段合入后以续接指令另派给本线程。

## 1.3 Force 预检缓存键

现状（`isla-lib/src/executor/region_merge.rs`）：

- `with_function_regions`（约 501 行）按键 `(function_name, loop_analysis)` 构造 `FunctionRegions`：`have_exception` 取 `shared.symtab.lookup(shared.symtab.to_str(HAVE_EXCEPTION))`，并且 `.with_constant_returns(...)` 带上摘要里的常量返回。
- `validate_force_regions`（约 1599 行）向**同一个缓存、同一键**插入条目，但：没有 `.with_constant_returns(...)`；`have_exception: Some(HAVE_EXCEPTION)` 直接用常量名，没有经过 symtab 查找。谁先填缓存，后面的普通入口就用谁的分析，因此结果依赖预检顺序。

做法：

1. 把“构造某函数的 `FunctionRegions`”收成一个函数（放在 `region_merge.rs` 里 `with_function_regions` 旁边即可，不新建文件），参数为 `instrs`、`shared`、`summaries`、`loop_analysis`。`with_function_regions` 和 `validate_force_regions` 都调用它；`have_exception` 统一用 symtab 查找那一种（先核对 `HAVE_EXCEPTION` 常量与 symtab 查找的关系，若两者本来等价，在提交说明里写明，仍统一写法）。
2. `validate_force_regions`：没有任何 `MergeMode::Force` 的跳转时直接返回，不计算 `function_effect_summaries`（现在是 `OnceLock` 懒算，保持懒算即可，关键是 Force 不存在时零开销）。
3. 测试（TDD，先红后绿），放在 `isla-lib/src/executor/tests/` 现有区域测试旁：
   - 构造一个函数，其中一个跳转的死边只有借助常量返回信息才能裁掉（例如 helper 无函数假设、字面恒返 false；死边上含让结构不可合并的回边或效应），同一函数另有真正的符号分支。
   - 三种顺序：冷缓存走普通入口、先 `validate_force_regions` 再走普通入口、先普通入口再 `validate_force_regions`。三者得到的区域（裁边、节点、汇合点）一致，且该分支可合并（1 叶）。修复前，第二种顺序应能观察到差异（这就是红测）。
   - 翻转条件使问题边可达时，Force 按契约报告失败。

## 4.1 拒绝带产生点（最小诊断）

目标：每条 `SpeculativeRejectReason`（尤其 `StateEffect`、`RetryOperand`）在诊断里直接给出是哪一个产生点，不再靠人读源码猜。STORE 当前剩下的拒绝键见 [S2 结果](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-merge-write.md) “原六个拒绝键”表，下一步 S1 要用这些子原因做验收。

做法：

1. 参考私有分支 `perf/store-merge-write-20261128` 顶端的诊断提交 `7ee2f031`（“诊断区域内写入被拒绝的来源及操作数重放状态”，改了 `executor.rs`、`frame.rs`、`region_merge.rs`、`memory.rs`），可复用其中合适的部分，但以本简报为准整理。
2. 给 `StateEffect` 增加子原因（用枚举，不用字符串），至少区分：写宽零字节（`memory.rs` `speculative_ram_write` 返回 false 的 `bytes == 0`）、与不透明区重叠、无 RAM 版本（`preflight` 的 `WritesMemory`）、`Custom` 区、远端臂不可转移、循环内写内存、入口静态摘要（`region_summary.rs` 的直接原语效应，S1 的目标就是这一类，要记下是哪个原语名）、`Loc::Addr` 深度。其余产生点按实际代码补齐；`RetryOperand` 同理记录是哪类操作数（例如写宽、地址）。
3. 在产生处记录：函数、PC、阶段（入口静态拒绝／候选重试／子层拒绝向外传播／最终交付）、子原因、片段归属。同一事件只计一次。直接使用现成源位置，不为打印增加求解。
4. 诊断输出走现有 `--merge-diagnostics` 的结构化记录（已有 `merge_root_end`、`local_join_rejected` 等），新增字段而不是新开输出通道。`run_scenarios.py` 的 `expect_local_rejection` 若需要按子原因匹配，留到第 0 阶段合入后再接，本任务不改 `test/path-merge/`（第 0 阶段分支正在改它）。
5. 测试：为每个子原因至少一个能触发它的单测，断言记录的子原因与函数/PC 正确。现有的 S2 区域准入测试（`region_admission_tests.rs`）应继续通过。

## 验收

- `cargo fmt --check`；`cargo test -p isla-lib -- --skip i128_to_i64 --test-threads=16`；`cargo test -p isla -- --test-threads=8`（编码夹具需要工作树根有 `rv64d.ir`：`ln -s /data1/baiyifan/workplace/isla-runner/.worktree/isla-long2h-20261126/artifacts/store-path7200/rv64d.ir rv64d.ir`，不要提交这个链接）。
- 不需要跑 STORE／LOAD 长测；4.1 只需一次 STORE 短测（`-T 64`，程序限时 300 秒，外限 360 秒，走 scheduler，冻结输入用 `merge2h-store`）确认诊断里每条拒绝都带子原因，并列出各子原因计数表。

## 硬性规则

- 中文提交、中文注释；TDD；`cargo fmt`。防御性编程，内部不变量违反直接 panic，不加 fallback。
- 只改本工作树；不动 isarch、不改 STATUS.md、不 push、不改子模块指针。可以在本私有分支按功能提交。
- 不新增配置开关（内部诊断与修复原生合入）；不用环境变量做配置。
- `TMPDIR=/data1/baiyifan/tmp-codex`；所有产物放 `/data1`，不写 `/tmp`（tmpfs 已满）。`CARGO_TARGET_DIR` 用本工作树的 `target`。
- Codex 不许留下脱离会话的进程（`nohup`、`setsid`、`&`、自写排队/等待脚本）。长任务交 scheduler 提交，在本回合内轮询 scheduler 状态直到出结果、写入报告后才结束回合；确实等不了，在最终消息里写明还有哪些进程在跑、结果写到哪。节点选择全交给 scheduler。
- 单步 30 分钟无进展就停下，把卡点写进报告。不要过度测试。

## 汇报

写 `agents/path_merge_calibration_20261128/result-force-provenance.md`（主仓库路径，用绝对路径写入）：先结论（两项各改了什么、测试结果、提交号），再给 STORE 短测的子原因计数表，最后列遗留问题。
