# Area 06｜Sail-RISC-V workaround 配置审计

**78 份 TOML 仍有 284 个待关闭条目。其中 278 个由 76 个 `make solve-*` 专用目标默认加载，另外 6 个只有显式加载对应文件时才生效。** 本次配置迁移去除了 0 项。相对旧的 79 份配置基线，较早的两个提交已删除 5 项。当前 TOML 中的时间限制、内存限制和诊断上限均为 0 项。

审计已完成。目标目录所在的 `/data1` 挂载为只读，指定的 `area-06-workaround-configs.md` 未创建。完整报告和可供脚本读取的行号清单见下文。审计只读源码、配置和 Git 历史，未运行 `cargo` 或 `isarch`。

## 当前限制怎样生效

每个标量键、区域表或配额表计一项。`sample_bias` 与 `sample_bias_direction` 计入所属区域。`on_limit_reached` 是达到限制后的处理策略，计在待关闭条目中。

| 文件:行号 | 名称或键 | 当前配置值和默认加载数 | 对探索或结果的影响 | 去除方案 |
|---|---|---|---|---|
| 逐文件清单「分支」列 | `max_forks_per_branch` | `1`，75 项，默认加载 73 项 | 这些文件都没有 `limit_filter`。加载后，该配置覆盖整次执行。一条路径在同一分支位置和调用上下文的第二次 fork 会触发限制，符号值具体化时也会限制对剩余值域的 fork。被省掉的分支或取值无法进入后续 DAG。 | 注释赋值，缺省为 `None`。 |
| 逐文件清单「区域」列 | `[[execution_limits.path_merge.regions]]`，`kind = "fork_limit"` | 129 项，默认加载 127 项。122 项为 `1`，7 项为 `0`，后者全在 `vvtype.toml`。 | 源码位置命中后，按路径、区域及分支位置和调用上下文计数。`0` 在首次 fork 就触发限制，`1` 在同一计数位置的第二次 fork 触发。被省掉的条件臂或剩余值域无法进入后续 DAG。 | 注释整个表，包含表头、预算、源码坐标和采样字段。 |
| 逐文件清单「区域」列中带 `/` 的区间 | `sample_bias`、`sample_bias_direction` | 24 个区域设置，全部默认加载。分母为 `16`、`256`、`65536`、`4294967295`，分别有 8、10、3、3 项。 | 命中带偏置的区域并进入分支采样时，哈希取模为 0 才优先选配置指定的方向。在 `vxtype.toml` 的三处区域，指定方向的优先条件为 `1/4294967295`。这是采样偏好，实际走向还受可满足性判定影响。 | 随所属区域表一起注释。 |
| 逐文件清单「到限」列 | `on_limit_reached` | `"concretize"`，78 项，默认加载 76 项 | 达到 fork 上限后，条件分支只继续一个具体方向。符号值具体化处只保留当前求解模型，舍弃已知可满足的剩余值域。 | 与预算同时注释。执行器的缺省处理策略仍为 `Truncate`，所以只去掉这一行会让仍有预算的路径改为截断。 |
| `vvtype.toml:32–33`、`vxsg.toml:22–23` | `[execution_limits.case_quota]` | `Illegal_Instruction = 2`，2 项，均默认加载 | 执行结束后，按助记符、完整 `test-ins`、返回类别分组，对每组最多保留 2 个非法指令用例。直接影响 `gen` 输出中的见证数量，DAG 的构建和路径条件在此前已经确定。 | 注释整个配额表。省略该表时无配额。 |

默认加载指当前 `isla/scripts/run.mk` 为专用目标追加 `--execution-limits-config`。isarch 读取后会整体替换主 ISA 配置的 `execution_limits`。不带该选项的普通调用不会自动载入这些 Sail-RISC-V 文件。`vfmerge.toml`、`vfmv.toml` 仍有各 3 个条目，两者的 Make 专用目标目前只选 ISA 配置。区域是否实际触发取决于本次 IR 能否解析文件及匹配位置、相应控制流是否可达，以及执行是否走到 fork 判断。源码显示，区域合并成功时可以在普通 fork 限制判断之前继续执行。本次未用运行数据确认触发次数。 [Make 加载入口](/data1/baiyifan/workplace/isla-runner/isla/scripts/run.mk:109) · [isarch 配置替换](/data1/baiyifan/workplace/isla-runner/isla/src/isarch_main.rs:662) · [普通 fork 入口](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor.rs:2242) · [剩余值域处理](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor.rs:3111) · [用例配额](/data1/baiyifan/workplace/isla-runner/isla/src/isarch/exec.rs:1237)

