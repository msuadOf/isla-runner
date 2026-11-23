# 延后模式下强制查询与 `solver_unknown` 回退（long11 B-retry，只读）

## 结论

long11 B-retry 的非成功根区域共有 13,721.52 秒。三个 `pt_walk` 根站点
`pc167/220/236` 占 8,405.82 秒（61.26%）。`checked_mem_read` 的
`pc6/13` 占 2,035.87 秒（14.84%）。`vmem_read_addr:149` 占 546.04 秒
（3.98%）。三类已能从根结束记录定位的 `solver_unknown` 合计占 80.08%。
加上 `translateDataAddr` 的 `union_payload` 1,336.14 秒后，简报列出的四类
占 89.81%，但后者不是 `solver_unknown`，不可混作同一种问题。

最重要的结论不是“出口认证太慢”。128 条 `region_deferred_exit` 诊断中，127 条
没有出口义务，且没有出口认证结果；剩余一条有 13 个构造子义务，出口验证返回
`Unsat`。因此本批 `solver_unknown` 主要在区域执行中传播，而不是由出口义务或
出口认证直接拒绝。`branch_feasibility` 累计被跳过 28,185 次，远高于 `general`
22 次、`model_or_general` 62 次和 `ctor_obligation` 13 次；它表示延后分支可行性
检查，并不单独返回 `Unknown`。直接令执行无法继续的应是一般／模型查询或其他
调用方对“未判定”的处理。

当前日志缺少把 `region_deferred_exit.first_blocked_source` 连接到根 `attempt` 的
标识。故不能诚实地把某一条 `first_blocked_source` 唯一归给 `pt_walk:167`、`:220`
或 `:236`，也不能从这些记录判定“第一条”就是最终拒绝的调用。根结束记录能可靠
给出失败传播的 Sail 位置，强制查询诊断能可靠给出区域内被跳过的查询种类；两者
尚不能逐条关联。

最小改法的优先级如下：

1. 先补关联诊断，不改求解语义：给 `region_deferred_exit` 加根 `attempt`、当前
   函数／pc、失败阶段和首个“会返回 Unknown”的调用类别。
2. 在已知有限域的分支上先用结构化常量／区间判定，再调用强制查询。重点是
   `sv_width`、页级 `level`、访问宽度与对齐分支。
3. 在遇到首个不可延后的模型查询时，立即拒绝该区域并回退普通分叉；不要等本轮
   区域执行完成。
4. 仅在前两项显示某个大区域仍反复遇到同一查询时，缩小该区域边界。

## 数据和定位方法

受测对象是 `.worktree/isla-long11-20261121/artifacts/B-retry/` 的 Isla
`21a8ae9`。根时间取 `summary.json` 的 `rejection_site_rows[].root`，不是
inclusive 时间，避免把嵌套区域重复相加。失败传播位置取 `raw.log` 的
`merge_root_end.failure.at`。源文件编号取同次冻结
`artifacts/rv64d.ir` 最后一行 `files` 表：`72=sys/vmem.sail`，
`74=sys/vmem_utils.sail`，`22=.../read_write_v1.sail`。因此下表的行号属于
冻结 IR 对应的 Sail 源，而非当前 checkout 的行号。

| 根区域 | 根数／墙钟 | 失败传播位置 | Sail 表达式与含义 | 可确认的强制查询结论 |
| --- | ---: | --- | --- | --- |
| `pt_walk:167` | 23／4,217.92 s | `sys/vmem.sail:88:14-69` | `match read_pte(pte_addr, 2 ^ log_pte_size_bytes)`，读本级 PTE。 | 区域内存在延后的查询，但采样不能把其首位置与此根唯一配对。不是出口义务或认证拒绝。 |
| `pt_walk:220` | 21／2,694.09 s | 同上 | 同一 PTE 读取；根 pc 不等于实际失败 pc。 | 同上。 |
| `pt_walk:236` | 12／1,493.80 s | 同上 | 同一 PTE 读取。 | 同上。 |
| `checked_mem_read:6` | 10／1,130.09 s | `read_write_v1.sail:182:20-60` | 普通读请求的 `read_mem#(request, 64, pa, request.size)` 分派。 | 失败已传播到内存读取调用；日志不能证明是此表达式自身要求模型。 |
| `checked_mem_read:13` | 5／905.77 s | 同上 | 同一 64 位物理读分派。 | 同上。 |
| `vmem_read_addr:149` | 3／546.04 s | 同上，经 `checked_mem_read:13` | 每个拆分访存片段的 `mem_read` 后进入物理读。 | 这是下游读取失败传播，不是 `vmem_read_addr` 的本地强制查询。 |

