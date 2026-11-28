# 继续帧汇合选边与守卫公因子

固定 SD (4,2) 的第二段 PTE 已直接读取首段真实写出的 RAM，R6 通过这项验收。全矩阵与基点逐格一致。守卫公因子通过定向等价验证，R7 的 1.5 倍门槛仍未达到。SD 写侧 PMP 从首段 7.318 秒增至第二段 28.661 秒，后两段的写侧采样到程序限时仍未到达。

候选位于 Isla 私有分支 `perf/merge-select-20261128`。从 `be425348` 创建工作树，合入 L 组测试后以 `ed9f52b0` 为矩阵基点。选边和守卫公因子分别提交为 `e3933650`、`e23fd022`。

## 冻结 SD (4,2) 中失效的判断

首段写把 RAM 更新为 `52760`。`checked_mem_write` 随后生成两层汇合数组 `52761 = ite(B,0,52760)` 和 `52765 = ite(A,52761,0)`，其中 `0` 是原 RAM 的符号编号。真实写根 `vmem_write_addr@218` 的成功标签判断是 `52779=true`，由标签定义可得 `A=true`、`B=false`。

| 观测点 | 臂、守卫 | RAM | 选择器及绑定 |
| --- | --- | --- | --- |
| `@218` 分支前 | 臂 2，父条件 `45939` | `52765` | 标签比较结果 `52779` |
| 失败臂第一条指令 `@219` | 臂 172，`!52779` | `52765` | 两个选择器均未定 |
| 成功臂第一条指令 `@231` | 臂 173，`52779` | `52765 → 52765` | 两个输出都有汇合标记，四个子绑定均匹配。推出了 `B=false`，外层 `A` 未匹配 |
| `@234` | 臂 173，`45939 ∧ 52779` | `52765` | 成功继续 |
| 第二段首次 PTE 读 | 读表臂 250 | `52765` | 仍带前一段的成败选择 |

