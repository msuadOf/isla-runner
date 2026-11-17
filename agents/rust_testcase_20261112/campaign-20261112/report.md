# 修复版 emu 大规模 campaign 报告

正式四场景合计执行 4000 个 mutant：3998 agree、0 条三方分歧，其中 R-XS-001 为 0 条、新分歧为 0 条；基础设施未完成 2 条。四场景预算全部完成。

## 每场景结果

| 场景 | corpus entry | mutant | agree | 分歧 | R-XS-001 | 新分歧 | 基础设施 | isarch 秒／千例 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sv39-load | 1359 | 1000 | 1000 | 0 | 0 | 0 | 0 | 1741.3 |
| sv39-store | 609 | 1000 | 1000 | 0 | 0 | 0 | 0 | 1490.1 |
| sv48-load | 2074 | 1000 | 1000 | 0 | 0 | 0 | 0 | 2144.8 |
| sv48-store | 958 | 1000 | 998 | 0 | 0 | 0 | 2 | 1844.2 |

模型探索状态与进程退出码：

| 场景 | isarch 退出码 | 模型状态 | errors | execution / SMT / unfinished / model-query timeout |
| --- | ---: | --- | ---: | --- |
| sv39-load | 未知 | partial | 5 | [0, 0, 0, 0] |
| sv39-store | 0 | partial | 5 | [0, 0, 0, 0] |
| sv48-load | 0 | partial | 7 | [0, 0, 0, 0] |
| sv48-store | 0 | partial | 7 | [0, 0, 0, 0] |

模型状态取自每场景 `output/rv64_z*.json` 的导出记录；它与正式 mutant 的三方结果分别统计。接管的 Sv39 LOAD 原父进程已退出，接管者无法 wait 取得退出码，因此保留 null；完成性由 1000 条 Rust 执行记录与逐例结果交叉核对。其他场景的退出码由接续驱动直接取得。

形态 A/B 与完整认证：

| 场景 | 形态 | 上硬件前完整认证 |
| --- | --- | ---: |
| sv39-load | {'B': 476, 'A': 524} | 1000 |
| sv39-store | {'B': 532, 'A': 468} | 1000 |
| sv48-load | {'A': 489, 'B': 511} | 1000 |
| sv48-store | {'B': 476, 'A': 524} | 1000 |

分歧不包含超时、取消和基础设施失败；已知规则命中仍记作原始分歧，不改算 agree。每场景的权威原件为 `formal/fuzz/difftest-results.jsonl`、`formal/fuzz/findings-summary.json` 及 `formal/fuzz/difftest/input-*/result.json`。

## 冒烟与远端等价性