`first_blocked_source` 的可映射样本也说明被延后的查询主要是控制流判定：

| 文件编号映射 | Sail 表达式 | 记录的类别 | 解释 |
| --- | --- | --- | --- |
| `72:294` → `sys/vmem.sail:294` | `initial_level = if sv_width == 32 ...` | `branch_feasibility` | 对 `sv_width` 枚举的分支可行性。 |
| `72:337/338` → `sys/vmem.sail:337/338` | `satp_mode_width` 对 `Sv39`／`Sv48` 的映射分支 | `branch_feasibility`，少数同区域含 `general`／`model_or_general` | 映射分派需要决定模式。 |
| `72:416` → `sys/vmem.sail:416` | `svAddr[sv_width - 1 .. pagesize_bits]` | `branch_feasibility`，并有 `general`／`model_or_general` 样本 | 可变切片端点与翻译调用。 |
| `74:74` → `sys/vmem_utils.sail:74` | `width > 2 ^ sys_misaligned_allowed_within_exp` | `branch_feasibility` | 非对齐访问是否允许。 |
| `74:87` → `sys/vmem_utils.sail:87` | `2 ^ count_trailing_zeros(vaddr_bits)` | `branch_feasibility`，并有 `model_or_general` | 拆分访问的每片字节数。 |
| `46:67/124` → `pmp/pmp_control.sail:67/124` | PMP 地址匹配模式／`PMP_PartialMatch` | `branch_feasibility` | PMP 条目分派。 |

编号 `-1` 是 IR 内建位置，无法映射到 Sail 文件。没有记录到 `range_proof` 或
`symbolic_value_enumeration`；这只说明本批最多 128 条诊断样本没有它们，不证明
整次运行绝对没有。`general` 与 `model_or_general` 是本批已记录的、会直接得到
`Unknown` 的类别：前者来自 `check_sat_with_strategy`，后者来自 `check_sat` 或取
模型路径。代码分别在 `isla/isla-lib/src/smt.rs:3458-3467` 和 `:3626-3633`；记录入口在
`isla/isla-lib/src/smt/deferred_assertions.rs:60-64`。

## 为什么这些位置需要当场答案，以及建议

### 页表读取与物理读

`pt_walk` 的三个重站点最后都传播到 `read_pte`，而 `checked_mem_read` 和
`vmem_read_addr:149` 最后都传播到 `read_mem#`。读取结果决定 PTE／访存结果的
构造子和载荷；执行器必须选定可继续的控制流或取得模型，不能只把“读到了哪个
构造子”留到正常出口验证。因此不建议把读取分派本身改成出口义务：那会把未选定的
返回构造子继续传播，改变错误和普通路径的语义。

可做的最小改法是先在调用点消去已知情形，再尽早失败：

- 对宽度、`sv_width`、`level` 和已知对齐条件，先使用现有有限域／结构化布尔化简。
  `smt/dedup.rs:45-61` 已在延后模式对恒假和有限域条件剪枝；可把相同的“已知单值”
  判定扩展到上述分派的进入处。它不调用 Z3，也不把未知误判为假。
- 当读取结果仍需 `check_sat` 或模型取值时，在首次 `model_or_general` 处返回
  `SpeculativeRejectReason::SolverUnknown`。候选入口在 `smt.rs:3630-3632` 与
  `smt.rs:3766-3768`，拒绝复用 `executor/region_merge.rs:189` 的现有 `reject`。
  这会立刻走已有普通执行回退，不再执行该根区域的剩余部分。