全量 TOML 中没有 `limit_filter`、`branch_limit`、`merge_policy`（包括 `Off`／`Adaptive`）、`max_forks_per_path`、`max_backjumps_per_loop`、`max_path_depth`、`max_fork_pct_*`、区域步数／嵌套／片段上限、`finite_domain_max`、`rlimit`、`bool_proof_rlimit`、终态过滤和其他采样或枚举上限。`vvtype.toml:6–7` 的“每条指令不超过 100 条”是注释里的目标。该文件第 16–18 行关于不同 IR 分支位置共享区域预算的说明已经过时。当前实现按区域和 `ControlFlowScope` 计数。 [区域预算实现](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/executor/execution_limits.rs:433)

每份文件还包含 `strict = false` 与 `ir_sha256`，合计 156 个来源校验字段。现有值使 IR 哈希不匹配时发出告警并继续，保留即可。 [IR 哈希检查](/data1/baiyifan/workplace/isla-runner/isla/src/isarch_main.rs:380)

## 逐文件关闭清单

所有文件都位于 `sail-riscv/configs/isla/workarounds/`。前四个数据列是 TOML 原始行号，区间**包含首尾**，`-` 表示无条目。分支列的值统一是 `1`，到限列统一是 `"concretize"`，配额列统一是 `Illegal_Instruction = 2`。区域列使用 `起行-止行=预算`，可选后缀 `/分母f` 或 `/分母j` 表示分别偏向 `fallthrough` 或 `jump`。带偏置时，区域起行加 3 和加 4 分别是两个采样键。最后一列是默认绑定的 `isla/scripts/run.mk` 行号。

