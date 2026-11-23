# 简报：STATUS.md 核销与排期更新（2026-11-24）

只改文档，不改代码，不 commit（git 由 Claude 做）。目标：STATUS.md 只保留“现在要做什么、做到哪、谁在做”，已完成的内容核销掉（AGENTS.md 规定：待办完成立即删除；历史进 docs/RESULTS.md 和 agents/ 下的归档）。

## 1. 核销（先做）
1. 在 `agents/status-history-20261124.md` 新建归档，把从 STATUS.md 删除的内容**原样**搬进去（带小标题和原位置说明），STATUS.md 里不留复制。需要核销的：
   - “scheduler”一节下所有“已合入”条目（热交接、网络恢复、单任务内存保护、分派跳过不可达节点、nodes 白名单）以及“会话节点分配已验收”“默认节点顺序”那两句：改成 STATUS 里仅保留一行“scheduler：无待办，历史见归档”；若 scheduler 目前确有未完成事项（核对 `git status`、scheduler/ 目录里正被别的会话修改的 scheduler/README.md、native/stop_policy.py、native/worker.py、tests/test_continue_error.py：这些是别人的未提交改动，只读，不要动，也不要写进 STATUS 的责任归属里，只在 scheduler 一节写一句“有他人未提交的 scheduler 改动，状态待其会话更新”）。
   - “普通非对齐访问（已合入）”“延迟 Z3 作用域候选待办（已合入）”“合并历史共享候选（已合入）”三节整体核销。
   - T1“已合入 Isla isarch”下的逐项列表：缩成一小段“已合入摘要”（每类一行，指向 docs/RESULTS.md 对应条目和 result 报告），细节搬归档。
   - 文末与已删除内容对应、不再被引用的链接定义（[long3]、[slice-endpoints] 等）：逐个 grep 确认没有被 STATUS 正文引用后删除；仍被引用的保留。
2. T2、T3 两节不属于本次，原样保留（不要改动其内容）。

## 2. T1 排期重写（“剩余待办”一节整体替换）
先写一句现状：LOAD、STORE 均未生成完整 DAG；LOAD 卡在 sail_mem_read@78 的读长范围证明（65 个候选读长中 36 个越界，UnknownFiniteDomain）；两侧后段大量时间在原生 Z3 分支查询；已决定：不再逐点修原语，改统一入口 + 随臂增量有限域；嵌套局部化要对任意层、任意原因生效，不设“最外层/最内层”特殊层；外层汇合要做到最少路径数。carbon 的数据总体可信（可手工抽查，不为验证另开实验）。

然后用“进行中（4 个并行）”和“待办（按顺序）”两张表（或有序列表），每项写：内容一句话、负责（Astra/Sol/Claude）、分支或工作树、依赖/验收、链接。内容如下，核对后写入：
进行中：
- A 阶段 1 统一具体化入口 + 随臂增量有限域：Astra，perf/stage1-resolver-20261123，简报 iter/brief-stage1-resolver.md；验收：sail_mem_read@78 的 36 个越界候选被排除，UnknownFiniteDomain 拒绝清零，LOAD 600→1800 秒看是否出完整 DAG。
- B 阶段 1b：Astra，perf/stage1b-pe-poison-20261123，简报 iter/brief-stage1-pe-poison.md 加后续追加要求：（1）清查并相对化所有“最外层/根”限制（region_merge.rs、region_engine.rs、transaction.rs、executor.rs 里的 nested/最外层判断，包括只有两项不兼容整根回退）；（2）commit_verified_prefix，任意层，失败原因集合覆盖 review 列出的全部原因，不能覆盖的逐项写明理由；（3）构造子内 Poison 载荷递归合并（pt_walk 126 次 union_payload 拆片）；验收：Rust 草稿测试 iter/draft-region_any_depth_tests.rs 与 Sail 场景草稿 iter/draft-scenarios/I1–I5（复制到 isla/test/path-merge/scenarios/ 的 I 组）。
- C 最少路径数分组：Astra，perf/min-paths-20261124，简报 iter/brief-min-paths-grouping.md；验收：结构体 3/7/x 反例 1 组、穷举 oracle（n≤6）、顺序无关、Sail 场景 I3/I4。
- D JSON 拒绝原因输出 `类型名::变体名` 完整形式：Sol，perf/json-reason-names-20261123（scheduler 侧 perf/json-reason-names-runner-20261123 工作树），简报 iter/brief-json-reason-names.md；scheduler 须与新输出一并切换。
待办（按顺序）：
1. 合入顺序与冲突处理（Claude）：D → C → A → B（D 是机械改名先进，C 只动 join_groups.rs，A 动 finite_domain/primop，B 最大放最后）；每次合入后 release 构建 + 定向测试。
2. 合入后用 LOAD、STORE 各 600 秒 `-T 64` 探针复测，再 1800 秒；并在 LOAD 上实测 P-F、P-G 开关。
3. 拒绝原因分类细化：给枚举加 `category()`（未判定、限额、需要具体化、状态不兼容、结构不支持、语义与策略），统计与 partial_commit 按类别汇总；待用户确认类别划分，D 合入后做。
4. 阶段 2：变长岛定长汇合（consumer_continuation 穿过纯包装调用）。依赖 A 的数据。
5. 阶段 3：IncrementalChoiceDag + 根出口相关约束切片（对付原生 Z3 分支查询：STORE 末窗 17/21 栈、LOAD 750 秒后）。
6. 阶段 4：嵌套并行放宽（嵌套臂携带 Def::Assert、粒度门槛）+ 提交期并行认证（427 个错误叶批量）。
7. LOAD、STORE 均生成完整 DAG 后：1800→3600 秒；其余 345 个 clause；SymBits 表示（路线 A，按需）。
8. 低优先级：有状态内存回调合并时丢失状态。
9. 运维：/data1 约 92%，已合入的 worktree 的 target 目录统一清理（不删证据目录，不删 scheduler 队列引用的文件）；codex-companion 状态索引锁与归档已合入（父仓 39804eca、1fb8df24、99d98607），无待办；”companion 把任务推断为完成而 Codex 回合其实仍在继续“的误判待查（codex-companion/scripts/lib/codex.mjs 的 inferred completion）。

## 3. 其他同步
- 页首“最后更新为”改 2026-11-24；话题总览表里 T1 一行的“当前状态”更新为一句话（四个并行分支在做、尚无完整 DAG）。
- specs/TODOs.md 与 agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/status.md：把上述排期同步成摘要（不要复制长篇），完成项删除。docs/RESULTS.md：补 2026-11-23 到 24 已合入项的逐次条目（用各 result-*.md 的结论，保持“先结论后例子”，带版本/提交号），已有条目不重复。
- 不要把本机绝对路径写入文档；链接按文件相对位置；历史结论不静默改，必要时注明适用版本。

## 规矩
中文；先结论后细节；写完自查：STATUS.md 所有相对链接目标存在（用脚本或 ls 逐个检查）、git diff --check 通过；在回复里列出“核销了什么、归档到哪、排期表有几项”。
