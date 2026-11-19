# 求解返回值盘点（Isla bebb68fd）

下表行号相对于指定 Isla 工作树，取自改动前。检索了 `SmtResult::Unknown`、`.is_sat()`、`.is_unsat()`、`check_sat*`、`get_var`、`SmtError::Timeout` 和 Z3 FFI；测试断言、离线诊断和跨组件调用也单列。

| 位置 | 场景与现状 | 处理 |
| --- | --- | --- |
| isla-lib/src/smt.rs:2283、2293、2302、3034–3283、3370–3416；error.rs:58 | 原生 Z3 未判定、defer 没执行的查询、关闭布尔证明都曾使用 Unknown。`is_sat/is_unsat` 将 Unknown 转为 Z3Unknown；线程中断与模型求值超时独立走 Error(SmtError::Timeout) → ExecError::Smt，ExecError::Timeout 是执行时限 | 在真实 Z3 结果形成处保留来源、耗时和用途，避免将合成 Unknown 计为杀路径 |
| isla-lib/src/executor.rs:342、520、2195–2344；smt/dedup.rs:39–84 | 模拟钻石、普通 Jump、区域内 Jump 分别查两侧。未查返回 None 并保留；真实 Unknown 原来在第一侧或第二侧早退 | 普通探索逐侧处理。纯尝试性的钻石模拟照旧可回到正式 Jump，正式选择只执行存活侧 |
| isla-lib/src/executor/region_merge.rs:135–148、563–590、680–728；region_engine.rs:58–117；smt/deferred_assertions.rs:150–199 | 区域臂入口、臂末尾、根出口可行性和根待证义务。Unknown 通常拒绝；线程中断通常计 SmtError；墙钟 Timeout 独立 | 可归属某臂的查询删该臂。根整体查询拒绝后正常回放，回放期间各路径独立判死。真实错误模式直接传播 |
| isla-lib/src/executor.rs:752、2475–2518、2626–2710、2826；primop.rs:287–355 | Assume、SymbolicAssertion、Assert、构造子标签和函数前提比较。真实错误可能返回区域拒绝；部分断言延至根 | 当前臂/路径死；出口聚合义务仍回放。合成 Unknown 维持原有控制流 |
| isla-lib/src/executor/symbolic_length.rs:250–373、401–458、470–484、538；executor.rs:1589–1751、3030–3150；smt.rs:1988 | 内存地址/长度分区探测、选候选与剩余、PC 和分支受限具体化。模型求值经 FFI 可中断；部分旧检测为断言 | 已知候选时逐侧处理；未形成候选的必需查询归属当前路径。沿用重试操作数、守卫与分叉检查点 |
| isla-lib/src/primop.rs:140–177、436–438、1308–1332、2338–2490、2832–2834、3134–3183、3278–3332、6755；memory.rs:539、548、840 | 布尔折叠、范围/边界检查、符号值与索引具体化、内存安全检查；原生 Unknown 有的提前报错，有的保留符号结果 | 探索解释器边界处理传出的真实失败；显式配置的可选布尔资源预算和未查询保有原来的保守表达 |
| src/isarch/exec.rs:917–1008、1122–1192、2012、2272–2421、2439–2771 | 终态可行性、终值独立 deadline、模型值提取与非法终态多样化；部分错误记录 partial，部分可选 Unknown 略过 | 仅终态探索收集器将真实 SMT 失败记为路径死，复用计数和作废摘要。缓存认证和输入绑定走验收错误 |
| src/isarch/resident*.rs、mod.rs:196、361、encoding.rs:62、exec.rs:1845；isla-lib/src/executor/samples.rs:184–188、501–507、591–599、sample_fast.rs:171–176、306–314、sample_mutation.rs:73 | 缓存恢复、绑定、输入匹配、唯一性判定、固定编码启动。多数 Unknown 传播，快档证明 Unknown 令证明失败 | 保持错误传播，真实 Unknown 也传播。快档不可将真实错误当未接纳。载入作废 manifest 显式拒绝 |
| isla-lib/src/executor/merge_enumeration.rs:213、executor.rs:3618、3745–3780、3806–3855；src/execute-function.rs:404、424；isla-axiomatic/src/page_table.rs:997、page_table/setup.rs:1097 | 终态类别枚举、通用 collector 的诊断重查、单函数命令与公理模型页表工具 | 保持各调用者的职责，类别判定和验收继续报错；不把通用求解器全局改成 Unsat |
| isla-lib/src/smt/dump.rs:478、witness_shadow.rs:92、simplify.rs:975、988；smt.rs:3555、4067 等 | 诊断重放、影子证明、测试断言 | 不计为运行路径丢弃。诊断不能改变原查询结果 |

`smt/z3_timeout.rs:26–34` 有线程局部查询计数，未有返回值注入。可在三条真正执行 Z3 的查询路径使用同一测试替身；避免替身命中只返回 None 的判定。