| 文件 | 分支 | 到限 | 区域 | 配额 | 默认绑定 |
|---|---:|---:|---|---:|---:|
| masktypei.toml | - | 9 | 23-30=1 | - | 112 |
| masktypev.toml | - | 12 | 17-24=1 | - | 113 |
| masktypex.toml | - | 9 | 14-21=1 | - | 114 |
| mvvtype.toml | 9 | 10 | 19-26=1, 32-41=1/16f, 43-52=1/16f, 54-63=1/16f, 65-74=1/16f, 78-87=1/16j, 94-103=1/65536j | - | 115 |
| mvxmatype.toml | 6 | 7 | 10-17=1 | - | 120 |
| mvxtype.toml | 6 | 7 | 10-17=1, 20-27=1 | - | 116 |
| nistype.toml | 6 | 7 | 10-17=1 | - | 121 |
| nitype.toml | 6 | 7 | 10-17=1, 20-27=1 | - | 122 |
| nvtype.toml | 5 | 6 | 8-15=1, 17-24=1, 26-35=1/65536j | - | 130 |
| nxstype.toml | 6 | 7 | 10-17=1 | - | 131 |
| nxtype.toml | 6 | 7 | 10-17=1, 21-28=1, 33-42=1/65536j | - | 132 |
| rivvtype.toml | 7 | 8 | 14-23=1/16f, 26-33=1, 36-43=1 | - | 145 |
| rmvvtype.toml | 7 | 8 | 12-19=1, 23-30=1, 34-41=1 | - | 146 |
| vabs_v.toml | 6 | 7 | 11-18=1 | - | 195 |
| vaesdf.toml | 6 | 7 | 13-20=1 | - | 166 |
| vaesdm.toml | 6 | 7 | 16-25=1/256f | - | 167 |
| vaesef.toml | 6 | 7 | 13-20=1 | - | 168 |
| vaesem.toml | 6 | 7 | 16-25=1/256f | - | 169 |
| vaeskf1_vi.toml | 6 | 7 | 13-20=1 | - | 170 |
| vaeskf2_vi.toml | 6 | 7 | 14-21=1 | - | 171 |
| vandn_vv.toml | 6 | 7 | 12-19=1 | - | 147 |
| vandn_vx.toml | 6 | 7 | 12-19=1 | - | 148 |
| vbrev8_v.toml | 6 | 7 | 12-19=1 | - | 154 |
| vbrev_v.toml | 6 | 7 | 12-19=1 | - | 153 |
| vclmul_vv.toml | 7 | 8 | 14-21=1 | - | 151 |
| vclmul_vx.toml | 7 | 8 | 14-21=1 | - | 152 |
| vclmulh_vv.toml | 7 | 8 | 14-21=1 | - | 149 |
| vclmulh_vx.toml | 7 | 8 | 14-21=1 | - | 150 |
| vclz_v.toml | 6 | 7 | 12-19=1 | - | 156 |
| vcpop_m.toml | 6 | 7 | 12-21=1/256f | - | 189 |
| vcpop_v.toml | 6 | 7 | 14-23=1/256f, 27-34=1 | - | 188 |
| vctz_v.toml | 6 | 7 | 12-19=1 | - | 157 |
| vexttype.toml | 7 | 8 | 11-18=1, 21-28=1, 31-38=1, 41-48=1 | - | 144 |
| vfirst_m.toml | 6 | 7 | 11-18=1 | - | 190 |
| vfmerge.toml | 7 | 8 | 13-20=1 | - | - |
| vfmv.toml | 7 | 8 | 12-19=1 | - | - |
| vghsh_vv.toml | 6 | 7 | 17-26=1/256f | - | 172 |
| vgmul_vv.toml | 6 | 7 | 15-24=1/256f | - | 173 |
| vicmptype.toml | 6 | 7 | 10-17=1 | - | 125 |
| vimctype.toml | 6 | 7 | 11-18=1 | - | 134 |
| vimstype.toml | 6 | 7 | 10-17=1 | - | 124 |
| vimtype.toml | 6 | 7 | 11-18=1 | - | 133 |
| viota_m.toml | 6 | 7 | 12-21=1/256f, 25-32=1 | - | 194 |
| visg.toml | 6 | 7 | 11-18=1 | - | 141 |
| vitype.toml | 7 | 8 | 11-18=1, 21-28=1, 30-37=1, 39-46=1, 48-55=1, 57-64=1, 66-73=1, 75-82=1, 84-91=1, 93-100=1, 102-109=1, 111-118=1, 120-127=1 | - | 123 |
| vmsbf_m.toml | 6 | 7 | 12-21=1/256f, 24-31=1 | - | 191 |
| vmsif_m.toml | 6 | 7 | 12-21=1/256f, 24-31=1 | - | 192 |
| vmsof_m.toml | 6 | 7 | 13-22=1/256f, 25-32=1 | - | 193 |
| vmtype.toml | 6 | 7 | 13-20=1 | - | 140 |
| vmvrtype.toml | 6 | 7 | 10-17=1 | - | 143 |
| vrev8_v.toml | 6 | 7 | 12-19=1 | - | 155 |
| vrol_vv.toml | 7 | 8 | 14-21=1 | - | 158 |
| vrol_vx.toml | 7 | 8 | 14-21=1 | - | 159 |
| vror_vi.toml | 7 | 8 | 14-21=1 | - | 160 |
| vror_vv.toml | 7 | 8 | 14-21=1 | - | 161 |
| vror_vx.toml | 7 | 8 | 14-21=1 | - | 162 |
| vsha2ms_vv.toml | 6 | 7 | 14-21=1 | - | 177 |
| vsm3c_vi.toml | 6 | 7 | 13-20=1 | - | 174 |
| vsm3me_vv.toml | 6 | 7 | 15-22=1 | - | 175 |
| vsm4k_vi.toml | 6 | 7 | 13-20=1 | - | 176 |
| vvcmptype.toml | 6 | 7 | 10-17=1 | - | 126 |
| vvmctype.toml | 6 | 7 | 11-18=1 | - | 135 |
| vvmstype.toml | 6 | 7 | 11-18=1 | - | 138 |
| vvmtype.toml | 6 | 7 | 11-18=1 | - | 139 |
| vvtype.toml | 25 | 26 | 45-52=0, 58-65=0, 74-81=0, 89-96=0, 108-117=0/16j, 128-135=0, 142-149=0 | 32-33 | 111 |
| vwsll_vi.toml | 6 | 7 | 12-19=1 | - | 163 |
| vwsll_vv.toml | 6 | 7 | 12-19=1 | - | 164 |
| vwsll_vx.toml | 6 | 7 | 12-19=1 | - | 165 |
| vxcmptype.toml | 6 | 7 | 10-17=1 | - | 127 |
| vxmctype.toml | 6 | 7 | 11-18=1 | - | 136 |
| vxmstype.toml | 6 | 7 | 11-18=1 | - | 137 |
| vxmtype.toml | 6 | 7 | 10-17=1 | - | 128 |
| vxsg.toml | 6 | 7 | 11-20=1/16j, 26-33=1 | 22-23 | 129 |
| vxtype.toml | 7 | 8 | 13-20=1, 23-30=1, 34-41=1, 44-51=1, 54-61=1, 65-72=1, 79-88=1/4294967295f, 93-102=1/4294967295j, 108-117=1/4294967295j | - | 117 |
| zvabdtype.toml | 6 | 7 | 13-20=1 | - | 180 |
| zvksha2type.toml | 6 | 7 | 14-21=1 | - | 178 |
| zvksm4rtype.toml | 6 | 7 | 14-21=1 | - | 179 |
| zvwabdatatype.toml | 7 | 8 | 15-22=1 | - | 182 |

