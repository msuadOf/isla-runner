# long11 B-retry 到限路径重新归因

## 结论

82 条最终逐路径到限中，按每条路径**最慢的单次 check 的 Sail 位置**作互斥归类，51 条（62.2%）属于页表切片类，20 条（24.4%）属于 PMP/PMA 重复查询类，11 条（13.4%）属于其他。第一项应优先：它覆盖最多路径和活动时间（62,989.8 / 101,386.4 秒），且最慢单次 check 的前两项是 `pte_is_non_leaf` 的 218.95 秒和 `pt_walk` 分支的 163.11 秒。

NA4 前态约束已经移除了原先的 `pmp_control.sail:77:6` 主导项；long9 中它是 14 条路径的最大 check，long11 中为 0。剩余瓶颈不是单一 NA4 断言，而是合并路径反复在页表的模式／层级／叶或非叶边界，以及物理访问的 PMP/PMA 结果上求解。82 条累计 29,198,185 个 IR 步，其中 22,052,960 个（75.5%；逐条中位数 78.0%）之后被回滚；这说明仅缩短一次 check 不足以消除长尾，优先目标应是少生成或少重放这些等价的边界组合。

| 类别（按最大 check 位置） | 路径 | 占比 | 活动时间，秒 | SMT 占活动时间 | 证据与最小验证点 |
| --- | ---: | ---: | ---: | ---: | --- |
| (1) 页表切片 | 51 | 62.2% | 62,989.8 | 39.8% | `vmem*`、`vmem_pte` 或 `zeros` 为最大 check；先让合并记录携带已证的分页模式／`pt_walk` 层级边界。 |
| (2) PMP/PMA 重复查询 | 20 | 24.4% | 24,896.4 | 44.5% | `mem.sail:181/222` 或 `range_util.sail:22` 为最大 check；先只复用完全相同的前缀检查结果。 |
| (3) 其他 | 11 | 13.4% | 13,500.2 | 44.8% | `sys_control`、IR 合成位置或并发库位置；暂不扩展优化范围。 |

这里的分类只用于给下一步排优先级：一条路径即使归入页表类，仍可能调用 `pmpCheck`。分类规则是最大 check 的源码位置，不把“曾经过 PMP”误计为 PMP/PMA 主因。每条都仍保留完整原始账单，见 [逐路径分账](limit-causes-paths-long11.md)。

## 口径与数据

数据是 `.worktree/isla-long11-20261121/artifacts/B-retry/raw.log` 的 82 条 `PATH_ACCOUNT timeout_final`，并以同目录的 `summary.json`、`progress.tsv` 交叉核对数量。每条的 `active_s` 是活动墙钟，包含继承的共享前缀；`smt_s` 是已发生的受保护 SMT 调用，含已回滚调用；`pmp_backedges` 是 `zpmpCheck` 的循环回边数。冻结 Sail-RISC-V 为 `2edce019`，long11 Isla 工作树为 `21a8ae9`。未运行 cargo、isarch 或 scheduler，未计算哈希。

82 条总活动时间为 101,386.4 秒。其中 SMT 42,201.4 秒（41.6%），解释器 25,614.5 秒（25.3%），合并 6,445.4 秒（6.4%），求解器设置 26,011.6 秒（25.7%）。单路径中位数分别为：活动时间 1,219.8 秒、SMT 44.6%、解释器 302.1 秒、合并 90.1 秒、求解器设置 329.8 秒。15 条 SMT 占比低于 30%，52 条在 30–50%，15 条在 50–70%，没有路径达到 70%。因此当前长尾是“反复构造／回滚加中等至高 SMT”的混合成本，不是少数单次 Z3 极端超时。

## 与 long7／long8／long9 的同口径比较

| 指标 | long7 | long8 | long9 | long11 B-retry |
| --- | ---: | ---: | ---: | ---: |
| 最终逐路径到限 | 66 | 73 | 84 | 82 |
| SMT 占活动时间中位数 | 37.2% | 46.4% | 50.5% | 44.6% |
| SMT ≥50%／≥70% 的路径 | 14／4 | 24／5 | 43／2 | 15／0 |
| 解释器时间中位数，秒 | 361.6 | 289.0 | 264.4 | 302.1 |
| 合并时间中位数，秒 | 111.0 | 100.3 | 85.1 | 90.1 |
| 求解器设置时间中位数，秒 | 277.3 | 257.0 | 278.1 | 329.8 |
| 已回滚 IR 步比例中位数 | 78.6% | 77.9% | 77.9% | 78.0% |
| `pmpCheck` 调用／回边中位数 | 7／448 | 8／512 | 8／512 | 8／512 |
| 最慢单次 check 中位数／最大值，秒 | 83.8／294.4 | 85.2／407.9 | 79.3／346.0 | 101.3／218.9 |

NA4 之后，SMT 占比从 long9 的 50.5% 降为 44.6%，≥50% 的路径从 43 降为 15，且没有 ≥70% 的路径；但回滚比例和 PMP 循环中位数基本不变。最大单次 check 的绝对峰值下降了，但中位数反而升到 101.3 秒：瓶颈从 `pmp_control.sail:77:6` 的 NA4 断言转移到更多不同的页表和物理访问结果判定，而没有消失。