- sv39-load 本机四路，50 例：30 agree、0 分歧、R-XS-001 0、基础设施失败 20。
- sv39-store 本机四路，50 例：41 agree、0 分歧、R-XS-001 0、基础设施失败 9。
- 相同 20 份 `certified.jsonl`（10 个正常返回、10 个页错误） 在本机和强制 public-4090server 各回放一次，桶、agree、三方 cause、窄规则、完整 native NEMU trace 与 ECFG3_REF/GUIDE/NATIVE 逐行比较：20/20 一致。用时 164.1 秒。证据：[equivalence.json](equivalence.json) 和 `equivalence/local/`、`equivalence/remote/`。
- 兼容观察器对相同 100 个已认证输入复跑：{('sv39-load', 'agree'): 50, ('sv39-store', 'agree'): 50}，用时 237.8 秒；原先已有的 71 份 native trace 全部逐字节一致。详见 [smoke-replay.json](smoke-replay.json)。
- 首轮原观察器漏掉 LOAD 20 例、STORE 9 例的 payload PC，保留为 29 次 worker-error。新版 emu 会批量推进 NEMU，旧 regcpy 观测点未必经过 payload；关闭 squash 的单例诊断仍失败。任务目录的 observer/ 保留原观察器副本，加上逐指令检查 payload 的 difftest_exec 钩子，继续使用原 native() 独立执行与原判定规则；同时用按名称链接与 $ORIGIN RUNPATH 修正远端动态链接。本次不是未经修改的历史观察器配置，这项兼容修正和原失败均单列，未改 Isla 或历史 Python 源码。
- 两次单例诊断单列：关闭 squash 的旧观察器重放为 worker-error；增加逐指令钩子后原失败输入为 agree。它们不并入正式 4000 例或冒烟 100 例。最初阶段续跑脚本因首轮基础设施失败而按断言退出，未启动正式任务；修正后重新接续，无 mutant 取消。
- 明确 U/S 域、兼容观察器的全链路新冒烟 sv39-load：50 例、50 agree、基础设施失败 0，R-XS-001 0。原始命令与结果在 `sv39-load/smoke-corrected/`。
- 明确 U/S 域、兼容观察器的全链路新冒烟 sv39-store：50 例、50 agree、基础设施失败 0，R-XS-001 0。原始命令与结果在 `sv39-store/smoke-corrected/`。
- 旧 E2 配置的未完成正式尝试单独保留：{'agree': 465, 'worker-error': 1, 'cancelled': 46}，共 512 条 Rust 执行记录；46 个取消中有 34 个没有启动 worker，所以不能只数 result.json 目录。第323号输入为 VirtualSupervisor，被 worker 的 U/S 边界拒绝。源 E2 只有 mstatus 位约束，缺少 cur_privilege.allowed；在任务副本删除具体 Supervisor 默认值，增加 allowed=[User,Supervisor] 后重新导出 corpus 并重跑。未修改模型语义或 Isla 源码，旧尝试不并入正式预算。详见 [reason.json](attempt-legacy-e2/reason.json)。
- 首次加载修正配置时，具体默认值与 symbolic allowed 冲突，加载被拒绝；修正后再运行，未产生 mutant。该次命令和错误保留在 `attempt-config-conflict/`。旧目录改名后，case.json 中的历史绝对运行路径保持原文；复现时读取对应 certified.jsonl，在新目录重新构建，避免直接使用已迁移的旧 ELF 路径。
- 正式批次完成后独立重放 2 个远端超时输入，强制使用本机共享四槽、最多两路：2 agree，用时 5.0 秒。重放不改写正式失败，也不补进正式 agree；命令、原输入和新结果见 [timeout-replay/summary.json](timeout-replay/summary.json)。

## R-XS-001 与新分歧分组

R-XS-001 命中 0。本轮没有启用 `--fuzz-avoid-known-ppn-overflow`；实际已观察到 1013 个叶 PPN≥2^36 且页错误三方一致的正式输入。这个计数说明超宽区域并未被整体排除；本轮有限样本不证明所有优先级组合都已覆盖。
新分歧分组为空，机器清单见 [new-disagreements.json](new-disagreements.json)；不存在可列出的新分歧复现组。

三方 cause 分布（Isla / XS / NEMU）：

| 场景 | cause 组合 | 数量 |
| --- | --- | ---: |
| sv39-load | 0/0/0 | 145 |
| sv39-load | 13/13/13 | 254 |
| sv39-load | 5/5/5 | 601 |
| sv39-store | 0/0/0 | 72 |
| sv39-store | 15/15/15 | 687 |
| sv39-store | 7/7/7 | 241 |
| sv48-load | 0/0/0 | 300 |
| sv48-load | 13/13/13 | 517 |
| sv48-load | 5/5/5 | 183 |
| sv48-store | 0/0/0 | 84 |
| sv48-store | 15/15/15 | 726 |
| sv48-store | 15/None/None | 2 |
| sv48-store | 7/7/7 | 188 |

## 运行失败、资源与耗时

从 2026-11-12 16:31:00 +0800 至 2026-11-12 20:06:43 +0800，含准备、冒烟、等价性、导出和正式执行的墙钟为 12943.1 秒（3.60 小时）。正式 isarch 进程墙钟合计 7220.4 秒，平均每千例 1805.1 秒。这是共享主机观测，不能当作稳定性能基准。

