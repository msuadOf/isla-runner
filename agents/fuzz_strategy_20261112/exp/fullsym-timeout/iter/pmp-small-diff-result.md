# 小规模符号 PMP 差分结果（2026-11-17）

**PMP 缩到 4 项后，完整差分仍未完成。** 普通分叉侧在 45 秒包装外限内未完成探索／认证；区域合并侧得到 5 份接纳且路径内守卫、后态唯一的样本，但整体探索仍为 partial。已实际验证 TOR、NAPOT、M 模式 L=1／L=0 对照、U 模式全不匹配；跨界 STORE 尚未接纳。没有双向逐字段一致的证据，不能签“折叠语义差分 PASS”。这次也没有确认任何两侧语义不一致。

最直接的例子：M 模式、`lb x2,0(x1)`、地址 `0x800000c0`，第 3 项 NAPOT 的 R=0。输入只把 L 从 1 改为 0，合并侧分别返回 `Memory_Exception(E_Load_Access_Fault)` 和 `Retire_Success`，成功时 x2=`0x30`。这说明新样本确实走到了 PMP 开启的行为，不再全是 PMP OFF；但普通分叉侧没有给出对应认证结果，仍不是差分通过。

按简报要求，发现 4 项配置仍跑不完整后立即报告了该发现。随后只补同档 30 秒的局部样本检查，没有升级到 1–2 分钟以上或长跑。全部 6 个已提交任务已结束，无遗留进程；未取消／重启 daemon 或其他会话任务。

## 测试域与预算

这是**验证机制用的测试配置，不是产品配置，不减产品条目**。稳定目录为 [raw/pmp-small-diff-20261117](raw/pmp-small-diff-20261117/)。[pmp4.toml](raw/pmp-small-diff-20261117/pmp4.toml) 通过 includes 加载当前 `isla/configs/riscv64_xiangshan_fullsym.toml` 的逐字副本 `base-frozen.toml`，只覆盖：

```toml
includes = ["base-frozen.toml"]
[const_primops]
sys_pmp_count = "4 : %i64"
```

合并配置核对只有这一个字段变化。`sys_pmp_usable_count=32`、grain=10、64 项寄存器数组及其他设置均保留。只有循环检查数量变为 4，并未把数组截短。基础配置与 fef41037 工作树配置、上一轮冻结配置逐字一致；未计算哈希。

PMP 数组没有默认具体值，读取时仍创建符号值；两侧探索都没有使用 `--prestate`，也没有固定 x1/x2。六份具体前态只在 judge 阶段绑定，第 31 项移到 3，TOR 下界从 30 移到 2。其余输入沿用上一轮的显式构造，包括 Bare、MPRV=0、RV64I/S/U。L=0 对照除 sample_id 和 L 位外，与 L=1 输入完全相同。

`isla-lib/src/executor/region_merge.rs` 的 `DEFAULT_REGION_STEP_BUDGET=8192`，`TaskState::with_region_step_budget` 是内部接口，现有调用仅在 Rust 测试中；未找到 CLI、TOML 或环境变量入口。本轮未改执行器／Rust 测试，未跑小预算组。**分段路径未覆盖**，已有 Rust 分段测试不能代替本次真实 PMP 差分。

计算源码版本为 `fef41037`，二进制沿用上一轮冻结的 `iter/raw/merge-iterate-20261116/inputs/isarch-census`，IR 沿用 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`。同一二进制、IR、测试配置、Default 后端和 T32；A 不加 `--path-merging`，B 加该参数。A 的最后统计 `attempts=0`、`retained_merge_records=0`，确认普通分叉没有启用区域合并。本轮所有任务都在本机 `public-Super-Server` 上运行。

**每次提交前均明确：程序限时 30 秒，命令包装外限 45 秒（TERM 后最多 5 秒清理），scheduler 外限 1 分钟，T32。** 使用 `scheduler/scripts/append_queue.py`，未修改 daemon 配置。命令示例（相对各任务 cwd）：

```sh
timeout --signal=TERM --kill-after=5s 45s \
  ./lib/ld-linux-x86-64.so.2 --library-path ./lib ./isarch \
  -A rv64d.ir -C scenario.toml -T 32 --tastic default \
  --instruction-bits 0x00008103 \
  --judge-resident input.jsonl --judge-resident-out judged.jsonl \
  --timeout 30s --merge-diagnostics summary --path-merging \
  solve-state --clause=LOAD
