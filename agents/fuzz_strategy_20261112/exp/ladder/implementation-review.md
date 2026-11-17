# 本次增量审查与验证

## 稳定 DAG 版本（v3）的历史记录

范围限源副本相对 cache-fuzz 起点的六文件（见 `inputs/stable-dag-v3-files.txt`）。未审历史提交；未改原语、Sail、SMT编码、调度器或其他工作树。没有发现本次增量的致命问题。

- DAG-only 只影响终态收集与缓存的先后：正常返回路径先验证SAT，按既有 SamplePath/ResidentPath 记录完整公式、结果、内存、守卫与 pure_definitions，然后跳过枚举、样例具体化及旧JSON见证生成。ExecuteAs 续执行及错误统计保持原逻辑；错误不伪装成完成。
- 快档事实的 false 表示没有充分证明，完整 judge 保持原查询。读回显式要求重新分析时，允许得到更强证明，同时逐项核对缓存所有 true 声明，并真正采用新证明。这是通用充分条件校验，不依赖模型名称。
- CLI 拒绝无写出目录的 path-cache-only，也拒绝与样本输出、fuzz、judge 混用；普通路径仍走旧流程。原schema2编码不变。
- Poison 诊断复用 frame.get_exception()，读取原有 Sail 异常与 throw 位置，不改变控制流。
- CLI新增回归、异常诊断回归及保守事实缓存的2类恢复／重分析／完整judge回归均有红绿证据。最后一项还检验了普通缓存样本导出与检查；没有执行全库测试。
- release v1/v2/v3 与 fmt 检查通过。v1为DAG-only，v2增加正确异常诊断，v3仅增加保守事实重分析兼容；现场成本使用冻结v2，不把v3新入口结果冒署为v2已实测。

尚未验证真实全符号缓存完整性与完整类身份集合；模型异常终态契约见 [待决](exception-dag-pending.md)。

## 效应检查候选的性能否决

另存的 v4/v5 尝试把潜在 StateEffect 延后到实际指令执行前检查，分别覆盖callee和区域扫描；两组正反回归以及12项推演保护通过。v4仅观察660.670秒／855正常路径后人工停止，属于未完成候选。v5全动态版本在78.093秒采样RSS32.05GiB被本任务保护终止，只有17正常返回路径；不能以fork减少称性能改进。

这组核心修改已全部回退到源副本起点：最终 `isla-lib/src/executor.rs`、`executor/region_merge.rs`、`executor/region_summary.rs` 与只读起点一致。历史候选源码分别保留在 `inputs/fullsym-v4.patch`、`inputs/fullsym-v5.patch`，红绿及资源失败日志保留；不把这14项候选测试算成最终核心改动验收。当时稳定DAG版本的增量为前述六文件，release冻结为 `bin/isarch-dag-final`；当前七文件源码另见末节。


## 查询 v7 的增量审查

新增范围为 `isla-lib/src/smt.rs`；另外 `src/isarch/exec.rs` 保留可选 `ISLA_PROFILE_PATHS=1` 观测。后者只复用现有逻辑路径统计，不用它推算物理墙钟。最终候选补丁和稳定v3补丁分别记录，不能混称同一实测程序。

查询实现复用 `Model::new/get_exp`、`Ast::simplify/get_bool_value`、`has_stashed_model` 及现有失效逻辑：

- 无新增断言时，旧模型仍是全部当前断言的见证；`check_sat` 可直接返回Sat。
- 新条件求值为true才能复用Sat；false和未解释结果完整求解，不漏另一种取值。
- 恒假目标对任何上下文均不可满足；恒真目标仍查上下文，不能掩盖死路径。
- 新增断言、臂条件、事务提交和回滚的缓存所有权仍由既有代码维护；未新建模型版本锁、输入约束或执行限制。
- 普通缓存恢复、类枚举及judge仍用完整路径公式；查询优化不返回局部模型冒充完整后态。

先有失败回归再实现：`witness-tdd-red.log`、`simplify-tdd-red.log`。v7 SMT组36项通过（`simplify-smt-tests-green.log`），包括相反取值可达、缓冲断言使缓存失效、回滚恢复模型、恒真目标遇到不可满足上下文；缓存恢复／两类枚举／完整judge夹具通过（`query-judge-green.log`）。统计回归明确计入新增的模型求值操作。事务组及fmt结果见对应日志，不把编译警告写成失败；没有运行全库测试。

E-cfg路径集合和错误摘要一致，整项62.073秒，仍partial。全符号LOAD查询v7已独立实测7200.909秒外层预算停止，33,906正常返回，无缓存；不以小夹具、较快的E-cfg或更多终态数签收全符号。

v4后续补完整运行结果为7200.491秒预算停止、15,635正常返回路径，无DAG缓存；它仍未采用。上述660.670秒是同候选的早期人工停止诊断，历史不覆盖完整运行。

事务组首次单独筛选因既有测试未初始化SMT而失败（1通过／30失败），不是查询逻辑回归。未改历史测试；用已有初始化回归与事务组同进程顺序执行后32执行项全部通过，见 `inputs/query-transaction-tests-initialized.log`。其中包含31项事务测试与重复执行的1项模型缓存回归。

## 收尾版本核对

当前七文件增量为 `inputs/final.patch`／`inputs/changed-files.txt`，程序为 `bin/isarch-query-v7`。旧稳定DAG补丁已原样另存 `inputs/stable-dag-v3.patch`，没有静默覆盖其历史实验来源。源码与继承dirty起点比较，七文件以外未发生增量；fmt已通过，源码最后修改后已构建并完成上述回归，之后只整理本目录报告。

