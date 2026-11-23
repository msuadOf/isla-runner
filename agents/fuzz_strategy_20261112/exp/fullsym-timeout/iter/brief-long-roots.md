# 简报：2 小时整场里"长期不结束的根区域"到底是什么（只读，分析已有日志）

## 背景
Isla `75390184`（已合入 get_X 范围义务、有限域精确 `%i→%i64`、保守端点越界检查出口义务、嵌套 solver_unknown 局部化缺省关），本机 `-T 64`，单路径预算 7200 秒，程序限时 7200 秒。两个整场：
- STORE：`.worktree/isla-store-probe-20261122/artifacts-full2h-STORE/B-retry/`（`progress.tsv`、`raw.log`、`publication.tsv`、`z3-observer.tsv`；在 ~3600 秒因 RSS 48 GiB 上限被 scheduler 杀，无 summary）。`progress.tsv`：900 秒起 `active=4`、`root_success=22` 不再增长、在途区域 72→88→104，RSS 18.8→30.9→47.2 GiB，`regions_finished` 23,936→29,904→35,868。
- LOAD：`.worktree/isla-store-probe-20261122/artifacts-full2h-LOAD/B-retry/`（仍在运行；只读，不要干扰；RSS 33→54→80 GiB，`active=7`、`root_success=31` 平台、在途 126→154→182）。
此前（584bc535）LOAD 是 14 个长根，现在 7 个；STORE 4 个。

## 要回答（只读；不跑 cargo/isarch/scheduler；不改任何文件；只新建 `result-long-roots.md`，中文先结论后例子）
1. 这 4 个 STORE 长根、7 个 LOAD 长根分别是什么：根站点（函数、pc、SourceLoc→Sail 源码文件行）、入口时刻、已运行多久。数据来源：`raw.log` 里的 `merge_root_start/merge_root_end`、`region_snapshot`／`PATH_ACCOUNT` 的 `progress` 事件（最新一条各活动任务的 `site`、`last_source`、`slow_sources`、`control_steps`）、`merge_timing_site`。
2. 每个长根的嵌套结构：在途区域数（`regions_in_flight`）按根拆分的分布、嵌套深度（`record_depth`、`region_depth`）、最深的几层区域的函数链（用 `backtrace`／`merge_diagnostics` 的 `region_admission`／`at` 信息）。判断"在途区域持续增长"是因为：某个循环的每一轮都在嵌套新区域（循环展开成嵌套）、还是递归调用（pt_walk 的层级）、还是 split_misaligned 之类的多分支。要有证据（深度随时间变化、函数链重复的模式）。
3. 它们在 `active=4/7` 这段时间里推进速度：`regions_finished` 增速（约每秒多少），每个根的 `control_steps` 增速，是否线性、是否在放缓；每步成本（`active_ns / control_steps`）。
4. 内存：RSS 增长与在途区域数的比例（每个在途区域约多少 MiB）；峰值外推（若线性增长到 2 小时会到多少 GiB）；占大头的是哪类（`resident_bytes_logical`、`active_frame_bytes_logical`、事件缓冲，见 `progress.tsv` 的对应列和 `--memory-stats` 输出）。
5. 结论：这些根"不结束"的最可能结构性原因，及两个最小可验证的改动方向（例如：循环迭代的嵌套改为滚动收敛 `1ea3b6e1` 是否对其生效？某类区域是否应当早点 Separate／提交？），只写意见，附证据。

## 规则
中文；不删文件；不算哈希；不用 nohup/setsid/&；单步 30 分钟无进展停下写明卡点；`raw.log` 很大，用 grep／流式处理，别整文件读入；汇报先结论后例子。
