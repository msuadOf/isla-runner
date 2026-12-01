# 简报：回归测试与文档的整体审查（astra high，总时长上限 3 小时，不得产生二级子代理，2026-12-01）

## 对象

私有分支 `perf/join-probes59-20261201`（提交 `9ab44a10` 运行器与观测、`39f2dbab` 场景与文档），工作树 `.worktree/isla-join-probes59-20261201`。报告见 [result-join-probes59.md](result-join-probes59.md)。内容包括：

- 汇合点探针机制：`join_probes`，property 的 `--join-probe`，取代 `tail_function`；
- 190 个场景的逐场景审计与补齐；
- `test/path-merge/README.md` 与 [merge-everything/capability.md](merge-everything/capability.md)。

## 用户的判据要求（2026-12-01，逐条核对）

1. **预期汇合点要实测**：符号执行时预期在某处汇合，测试就要记录实际的汇合处，与预期对比，不符即报错。
2. **期望写死**：所有检测都精确、写死；预期必须是与实现无关的指标或结果。
3. **按语义等价比较**：语义上无关的次序不比（例如不同地址写入的先后、寄存器读写的先后）；语义上必要的次序必须比（例如同一字节地址上写入的先后）。
4. **全部能合并**：期望符合 [plan-merge-everything.md](plan-merge-everything.md)。仍期望"不合并"的场景，只能是非缺省配置或真正的叶子（退出、断言失败、未捕获异常）。
5. **实现细节不作判据**：终态数、根数、叶数、步数、命中次数、原生查询数、内部拒绝原因只能作诊断。

## 要做的

1. **机制审查**：检查探针观测和比较是否正确、完备。
   - 只统计交付路径；回滚是否撤销；同一次调用跨多条交付迹时，输入取并集是否正确；Z3 判定输入覆盖时，路径守卫与事件守卫的合取是否正确。
   - 漏执行、重复执行、汇合点前移或后移是否都能检出，有没有能逃过检测的情形。
   - 有没有判据把语义无关的次序算了进去，或把语义必要的次序漏掉了。
2. **场景审查**：逐目录抽查，每个子目录至少 30%；`merge-everything`、`merge-failures` 全查。
   - 探针是否放在 Sail 语义上真正的汇合位置，每次执行覆盖的输入是否按语义推出；
   - 逐输入期望是否正确，终态守卫是否写死；
   - 与"全部能合并"原则是否一致；`capability_xfails` 登记的是否确属形状差距；
   - `title`／`intent`／`must_merge`／`must_not_merge` 与判据是否一致。
3. **文档审查**：README、capability.md 与实际机制、判据是否一致，有没有过时说法，例如 `tail_function`、`ordered_memory_events`、`expect_native_checks`。
4. **找遗漏**：对照 [merge-failure-catalog.md](merge-failure-catalog.md) 的拒绝原因和 capability.md 的 M1–M8，列出没有场景覆盖的能力或形状，补上最小场景（带探针和逐输入期望）。
5. **同轮修复**：发现的问题直接在本分支修复，一个功能一个提交，说明用 `test(path-merge): 中文描述`。修复后跑全矩阵（6–8 片并行，只构建一次）和运行器单测，确认没有新增未解释的 FAIL。

## 规则

- 不改执行器语义（只允许 property 观测）；不改 isarch、STATUS.md、子模块指针；不 push、不 merge。
- 长任务交给 scheduler；`/data1` I/O 忙时，临时产物可以放内存盘，用完即清。不留 `nohup`／`setsid`／`&` 进程，在本回合内等到结果。单步 30 分钟没有进展就停下汇报。
- 交付前 rebase 到 isarch 最新头。
- 报告写到 `agents/path_merge_calibration_20261128/result-tests-review61.md`，中文，专业词汇保留英文。先写结论：发现几类问题，修了哪些，哪些需要 Claude 或用户定夺；再逐项写依据、修复的文件:行号和提交号。
