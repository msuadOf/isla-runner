# 追加任务：defer 下常量假断言按"死臂"处理（对齐普通模式），小步实验

## 背景（已核实，代码依据）
- isarch 用乐观断言（isla/src/isarch_main.rs:631）。断言条件为具体 false 时 `optimistic_assert` 不发查询，直接返回 AssertionFailure（isla-lib/src/primop.rs 约 310–315）；isarch/exec.rs 约 2777 行把该路径丢弃，只计 assertion_filtered_paths，不进 DAG，不算 error。
- 非 defer 的区域合并已有同语义：断言失败的臂走 `solver.commit_dead_transaction()`（isla-lib/src/smt/transaction.rs:353-361；调用点 isla-lib/src/executor/region_merge.rs 约 680、1515）：撤销该臂事件，向父层加入 `¬g`（g 为该臂完整到达守卫），臂记 None，不参与合并。
- pmpMatchAddr 的 NA4 分支 `assert(sys_pmp_grain < 1)`（sail-riscv/model/pmp/pmp_control.sail:77）；配置 sys_pmp_grain=10（已对照香山 PlatformGrain=12、PMPOffBits=2、G=10 核实），条件是常量 false。Sail pmpWriteCfg 保证真实写入路径不会产生 NA4，但全符号前态不经过写入路径，所以前态里 A=0b10 的取值存在；普通模式靠该断言把这些前态丢掉。
- 上一轮（result.md "验证域修订：最终结论"）：defer+断言义务候选里，这个常量假断言被当成"符号断言义务"（STORE 根 symbolic_assertion 932 次均在 pmpMatchAddr@15），出口检查必 SAT 回退。这与普通模式语义不一致。
- 评审结论（Fable，已被用户听取）：不要新建义务机制，让常量假断言走已有 `commit_dead_transaction` 路径；`¬g` 必须是完整到达守卫（含"前面各轮都未提前返回"），不能简化成无条件 `A_i≠NA4`，否则会误删"前面某轮已匹配并提前返回、后面第 i 项是 NA4"的前态。

## 本任务目标
让 defer 候选下的"具体 false 断言"走死臂路径，使区域内零查询、出口零查询、不因此回退；符号断言保持上轮行为（义务/回退）不变。通用，Isla 代码不得含 RISC-V/模型名或位置特判。只改默认关闭的 defer 候选路径，不改默认行为。

## 步骤（严格按序，每步写数据；到停止点就停）
1. **只读定位（不跑 cargo/isarch，约 10 分钟内）**：
   a. 找出 defer 路径里具体 false 断言为什么没走 commit_dead_transaction，而被计成 symbolic_assertion 义务/拒绝（给出文件:行号）。
   b. 对现有 544（或手头全部）义务记录，按"断言源位置 + 条件是具体 false / 符号"分组计数。缺字段则从 dump/日志推断，不要重跑长测；写明哪些是推断。
2. **先写失败测试（TDD）**，放在已有 region 测试模块，沿用现有合成 IR 夹具：
   - T1：循环 3 轮，每轮 match，某臂含常量 false 断言；比较合并结果与逐路径枚举的前态条件是否逻辑等价。
   - T2（关键）：第 0 轮已匹配并提前返回、第 1 轮才含常量 false 断言的臂；该前态必须保留（区分带守卫的 ¬g 与无条件 A≠NA4）。
   - T3：符号断言（条件为符号）保持上轮行为（义务检查/回退）。
   - T4：断言之后有写出的臂仍被拒绝，不能静默丢弃。
3. **最小实现**让 T1–T4 过；`cargo fmt`；区域套件、查询去重套件、义务测试回归全过。
4. **小配置 judge**（沿用已有 pmp2 小配置，PMP count=2，其余冻结）：两份具体输入——第 0 项 A=NA4 应被过滤；第 0 项匹配且第 1 项 A=NA4 应被接受且后态一致。candidate 开/关结果必须一致。
5. **STORE 30 秒短测，LOAD 同**：同二进制开关对照，-T 32，程序限时 30 秒，包装 35 秒，scheduler 外限 1 分钟，4090 优先（`nodes:["public-4090server"]`，不指定 preston）。记录：64 轮区域提交次数、出口查询次数与回退次数、终态吞吐 terminals/min、RSS，以及区域提交之后下游单次查询耗时分布（这是 Fable 点出的最大未知数，必须量）。
6. 只有第 5 步已出现 64 轮区域提交，才升 1–2 分钟；否则停下写数据。

## 停止判据
- 步骤 1 证明常量 false 断言并非本改动能解决（例如拒绝主要来自符号断言或其他站点）→ 停，写分组数据交用户。
- T2 无法通过（带守卫的 ¬g 与普通模式不等价）→ 停，写反例。
- 步骤 5 出现真实回退/区域仍不提交 → 停，写原因，不加新机制。
- 任意单步 30 分钟无进展、RSS 撑爆 → 停。

## 规则
- 只改自己的独立工作树（沿用 `.worktree/isla-timeout-iter-segment-dedup`，分支 fix/fullsym-segment-dedup-20261116）；git 写操作（commit/merge/push）由 Claude 做，你不提交、不 push；不动基础配置、Sail 模型、默认行为。
- 不许使用 workaround（不用 ordered_symbolic_retries、不具体化前态、不关 PMP/非对齐、不减条目）。
- 文档写主检出绝对路径；结果追加到本目录 result.md 新章节"常量假断言死臂"，更新 status.md；中文；先结论后例子；写清未验证。
- 长任务（步骤 5）通过 scheduler 提交，在本回合内轮询状态直到出结果、写入报告后才结束回合；不得 nohup/setsid/& 或自写排队脚本；节点调度交给 scheduler。每次提交前写明程序限时与外限。
- 不要过度测试；到停止点就停。
- 术语：fuzzing 语境一律写 corpus / corpus entry，不写"种子"。