## 已去除的 5 项

| 旧版本文件:行号 | 旧键和值 | 原影响 | 当前状态 |
|---|---|---|---|
| `4f2ac293` 的 `vexttype.toml:38–44` | `region_fork_limits`，`1` | 限制 `get_start_element` 旧陷阱分支的重复 fork。 | `c70482a7` 删除，缺省不生效。 |
| `4f2ac293` 的 `vxtype.toml:13–19` | `region_fork_limits`，`1` | 限制 `init_masked_result` 调用的 `vstart` 合法性检查分支。 | `c70482a7` 删除，缺省不生效。当前文件第 10–12 行仍留有旧注释，紧随其后的区域预算指向逐 lane 饱和运算。 |
| `b88854b1^` 的 `mvvcompress.toml:6` | `max_forks_per_branch = 1` | 限制同一分支位置的重复 fork。 | `b88854b1` 删除整个文件，缺省不生效。 |
| `b88854b1^` 的 `mvvcompress.toml:7` | `on_limit_reached = "concretize"` | 到限时只继续一个方向或保留当前求解模型。 | 同上。 |
| `b88854b1^` 的 `mvvcompress.toml:11–17` | `region_fork_limits`，`1` | 限制逐 lane 压缩循环内的重复 fork。 | 同上。 |

`isla/scripts/run.mk:142` 仍给 `solve-MVVCOMPRESS` 传已删除的 `mvvcompress.toml`。按当前加载源码，默认调用会在打开配置文件时返回错误，无法进入符号执行。父仓固定的 Isla `0bc1af75` 也保留该绑定。这是旧文件删除后留下的入口故障，该行不计入 284 项现存配置。 [Make 绑定](/data1/baiyifan/workplace/isla-runner/isla/scripts/run.mk:142) · [配置文件读取](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config.rs:1795) · [命令行错误处理](/data1/baiyifan/workplace/isla-runner/isla/src/isarch_main.rs:593)

## 检索与复核

- 用 `rg --files --hidden --no-ignore sail-riscv/configs -g '*.toml'` 枚举全目录。78 份 TOML 全部在 workaround 目录。检索表头及 `limit_filter|branch_limit|fork_limit|merge_policy|mode|max_forks|max_backjumps|max_path_depth|max_fork_pct|on_limit_reached|quota|bias|budget|finite_domain|rlimit|timeout|rss|diagnostic|enabled`，再用 Python `tomllib` 递归枚举所有键和值，区分活动配置和注释。
- 用 `git ls-tree`、`git status`、`git show` 与 `git log` 核对基线和实际内容。Sail-RISC-V 工作树与父仓 gitlink 同为 `d877550e`，`configs/` 干净。Isla 加载行为使用实际检出的 `f983744c` 核对。将 78 份文件的新区域表还原成旧键并逐文件比较 `d877550e^`，解析后的配置完全相等。旧基线的区域数按 `4f2ac293` 的 132 项、`c70482a7` 的 130 项、`b88854b1` 的 129 项逐步核对。
- 在内存中按表模拟注释，并重新解析全部 78 份文件。合计注释 1,237 行活动 TOML，每份解析结果只剩 `[execution_limits]` 下的 `strict` 与 `ir_sha256`。同时将现存文件名和 Make 绑定逐一交叉核对，得到 76 个有效默认绑定、2 个无默认绑定文件、1 个指向已删除文件的绑定。

## 建议的改动清单

1. 按逐文件表注释「分支」「到限」「区域」「配额」四列的全部行。按 `|` 取列，区域列按逗号拆项，取 `=` 左侧作为首尾行号。每个区域和配额表的表头也加 `# `。选择注释是为了保留旧值和坐标，便于审阅差异及回退。
2. 保留 `[execution_limits]`、`strict = false` 和 `ir_sha256`。独立配置加载器要求顶层表存在，且 `enabled = false` 与其他字段共存会被校验拒绝。应用后重新解析，预期每份文件只剩这两个活动键。 [独立文件解析](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config.rs:1795) · [开关校验](/data1/baiyifan/workplace/isla-runner/isla/isla-lib/src/config.rs:1908)
3. 将 `isla/scripts/run.mk:142` 的失效绑定交给 Make 入口负责人删除，恢复 `solve-MVVCOMPRESS` 的配置加载。若还要求 `make solve-*` 继承 `-C` 中的合并和求解设置，由入口负责人同步解除其余 76 个默认绑定。只注释 Sail 配额后，带来源校验的独立文件仍会整体覆盖 `-C` 中的 `execution_limits`。
