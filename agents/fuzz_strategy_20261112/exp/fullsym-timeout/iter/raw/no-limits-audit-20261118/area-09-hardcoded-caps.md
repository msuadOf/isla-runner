Area 09 静态审计已完成。指定报告文件 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/no-limits-audit-20261118/area-09-hardcoded-caps.md` 未能创建。只读沙箱拒绝了写入，当前审批设置也禁止提权。以下是完整审计结果，可原样保存为报告。

# Area 09 · 写死数值上限审计

**共确认 16 项仍存在的限制或容量边界，其中 11 项在对应入口或模式里省略限制参数时生效，5 项要显式配置。另有 3 项旧限制已移除、8 组诊断设置、4 组时间或内存硬限制。**

最直接的遗漏有两处。`isla-property` 仍写死回跳、控制流步数和分叉次数，能提前停止符号路径。isarch 开启合并枚举后，每类默认枚举 1,024 个投影，每条终态路径默认枚举 65,536 个投影。只配置一个 binary 样本后端时，解析器还会隐式加上 250 亿字节预算。

父仓库 `be74d420` 的 gitlink 和实际 Isla HEAD 均指向 `f983744c0ceee3803eb01c956ddb29e408873f22`。两个受审源码目录无未提交变更。该提交只修改准则，生产源码与 `0bc1af75` 一致。按简报仅做源码和 Git 核对，未运行 Cargo 或 isarch。

## 当前限制

合并枚举缺省 `enabled=false`。isarch 先保存终态的 checkpoint、合并记录和纯计算定义，再枚举见证。只导出 DAG 时会跳过见证枚举。因此执行阶段的上限能使终态无法进入 DAG，后处理上限影响的是守卫类目录、投影计数或具体见证。入口见 `isla/isla-lib/src/config.rs:1636–1648` 和 `isla/src/isarch/exec.rs:2058–2121`。

| 文件:行号 | 名称或键 | 当前值及缺省状态 | 限制及影响 | 去除方案 |
|---|---|---|---|---|
| `isla/src/property.rs:73–85`，`isla/isla-lib/src/executor/execution_limits.rs:675–702` | `max_backjumps_per_loop` | **生效**，写死 1,000 | 超限停止循环路径，漏掉长循环后的终态。属性检查将限制错误计为失败。 | 删除 `isla-property` 的固定覆写。 |
| `isla/src/property.rs:73–85`，`isla/isla-lib/src/executor/execution_limits.rs:834–840` | `max_path_depth` | **生效**，写死 1,000,000 | Jump、Goto 和 Call 均计数。长路径超限时停止。 | 同上。 |
| `isla/src/property.rs:73–85`，`isla/isla-lib/src/executor.rs:2252–2274,3596–3647` | `max_forks_per_branch` | **生效**，写死 1,024 | 达到分支配额后截断，未执行的臂无法参与属性检查。 | 同上。`isla/src/property129.rs:73` 已用 `TaskState::new()`。 |
| `isla/isla-lib/src/executor/execution_limits.rs:501–509,536–549`，`isla/isla-lib/src/executor.rs:2111–2122,2252–2262,2360–2373,2575–2587` | 控制流步数和 fork 编号 | **生效**，`u32::MAX` 后递增会 panic | 无限制处理器时也递增。达到表示边界会中止执行，使尚未完成的终态无法进入 DAG。 | 加宽仍参与执行的计数和编号。纯诊断计数溢出时避免中止执行。唯一编号继续防止回绕。 |
| `isla/isla-lib/src/config.rs:1640`，`isla/isla-lib/src/executor/merge_enumeration.rs:683–691,795–814` | `class_cap` | **枚举开启后生效**，1,024 | 每个守卫类只枚举前 N 个不同投影。样本缺见证，count 也会截断。 | 保留显式值，缺省改为 `None`。 |
| `isla/isla-lib/src/config.rs:1641`，`isla/isla-lib/src/executor/merge_enumeration.rs:608–621,795–814`，`isla/isla-lib/src/executor/merge_parallel.rs:76–90,317–341` | `path_cap` | **枚举开启后生效**，65,536 | 限制一条终态路径中的投影总数。前面的类可耗尽配额，使后面的类没有见证。 | 缺省改为 `None`，同步改串行、并行规划和流式写入。 |
| `isla/isla-lib/src/config.rs:2009–2038`，`isla/src/isarch/samples.rs:143–149`，`isla/isla-lib/src/executor/sample_budget.rs:115–126` | `max_output_bytes` | **单 binary 后端隐式生效**，25,000,000,000 字节。结构体缺省为 `None` | 容量不足时拒收下一份见证，并停止流式枚举。显式值小于 1,024 字节会被拒绝。 | 删除隐式注入。支持无字节配额的流式写入，保留显式配额的格式校验。 |
| `isla/isla-lib/src/config.rs:1642,2018–2038`，`isla/isla-lib/src/executor/merge_enumeration.rs:689–691` | `sample_stride` | **缺省不采样**，1。大于 1 时生效，0 无效 | 跳过部分序号的见证导出，枚举继续。 | 默认逐个导出，保留显式采样。 |
| `isla/isla-lib/src/config.rs:1646,1994–1998`，`isla/isla-lib/src/executor/merge_predict.rs:207–212,286–310,343–364` | `predict_probes` | **predict 的估计阶段生效**，256，解析下限 200 | 精确计数未完成时固定抽查次数。守卫类仍有目录，未观察到的分布标为未知。 | 有限探测改成显式近似选项。 |
| `isla/isla-lib/src/config.rs:1648,2003–2007`，`isla/isla-lib/src/executor/merge_predict.rs:125–152,231–271` | `predict_domain_cap` | **predict 生效**，256 | 任一分量发现第 257 个可行投影时停止精确域计数，随后转入估计。 | 缺省不限。显式配额命中后继续标明结果不完整。 |
| `isla/isla-lib/src/executor/merge_predict.rs:46,95,109–114,275–284` | 预测值的 `f64` 容量 | **predict 生效**，要求计算结果有限 | 即便 `BigUint` 已取得正确的精确总数，转换成 `f64` 超范围也会 panic。估计权重另有有限值断言。 | 精确总数直接用十进制字符串输出。浮点统计超范围时报告不可用，保留精确结果。 |
| `isla/isla-lib/src/config.rs:552–558`，`isla/src/isarch/encoding_slices.rs:397–410,442–455`，`isla/src/isarch/exec.rs:2919–2925` | 分片 `case_limit` | **缺省不生效**，`None`。显式值须为正 `u32` | 确定性排序与归并后，截去分片的其余 testcase JSON 条目。 | 保持缺省 `None`，清理默认使用的配置里的限制项。 |
| `isla/isla-lib/src/config.rs:2045–2059`，`isla/src/isarch/exec.rs:1237–1245,1261–1284,1352` | `case_quota` | **缺省不生效**，`None`。显式配额 0 丢掉整桶 | 按助记符与返回类别限制 testcase JSON，可能使某一返回类别没有 testcase。 | 保持缺省 `None`。关闭时删除键。 |
| `isla/src/isarch_main.rs:861–869`，`isla/src/isarch/samples.rs:61–68`，`isla/isla-lib/src/executor/samples.rs:752–769` | `--check-samples-limit` | **缺省不生效**，`None` 实际传给 `.take(usize::MAX)` | 显式值只把前 N 行交给 judge。缺省实质受迭代器计数类型约束。 | `None` 直接读到 EOF，保留 `Some(n)` 的前 N 行行为。 |
| `isla/src/axiomatic.rs:169–170,321–333,654`，`isla/isla-lib/src/executor/task.rs:134,145–146`，`isla/isla-lib/src/executor.rs:1578–1610` | `--pc-limit` | **缺省不生效**，`None` | 显式开启后，同一具体 PC 的访问次数超限即停止该路径。适用相应二进制及 API。 | 保持缺省 `None`，保留显式限制及未完成状态。 |
| `isla/src/isarch/exec.rs:2187–2207,2306–2309,2430–2435,2796–2801` | 单模型代表输出 | **代表输出时生效**，无枚举结果时每终态导一份样本。普通 testcase 输出按终态和编码使用一次最终模型 | 同一路径的可行取值仍在符号关系中，具体文件只见证一个。例如同一 ITE 的另一值可能没有输出。 | 把代表生成作为明确的输出模式。需要完整见证时走不限的枚举入口。 |

## 已移除的缺省和交叉核对

| 文件:行号 | 键或机制 | 现值及缺省状态 | 限制和影响 | 处理 |
|---|---|---|---|---|
| `isla/isla-lib/src/executor/region_merge.rs:15,755–767`，`isla/isla-lib/src/config.rs:1877–1884` | `step_budget` | **旧 8,192 已移除**。缺省与显式 `-1` 均为 `None` | 区域共享预算及逐轮预算都只在给定正数时创建。 | 保持缺省不限。 |
| `isla/isla-lib/src/config/region_options.rs:59–64,99–103`，`isla/isla-lib/src/executor/region_merge.rs:508` | `max_merge_depth` | **旧 16 已移除**。缺省与 `-1` 均为 `None` | 仅显式正数触发准入深度比较。`0c985a9f` 同时替换旧步数及深度常量。 | 保持缺省不限。 |
| `isla/isla-lib/src/primop.rs:1285–1334` | 符号 i128 固定候选 | **旧候选表已移除**。`4d0bf58b` 替换历史常用值及 `0..=512` | 当前取一个模型值，并查询其他值是否可行。该查询证明唯一性，可行多值仍保留符号关系。 | 保留现有证明。无 SMT 下结构识别和形状消费者的能力另行核对。 |
| `isla/isla-lib/src/config/path_merge.rs:85–92`，`isla/isla-lib/src/executor/region_merge.rs:768–777`，`isla/isla-lib/src/executor/region_engine.rs:218–225` | `max_fragments` | `None` 或 `-1` 缺省不限，0 无效 | 正数 N 允许 N−1 个新增片段。`None` 时根本不创建计数器。 | 保持缺省不限。 |
| `isla/isla-lib/src/config/path_merge.rs:14–25`，`isla/isla-lib/src/smt/proof_budget.rs:4–7`，`isla/isla-lib/src/smt/query.rs:189–230` | `bool_proof_rlimit` | 缺省 0，运行时转换为 `None` | 显式正值约束可选证明，Unknown 时保留符号关系。 | 保持 0 的不限语义。 |
| `isla/isla-lib/src/executor/execution_limits.rs:139–164,374–379,485–491`，`isla/isla-lib/src/executor/region_merge.rs:193–200,345` | fork、回跳、深度、比例、抽样和策略 | 数值限制缺省 `None`，规则列表空。`Truncate` 仍是限制触发后的缺省动作。合并未开启时 Off，开启后全局缺省 Adaptive | 显式 fork 配额 0 是实际阈值。上下文深度 0 表示键中保留零层。Off/Adaptive 影响区域合并准入，可能转普通分叉。 | area 01–03 统一处理策略。清除限制用键缺席。 |
| 当前两个源码目录。候选 `bb0f4448` 的 `src/isarch_main.rs:687–690` | `finite_domain_max` | **当前版本无此字段**。候选功能关闭，明确开启后省略上限会用 64 | 候选超过 64 个值便不再认作已知结构域。该提交不是当前 HEAD 的祖先。当前 `get_finite_domain_var` 用于终态模型取值。 | 移植候选时去掉隐式 64，保留显式可选限额。 |
| `isla/isla-lib/src/executor/merge_enumeration.rs:425–434`，`isla/isla-lib/src/executor/merge_parallel.rs:59–70` | 内部目录的 `path_cap=usize::MAX`、`class_cap=1` | MAX 仍参加比较，类型最大值仍是有限数。1 用于每个守卫类登记一次 | 影响内部完整类目录的计数表示。实际见证仍走用户枚举配置。 | 用 `None` 表达完整遍历，独立表达“每类登记一次”。 |
| `isla/isla-lib/src/tracetool/sequence.rs:5,23–33,72–80`，`isla/isla-lib/src/executor/sample_binary.rs:13,42–48,66` | trace 容量、二进制 `u64::MAX` | `ChunkCapacity::Unlimited` 大于任意 `usize`。二进制 MAX 是空类号和结束标记 | trace 换块时保留旧块。二进制格式保留值会拒绝作为真实类号。 | 保留轨迹语义和格式。编号加宽时核对格式保留值。 |
| `isla/src/isarch/target/riscv/pma.rs:189–190,243–274,563–569` | PMA 符号大小区间 | 显式选 `size="symbolic"` 且省略边界时生效，`0x1000..=0x80000000000` | 两端进入 SMT 断言，改变目标平台输入域。进一步放宽取决于平台地址范围、区域非重叠和无溢出条件。 | 保留平台域约束。扩大平台域时显式定义合法范围。 |
| `isla/isla-lib/src/bitvector/b64.rs:161`，`isla/isla-lib/src/bitvector/b129.rs:211`，`isla/isla-lib/src/ir.rs:325–333`，`isla/src/isarch/value_hints.rs:364–375` | 位向量后端容量 | 具体单段 64/129 位。一般宽值可分段，钉值入口会拒绝超过单段宽度的寄存器 | 显式钉宽值时可能无法启动该输入。 | 保留合法位宽。需要更宽钉值时补齐分段表示。 |
| `isla/src/isarch/fuzz/classifier.rs:92–110`，`isla/src/isarch/fuzz/options.rs:48–71`，`isla/src/isarch/fuzz/campaign.rs:166–184,205–212,266–306` | 初始 corpus、campaign 配额 | 初始 corpus 每类 1 份、stride 1，继承 `path_cap`。campaign 默认 2,000 次请求、5% 对照、coverage 反馈 | 初始 corpus 可能因继承的 `path_cap` 漏整个类。campaign 的次数和配额分配已有 DAG 上的变异请求，`attempts` 只计数。 | 保留每类一个 corpus entry，解除继承的缺省总量。保留 campaign 实验设置。 |
| `isla/src/isarch/resident.rs:55–90`，`isla/isla-lib/src/executor/merge_parallel.rs:9–16,123–165`，`isla/isla-lib/src/executor/sample_budget.rs:132–144` | 分批、并行及落盘分块 | resident 每批默认 `-T` 条。枚举线程缺省最多 16，分区目标为线程数的 4 倍。每 256 行或 256 KiB 刷块 | 每批继续遍历后续路径，分区保留两侧，刷新后继续写入。 | 保留。 |

配置式模型异常过滤也能在终态登记前移除匹配异常，缓存重读同样应用过滤。它属于非数值规则，未计入上述 16 项。见 `isla/src/isarch_main.rs:849–858` 和 `isla/src/isarch/exec.rs:1741,1934–1946`。

## 诊断和硬限制

| 文件:行号 | 名称或键 | 现值及缺省状态 | 影响及处理 |
|---|---|---|---|
| `isla/isla-lib/src/timeout.rs:95–98,131–141,173`，`isla/src/isarch/exec.rs:1914–1928` | 超时热点与归因 | 3 个热点，归因比例 0.5、0.7。可选路径统计报前 12 个热点。 | 控制报告内容。诊断，不动。 |
| `isla/isla-lib/src/smt/z3_timeout.rs:84–110,154–183` | probe 与 SMT 耗时极值 | 开启 probe 时，check 200,000 条、round 8,192 条、其他 250,000 条，各带截断标记。smtperf 的最快和最慢各 3 条。 | 截日志。诊断，不动。 |
| `isla/src/isarch_main.rs:622–642`，`isla/isla-lib/src/smt/dump.rs:552–560` | 慢查询导出 | 默认关闭。指定目录时缺省 20 秒、最多 5 份。 | 限制诊断文件数。诊断，不动。 |
| `isla/isla-lib/src/executor/stats/merge_diagnostics.rs:240,325,338,638–658`，`isla/isla-lib/src/executor/stats/merge_timing.rs:98` | 合并诊断条目 | 摘要 96 字符、部分列表 8 条。键最多 4,096、每键 1,024 字节。样例每键 3、总数 1,000、行长 4,096。 | 截诊断摘要、键和例子。诊断，不动。 |
| `isla/isla-lib/src/executor/stats/region_progress.rs:89,213,235,249` | 区域进展 | footprint 采样 4,096，汇总至少 256 步且有回边，列表 64 条，站点 512 个后并入 `other`。 | 只限制诊断记录。诊断，不动。 |
| `isla/isla-lib/src/executor/merge_components.rs:353–359,371–374,403–440`，`isla/isla-lib/src/executor/merge_enumeration.rs:562–564,880–884` | `ISLA_ENUM_COMPONENTS` | 默认关闭。每分量最多 8 个见证，执行 64 次联合抽查。乘积溢出 `u128` 时记为缺失。 | 抽查结果用于诊断。查询错误可经 `finish(..)?` 传播，足以中止开启诊断的输出。保留诊断数值。 |
| `isla/isla-lib/src/executor/merge_glue.rs:38,115,242–266` | `ISLA_ENUM_GLUE_DETAIL` | 默认关闭。摘要 220/280 字符，首类域探查上限 256，超过时报告下界 257。 | 数值用于报告。详细诊断的查询错误可经 `counted?` 传播。保留诊断数值。 |
| `isla/src/isarch/exec.rs:1407–1421`，`isla/isla-lib/src/executor/merge_enumeration.rs:797,860` | 快照和进展报告 | 开启后每 15 秒或每 4,096 次报告，视入口而定。 | 控制打印频率。诊断，不动。 |
| `isla/src/isarch_main.rs:538–555,621`，`isla/src/isarch/exec.rs:1558–1562` | 路径、分片和单次 Z3 操作时限 | `--timeout`、`--smt-timeout` 缺省未设。分片可显式设 `timebox_s`。路径和分片时限同时给定时取较小值。 | 时间硬限制，保留。 |
| `isla/src/isarch/exec.rs:919–939,2399–2411`，`isla/src/isarch/fuzz/options.rs:96–102` | 终态模型与差分测试时限 | 终态模型默认 30,000 毫秒，实际中断需要对应构建 feature。差分测试单例默认 120 秒，范围 1–600 秒。 | 时间硬限制，保留。 |
| `isla/isla-lib/src/executor/sample_outputs.rs:114–136`，`isla/isla-lib/src/executor/sample_budget.rs:58–74` | 流式输出停滞时间 | 每 60 秒检查，连续 3,600 秒无进展或存在 `.stop` 文件时停止流式见证生成。 | 保留停滞时限与显式取消。 |
| `isla/src/isarch/resident.rs:43–46`，`isla/isla-lib/src/executor/stats/memory_stats.rs:161–165` | RSS/scope | 受审源码中的命中负责读取或估算内存。scheduler 配额由外部配置。 | 保留外部内存硬限制。 |

## 检索方法

对 `isla/isla-lib/src` 和 `isla/src` 的 Rust 源码执行以下扫描。逐项检查命中项的调用者、缺省与筛选后果。area 01–04 的直接责任文件只作交叉核对。

```sh
rg -n -g '*.rs' 'const [A-Z_0-9]*(MAX|LIMIT|CAP|BUDGET|DEPTH|QUOTA|BOUND|THRESHOLD)[A-Z_0-9]*' isla/isla-lib/src isla/src
rg -n -g '*.rs' '\.take\(|truncate\(|min\(.*[0-9]{3,}|[<>]=?\s*[0-9][0-9_]*\b|\b[0-9][0-9_]*\s*\.\.[=]?\s*[0-9][0-9_]*\b' isla/isla-lib/src isla/src
rg -n -g '*.rs' 'unwrap_or\([0-9_]{2,}\)|unwrap_or_else|default.*[0-9_]{3,}|with_max_[A-Za-z_]+\([0-9_]+\)' isla/isla-lib/src isla/src
rg -n -g '*.rs' '(usize|u64|u32|u16|u8|i64|i32|i128)::MAX|Some\(0\)|Some\(-1\)|retries|retry|attempt|sample|sampling|stride|checked_add|stop_reason|rlimit|quota|budget|max_[a-z]' isla/isla-lib/src isla/src
git -C isla log --all --oneline -G 'finite_domain_max' -- isla-lib/src src
git -C isla merge-base --is-ancestor bb0f4448 HEAD
git -C isla show 0c985a9f -- isla-lib/src/executor/region_merge.rs
git -C isla log --oneline -G '0\.\.=512' -- isla-lib/src/primop.rs
```

## 建议的改动清单

1. **属性入口**。在 `isla/src/property.rs:73–78` 改用 `TaskState::new()`，删除三处固定配额及因此未使用的导入。`isla-property129` 已采用此写法。
2. **枚举缺省**。在 `isla/isla-lib/src/config.rs:1608–1648,2018–2029` 将 `class_cap`、`path_cap` 改为缺省 `None`、显式正数 `Some(n)`。同步改 `executor/merge_enumeration.rs:425–434,608–621,683–691,795–814` 和 `executor/merge_parallel.rs:59–90,123–131,317–341`。完整类目录采用无配额语义。`isla/src/isarch/fuzz/classifier.rs:92–110` 保留每类一个 corpus entry。
3. **流式输出**。删除 `isla/isla-lib/src/config.rs:2031–2036` 的 250 亿字节注入。更新 `isla/src/isarch/samples.rs:143–149`、`executor/sample_outputs.rs:103–146` 和 `executor/sample_budget.rs:115–143`，让后端支持不限字节的流式落盘。显式限额继续携带停止原因、截断统计和正常结束标记。
4. **预测**。修改 `isla/isla-lib/src/config.rs:1646–1648,1994–2007` 与 `executor/merge_predict.rs:125–152,229–311,354–363`。默认执行精确计数，显式选择近似时才使用有限探测。`executor/merge_predict.rs:275–284` 的精确数以字符串输出，浮点统计字段可缺席。保留 `executor/merge_glue.rs:258–266` 的诊断用 256。
5. **代表和 judge**。在 `isla/isla-lib/src/executor/samples.rs:764–769` 让 `None` 直接读到 EOF。在 `isla/src/isarch/exec.rs:2187–2207,2306–2309,2430–2435` 明确代表和完整见证的输出口径。保留 `case_limit`、`case_quota`、`--pc-limit` 未设限和 `sample_stride=1` 的缺省。
6. **执行计数**。从 `isla/isla-lib/src/executor/execution_limits.rs:501–509,536–585` 追踪 Frame、事件、缓存和序列化中的计数及 fork 编号。优先消掉纯诊断计数溢出会中止执行的情形。加宽唯一编号时处理协议兼容并保留防回绕检查。
7. **验收**。让缺省枚举分别越过旧类上限和路径上限，对照串行、并行和流式输出的覆盖。核对单 binary 输出没有隐式字节预算，显式配额仍正确标记截断。有限域候选合入时覆盖超过 64 个已知值的情况。