long7 的最大 check 主要是 `vmem.sail:123:31`、`:136:33` 和 `vmem_pte.sail:83:4`；long8 加入 IR 合成位置与 `pmp_control.sail:77:6`；long9 则由 `pmp_control.sail:77:6`（14 条）和 `range_util.sail:22:2`（11 条）居前。long11 的前五项已经变为 `mem.sail:181:5`（13）、`vmem.sail:123:21`（10）、`vmem.sail:136:33`（8）、`prelude.sail:93:21`（6）和 `vmem_utils.sail:183:6`（6）。

## 停点与最大 check 站点

停点是预算耗尽后下一 IR 安全点的位置，不等于此前最贵的 query 所在位置。

| 停点 | 路径 |
| --- | ---: |
| `vmem_read_addr:162`／`:150` | 7／7 |
| `pt_walk:529`／`:237` | 6／6 |
| `bool_bit_backwards:9`／`sail_mem_read:78` | 6／6 |
| `pt_walk:389`／`translateDataAddr:67` | 4／4 |
| `vmem_read_addr:246` | 3 |
| 各 2 条 | `pt_walk:180`、`:168`、`:232`、`:224`，`translate_TLB_miss:131`，`pmpCheck:81/:83/:130`，`checked_mem_read:7/:11`，`effectivePrivilege:16`，`zeros:0` |
| 各 1 条 | `range_subset:12/:18`、`pte_is_invalid:8`、`pte_is_non_leaf:8`、`pt_walk:241/:362/:363`、`vmem_read_addr:257`、`zeros:1` |

| 最大 check 位置 | 路径 | 模型动作和昂贵原因 |
| --- | ---: | --- |
| `mem.sail:181:5` | 13 | `phys_access_check` 已先调用 `pmpCheck` 和 `pmaCheck`，此处合并两者的 `option` 结果；符号物理地址、宽度、权限和区域匹配一起进入 query。 |
| `vmem.sail:123:21` | 10 | `pt_walk` 将 PTE 的 `G` 位并入全局翻译状态；它随后与叶／非叶和递归层级组合，故同一页表前缀会在不同合并臂反复被判定。 |
| `vmem.sail:136:33` | 8 | 按 Sv32/Sv39+ 选择每层 PPN 位数；模式与层级未随切片明确携带时，宽度、切片端点和超页检查共同扩大公式。 |
| `prelude.sail:93:21` | 6 | 泛型 `zeros(n)` 的隐式宽度在页表保留位／超页零比较中被具体化；这是页表公式尺寸的症状，不是独立的“填零”工作。 |
| `vmem_utils.sail:183:6` | 6 | 地址翻译成功／失败后进入物理读；一次访问又带回翻译、PMP/PMA 和读路径条件。 |
| `vmem_pte.sail:70:4` | 5 | 三个 X/W/R 位的合取判定 PTE 是否非叶；决定继续 `pt_walk` 还是执行叶权限检查。 |
| `vmem.sail:140:17` | 5 | 超页低 PPN 位和零比较；其切片宽度由当前 level 决定。 |
| `mem.sail:222:4` | 4 | `checked_mem_read` 对 `phys_access_check` 的失败结果分支；与 `:181` 同属物理访问许可路径。 |
| `sys_control.sail:12:38` | 4 | `effectivePrivilege` 在 MPRV、访存类型与 MPP 上选择有效特权，属于其他类。 |
| `range_util.sail:22:2` | 3 | 无符号区间包含关系，用于地址／区域边界；本批次作为 PMP/PMA 类的边界 query 处理。 |
| IR `1067:0`／`1068:0` 及并发库读 | 7 | 没有可回指的 Sail 源行，保留为其他，不能据此声称某个 Sail 函数是根因。 |

冻结源码对应关系：`pt_walk` 在 `sail-riscv/model/sys/vmem.sail:86-168` 取当前层 VPN 切片、读 PTE、判无效／非叶、递归并检查超页；`pte_is_non_leaf` 与 `pte_is_invalid` 分别在 `model/sys/vmem_pte.sail:68-103`；`phys_access_check` 在 `model/sys/mem.sail:169-186`；`pmpCheck` 在 `model/pmp/pmp_control.sail:99-133` 顺序扫描 PMP 条目；`range_subset` 在 `model/core/range_util.sail:12-23`；有效特权在 `model/sys/sys_control.sail:11-14`。这些位置解释的是查询来源，不表示 Sail 模型行为错误。

## 三类代表路径

`raw_line` 是 B-retry 原始日志的行号；同一行的全字段可在 [逐路径分账](limit-causes-paths-long11.md) 中查到。