| 场景 | 分类桶 | 节点分担 | 远端最大并发 |
| --- | --- | --- | --- |
| sv39-load | {'agree': 1000} | {'baiyifan@192.168.103.89': 137, 'local': 699, 'public-4090server': 164} | {'baiyifan@192.168.103.89': 4, 'local': 4, 'public-4090server': 4} |
| sv39-store | {'agree': 1000} | {'local': 731, 'baiyifan@192.168.103.89': 118, 'public-4090server': 151} | {'local': 4, 'baiyifan@192.168.103.89': 4, 'public-4090server': 4} |
| sv48-load | {'agree': 1000} | {'public-4090server': 182, 'baiyifan@192.168.103.89': 140, 'local': 678} | {'public-4090server': 4, 'baiyifan@192.168.103.89': 4, 'local': 4} |
| sv48-store | {'agree': 998, 'other-failure': 2} | {'baiyifan@192.168.103.89': 226, 'public-4090server': 166, 'local': 608} | {'baiyifan@192.168.103.89': 4, 'public-4090server': 4, 'local': 4} |

正式基础设施失败明细（缺失 cause 的输入不进入三方语义分歧分组）：

| 输入 | 分类桶 | 返回码 | 超时 | 取消 | 秒 |
| --- | --- | ---: | --- | --- | ---: |
| [sv48-store/formal/fuzz/difftest/input-000797](sv48-store/formal/fuzz/difftest/input-000797/result.json) | other-failure | 124 | True | False | 102.393 |
| [sv48-store/formal/fuzz/difftest/input-000798](sv48-store/formal/fuzz/difftest/input-000798/result.json) | other-failure | 124 | True | False | 102.362 |

Sv48 STORE 的 input-000797、input-000798 均在 public-4090server 上触发包装内部 100 秒外限，返回 124。日志只有 emu 初始化信息，尚无 payload、XS cause 或 NEMU cause，因此不能判定语义是否一致；正式分类桶为 other-failure，按基础设施超时统计。事后节点负载采样为 27.49 / 33.95 / 25.24，只作当时环境记录，不据此断言超时根因。正式取消为 0；历史取消另列于旧配置尝试。接管快照曾读到 worker 写入中的空 JSON，已改为下轮重读，未影响执行进程或十分钟进度记录。

节点服务时间（包装开始到 emu 完成及产物回收，含 SSH 和失败尝试；各并发任务的时间相加，不等于墙钟）：

| 场景 | 节点 | 执行次数 | 累计秒 | 平均秒／例 |
| --- | --- | ---: | ---: | ---: |
| sv39-load | baiyifan@192.168.103.89 | 137 | 4457.4 | 32.54 |
| sv39-load | local | 699 | 2900.2 | 4.15 |
| sv39-load | public-4090server | 164 | 4663.9 | 28.44 |
| sv39-store | baiyifan@192.168.103.89 | 118 | 3985.5 | 33.78 |
| sv39-store | local | 731 | 2470.9 | 3.38 |
| sv39-store | public-4090server | 151 | 3667.6 | 24.29 |
| sv48-load | baiyifan@192.168.103.89 | 140 | 4630.1 | 33.07 |
| sv48-load | local | 678 | 3075.8 | 4.54 |
| sv48-load | public-4090server | 182 | 4449.8 | 24.45 |
| sv48-store | baiyifan@192.168.103.89 | 226 | 3689.7 | 16.33 |
| sv48-store | local | 608 | 2822.4 | 4.64 |
| sv48-store | public-4090server | 166 | 4416.6 | 26.61 |
资源偏差：一次额外 exec-hook 诊断没有进入冒烟的四路队列，按 ELF 构建完成到 difftest.log 最后写入的活动区间估计，本机短时 5 路（约 16:55:40），超过任务要求的 4 路。该估计不是逐进程采样，但不能据此声称全程满足上限。发现后本机入口也统一到共享四槽包装；后续没有额外直启诊断。证据：[diagnostic-overlap.json](diagnostic-overlap.json)。