- 若该查询通常发生在 PTE 读取之后，将区域边界放在 `read_pte` 前或后，而不是包住
  后续递归、PMP 和 PTE 权限检查。区域调度点在 `executor/region_merge.rs:685-721`。
  这是性能策略，不应改变 Sail 的 `read_pte` 或 `read_mem` 语义。

### `sv_width`、地址切片和非对齐拆分

这三类是控制流／整数形状表达式，不需要模型的具体值就能完成部分判断。`sv_width`
的域固定为 32、39、48、57；`level` 的初值也随此域确定。`width` 来自指令访问宽度，
常是有限域。对这些已知域，可在进入区域前生成有限的普通分支，或用现有
`finite_domain_bool` 直接排除恒假臂。这样适合方案 (b)，也适合方案 (c)。

`svAddr[sv_width - 1 .. pagesize_bits]` 和 `count_trailing_zeros(vaddr_bits)` 若端点仍是
符号值，则必须先具体化或枚举，不能仅把范围证明延后到出口，因为解释器此刻必须知道
切片宽度或循环拆分数。`executor/symbolic_length.rs:742-749` 已在有限域模式对候选
可达性调用 `check_candidate_sat`，并在区域内遇到 `Unknown` 时拒绝。最小修改应优先
复用此路径：先从约束提取单值／小域；否则立即拒绝区域。不要把未定长度伪装成任意
默认长度。

PMP 地址匹配也是控制流选择。若入口状态能给出确定的匹配模式或已知无匹配，可用
结构化／有限域判定；否则应尽早回退。把 PMP 权限断言整体延后有语义风险：它决定本次
读是否应返回访问异常，不能在读出 RAM 数据后才补判。

### 出口义务与认证

范围／构造子安全检查可以延后，前提是执行不依赖它的真假。`defer_safety_check`
会记录义务，`check_deferred_assertions` 在区域出口重建前缀验证；位置分别为
`smt/deferred_assertions.rs:74-80` 与 `:185` 起。B-retry 的唯一有义务样本得到
`Unsat`，没有构成拒绝。因此这不是本轮 13,721 秒浪费的首改对象。

最外层候选认证在 `executor/region_merge.rs:716-721` 调用
`check_candidate_sat`。它只能认证已形成的候选，不能替代执行中要选择构造子、切片
长度或内存返回路径的查询。保留该认证，并在诊断中区分 `ExitObligation` 与
`ExitCertification`，避免再次混淆。

## 入口预测与可节省上界

“进入区域即预测会拒绝”只有在预测依据不依赖区域内新增约束时才可靠。例如已知
`sv_width`／`width` 的有限域，或已经触发首个 `model_or_general` 查询，都可立即
中止当前区域并复用普通分叉。不能只因区域含 `pt_walk`、PMP 或内存读就拒绝；它们也
可能在别的输入上完成，静态按函数名拒绝会无谓丢弃合并机会。

更稳妥的实现点是“首次不可延后查询”而不是区域入口：`note_deferred_mandatory_query`
已经有查询类别和源位置，但尚不持有区域标识。为它传入当前根 attempt；若类别为
`general`、`model_or_general` 或无法安全延后的符号长度枚举，立即返回现有区域拒绝。
`branch_feasibility` 应继续作为观测或有限域剪枝，不应单独触发拒绝，因为它当前返回
`None` 并允许守卫继续积累。

节省只能报上界。若三个 `pt_walk` 重站点均能在区域开始时预测，理论上最多避免
8,405.82 秒，即 61.26%。再加 `checked_mem_read:6/13` 与 `vmem_read_addr:149`，上界为
10,987.72 秒，即 80.08%。若把 `translateDataAddr` 的非 `solver_unknown`
`union_payload` 也另行解决，简报四类的合计上界为 12,323.85 秒，即 89.81%。

这些不是预期加速比：普通分叉仍要执行，且首个强制查询通常发生在根区域启动之后。
真实节省等于“原根时间减去首次不可延后查询前的时间，再减普通回退成本”，需要新增
attempt 关联和首阻塞时间戳后才能测量。

## 限制

本报告只读取冻结 IR、B-retry 的 `summary.json`／`raw.log` 和现有 Isla 源码；没有
运行 cargo、isarch 或 scheduler，也没有修改源码。报告的唯一新增文件即本文件。