v7全符号LOAD在7200.909秒停止，采样峰值21.154GiB；稳定DAG版本全符号STORE在外层120m预算停止，监督器记录7202.570秒、124，执行已确认且预约0，实际检查无缓存manifest。目标未达成，v7 STORE未作实际性能验收。


## 用户授权后的schema3与查询复用增量审查

范围为相对v7的24个文件，见 `inputs/authorized-v11-files.txt` 与 `inputs/authorized-v11.patch`。多数测试文件只给既有正常路径补Normal字段；生产逻辑集中在SamplePath／DTO／collector／corpus标签核对、缓存manifest和SMT查询／布尔原语。不审其他工作树、T1变更或继承提交。

- 明确的Sail异常只在完成终态中归类，保留完整路径公式、异常值、位置及异常发生时状态；ExecuteAs只在非异常终态中续执行。未知Poison、ExecError、求解失败继续走原失败路径，负例已验证。
- schema检查在Manifest强类型解码前进行；schema1/2明确拒绝。终态类型同时存在于JSON和bincode的同一DTO、样本和调试DAG；manifest的正常／模型异常计数与数据和摘要交叉核对。Normal包含原有架构陷阱，SailException不表示正常退休。
- judge仍从完整前态重算实际结果并证明唯一性；成员检查和corpus认证额外比较terminal，包括抛出位置。旧正常样本缺省Normal后重新认证，未以程序或文件哈希作有效性门槛。类型冒充的负例先红后绿。
- 查询复用保存原solver全部断言、所有缓冲断言和本次条件。每一项入独立Z3 scope，按共同AST前缀仅撤销变化后缀；旧查询目标不泄漏到新查询。执行solver的保存点、迹和SMT符号不改。Context和种子沿用原值。
- v9让本已增量的小查询也进第二个上下文，E-cfg回退，未作为最终方案。v10/11只复用原来会创建完整快照的查询；小查询和显式with_incremental_checks保留原入口，不改其他策略。
- 单侧模型见证只证明一侧存在解，另一侧仍完整求解。只有反面Unsat才返回恒定布尔值；Sat或Unknown都保持符号，不加输入等式、不固定变量。

红绿证据：step1-terminal-red／step1-corpus-red、step1-contract-tests（7项）、step1-cache-codec-tests（17项）；step2-prefix-red／step2-prefix-green、step2-query-tests（4项）、step2-selective-green（2项）、step2-model-red／step2-model-green（3项）。这些有重复覆盖，不累计冒称独立测试总数。release及fmt完成，未跑全库测试。

没有发现本次增量的致命问题。E-cfg仍有68原错误并标partial；default组合版与基线接近，不能宣称解决全符号性能。长实验仍在等待T1释放节点，新schema真实全符号覆盖尚未验收。

## 排队期间准备的v12静态常量候选审查

范围仅相对v11的6文件（`inputs/step3-constants-v12.patch`），其中primop.rs只修正旧统计测试遗漏模型求值的问题，不再改生产查询算法。没有改动态preflight、Sail、内存约束、超时或执行预算。v11被冻结的排队程序保持，v12还不是远端验收版本。

常量摘要只接纳实际加载函数体中的 `Copy(RETURN, Bool); End` 且返回类型为Bool，不靠名字、Pure标签或执行Reset闭包猜值。函数内分析以完整CFG为输入，入口事实为空；仅跟踪本函数声明的槽与RETURN。合流取共同常量，未知调用／不透明原语／Reset、普通与字段嵌套的地址写入清除事实；循环回边可以将原常量变为未知。分支证明不依赖删去异常边或当前运行态的求解模型。

只在效应摘要与执行器区域CFG中使用已证明的分支极性；原IR和完整活跃性CFG不改。默认FunctionRegions调用者未安装常量摘要时仍保留原行为。效应图的SCC基于原完整调用图，剔除不可达调用后仍在原分量中迭代，不会因新图拆分漏传播。函数本身的常量返回标签不从callee继承。实际到达打印时的StateEffect分类与preflight拒绝仍在，新增正反例均验证。

红灯是语义断言失败而非编译失败（`step3-constants-red.log`）；候选5项回归及统计测试通过，相关CFG为26通过／1原忽略，最终3项摘要回归通过。fmt和release通过，没有跑全库。E-cfg default23.023秒／qfaufbv91.106秒，都不是提速；新区域分组使148→146路径、68→0条excluded错误，不能称集合不变。12项历史正常输入在双编码交叉解码后全部接纳且后态一致，只支持有限成员与后态核对，不证明整个输入集合等价。

未发现这6文件中须立即修复的致命问题；真实全符号性能、放大区域后的内存和全集合语义仍未验证。v5的32GiB结果保持，不能把本候选的小基线内存外推成其问题已解决。

### 后续边界核对与同轮修正v13

执行器Call入口在函数体前应用function_assumptions，可以返回与字面量函数体不同的值。v12的通用常量摘要遗漏了这一覆盖入口，已新增失败回归并直接修复：按与执行器初始化相同的函数身份解析假设目标，被覆盖函数不取得字面量摘要。没有按模型名称选择性能路径，也不改变假设配置或运行语义。负例红灯和4项摘要回归绿灯保留；fmt、release和新E-cfg default完成。未再次扩大评审或重复整套结构测试。v12保留历史候选，当前使用v13作为准备候选；v11排队程序不变。