```

A 删除 `--path-merging`；SB／SD 替换指令为 `0x00208023`／`0x0020b023` 及 clause=STORE。严格 B→A 使用 B 导出的完整 Sample，并将 resident 参数替换为 `--check-samples input.jsonl --check-samples-report report.json --check-samples-judge judged.jsonl`。完整 argv、环境和稳定输入位置都在对应 `*-task.json`。

## 实际结果

任务 ID 的共同前缀为 `pmp-small-diff-20261117-`。以下“接纳”仅针对已保存路径，不证明未完成路径也不能接纳同一输入。

| 后缀 | 模式／输入 | 保存路径 | 接纳／导出 | 总命令秒数 | 退出与结论 |
| --- | --- | ---: | --- | ---: | --- |
| `lb-a-30s-r1` | A，四份 LB 前态 | 最后周期快照 1487 | 0 份导出；无最终报告 | 46.107 | 124，45 秒包装外限；未到 resident 阶段 |
| `lb-b-30s-r1` | B，四份 LB 前态 | 8 | 4/4 | 38.650 | 1，探索 partial，execution-timeouts=6 |
| `sb-b-30s-r1` | B，NAPOT S STORE | 10 | 1/1 | 38.284 | 1，探索 partial，execution-timeouts=6 |
| `lb-b-to-a-30s-r1` | B→A 严格 J1，四份真实 Sample | 无最终报告 | 0 份导出 | 45.978 | 124，45 秒包装外限；认证未完成 |
| `sd-b-30s-r1` | B，跨界 U STORE | 17 | 无判定报告 | 41.267 | 缺 mip 导致 judge panic，scheduler 检出错误并终止该项，143 |
| `sd-b-30s-r2` | B，同一跨界输入新增 mip=0 | 9 | 0/1 | 40.191 | 1，探索 partial，execution-timeouts=20 |

A 的最后周期快照还含 1714 个已提交任务、1463 个已完成任务、219 个排队任务；这不是最终完整状态，不能把 1487 条保留路径当成完整探索。B 的 LB／SB／SD r2 的探索耗时分别为 30.735／31.429／35.487 秒，随后 resident judge 耗时约 1.012／0.344／0.109 秒。程序超时不是严格墙钟截断，所以另设了 45 秒包装外限。

### 哪些行为有真实样本

| 输入／sample_id | 特权级与配置 | 预期行为 | B 的实际结果 | A 侧／差分 |
| --- | --- | --- | --- | --- |
| TOR／0 | U，第 3 项 `0x09`，`[0x80000000,0x80001000)`；LB 地址 `0x80000040` | 允许读 | Success，x2=`0x30` | 未认证 |
| NAPOT／1 | S，第 3 项 `0x1b`，同一区间；SB 地址 `0x80000080` | 允许写 | Success，后态内存该字节=`0x5b` | 未运行 STORE 的 A 组；首组 A 已暴露完整探索阻塞 |
| 跨界／2 | U，第 3 项 `0x0b`；SD 地址 `0x80000ffe`、8 字节 | 原始访问跨界；冻结 IR 会拆分 | 尚未接纳 | 未认证 |
| 锁定／3 | M，第 3 项 `0x98`，NAPOT、L=1、R=0；LB 地址 `0x800000c0` | 拒绝读 | Memory_Exception / E_Load_Access_Fault，x2 保持原值 | 未认证 |
| 解锁／4 | 与 3 仅 L 位不同，第 3 项 `0x18` | M 模式绕过 R=0 | Success，x2=`0x30` | 未认证 |
| 全不匹配／5 | U，TOR 仍开启，LB 地址 `0x80002000` 在区域外，前 3 项 OFF | 四项都不匹配后拒绝 | Memory_Exception / E_Load_Access_Fault，x2 保持原值 | 未认证 |

上述 5 份 B 样本均 `guard_unique=true`、`post_unique=true`，在该侧所有已保存路径中各接纳一次；resident 报告的 `consistent_paths=0` 是该模式不与预填期望后态比较的计数方式，不能读成不一致。严格 B→A 没有导出任何样本，因此没有 A 产物可交给 B 反向认证；A→B 未运行。**双方前后寄存器、内存、结果逐字段相同这一验收条件没有达成，成对比较数为 0。**

这次确实测到了符号折叠：LB B 日志有 8 次 `pmpCheck` 调用，各出现 3 次 `loop_iteration_fold`，其中 5 次观察到 `loop_call_return`。条目在探索时仍是符号值，说明不是靠具体 PMP 条件直接剪掉循环。证据在 `lb-b-loop-evidence.json` 和原始日志；它仍不足以签收整条指令的全部输入域或 64 项产品配置。

### 跨界输入与接口错误

冻结 IR 中 `sys_misaligned_allowed_within_exp=0`、`sys_misaligned_byte_by_byte=false`，`vmem_write_addr` 调 `split_misaligned`，把上述 SD 拆为起址 `0x80000ffe/0x80001000/0x80001002/0x80001004` 的四次 2 字节访问。第一份在 TOR 内，其余在外，不能直接计为 `PMP_PartialMatch` 分支覆盖。本轮保留这一静态调用链记录；没有跨界输入的已接纳动态样本。

SD 首次失败是 `Type("缺少前态寄存器：mip")`：fef41037 的 judge 在检查输入是否匹配之前，就要求其他完成路径延迟读取的寄存器。它与既有 ablation 预接纳检查顺序问题一致，不能归因于两侧模型语义差异。按冻结 IR 的 `mip: Minterrupts { bits: bv64 }`，另建 `boundary-u-store-mip0-input.jsonl`，明确选择 mip=0，保留原输入和失败日志，未把补字段结果转署给旧样本。r2 不再报缺字段，但仍因探索 partial 没有接纳。准备脚本同步为以后生成的新输入显式包含 mip=0；已跑任务引用的旧输入没有覆盖。

## 阻塞与下一步

仅把 PMP 数量改成 4，并不足以让其余全符号输入不变的 LOAD 普通分叉和区域合并在短测内完成。合并侧能提供部分 PMP 行为的真实样本，普通分叉侧仍存在大量路径；本轮没有测出其全部成本来源，也不据此声称 PMP 折叠错误或某个热点是唯一原因。

继续签收所需的是：A、B 在同测试域完整结束，再把两侧导出的真实样本分别交给另一侧完成严格 judge，并比较全部前后寄存器、内存与结果字段。当前既没有完整 A/B，也没有完成的单向严格认证。若下一轮仍要求保留整条指令的其余全符号域，就需要解决该探索阻塞；若改做真实 IR 的函数级 `pmpCheck` 独立差分，须明确它验证的是函数关系，不替代完整 LOAD/STORE。分段机制另需可控小预算的验证入口。本轮不擅自增加其他配置钉值，也没有用 Sail C 模拟器替代规定的双向检查。

## 证据与工作树边界

- [准备脚本](prepare-pmp-small-diff.py)、[计划](pmp-small-diff-plan.md)、[状态](pmp-small-diff-status.md)。脚本是离线固定输入／任务构造工具，不实现 fuzz 流程。
- [配置差异](raw/pmp-small-diff-20261117/config-audit.json)、[六份候选清单](raw/pmp-small-diff-20261117/inputs/inputs-manifest.json)、[实际 B 样本（5 份）](raw/pmp-small-diff-20261117/b-accepted-samples.jsonl)。LB 单独的严格 J1 输入为 `b-lb-samples.jsonl`。
- [处理后汇总](raw/pmp-small-diff-20261117/summary.json)、`results.json`、各 `*-task.json`／`*.log`、[最终队列快照](raw/pmp-small-diff-20261117/final-queue-status.json)。6 项退出证据全部 `execution_confirmed=true` 且 `remaining_group_cleanup=false`，队列无本轮 running/queued。

所有样本、配置、任务、日志在主检出 agents 下的稳定目录，不在 Isla 工作树 output，不删除队列引用文件。Isla 工作树仍为 `fix/pmp-judge-samples-20261117@fef41037` 且干净；本轮没有 Rust 改动或 Isla 新提交，未合并、未 push，未移动父仓 gitlink、未改基础配置或模型。上一轮误放的文档提交已由用户撤回，本轮未重引入。

## 2026-11-17 接续 2：预算入口已实现，得到一份局部双向见证，完整验收仍未达成

**通用步数预算已实现并提交 `ae69da1c`；PMP=2 的 A 侧已按 1→2→5 分钟跑完允许的梯度，仍没有完整探索结果。** 最后一档 SB 导出了一份真实 A 样本，两个方向的对应后态逐字段相同；但 A 任务被外限截断，反向 B 检查也标为 `completed=false`，因此只支持这一个具体输入的已接纳路径，不支持全组完整双向认证或全局接纳唯一。PMP=4 的 1300／600 步探针都没有触发真正分段，分段验收也未完成。本节是最新结果；上文保留前轮适用版本及结果。

具体例子是 S 模式 `sb x2,0(x1)`，x1=`0x80000080`、x2=`0x5b`，PMP 第 1 项为 NAPOT RW。A 的 5 分钟档输出 `Retire_Success`，后态该字节为 `0x5b`；与原 B 样本的 **148 个前态寄存器、147 个后态寄存器、前后内存、result、ret_val、terminal 原样全等**。将这份 A 样本交给新 B 严格检查，报告为接纳 1、consistent 1、inconsistent 0；B 新导出的状态也与 A 原样全等。执行方式元数据（mode、路径签名、守卫编号）不参与架构状态比较，没有归一化或忽略某个架构状态字段。

### 新增的生产入口与验证

只改 Isla 工作树中的 4 个 Rust 文件：配置解析、`ExecutionLimits`、`TaskState` 和现有分段测试夹具。入口是通用 TOML 字段，不含任何模型名字：

```toml
[execution_limits]
region_step_budget = 1300
```

可放进 `-C` 配置，也可使用现有 `--execution-limits-config` 文件入口。缺省 `None` 沿用原 `8192`；允许 0，语义沿用内部零预算的立即拒绝区域推演并普通执行；负数、布尔、浮点、字符串拒绝。`enabled=false` 仍禁用该组配置。没有改变原分段／滚动算法、抽样限制、基础配置或模型。

验证与实施分别记录：

- 配置测试先失败，错误为 `Key region_step_budget is not allowed in [execution_limits]`；见 `config-red.log`。实施后 2 项定向测试通过，检查缺省值、0／1300／8192 实际传到 TaskState，以及非法类型和禁用配置；见 `budget-green.log`。
- 现有 10 项 `loop_segment_` 回归通过，夹具已改为通过新配置通道传预算，包含零预算及输入／结果关系保持；见 `segment-regressions-corrected.log`。它们不代替真实 PMP 分段提交证据。
- `cargo fmt --check`、release 构建及本次局部代码审查通过。构建见 `release-build.log`；仅有既有警告，未额外扩大测试。最初一次分段测试过滤器匹配 0 项，纠正后才得到上述 10 项结果，0 项运行不计通过。

工具为 rustc 1.93.1／cargo 1.93.1，沿用任务 JSON 指定的官方 Z3 5.4 库目录作为 native link search 与 rpath。定向命令为 `cargo test --release -j 2 -p isla-lib --lib region_step_budget -- --nocapture`；10项回归实际执行已构建测试二进制的 `loop_segment_ --nocapture` 过滤器，等效复验命令为 `cargo test --release -p isla-lib --lib loop_segment_ -- --nocapture`。构建命令为 `cargo build --release -j 2 --bin isarch`，cwd 均为 `.worktree/isla-pmp-judge`。

### PMP=2 的同域输入与 A 侧梯度

测试配置 `pmp2.toml` 仍用 includes，只把 `sys_pmp_count` 从 64 改到 2，其他基础字段保持，usable_count=32、grain=10、数组长度64均不改。前态有效条目移到 1，TOR 下界移到 0；PMP 条目在探索阶段仍全部符号，命令没有 `--prestate`，没有固定 x1/x2。按新简报不再追跨界，正式差分集合为原其余五份输入。

B 的 r3 见证组在 T32／程序30秒下导出四份 LB 和一份 SB，均在已保留路径上接纳且后态唯一，但探索 partial。A 各档使用同一份 B 真实样本、相同 PMP=2 配置、原 IR、Default 后端、T32、本机，关闭区域合并，严格 B→A 检查同时尝试保存路径缓存。每档确实不完整后才提交下一档：

| A 输入 | 程序限时 | 包装／scheduler 外限 | 实际总秒数 | 导出 | 退出与结论 |
| --- | --- | --- | ---: | ---: | --- |
| LB 四份 | 1 分钟 | 80／90 秒 | 81.733 | 0 | 124；没有最终报告 |
| SB 一份 | 1 分钟 | 80／90 秒 | 81.053 | 0 | 124；没有最终报告 |
| LB 四份 | 2 分钟 | 145／150 秒 | 147.342 | 0 | 124；没有最终报告 |
| SB 一份 | 2 分钟 | 145／150 秒 | 146.057 | 0 | 124；没有最终报告 |
| LB 四份 | 5 分钟 | 330／345 秒 | 333.190 | 0 | 124；没有最终报告 |
| SB 一份 | 5 分钟 | 330／345 秒 | 331.689 | 1 | 124；得到一份匹配见证，仍无最终报告 |

外层 TERM 另有最多5秒清理。5分钟档的最后周期快照中，LB／SB 分别仍有271／230个排队任务，保留12302／12835条终态路径；这些是周期快照，不是最终完整数。A 没有完整 manifest／检查收尾，不能从保留路径数或那一份输出推成完整探索。达到5分钟档后未继续升级。

| 行为 | B 见证 | B→A | A→B |
| --- | --- | --- | --- |
| TOR U LOAD、L=1 M LOAD、L=0 M LOAD、U 全不匹配 | 四份已接纳、路径内唯一 | 1／2／5分钟各档均没有导出对应 A 样本 | 无 A 产物可执行 |
| NAPOT S STORE | 一份已接纳、路径内唯一 | 5分钟档导出匹配 A 样本，全字段比较相等；任务未完整收尾 | T32／程序30秒／包装45秒／scheduler1分钟，接纳1、consistent1；整体仍 partial |

反向 B 的严格报告明确 `completed=false`、execution-timeouts=6。因而双方**有一对具体样本的局部互认证据，没有完整双向验收**；没有发现该对样本的语义不一致，也没有把未完成／零输出认作语义反例。A 使用原 fef41037 冻结二进制；预算组与 A→B 使用 ae69da1c 对应构建，缺省预算未变。所有组 IR 均为原 `exp/cache/inputs/rv64d.ir`，没有更换模型或用哈希判定样本有效性。

### 小预算实际测到了什么

以下为独立 PMP=4 机制探针，输入仍使用第1项、其余项OFF的具体前态供末端 judge，探索时这些项仍是符号值。它们与 PMP=2 的正式差分组分别记录，不跨配置签一致。两项都从程序30秒起步、T32、包装45秒、scheduler1分钟；本机优先，1300组因本机在跑A而由4090执行，600组在本机。没有作跨节点性能比较。

| 配置预算 | 结果 | 接纳／导出 | 实际分段提交 | 已记录滚动收敛事件 | 最后统计的 step_budget 拒绝 |
| --- | --- | --- | ---: | ---: | ---: |
| 1300 | 34.456秒、退出1；探索partial、11条执行超时 | LB 4/4，路径内守卫／后态唯一 | 0 | 51 | 72 |
| 600 | 46.406秒、包装外限退出124；无最终检查报告 | 0份导出 | 0 | 105 | 612 |

分段数按 `merge_timing_site` 最新快照中 `outcome=segmented` 的 root 提交计数统计，同时核对 `loop_segment` 事件：两项都为0，`pmpCheck` 提交数也为0。滚动次数是该事件的总记录数，不能当成分段次数或性能收益。1300组使用远端**完整** `work/stdout.log` 及原始产物核对，没有用被截短的 client 日志尾部冒充完整统计。

原因边界已核实：`region_merge.rs::preflight` 在实际回边上为滚动迭代续配预算；根循环收敛时还优先进入 `iterative && single_work && exit_spine` 分支。因此“2×约650步”不是累计两轮后必须切段的上限。1300仍可逐轮滚动；600增加预算拒绝和普通执行，并未让本次运行转入分段。**本轮没有真实分段产生的样本，不能执行或签收分段样本与 A 的互验。** 不据这两档结果推断所有输入／所有预算都无法分段，也没有为凑提交数改算法或额外增加策略开关。

### 输入修补、原始证据与收尾

新建输入显式选择 mip=0、mtime=0，不是补造旧导出样本的后态：首轮缺mtime；第二轮暴露出我构造的 mip 少了一层类型化 bits 对象，导致解析 panic；修正为 `{"struct":{"bits":{"bits":"...64位..."}}}` 并递归检查所有寄存器后，r3才得到上述五份见证。两轮失败原样保留，不计认证通过。为兼容该版本“匹配前要求其他路径读取字段”的限制，严格 J1 输入把原构造前态中未被对应已接纳路径读取的字段补回；已有导出字段逐项核对相等，未填造期望后态。

A 的第一版2分钟包装命令位置写错，LB／SB均以127在启动阶段失败，未进入求解。修正并检查 loader／全部输入后，以新 ID r2 重跑；表格只列真正执行的2分钟档，不把启动失败当探索超时。

全部数据在 [raw/pmp-small-diff-2-20261117](raw/pmp-small-diff-2-20261117/)：`pmp2.toml`／`pmp4-budget*.toml`、`inputs-v3/`、`b-*-complete-input-samples.jsonl`、`a-sb-complete-input-samples.jsonl`、对应task JSON／日志／原样judge输出。主要处理后证据为 [summary.json](raw/pmp-small-diff-2-20261117/summary.json)、[单样本双向字段比较](raw/pmp-small-diff-2-20261117/sb-bidirectional-field-comparison.json)、[退出审计](raw/pmp-small-diff-2-20261117/final-exit-audit.json)；[收集脚本](collect-pmp-small-diff-2.py)仅处理本轮任务，不实现fuzz流程。17个队列项均已退出或取消，全部有执行退出确认，待清理进程组和在途任务均为0；没有取消／重启daemon或其他会话任务，所有队列引用文件保留。

**剩余阻塞有两项**：A 在允许的最高5分钟档仍不完整；小预算只改变了滚动／回滚成本，没有提供本轮所需的真实分段见证。下一步可由主线决定做真实 IR 的函数级 PMP 差分以隔离其他全符号域，或继续解决整条指令的普通分叉探索；独立分段验收则需要能单独选择该机制的验证入口或合适的执行形状。这些会改变下一轮验证方案，本轮不擅自增加配置钉值、延长预算或改合并算法。

源码仅提交到 `fix/pmp-judge-samples-20261117@ae69da1c`，工作树干净；没有文档／脚本进入 Isla 提交，未合并、未push、未移动父仓gitlink，产品基础配置和模型未改。通用配置入口实施完成；整组完整差分及真实分段验收仍未达成。
