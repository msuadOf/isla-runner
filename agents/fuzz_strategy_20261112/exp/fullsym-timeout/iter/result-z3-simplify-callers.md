# LOAD 的 Z3 化简与代入调用方（2026-11-24）

**四窗中，有限域的四处调用合占 87.75% 的有效 CPU 栈。** 单独化简缓存 `Rewrites::simplified` 在 2300 秒窗占 53.47%。联合候选改写 `Rewrites::narrow` 的化简与代入在 2940 秒窗合占 66.18%。末窗切到分支候选排除，`excludes_branch_candidate` 一处合占 83.45%。例如，末窗 5,044 条样本中，有 2,330 条在对路径断言代入候选，另有 1,879 条在判断代入后的断言是否恒假。 [计数和调用方](#四窗调用方)

原采样文本停在 SMT 薄包装层。用原始 perf 数据离线展开后，两类 API 的 17,832 条样本均找到了语义调用方。源码确认联合候选及分支排除会循环处理同一个原始断言，候选值可以不同。要确定相同输入重复了多少次、一次遍历了多少节点，还缺调用次数、输入身份和表达式大小。这四窗覆盖页表遍历、TLB 更新和后续地址翻译，历史长根第二轮 RAM 读长处理仍缺采样。 [原采样范围](result-load-read-length-profile.md) · [明细计数][counts]

## 四窗调用方

各列分母为该窗全部有效 CPU 样本，合计列分母为 19,606。按栈内 API 向调用者方向展开，排除 libz3、标准库及只转发调用的 `Ast::simplify`、`Ast::substitute_many`、`Ast::substitute`。保留负责判定布尔值的 `Ast::structural_bool` 和位向量取值的 `Ast::finite_bits`。合并同一函数的内联闭包与泛型实例。各窗均未出现同时命中两个 API 的栈，也未见 `Z3_simplify_ex` 或原生 `Z3_solver_check*` 帧。 [逐窗排名][ranks] · [聚合规则][aggregate]

| 最近语义帧 | API | 2300 秒（4,492） | 2600 秒（5,025） | 2940 秒（5,045） | 3238 秒（5,044） | 合计 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `Ast::structural_bool` | 化简 | 3,432（76.40%） | 3,125（62.19%） | 2,027（40.18%） | 2,049（40.62%） | 10,633（54.23%） |
| `Rewrites::narrow` | 代入 | 643（14.31%） | 1,309（26.05%） | 1,966（38.97%） | 0 | 3,918（19.98%） |
| `PathConditions::excludes_branch_candidate` | 代入 | 4（0.09%） | 15（0.30%） | 574（11.38%） | 2,330（46.19%） | 2,923（14.91%） |
| `ConstBinding::ast` | 化简 | 24（0.53%） | 5（0.10%） | 0 | 210（4.16%） | 239（1.22%） |
| `Solver::finite_domain_bool` | 代入 | 16（0.36%） | 31（0.62%） | 0 | 22（0.44%） | 69（0.35%） |
| `Ast::finite_bits` | 化简 | 0 | 3（0.06%） | 38（0.75%） | 0 | 41（0.21%） |
| `Solver::project_finite_values` | 代入 | 0 | 7（0.14%） | 2（0.04%） | 0 | 9（0.05%） |
| 两种 API 合计 | | 4,119（91.70%） | 4,495（89.45%） | 4,607（91.32%） | 4,611（91.42%） | 17,832（90.95%） |

最近语义帧只有这七个。继续追过两个 AST 取值入口，可直接看到哪处业务逻辑发起操作。下表按四窗合计给出前 15 个「API、调用方」组合，末行补齐第 16 项。逐窗文件按各自样本数排名，包含上述两种口径。 [逐窗排名][ranks]

| 调用方 | API | 2300 秒 | 2600 秒 | 2940 秒 | 3238 秒 | 合计 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `Rewrites::narrow` | 代入 | 643（14.31%） | 1,309（26.05%） | 1,966（38.97%） | 0 | 3,918（19.98%） |
| `Rewrites::simplified` | 化简 | 2,402（53.47%） | 757（15.06%） | 9（0.18%） | 0 | 3,168（16.16%） |
| `PathConditions::excludes_branch_candidate` | 代入 | 4（0.09%） | 15（0.30%） | 574（11.38%） | 2,330（46.19%） | 2,923（14.91%） |
| `Rewrites::narrow` | 化简 | 506（11.26%） | 889（17.69%） | 1,373（27.22%） | 0 | 2,768（14.12%） |
| `PathConditions::excludes_branch_candidate` | 化简 | 4（0.09%） | 8（0.16%） | 366（7.25%） | 1,879（37.25%） | 2,257（11.51%） |
| `AnchorProjection::project_assertion` | 化简 | 495（11.02%） | 1,428（28.42%） | 247（4.90%） | 0 | 2,170（11.07%） |
| `ConstBinding::ast` | 化简 | 24（0.53%） | 5（0.10%） | 0 | 210（4.16%） | 239（1.22%） |
| `Solver::check_sat_with_for_branch` | 化简 | 2（0.04%） | 2（0.04%） | 0 | 87（1.72%） | 91（0.46%） |
| `Solver::finite_domain_bool` | 化简 | 12（0.27%） | 26（0.52%） | 0 | 36（0.71%） | 74（0.38%） |
| `Solver::finite_domain_bool` | 代入 | 16（0.36%） | 31（0.62%） | 0 | 22（0.44%） | 69（0.35%） |
| `Solver::structural_bool` | 化简 | 7（0.16%） | 9（0.18%） | 0 | 47（0.93%） | 63（0.32%） |
| `Solver::project_finite_definition` | 化简 | 0 | 0 | 59（1.17%） | 0 | 59（0.30%） |
| `Solver::combined_values` | 化简 | 3（0.07%） | 6（0.12%） | 10（0.20%） | 0 | 19（0.10%） |
| `Solver::project_finite_values` | 代入 | 0 | 7（0.14%） | 2（0.04%） | 0 | 9（0.05%） |
| `Solver::project_finite_values` | 化简 | 1（0.02%） | 3（0.06%） | 0 | 0 | 4（0.02%） |
| `Graph::retain_guarded`（第 16 项） | 化简 | 0 | 0 | 1（0.02%） | 0 | 1（0.01%） |

## 调用原因与重复工作的证据

位置均以受测 Isla `33d18fcc` 为准。以下涵盖最近帧前五及主要业务调用位置。源码中的循环和缓存可说明哪些访问可能共享，但持续采到同一栈也可能来自一次长调用。当前证据无法按输入区分两者的 CPU 份额。 [各位置和上层帧的样本数][counts]

| 调用方与位置 | 上一层语义帧 | 触发条件、已有缓存与判断 |
| --- | --- | --- |
| `Ast::structural_bool`，`smt/no_smt.rs:154` | `Rewrites::simplified` 3,168 条，`Rewrites::narrow` 2,768 条，`excludes_branch_candidate` 2,257 条，`AnchorProjection::project_assertion` 2,170 条，其他 270 条 | 先在 Isla 侧识别结构比较。未判定时调用 Z3，再读布尔常量或重试结构比较。函数本身无结果缓存，能否复用由调用点决定。单看这 10,633 条无法判断是重复调用还是单次昂贵。 [布尔判定源码][structural] |
| `Rewrites::narrow`，`smt/finite_domain/rewrites.rs:119,122` | 6,686 条均来自 `Solver::combined_values` 的组合遍历闭包，`smt/finite_domain/arithmetic.rs:501`。可见示例外层为 `Graph::visit` → `finite_domain_predicate` → `subrange_internal` | 联合候选对当前断言筛出相关的锚点和值。非空代入向量在两代缓存均未命中时走全式代入，再把残余式交给布尔判定。缓存键含断言及有序代入对。源码确认同一断言会被多个赋值组合处理，相关赋值相同且键仍在缓存时会复用。不同赋值可能重复访问相同子图。缺每个断言的不同代入键数、命中率和访问节点数。 [改写缓存][narrow] · [联合候选循环][joint] · [切片入口][subrange] |
| `PathConditions::excludes_branch_candidate`，`smt/finite_domain/prefix_index.rs:464,465` | 5,180 条均来自 `Solver::finite_domain_bool` 的候选循环，`smt/finite_domain.rs:417` | 逐候选找一条代入后恒假的相关断言。依赖索引只登记新追加的断言或臂条件，缓存按锚点和候选保存“已排除”或已检查的断言数。守卫变化等会清理该缓存。对相关断言使用整式 Z3 代入，且没有跨候选的残余式或子图重建缓存。源码确认同一断言上的多候选工作。缺代入键复现次数及残余 AST 大小，尚不能把末窗份额分给重复遍历和长调用。 [分支排除][exclude] · [缓存失效][invalidate] · [上层候选循环][fd-bool] |
| `Rewrites::simplified`，`smt/finite_domain/rewrites.rs:150` | `Solver::project_finite_values` 的无关断言路径（`smt/finite_domain.rs:730`）2,149 条，`Solver::combined_values` 的残余处理（`arithmetic.rs:524`）1,019 条 | 当前和上一代均未命中时化简输入 AST，保存布尔判定和残余。单锚点投影还有 `ProjectionCache.simplified`。联合路径已有 `narrow` 的结果，随后仍可能把产出的残余送进独立的化简表。能确认有第二次化简机会，其中也可能包含定义链生成的新残余。缺前后 AST 身份及已有结果命中率，不能把 1,019 条全算成重复化简。 [化简缓存][simplified] · [无关断言][independent] · [联合候选后续处理][joint] |
| `AnchorProjection::project_assertion`，`smt/finite_domain/projection.rs:86` | 2,170 条均来自 `Solver::project_finite_values` 的依赖断言处理，经内联的 `Rewrites::single` 未命中闭包进入（`smt/finite_domain.rs:752`） | 已按依赖索引在 Isla 侧稀疏重建受影响节点，同一候选下多个断言共用重建表。局部布尔折叠未决定真值时，对残余做结构判断及化简。两代缓存按锚点、候选、断言复用投影结果，复杂残余不随投影结果保活。不同候选仍可产生相同残余或含大量共同子图。缺残余 AST 身份与大小。 [单锚点投影][projection] · [投影结果缓存][single] · [候选循环][project-candidates] |
| `ConstBinding::ast`，`smt/const_binding.rs:25` | 239 条均来自 `Solver::translate_exp` 读取 `Var`（`smt.rs:3034`） | 绑定首次读值且 `pending` 为真时化简，结果写回绑定。本绑定的后续读值复用该结果。样本可能来自首次读取时的昂贵化简，也可能有多个绑定持有等价表达式。缺绑定身份及跨绑定 AST 身份。 [绑定实现][const-binding] · [翻译入口][translate] |
| `Solver::finite_domain_bool`，`smt/finite_domain.rs:420` | 69 条代入样本中，65 条来自 `Solver::structural_bool`（`smt/no_smt.rs:70`），4 条来自 `check_sat_with_for_branch`（`smt/dedup.rs:52`）。同一位置另有 74 条代入后的化简样本 | 给未排除的候选代入分支谓词，只有所有候选同值时才能据此判定分支。缓存复用候选和排除状态，谓词的代入及化简结果未缓存。循环对同一谓词使用不同候选，正反谓词也会分别处理。缺同一谓词和候选组合的实际调用次数。 [候选循环][fd-bool] · [求值入口][solver-bool] · [分支入口][branch] |

## 原生 API 调用点与缓存

检索范围为 `isla-lib/src/smt.rs` 和 `isla-lib/src/smt/`。受测版 `33d18fcc` 与调查时的 `d861e248` 中原生调用点相同。位置从 `isla-lib/src/` 起算。直接调用处的缓存一栏只指该包装函数自身。 [受测版与核对命令](#取证与复算)

| 原生 API 与位置 | 触发条件 | 调用处缓存 |
| --- | --- | --- |
| `Z3_simplify`，`smt.rs:1369` | `Ast::simplify` 被调用且进程级 tactic 为 `Default` | 无查表。替换当前 `Ast` 持有的引用，持有原 AST 的其他对象仍用原引用。 [源码][simplify-api] |
| `Z3_simplify_ex`，`smt.rs:1387` | `Ast::simplify` 走其余分支，为该次调用设置 `push_ite_bv`、`bv_le_extra` 和 `bv_sort_ac` | 无结果缓存，参数对象也在调用内创建及释放。 [源码][simplify-ex] |
| `Z3_substitute`，`smt/finite_domain.rs:314` | `Ast::substitute_many` 收到非空且等长的替换向量。`Ast::substitute` 是单对代入入口。空向量直接克隆原引用。 | 无查表，返回持有代入结果引用的新 `Ast`。 [源码][substitute-api] |

直接使用 `Ast::simplify` 的生产代码如下。采样出现过的布尔及投影上层见前表。

| 位置 | 化简触发条件 | 上层缓存 |
| --- | --- | --- |
| `smt.rs:3261`，`Solver::z3_assert` | 断言翻译完，加入回放断言表或提交 Z3 前 | 本调用点无化简缓存。 [源码][z3-assert] |
| `smt.rs:3787`，`Solver::check_sat_with_strategy` | 查询越过延后或禁用检查后，先化简目标以快速识别常量 | 本调用点无化简缓存。见证复用发生在化简之后。 [源码][strategy] |
| `smt/const_binding.rs:25`，`ConstBinding::ast` | 待化简绑定首次读值 | 写回绑定。 [源码][const-binding] |
| `smt/no_smt.rs:136,154`，`Solver::structural_i128` 与 `Ast::structural_bool` | 整数取值前化简，或结构比较无法判定布尔值 | 本地无结果缓存，布尔上层有各自的缓存。 [源码][structural-int] |
| `smt/finite_domain.rs:321,337`，`Ast::finite_bits` | 识别位向量常量，宽于 64 位时逐段提取后再化简 | 本地无结果缓存。定义链的 `projected` 可复用该候选的已投影符号。 [源码][finite-bits] · [定义链][defchain] |
| `smt/arithmetic.rs:23,99` | 检查除法或余数优化所需的二次幂形状，或在扩展结构直接比较失败后化简重建式 | 两处均无本地结果缓存。 [掩码检查][arithmetic-mask] · [扩展重建][arithmetic-width] |
| `smt/rewrite.rs:113,132,214` | 提取符号位，或在 ITE 相等判断的叶上化简相等式 | 符号位两处无本地缓存。相等式共用一次展开内的 AST 对缓存。 [符号位][rewrite-sign] · [相等式][rewrite-eq] |
| `smt/witness_shadow.rs:178,618` | 补齐缺失标量见证时整理常量，或修复等式见证中的位域后检查常量 | 见证池保存模型，这两处无化简结果缓存。 [补齐][witness-extend] · [修复][witness-repair] |

生产代码中，单对代入还用于两类投影。目标表达式在 `project_finite_values` 中按候选代入再尝试取常量，候选值所在的总有限域可缓存，单次代入未做独立缓存。 `AnchorProjection::contains_anchor`／`rebuild` 只对常规应用节点处理范围以外的节点走原生代入，依赖结果或同候选重建结果已有缓存。多对代入除 `Rewrites::narrow` 外，还用于 `combined_values` 的定义链补充路径，触发条件是从 Isla 原始定义中替换出了新表达式。该次直接代入无结果缓存，随后残余仍可进入化简表。以上各处连同 `finite_domain_bool` 和 `excludes_branch_candidate` 构成生产代码的直接代入调用清单。 [目标代入][project-target] · [依赖探测][projection-probe] · [非应用节点重建][projection-rebuild] · [联合候选补充路径][joint]

测试专用的直接化简调用位于 `smt.rs:4345`、`smt/division_tests.rs:34,35,137,139`、`smt/multiplication_tests.rs:28,29,79,80,83,112`、`smt/no_smt.rs:430`、`smt/rewrite_tests.rs:54,115`，在断言参照式或覆盖延后化简行为时执行，均无调用点缓存。测试专用代入位于 `smt/finite_domain/branch_tests.rs:39,45`、`tests.rs:160,177` 和 `arithmetic_reference.rs:62,64,80`，用于按候选生成基准值或残余，测试调用处没有对 Z3 代入结果查表。 [检索命令](#取证与复算)

## 优化方向

表中的份额是对应改动可能触及的现有 CPU 栈样本。要估算能省多少，需测命中率、每次遍历的节点数和改写后的总成本。三个目标按表中调用位置划分，彼此无重叠。

| 方向 | 样本数和占比（2300／2600／2940／3238 秒） | 首先验证的假设 |
| --- | --- | --- |
| **复用分支候选排除的稀疏重建。** 在 `excludes_branch_candidate` 复用单锚点投影的受影响节点重建和同一候选内的共享结果。对绑定器仍使用原生代入，保留“代入后确实恒假才排除”的条件。 | **5,180 条（26.42%）**。0.18%／0.46%／18.63%／83.45%。 | 同一候选检查多个断言时，测共享子图及恒等子树的占比。检查守卫切换后有多少重复的纯改写，以决定是否跨臂保留结果。 [排除][exclude] · [已有稀疏重建][projection] |
| **按受影响子图做联合候选代入。** 针对 `Rewrites::narrow` 的两代缓存均未命中路径，先在 Isla 侧复用无关子树，只重建依赖代入向量的子图。保持多对代入的同时替换语义及绑定器处理。 | **6,686 条（34.10%）**。25.58%／43.74%／66.18%／0%。仅代入直接触及 3,918 条（19.98%）。 | 按同一 Z3 上下文记录原始 AST、代入向量和访问的唯一节点数。区分键已变化但共享大子图与单次确实要遍历大部分节点。 [改写][narrow] · [组合遍历][joint] |
| **复用投影及残余式的化简结果。** 从 `combined_values:524` 的第二次化简入手，量出前一步已判定或已经化简、且中间未换式的比例，再考虑给单锚点投影残余共用有界的 AST 化简缓存。缓存键需包含 Z3 上下文和化简参数，AST 引用需随缓存保活。 | 起点位于 **1,019 条（5.20%）** 的调用位置。覆盖 `Rewrites::simplified` 与 `AnchorProjection::project_assertion` 的候选范围合计 **5,338 条（27.23%）**，64.49%／43.48%／5.07%／0%。 | 记录化简前后的 AST 身份、缓存命中和保留大小。先确认第二步确实接到相同输入或已化简的输出，再决定能否跳过。 [化简缓存][simplified] · [残余处理][joint] · [单锚点投影][projection] |

## 取证与复算

- 复用 Isla `33d18fcc1fbfa11951dc697dab73f1f9fc1b82d3` 的本机 T64、3300 秒 LOAD。输入是 `perf-2300-nominal.data`、`perf-2600.data`、`perf-2900.data`、`perf-3200.data`。首窗用 2300 秒补采，排除文件名为 `perf-2300.data` 的提前采样。原报告首窗解码丢样 10.20%，分母沿用成功解码的样本。 [原报告与输入位置](result-load-read-length-profile.md)
- 用 perf 中的映射记录对照 ELF `PT_LOAD` 和 Build ID。采样的 `isarch` Build ID 为 `786b41a7322135cb95287472100a5fcabfbcef29`。该 PIE 的可执行段 ELF 虚拟地址比文件偏移高 `0x1000`，展开时由可执行映射地址减段虚拟地址得出加载基址。用 libdw 的 CFI 规则和 perf 所存寄存器及栈字节逐帧展开，再用 `llvm-symbolizer` 读取内联帧。对返回地址查上一字节的源码位置，未扫描栈字节猜测返回地址。 [离线展开][unwind] · [内联解析][aggregate]
- 以时间戳（微秒）、线程 ID、API 命中集合逐条对比解码文本和原始记录，19,606 条样本完全对上，化简 10,913 条、代入 6,919 条。再用 `addr2line -i` 抽查 `Rewrites::narrow` 的化简、代入及上层 `combined_values:501` 三个地址，并核对受测版源码行。原报告将可见投影帧计为 0.12%–4.24%。那些比例对应原有截断栈。恢复调用方后，上述四个有限域调用位置合计为两类 API 样本的 96.48%。 [原报告](result-load-read-length-profile.md#按函数统计) · [明细计数][counts]
- 复算只读采样和源码。输出落在仓库的 `output/z3-simplify-callers-20261124/`。报告使用受测版本的源码行号，链接指向仍有对应行的当前源码。 [逐窗排名][ranks] · [统计程序][aggregate]

在仓库根目录运行以下命令可复算统计。

```sh
profile_dir=.worktree/isla-load2h-20261124/artifacts/load-profile
caller_out=output/z3-simplify-callers-20261124
for window in 2300-nominal 2600 2900 3200
do
    python3 "$caller_out/unwind.py" "$profile_dir/retry/perf-$window.data" "$caller_out/perf-$window-cfi.jsonl"
done
python3 "$caller_out/aggregate.py" "$profile_dir/retry" "$profile_dir/isarch" "$caller_out"
git -C isla grep -nE 'Z3_(simplify|substitute)' 33d18fcc -- isla-lib/src/smt.rs isla-lib/src/smt
git -C isla grep -nE '\.(simplify|substitute|substitute_many)\(' 33d18fcc -- isla-lib/src/smt.rs isla-lib/src/smt
```

[counts]: ../../../../../output/z3-simplify-callers-20261124/caller-counts.json
[ranks]: ../../../../../output/z3-simplify-callers-20261124/window-ranks.tsv
[unwind]: ../../../../../output/z3-simplify-callers-20261124/unwind.py
[aggregate]: ../../../../../output/z3-simplify-callers-20261124/aggregate.py
[structural]: ../../../../../isla/isla-lib/src/smt/no_smt.rs#L148
[structural-int]: ../../../../../isla/isla-lib/src/smt/no_smt.rs#L134
[solver-bool]: ../../../../../isla/isla-lib/src/smt/no_smt.rs#L69
[narrow]: ../../../../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L108
[simplified]: ../../../../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L142
[single]: ../../../../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L89
[joint]: ../../../../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L485
[subrange]: ../../../../../isla/isla-lib/src/primop.rs#L1855
[exclude]: ../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L439
[invalidate]: ../../../../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L238
[fd-bool]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L405
[independent]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L729
[projection]: ../../../../../isla/isla-lib/src/smt/finite_domain/projection.rs#L72
[projection-probe]: ../../../../../isla/isla-lib/src/smt/finite_domain/projection.rs#L53
[projection-rebuild]: ../../../../../isla/isla-lib/src/smt/finite_domain/projection.rs#L113
[project-candidates]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L746
[project-target]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L774
[defchain]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L622
[const-binding]: ../../../../../isla/isla-lib/src/smt/const_binding.rs#L19
[translate]: ../../../../../isla/isla-lib/src/smt.rs#L3032
[branch]: ../../../../../isla/isla-lib/src/smt/dedup.rs#L45
[simplify-api]: ../../../../../isla/isla-lib/src/smt.rs#L1368
[simplify-ex]: ../../../../../isla/isla-lib/src/smt.rs#L1375
[substitute-api]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L301
[z3-assert]: ../../../../../isla/isla-lib/src/smt.rs#L3254
[strategy]: ../../../../../isla/isla-lib/src/smt.rs#L3783
[finite-bits]: ../../../../../isla/isla-lib/src/smt/finite_domain.rs#L320
[arithmetic-mask]: ../../../../../isla/isla-lib/src/smt/arithmetic.rs#L19
[arithmetic-width]: ../../../../../isla/isla-lib/src/smt/arithmetic.rs#L90
[rewrite-sign]: ../../../../../isla/isla-lib/src/smt/rewrite.rs#L104
[rewrite-eq]: ../../../../../isla/isla-lib/src/smt/rewrite.rs#L201
[witness-extend]: ../../../../../isla/isla-lib/src/smt/witness_shadow.rs#L153
[witness-repair]: ../../../../../isla/isla-lib/src/smt/witness_shadow.rs#L610
