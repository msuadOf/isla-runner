# 全符号 LOAD/STORE 超时攻坚：2026-11-17 逐条进展归档

从 STATUS.md 原样迁出（2026-11-17 晚维护）；STATUS.md 只保留现状摘要。

  - 2026-11-17 见证求值（isla 分支 fix/fullsym-segment-dedup-20261116@26f76c97，默认关闭，未合主线）：误报 SAT 为 0，但 2 分钟 LOAD/STORE 只到 19/20 轮，未达 64 轮，性能门槛未过。剩余 Z3 成本 87% 仍是 SAT，73% 集中在 pmpRangeMatch@4 与 pmpReadAddrReg@39。下一步（brief-witness-local-complete.md）：核对 Z3 模型是否回写见证、拆分漏证、做"局部补全求解"；30 秒＋1 分钟阶梯最远轮数提升不到 1.5 倍即停。
  - 2026-11-17 后续两条均无性能收益、默认关闭、未合主线：局部补全诊断（c9aa36f6）显示热点漏证 490 项里"只补新变量即可成立"为 0，方向停止；区域布尔证明资源上限（1d0f0f62）30 秒短测每轮 SMT 曲线未变平，且下游分支查询膨胀，停止。下一步待 advisor 判断是否转"PMP 条目循环"结构性摘要。
  - 2026-11-17 长阶梯（26f76c97 见证快路，T32）：10 分钟 STORE 到 32 轮、LOAD 到 33 轮，每轮 SMT 秒第10轮约3秒→第32轮约60秒仍未变平，RSS 约 5 GiB；外推单次 pmpCheck 37–172 分钟（外推非实测），一个 clause 需串行多次调用，达不到每 clause ≤2h，必须改结构。下一步：区域内不发可行性查询、出口统一检查（brief-defer-exit-check.md）。
  - 2026-11-17 出口统一检查（defer 补丁，26f76c97 之上未提交，默认关闭）：区域内查询降为 0，但遇 pmpMatchAddr@15 的 NA4 断言（约 930 次）整段回滚，终态吞吐 LOAD 48→16、STORE 32→14/分钟，不接纳。下一步：断言记为带守卫的待检义务，出口统一查（brief-defer-assert-obligation.md）；同时核对基线 26f76c97 区域回归 3 项失败（nested_conditional_write_then_outer_read、base_slot_survives_even_when_statically_dead、crossing_loop_budget_rejection_preserves_complete_execution）是否本分支引入，合并前必须弄清。
  - 2026-11-17 断言义务（isla 分支 fix/fullsym-segment-dedup-20261116 上 fc470df1/a09fff93/33b85a89 + 未提交实验，默认关闭）：区域内零查询，STORE 2 分钟回边序列推到 64 轮（此前 10 分钟只到 32 轮），但出口验证已完成的约 1000 次检查全部 SAT、没有区域提交；判断为验证域缺约束（假反例），下一步离线求 unsat core 并按"先断言后假设"修正（brief-obligation-domain.md）。基线 3 个失败测试确认是本分支引入（e37858ba 槽位删除过宽等），已修，区域套件 107 通过；合并时须单独带 a09fff93、33b85a89。
  - 2026-11-17 验证域修正（brief-obligation-domain.md，未提交默认关闭）：4 份补采的出口义务离线核对，唯一被排除的断言"成功"约束加回才 UNSAT（循环证明），固定模型后仍 SAT——当前符号入口域允许 pmp 配置字节 0x10（A=NA4）且 grain=10，pmpMatchAddr 的 NA4 断言确实可失败。因此出口"全部错误守卫不可达"不成立，需要"错误前沿保留为普通路径"这类设计，待用户决定（**此结论已被下条修订**：普通模式本来就丢弃断言失败路径）。离线回放：dump 第 2/4/6/8 轮目标 DAG 持平、前提每轮 +4 项（Fable 判断成立）；长测命令/二进制未启用 --smt-timeout（73 秒记录不含装配）。Fable 与 AGY Carbon 意见见 advice-brief-3.md 与 agy/carbon-advice-3.txt。
  - 2026-11-17 修订与新进展（用户已定：不再用 Fable；PMP 条目数 0/2/4 可做诊断；超时按需启用；C 可试、F 可考虑）：
    - **NA4 断言的正确语义**：isarch 用乐观断言（isarch_main.rs:631），断言失败路径被丢弃（isarch/exec.rs:2777，不算 error、不进 DAG）；grain=10 已对照香山（PlatformGrain=12、PMPOffBits=2、G=10）核实，NA4 断言条件为常量 false。Sail 写入端（pmpWriteCfg）保证真实软件写不出 NA4，复位 A=OFF；全符号前态绕过写入端，故前态里有 A=NA4，普通模式靠该断言把这些前态丢掉。上条"需错误前沿"作废，改为：常量假断言按死臂提交（commit_dead_transaction，加完整到达守卫的否定，不能写成无条件 A_i≠NA4，否则误删"前面已提前返回、后面是 NA4"的前态）。
    - **死臂候选**（isla 分支 fix/fullsym-segment-dedup-20261116@516b4608，默认关闭，未合主线）：T1–T4、区域套件111项、去重/义务14项通过；30 秒 STORE/LOAD 出口义务查询0，最远轮25/23，但完整64轮提交仍0。我写的"30 秒内提交才升 2 分钟"规则本身不可能通过（defer 展开64轮约需2分钟，目标区域结束记录均为窗口截断），已补 2 分钟对照任务（brief-2min-pair.md，含每轮耗时日志）。pmp2 小配置 judge 开启侧未完成，后态一致未验证。
    - **1 分钟 SMT 上限在这批长测里没有执行**：实验二进制 isarch-witness-fast 未启用 smt-thread-interrupt，命令未带 --smt-timeout（iter/raw 181份任务配置0处），取模型另有独立30秒限时，见证快路直接调 Z3_model_eval 绕过看门狗；标准 `make solve` 模板才默认开1m。73秒查询因此不违反任何已生效限制。用户定：按需启用。
    - **结构方案评估**（只读，正文在 iter/codex-structural.log；因沙箱未落盘）：C（纯函数摘要跨调用复用）与 F（各轮独立执行，用到达守卫 reach_j 组合，死臂也要带 reach_j）都"有条件可行"，推荐先 C 原型、F 备选；pmpCheck 在真实 IR 上人工核对符合 F 形状，传递读集 {pmpcfg_n、pmpaddr_n、sys_pmp_count、sys_pmp_grain、xlen}。F 最后组合仍含 reach_j，不能消除下游继承的64项依赖。
    - **约束切片离线分析**（iter/codex-slicing.log）：按变量连通分量切片，92份循环查询总耗时 +2%（中位加速0.95×），晚轮未验证；结论：在线切片原型停止。
    - **问题区块（Sail 源码）**：pmp_control.sail:99 pmpCheck、:118–131 的64轮循环（每轮都在"前面各轮 NoMatch"条件下执行，addr 贯穿各轮）；:50/:52 pmpRangeMatch 的边界比较；pmp_regs.sail:70–90 pmpReadAddrReg；NA4 断言 :75–77。IR 位置 @4/@39 只是指令偏移，未逐行核对到源码行。
    - **进行中（后台 Codex）**：PMP 条目数 0/2/4 诊断（brief-pmp-small-count.md，仅诊断）；C 原型（brief-pure-summary-proto.md，工作树 .worktree/isla-summary-reuse-20261117，分支 exp/pure-summary-20261117）；2 分钟死臂对照（brief-2min-pair.md）。结果出齐后决定改循环处理方式：64轮提交成功且下游可接受→转 C；零查询下每轮仍增长→先改守卫表示（把"继续守卫"命名一次引用，不改循环结构）；被 get_X/split_misaligned 必需查询挡住→单独处理；F 只在区域内查询无法延后时才值得。
  - 2026-11-17 晚 本批结果（均为默认关闭的诊断，未合主线、未 push）：
    - **2 分钟对照**：defer+死臂零查询下展开到第 52 轮，64 轮提交仍 0；单轮耗时仍随轮号线性增长（约 0.04+0.085×轮号 秒），外推单次 pmpCheck 约 3 分钟（粗外推，不含出口/下游）；下游查询成本未测。基线 2 分钟只到约 16 轮。
    - **PMP 条目数 0/2/4**（仅诊断，120 秒档，24 项）：无任何 clause 完整完成。count=0 时页表遍历 pt_walk@157 仍大量预算失败，PMP 不是唯一阻塞；get_X、split_misaligned 有必需查询被拒。部分 DAG 终态含 `Error_internal_error: sys/vmem.sail:214: invalid translation mode in satp`（satp.MODE 取保留值 1/2，全符号前态绕过写入端合法化，与 NA4 同类，普通模式应丢弃，待核实为何仍进 DAG）。
    - **C 原型**（exp/pure-summary-20261117@3ed85282）：合成 IR 上 2–4 轮摘要等价且失效正确，真实 pmpCheck 读集与人工核对一致；真实 64 轮未做、循环终止性未证明。
    - **每轮耗时归因**（STORE 30 秒，第 2–25 轮拟合，result.md「每轮耗时归因」）：增长约 65% 来自 `Z3_solver_push` 触发的公式内部化/位爆破（无 check 也发生），Frame 克隆/读集合并等约 23%，保存点整表克隆约 3%，守卫构造约 0.3%。热点：isla-lib/src/smt/transaction.rs:154/243（start_transaction_with_guard）、:329/349/380（with_transaction_condition）。
    - **下一步（用户已定）**：实现「defer 推演里延迟 Z3 作用域到真有查询/出口时再建立」，TDD→pmp2 小配置 judge→STORE 30 秒对照（brief-lazy-z3-scope.md，Codex 在 `.worktree/isla-lazy-z3-scope-20261117` 做）。
  - **分支图（isla 子仓库，全部默认关闭候选，均未合主线）**：
    ```
    isarch ... 1d0f0f62 (区域布尔证明预算，已停止)
      └ fix/fullsym-segment-dedup-20261116  [.worktree/isla-timeout-iter-segment-dedup]
          516b4608 死臂候选 + 查询计时诊断
          ├ exp/pure-summary-20261117  [.worktree/isla-summary-reuse-20261117]
          │    3ed85282 纯函数摘要原型（旁支，不依赖后面的诊断）
          └ f3cf4715 每轮耗时/断言节点诊断
              a286b00c 每轮成本分账诊断
              └ fix/fullsym-lazy-z3-scope-20261117  [.worktree/isla-lazy-z3-scope-20261117]  ← 在做：延迟 Z3 作用域
    ```
    规则：实验改动沿"依赖它的分支"开新分支和工作树，旁支（如 C 原型）从共同祖先分出；合并时 a09fff93/33b85a89（槽位删除修复）单独带，不带 defer 实验代码。删工作树前先确认 scheduler 队列未引用。
