# 简报：第 3d 块 —— 全符号 LOAD/STORE 2 小时完整性对照（第 3a 二进制 vs 第 3c 二进制），走 scheduler daemon

背景：读 impl-3c-result.md。第 3b+3c 的通用改动（活跃性图与区域图共用常量剪枝图 + 读取条件定义共享）已证：E-cfg LOAD 能完整结束、582/582 旧 corpus 与新代表双向认证通过、内存正常；全符号上 missing_arm 在已探索部分归零（4617→0）。但：E-cfg 耗时 50.8s→153s（变慢），全符号 355s 窗口内推进的终态更少（405 vs 4190）、step_budget 拒绝新增 1019——放行的大区域每个更贵。355 秒窗口无法回答真正的验收问题："全符号 LOAD/STORE 能不能在 ≤2 小时内完整写出 DAG"，也无法判断净效果是变快还是变慢。本块用真实 2 小时预算回答。

## 任务
对 fullsym_load、fullsym_store（沿用 inputs/batch.json 声明与 impl-2c/3c 的同一设置：IR exp/cache/inputs/rv64d.ir、场景 inputs/fullsym.toml、指令字全符号、path merging、default、DAG-only、双格式缓存、`--merge-diagnostics summary`，不加任何前态钉值/约束），各用两个二进制各跑一次，共 4 个任务：
- 第 3a：`.worktree/isla-genmerge-20261114/impl-3a-evidence/` 下保存的第 3a release 二进制（若路径不明，在 impl-3b-result.md/provenance.json 找；必须是未含 3b/3c 的版本）
- 第 3c：`.worktree/isla-genmerge-20261114/target/release/isarch`（当前候选，含 3b+3c）
每项外层超时 2 小时（外限 `timeout` 比 2h 多留 ≥1 分钟收尾即可，总墙钟不超过约 125 分钟），线程 -T 32（若 scheduler/节点配置规定了不同线程请遵循 scheduler 并在报告中写明）。

## 运行方式（硬规矩，照 USE_CODEX.md §2.2 与 scheduler/README.md 的 “daemon” 一节）
- 走 scheduler daemon：用 `python3 scheduler/scripts/append_queue.py --batch <tasks.json>` 往共享队列追加；每项 id 全队列唯一（如 `fullsym3d-load-3a`、`fullsym3d-load-3c`、`fullsym3d-store-3a`、`fullsym3d-store-3c`）；可带 `"timeout":"125m"`（格式以 README 为准）；看状态用 `python3 scheduler/scripts/sched_ctl.py status`（详细在 scheduler/runtime/daemon/run/queue-status.json）。不要自己起 run_remote/controller，不要停 daemon，不要写自己的队列脚本，不用 nohup/setsid/&。
- 节点分配全交给 scheduler（本机、public-4090server 可用，preston 暂不可用）。远端运行需要自带 glibc 的 emu/isarch 包与 command_task 的文件声明——照 remote-run skill 和既有 batch.json/inputs 的 command_task 写法，仅声明必要文件（程序、库、IR、场景）。
- Codex 在本回合内轮询队列状态（间隔合理，如每 5–10 分钟读一次状态文件，不要更频繁）直到 4 项都出结果或到外限；所有结果写入后才结束回合。若 scheduler 拒绝或排队过久（总等待超过 3 小时仍未启动任何一项），停下写明现状，不绕过 scheduler。
- 内存：scheduler 有单任务 RSS 保护；不用额外设置，但若有任务被保护杀死，如实记录。

## 记录与对比（先结论后例子，区分实测与推断）
对每项：是否在 2 小时内完整结束（manifest complete）、总耗时、退出码、峰值 RSS（若 scheduler/节点给出）、完整 normal/异常终态数、区域尝试/成功/拒绝及分类、fork、step_budget 拒绝数、直接槽根因 top10（周期摘要最后一组）。若完整结束，再用 `inputs/` 里已有的方法判断导出样本的语义可用性（只做一次小规模 judge 抽样即可，不要展开）。若某项超时未完成，如实写，并给出同周期（如 snapshot N）对比。不同节点上的耗时不可直接比，写明各项运行节点。
结论格式：回答 (1) 3c 在全符号上能否 ≤2h 完成 LOAD/STORE；(2) 3a vs 3c 谁更快/更慢及主要原因（拒绝分类的变化）；(3) 下一个最大障碍是什么（如 step_budget 拒绝、init_mismatch、真实写保护），给出数据，不实现。

## 范围与规则
- 只读使用二进制；不改源码、不提交、不碰 T1 与其他树。输入、任务声明、状态快照与输出放 exp/fullsym-diag/impl-3d-evidence/，结论写 impl-3d-result.md。
- 中文；单步（单次轮询/整理）30 分钟无进展就停下写明现状（运行中的 scheduler 任务不算"无进展"）；不要过度测试。
