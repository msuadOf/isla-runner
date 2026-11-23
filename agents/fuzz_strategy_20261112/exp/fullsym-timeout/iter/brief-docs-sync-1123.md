# 简报：文档同步（2026-11-23 晚）— STATUS.md T1 一节、specs/TODOs.md、docs/RESULTS.md、agents/findings.md、议题 status.md
只改文档，不改代码，不 commit（git 由 Claude 做）。先读 STATUS.md、specs/TODOs.md 现状，保留其他议题与既有未提交内容，只更新 T1（全符号 LOAD→STORE 2 小时完整 DAG）。

## 要写入的事实（以各 result-*.md 为准，核对后写，保留证据链接）
已合入 isla isarch（父仓库指针提交）：
- 有限域：切片边界相关断言复用 ddc95c13（pt_walk:516 切片中位 7.3→0.3 s）；zeros(shift) a6d26f64；zero_extend f885c787；CLINT 宽度 9d7f34e3；RAM 读取字节数联合推导提速 762c83ff。
- 错误叶认证增量回放 f4eab5a8（事件处理量 −98.3%，LOAD 七个原始长根全部汇合，提交 95–133 s，最后一根 738 s；STORE 四根 550 s 内汇合）。
- 未判定原因分类 a5919a5c，再细分 830d71ed：unknown_finite_domain / z3_timeout / z3_resource_exhausted / unknown_z3 / unknown_deferred_mode / path_timeout；partial_commit_* 按类别拆分，旧组合开关报错；exit_unsat。
- P-F 循环折叠形状与历史释放 fa45863f（开关默认关；小夹具 N=16 嵌套扫描记录槽 641→3，LOAD 上暂未见内存收益）；P-G 嵌套臂递归并行 8756340a（开关默认关；小夹具变慢 26–27%，长根收益未测）。
当前状态：LOAD/STORE 均无完整 DAG。LOAD 后继在 sail_mem_read@78 读长范围证明被 unknown_finite_domain 拒绝（65 候选 36 越界）；后段 LOAD/STORE 大量时间在原生 Z3 分支查询（STORE 末窗 17/21 栈，LOAD 750 s 后待核实）；2 个后继根 set_X@31 因 unknown_deferred_mode 整根回滚。
设计结论：agents/fuzz_strategy_20261112/exp/fullsym-timeout/agy/carbon-generic-1.md、carbon-fixedwidth-1.md、carbon-algo-1-plan.md（carbon 数字未全部核实，已标注）；用户决定：不再逐点修原语，改统一入口 + 随臂增量有限域；同类原语一次性批量修；拒绝原因要细分类别（超时/资源耗尽是控制层面，不叫 unknown）。
排期（写成待办，完成项立即删除，按顺序）：
1. 进行中：阶段 1 统一具体化入口 + 随臂增量有限域（astra，perf/stage1-resolver-20261123）；阶段 1b P-E 局部化拒绝 + Poison 合并（astra，perf/stage1b-pe-poison-20261123）。
2. 之后：JSON 拒绝原因按类别再细化（indeterminate / limit / unsupported / merge_incompatible / retry / semantic，见 Claude 本轮梳理；待用户确认再派）。
3. 阶段 2：变长岛定长汇合（consumer_continuation 穿过纯包装调用）。
4. 阶段 3：IncrementalChoiceDag + 根出口相关约束切片（对付原生 Z3 分支查询）。
5. 阶段 4：嵌套并行放宽（嵌套臂携带 Def::Assert、粒度门槛）+ 提交期并行认证；P-G/P-F 开关在 LOAD 上实测。
6. 完整 LOAD 与 STORE DAG 出现后：1800→3600 秒；其余 345 个 clause；SymBits 表示（路线 A，按需）。
7. 低优先级：有状态内存回调状态丢失。
规矩：中文；先结论后细节；不写本机绝对路径；链接按文件相对位置；历史结论不静默改，注明适用版本。