| 类别 | raw_line | 停点 | 最大 check | 账单证据 |
| --- | ---: | --- | --- | --- |
| 页表切片 | [289397](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L289397) | `pte_is_non_leaf:8` | `vmem_pte.sail:70:4`，218.946 秒 | 1,338.749 秒活动时间，841.744 秒 SMT，5 次 `pmpCheck`、320 回边；190 条断言、0 条假设。 |
| 页表切片 | [286668](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L286668) | `pt_walk:529` | `vmem.sail:124:8-168:9`，163.108 秒 | 1,201.813 秒活动时间，638.059 秒 SMT，7 次 `pmpCheck`、442 回边；189 条断言、1 条假设。 |
| 页表切片 | [286714](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L286714) | `pt_walk:237` | 同上，163.108 秒 | 与上一行共享页表判定账单但在另一停点耗尽，说明是继承前缀后的重复组合，而非单独停点本身。 |
| PMP/PMA | [288246](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L288246) | `vmem_read_addr:246` | `mem.sail:181:5`，213.487 秒 | 1,205.171 秒活动时间，588.054 秒 SMT；2 次 `pmpCheck`、128 回边；245 条断言、1 条假设。 |
| PMP/PMA | [293958](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L293958) | `pmpCheck:83` | `mem.sail:181:5`，213.487 秒 | 1,200.230 秒活动时间，583.875 秒 SMT；3 次 `pmpCheck`、178 回边；与物理许可结果直接相连。 |
| PMP/PMA | [293981](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L293981) | `pmpCheck:81` | `mem.sail:181:5`，213.487 秒 | 与上一条为同一大 query 在不同 PMP 扫描停点后的继承路径，适合先测结果复用。 |
| 其他 | [287846](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L287846) | `effectivePrivilege:16` | `sys_control.sail:12:38`，165.340 秒 | 1,239.975 秒活动时间，613.512 秒 SMT；MPP／MPRV 有效特权条件是最大项。 |
| 其他 | [297288](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L297288) | `range_subset:18` | `sys_control.sail:12:38`，115.742 秒 | 1,219.338 秒活动时间，562.689 秒 SMT；不是页表或物理许可最大项。 |
| 其他 | [295203](../../../../../.worktree/isla-long11-20261121/artifacts/B-retry/raw.log#L295203) | `pmpCheck:130` | `sys_control.sail:12:38`，114.596 秒 | 1,256.074 秒活动时间，552.891 秒 SMT；即使停在 PMP 循环，最大公式仍是特权选择。 |

## 最小可验证优化点（仅意见，不实现）

### (1) 页表切片：先做

候选位置是 `isla/isla-lib/src/executor/merge_record.rs::RegionMergeRecord`（记录可随合并臂共享的事实）和 `executor/merge_enumeration.rs::tested_slices`／其在 `MergeEnumeration` 中汇集切片的位置（约 372 行）。只添加由既有路径条件证明的元数据：已选的分页模式、当前 `pt_walk` level，以及由它们确定的 VPN/PPN 切片端点；在同一合并记录的后续 guard 枚举中复用这些边界，不再把同一模式／层级的整段输入作为新的独立切片候选。`merge_glue.rs::CandidateGraph::diagnose` 已以去重后的 `unique_slices` 构造 guard 图，可作为观测点核对新元数据只减少候选、不改变路径条件。

最小验证应是一个合成的通用区域合并测试：两臂共享已经证明的模式和 level，但在 PTE 的叶／非叶结果不同；断言保留全部可达组合与相同的最终状态，且 `tested_slices`／guard 类数下降。然后才在 long11 冻结场景上跑 30 秒、1–2 分钟、5 分钟的同 T32 探针，比较到限路径数、最大 check 和回滚步数；不跨线程数比较。不得按 RISC-V 函数名或 PC 特判，也不得把未证明的模式／层级直接具体化。

### (2) PMP/PMA 重复查询：第二项

候选位置是 `isla/isla-lib/src/smt.rs::Solver::check_sat_with`，由执行器路径状态提供一个只在当前约束检查点有效的键：规范化的物理访问许可谓词加检查点身份。命中时复用已经证明的 SAT／UNSAT；一旦 `assert`、push/rollback、路径条件或访存参数改变就失效。路径分账的 `TaskScope::start`、`step` 与 `back_edge`（`executor/stats/path_account.rs:179-300`）已经识别 `zpmpCheck`／`zphys_access_check`，可先仅增加命中／未命中诊断，不改变语义。

最小验证是构造两次完全相同的 `phys_access_check` 条件：第二次不新增 Z3 check，结果和访存事件相同；改变地址、宽度、特权、访问种类、PMP 条目或任一前缀断言时必须未命中。之后用同样的 30 秒、1–2 分钟、5 分钟 T32 探针查看 `mem.sail:181/222` 族的最大 check 次数和 `pmp_backedges`，不以缓存命中数替代语义检查。

### (3) 其他：暂缓

11 条分散在有效特权、IR 合成位置和并发读接口，没有单一重复结构的实证。它们可在前两项后用同一分账复测；现在单独优化风险高于预期收益。

## 限制

`PATH_ACCOUNT` 能证明每条路径的时间、调用和回滚账单，不能单凭它证明两个不同 SMT 公式语义等价。因此上述“复用”是待验证的候选，不是已证明可以直接缓存的实现。原始日志的 `last_check` 不总有源位置，故停点表与最大 check 表分别报告，不把两者混为同一位置。