本任务当前输出占用 5.035 GiB；完成的大日志与 ELF 可为 `.gz`，原始文本可无损解压。包装脚本在 [emu.py](../../../difftest-xiangshan/remote-emu/emu.py)，自动优先选 4090 空闲槽，再选 preston，最后本机；任务允许上限分别为 16、6、4。首轮 12 路全部在 4090 时观察到高负载与慢例，后续先收紧至 6/2/4，再按实测分配为 4/4/4，总 worker 并发始终最多 12；各节点实际峰值按逐例时间区间计算。一次只运行一个 T8 isarch；冒烟与等价性各自设置四路 emu。额外诊断的资源偏差见上文。

## 配置、复现与适用范围

- 受测 emu：XiangShan `3f20ac89e9310aa36a4cbc29160bdf6f1a878671`，基于 `511ca530d` 移植 #6903，clang、EMU_THREADS=4。本机使用指定 build/emu；远端使用已部署 bundle 的 run-emu.sh 与自带 glibc。真实 NEMU 为 ready-to-run/riscv64-nemu-interpreter-so；`--diff` 指向本任务的兼容观察器，修改和对照见上文。
- isarch：只读使用 `.worktree/isla-randfill-20261112/target/release/isarch`，源码基线 `a38c5e0232d721da46bc80b230e9eeff274c57ee` 加该工作树未提交的随机填值改动；未改源码或重新构建。Z3 固定 release 的 RPATH，官方 `1fd1d3613`、C API 5.3.4.0。
- IR：备份 replay-p0/output/ecfg4b/rv64d.ir，来源记录 SHA-256 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`。配置为本任务 [E2-campaign.toml](E2-campaign.toml)，从 `isla/agents/path_merge_call_support/sym-prestate-tools/E2.toml` 复制，删除具体 cur_privilege 默认值并补上 User/Supervisor 的 allowed 集合；固定 x1=0x20000000，SUM/MXR 保持 E2 位域。
- 每场景重新导出随机 corpus：class_cap=1、sample_stride=1、path_cap=1000000、samples-random-seed=42；campaign fuzz-seed=42、A/B 变异、control-percent=0、feedback=none、batch=64、certify-all。corpus 由当前模型第零步认证，每个 mutant 上硬件前再经完整认证，不以哈希变化判断有效性。
- 每场景实际命令、退出码、秒数分别见 `export-command.json`、`export-done.json`、`formal/run-command.json`、`formal/run-done.json`。完整复现可读取对应 `formal/run-command.json`，把 `--fuzz-output` 改到新目录，并在新工作目录执行，保留其余输入快照路径。`python3 drive.py formal` 会跳过已有完成标记；本机／远端等价性脚本为 `equivalence.py`，本轮已验证 public-4090server，未跨机器重复等价性验证。单例可按运行目录命令调用原 paging_worker.py，输入为 `certified.jsonl`，正式运行使用的 profile/lock/files 与配置快照位于 `formal/inputs/`，不依赖之后的全局元数据更新。
- worker 外限 120 秒；远端包装内部 emu 寿命上限 100 秒，SSH 传输和产物回收另外计时。远端超时返回 124，通信／取回错误返回 125，均属于基础设施失败；普通退出码和终止信号保持 emu 语义。
- 原始探索存在模型排除内存区域的 Bad read/Bad write，因此 isarch 可退出 1 并保留已完成路径。这里的 campaign 完成只指指定 corpus 与 1000 个 mutant 的闭环，不等于整个符号输入域探索成功。没有改模型、窄规则或做 Git 写操作，也没有运行全量 make solve。本轮限于固定 VA、单条数据访存、空 TLB、MPRV+MPP 入口；随机取值不代表均匀采样或穷举。

处理后的完整数字见 [summary.json](summary.json)。