阻断点是外层选择器的原生 AST 匹配。选边从输出数组向下走，外层未定就无法继续消费已推出的内层方向。直达汇合也存在另一处遗漏，由红测确认其标签定义缺少汇合来源。 [现场选边](../../.worktree/isla-merge-select-20261128/artifacts/diag600/raw.log#L26423) · [诊断摘要](../../.worktree/isla-merge-select-20261128/artifacts/diag600/merge-select-summary.json) · [直达汇合红测](../../.worktree/isla-merge-select-20261128/artifacts/test-red-r2.log)

## 实现

- 在 `smt/join_selection.rs` 保留原生判断，并保存在定义时捕获的布尔和标签关系。真合取、假析取分别向下推导。标签比较只在一个同宽 ITE 子项仍可能成立时确定方向。构造新定义时检查所引用的绑定身份，保存点回滚和检查点重放按绑定生命周期恢复关系。 [选边实现](../../.worktree/isla-merge-select-20261128/isla-lib/src/smt/join_selection.rs)
- 在实际继续帧替换当前数组与活跃槽位，覆盖寄存器、调用者栈、返回槽和重试操作数。顺序 RAM 构造新 `Select` 前以当前事务冻结的守卫核对数组。下一次局部汇合直接消费两条到达帧的当前版本。计划和直达两条通路都为真实汇合登记来源。 [继续帧](../../.worktree/isla-merge-select-20261128/isla-lib/src/executor/region_merge/specialize.rs) · [读前核对](../../.worktree/isla-merge-select-20261128/isla-lib/src/memory/sequential.rs) · [当前版本合并](../../.worktree/isla-merge-select-20261128/isla-lib/src/executor/region_engine.rs)
- 折叠时精确匹配 `P∧q` 和 `P∧!q`，状态值用 `q` 选边，完整到达域为 `P`。臂条件与发布仍使用绝对条件，并集中的重复布尔字面量只保留一次。定向测试逐输入核对域内新旧值相等、域外不可达，也覆盖右臂额外受限时保留原值选择。 [守卫公因子](../../.worktree/isla-merge-select-20261128/isla-lib/src/executor/region_engine/join_groups.rs) · [守卫红测](../../.worktree/isla-merge-select-20261128/artifacts/test-r7-red.log)

## 验证

- 定向测试先红后绿。直达标签的来源为旧实现红测，守卫公因子用域外选择见证旧实现失败。候选通过两层标签选边、取反和未定方向、输入载荷保留、寄存器、检查点、远端 RAM 符号重命名及重绑定测试。顺序 RAM 用同址读回写入的符号字节，该字节决定下一段地址。测试直接核对新读等式的 `Select` 使用真实写入版本，并核对事务退出后只剩原数组。结构选边及读前核对新增原生查询 **0**。 [标签红测](../../.worktree/isla-merge-select-20261128/artifacts/test-red-r2.log) · [守卫红测](../../.worktree/isla-merge-select-20261128/artifacts/test-r7-red.log) · [通过日志](../../.worktree/isla-merge-select-20261128/artifacts/matrix-work/library-final-r5.log)
- `cargo fmt`、`git diff --check`、`cargo test --locked -p isla-lib -j 12 -- --test-threads=12 --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check` 通过。库单测 **1,533 通过、27 忽略**，集成和文档测试通过。按简报跳过已知整数窄化失败项。一次同时运行矩阵的全库检查中，自适应臂调度的耗时门槛测试失配，12 测试线程的全库重跑通过。 [首次门槛失配](../../.worktree/isla-merge-select-20261128/artifacts/matrix-work/library-final-r4.log) · [全库复验](../../.worktree/isla-merge-select-20261128/artifacts/matrix-work/library-final-r5.log)
- 在独立 Isla 工作树执行同一个 `make test-path-merge` 目标。基点和候选各 **1,224 格**，覆盖 B64／B129、缺省／长跑配置、off／recursive／flat 和运行器已有逆序对照。状态、能力结果及运行器形状校验逐格差异为 **0**。两边均为 1,128 PASS、64 XFAIL、16 XPASS、12 TODO、4 FAIL。命令均退出 2，来自既有 L14 长跑四格的 property 进程退出 −11。 [全矩阵](../../.worktree/isla-merge-select-20261128/artifacts/matrix-work/final-results/scenarios.md) · [基线](../../.worktree/isla-merge-select-20261128/artifacts/matrix-exact-base/results/scenarios.md) · [逐格对照](../../.worktree/isla-merge-select-20261128/artifacts/matrix-comparison.json)

L6 与 L7 在每种位宽及 recursive／flat 均相同。L7 保留门槛 1.5，四轮入口的原生守卫 DAG 以首轮 1 计分母，最大比值仍为 45 或 91。L7 的 16 个输入继续通过返回值、失败写前缀及读写顺序校验。

| 场景 | 配置 | 每格读时已定引用／有效读 | 四轮守卫节点 | 最大比值／门槛 |
| --- | --- | ---: | --- | --- |
| L6 | 缺省、长跑 | 0／1 | — | — |
| L7 | 缺省 | 0／4 | 1、13、27、45 | 45／1.5，未达 |
| L7 | 长跑 | 0／4 | 1、13、53、91 | 91／1.5，未达 |

L6 的原生检查总数每格为缺省 8、长跑 2，L7 每格为缺省 43、长跑 1，均与基点相同。 [逐轮观察](../../.worktree/isla-merge-select-20261128/artifacts/matrix-work/final-results/results.json)

在每轮 `step` 入口分账。本轮权限检查尚未执行，此时新增权限根为 0。表内「父条件」包括所有已经生效、未含 RAM 读等式的根，「读等式」包括等式及其发布守卫，节点并集扣除两组共享节点。四轮的读等式根数为 0、1、2、3。以 DAG 并集计数时，空合集仍为 1。

| 配置 | 父条件节点 | 含读等式的节点 | 两组共享节点 | 原验收并集 |
| --- | --- | --- | --- | --- |
| 缺省 | 0、6、11、14 | 0、7、22、37 | 0、0、6、6 | 1、13、27、45 |
| 长跑 | 0、6、39、69 | 0、7、22、58 | 0、0、8、36 | 1、13、53、91 |

在第四轮入口，前三轮都必须成功，之前读出的值仍决定后续地址。公因子缩短的是给值选边的条件，这些可达性与读取约束仍按原口径计数。 [缺省分账日志](../../.worktree/isla-merge-select-20261128/artifacts/guard-parts/results/L7-round-guard-no-growth/B64-default/recursive.log) · [长跑分账日志](../../.worktree/isla-merge-select-20261128/artifacts/guard-parts/results/L7-round-guard-no-growth/B64-long/recursive.log)

## 冻结 SD (4,2) 逐段结果

按简报复用 `split-segments/SD4` 的分段输入及 `accept-root` 的冻结 IR、配置、Z3 运行库和采样点。基线探针以 `f60c50d1` 为底，候选探针在同一版本上应用两项改动，再记录读所用的数组符号。均在 `public-4090server` 用 `-T 32`。首档程序 120 秒／外限 150 秒在进根前到限，300／330 秒到达 `@106`，600／640 秒复现失败原因。按固定前缀所需时间将候选扩至 900／960 秒。首档一次调度启动在共享内存目录的上级缓存权限处失败，将运行目录放入独立的临时目录后完成。 [冻结参数](../../.worktree/isla-merge-select-20261128/artifacts/diag600/command.json) · [基线调度结果](../../.worktree/isla-merge-select-20261128/artifacts/diag600/scheduler-result.json)

下表的守卫列分别记录原生 AST 节点、按定义追溯但将 RAM 读作为叶子的节点、沿 RAM 读等式追溯的节点。PMP 计时为同段写侧的 `pmpCheck@0` 入口到返回墙钟。共享节点负载会影响具体时长。

| 版本 | 段 | 写侧 PMP 秒 | 扫描轮数 | 原生节点 | 按定义，读作叶 | 按定义，带读等式 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 诊断基线 | 1 | 8.766 | 64 | 17,074 | 105,325 | 105,560 |
| 诊断基线 | 2 | 到限前未返回 | 已观察 27 | 32,022 | 228,484 | 229,272 |
| 诊断基线 | 3、4 | 未到达 | — | — | — | — |
| 候选 | 1 | 7.318 | 64 | 16,625 | 105,487 | 105,722 |
| 候选 | 2 | 28.661 | 64 | 31,125 | 228,838 | 229,618 |
| 候选 | 3 | 到达 PTE 读，未到写侧 | — | — | — | — |
| 候选 | 4 | 未到达 | — | — | — | — |

候选的首段实际写版本为 `55048`，成功臂在 `@231` 把当前 RAM 从 `55069` 换成 `55048`。`@234`、回边及第二段首个 PTE `Select` 都使用 `55048`。第二段实际写版本 `110718` 也用于第三段 PTE。 [成功臂](../../.worktree/isla-merge-select-20261128/artifacts/candidate900/raw.log#L27861) · [第二段首读](../../.worktree/isla-merge-select-20261128/artifacts/candidate900/raw.log#L31060) · [逐段摘要](../../.worktree/isla-merge-select-20261128/artifacts/candidate900/merge-select-summary.json)

同次实验的门槛为 **10.977 秒**。第二段耗时 **28.661 秒**，为首段的 **3.92 倍**，原生守卫节点为首段的 **1.87 倍**。候选在第三段译址阶段到达 900 秒程序限时，进程墙钟 902.06 秒，退出 124。第三、第四段写侧仍待验。调度器已确认任务退出，控制器退出 0。 [候选参数](../../.worktree/isla-merge-select-20261128/artifacts/candidate900/command.json) · [进程退出](../../.worktree/isla-merge-select-20261128/artifacts/candidate900/exit.json) · [调度结束](../../.worktree/isla-merge-select-20261128/artifacts/scheduler-candidate900/ended.json)
