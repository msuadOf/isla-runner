# 简报：第 2 块在全符号 LOAD/STORE 上的趋势对比（改前 vs 改后）

背景：读 impl-2-result.md 末段（全符号 LOAD 改前基线已有）与 impl-2b-result.md（E-cfg 语义等价已通过）。现在要看第 2 块在全符号场景下是否真的降低分叉与合并拒绝。

## 任务
沿用 inputs/batch.json 里 fullsym_load、fullsym_store 的声明（场景 exp/ladder/inputs/fullsym.toml、IR、指令字全符号、DAG-only），只把线程改 -T 32，并带 `--merge-diagnostics summary`：
1. fullsym_load：改后（第 2 块新二进制 .worktree/isla-genmerge-20261114/target/release/isarch）跑一次；改前基线已有（impl-2-evidence/before-fullsym-load/，355.954 秒退出 124），不重跑。
2. fullsym_store：改前（impl-2-evidence/isarch-before）与改后各跑一次。
3. 每次外层 `timeout --signal=TERM --kill-after=5s 355s`；同时最多 2 个（避免共享机互相干扰太多，前后各记 uptime）。若改后 360 秒内跑完（出完整 DAG），如实记录并另说明总耗时。
4. 对比：普通 fork 数、区域调用/成功/拒绝及拒绝分类、真实 SMT 查询数与累计线程秒、已收集 normal/异常终态数；用 --merge-diagnostics summary 的结果列出改后 incompatible_state 的主要失败槽/形态（前 10）。只看趋势；超时项不得填"完整"；共享机负载变化要标注，不把单次墙钟当加速比。
5. 若改后某项出错（崩溃、结果异常、比改前更差），停下分析原因，写明，不要改配置凑数。

## 范围与规则
- 工作树只读使用二进制；不改源码、不提交、不碰 T1 与其他树。结果与证据放 exp/fullsym-diag/impl-2c-evidence/，结论写 impl-2c-result.md（先结论后例子，区分实测与推断，数据对照表）。
- 本机前台、-T 32，不走 scheduler（用户本批例外）；不留脱离进程；单步 30 分钟无进展就停下写明现状；中文；不要过度测试。
