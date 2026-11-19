# 口径与输入审计

## 旧表与新表

- 旧表来自 `../ast-simplify-20261118/analyse.py`：只筛 `kind=region_progress`、`origin.function=pmpCheck`、`outcome=success`，未在计数条件中显式筛PC或轮号。本轮用原日志额外核实：LOAD/STORE均32条，全部PC76、回边整数`$17`达64；同日志均32个`region_commit(function=pmpCheck,branch_pc=76)`、同attempt最大轮号64，且32个`loop_call_return`。旧32不是把局部成功当完整循环。
- 新表来自 `../flat-merge2-20261118/analyse.py`：以`probe_query_event.event.type=region_commit`筛函数与PC，按`region.attempt`关联`round`最大`$17`，达64才计数。重算LOAD/STORE的目标提交分别0/0，`region_progress`无目标success，只有153/144个timeout；两边在本批数据的目标定义一致，无法用换计数方法消除差异。
- 新日志`bucket=2,limit=250000`分别在96.972/100.284秒截断；最远轮号47/46仅是已记录区域事件的下界，不能当作完整探索最大值。`region_iteration`本身亦有采样上限，不能在截断后反推进度。目标成功进度与调用返回未出现，不能把单一有界探针的0单独作为全程不存在提交的证明。

## 实验设置差异

旧采样逐路径`--timeout 120s`、整进程包装120秒；平铺第二轮标120秒的是包装窗口，其逐路径参数依然30秒。`../flat-merge2-20261118/prepare.py`无论传入30还是120都会执行`argv[argv.index('--timeout')+1]='30s'`，`budgets.md`也写明逐路径30秒；不是参数记录与实际执行不一致，而是此前跨实验比较混用了两个限时口径。

平铺第二轮两条递归任务使用的是`76235a36`平铺候选二进制（策略设recursive），不是未经修改的`fc7cc763`构建。该候选虽默认递归，仍含提取的共享合并核心与额外诊断。旧采样开启`ISLA_STATS=1`、`RUST_MIN_STACK=67108864`、`RUST_BACKTRACE=1`及有界慢查询导出；平铺任务环境为空、有64MiB shell栈设置、无慢查询导出。本轮将A/B环境和包装统一，关闭两侧慢查询导出，避免将上述差异当作版本效应。

## 本轮A/B

A：`fe2c9e08`的ast-simplify冻结构建。B：当前isarch主线`fc7cc763`，复用构造子任务初始复制的`output/ctor-unpack-20261118/isarch-baseline`，不使用`isarch-final`或`isarch-final-v2`。冻结构建来源见`../ctor-unpack-20261118/provenance.json`及其原baseline任务。当前构造子工作树HEAD已为`a201c1c7`，因此不能用该树当前编译结果冒充fc7cc763。

配置均取`../merge-iterate-20261116/inputs/current.toml`。Python解析TOML并去掉`execution_limits`后，所有表逐项相等；PMP count/usable/grain为64/32/10，完整64项符号数组、PMA和前态域不变。A追加旧`execution_limits.region_step_budget/region_options`，B追加新`execution_limits.path_merge`及其`diagnostics`。显式预算均8192；两提交的`isla-lib/src/executor/region_merge.rs::DEFAULT_REGION_STEP_BUDGET`也均8192，`ExecutionLimits::default/with_config`分别从旧/新字段应用。未使用-1或其它预算；无SMT、跳过布尔/分支检查、前缀固化等均保持false缺省。

相同IR、Z3官方5.4.0、T32、defer/lazy/witness、progress/probe-query/probe-round、环境、加载器、缓存写入方式和32GiB scope。无架构域裁剪，无候选开关开启。两项均逐路径120秒、包装130秒、scheduler150秒；实际观测窗以包装为准，终态每分钟按130秒归一，不能与旧120秒表直接作吞吐加速比。

## 排队与边界

复用既有4090 controller（其启动命令带continue-on-timeout/error），不新建排队脚本、不碰其他任务。初次添加前未创建cwd，driver拒绝本任务两项，尚无worker执行；创建目录后将本任务priority从0改1触发新队列内容校验并继续，其他条目保持不变。原共享controller结束后仍可服务其他会话，不应停止。

若同限时A/B无明显退化，按brief不启动提交二分；该结果只覆盖本次LOAD短窗，不代表完整clause/STORE/全域性能或语义签收。
