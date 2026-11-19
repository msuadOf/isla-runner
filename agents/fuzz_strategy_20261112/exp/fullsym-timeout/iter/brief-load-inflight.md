# 简报：全符号 LOAD 的 translateAddr@13 为何一直不结束

## 目标
让全符号 LOAD 在 2 小时内生成完整 DAG（无 error/panic/未完成路径）。先弄清并修复 `translateAddr@13` 区域一直"在途"不结束的原因。

## 现状（最新数据，isarch 60c5a0cc 之后合入 bv_rewrite 缺省开启）
- 本机 T32，原 IR，全符号 LOAD：10 分钟 RSS 约 18 GiB，218 个区域在途，`translateAddr@13` 已结束数为 0，PMP 根成功只有 24。
- 详见 `raw/state-effect-20261119/investigation.md` 的"最终候选全符号 load"一节和 result.md 12598 行起。
- 已合入：延后剪枝、bv_rewrite、扩展位宽有限域拆分。`defer_call_effect_checks`（调用传递效应延后检查）候选缺省关闭，开启后 10 分钟同样 0 个 `translateAddr@13` 结束。

## 任务
1. 新建工作树 `.worktree/isla-load-inflight-20261119`，分支 `perf/load-inflight-20261119`，基于 isla 子模块的当前 `isarch` 头（先 `git -C isla log -1` 确认）。
2. 小到大做探针：先 120 秒，再 5 分钟，需要再 10 分钟。本机 T32，不用 scheduler，重实验前加 `flock /data1/baiyifan/workplace/isla-runner/.worktree/local-heavy.lock`。
3. 对"在途"区域按 IR 位置统计：每个区域卡在哪个 PC、已跑多少步、有多少活跃 fork、等了多久。找出占用最多时间和内存的前几个区域并解释原因（路径数爆炸、某类查询慢、合并反复被拒等）。
4. 根据结论做通用修复（不特判 RISC-V 或函数名；不加探索限额；不改 Sail 标准行为；不具体化前态）。每个修复单独提交，修后复测同一档探针，对比在途数、`translateAddr@13` 结束数、RSS。
5. 每个修复后跑 PMP=2 judge 签收语义（沿用 `raw/state-effect-20261119` 的做法），区域串行测试通过。

## 规矩
- 中文；代码改动先写测试；`cargo fmt`；输出放数据盘；git 写操作只在工作树分支提交，不合并、不推送。
- Z3：测试用官方 5.4（`LD_LIBRARY_PATH` 与 `LIBRARY_PATH` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib`；若链接到系统 4.13，可对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，仅对测试二进制，不对 cargo）。
- 不开后台脱离进程；所有探针在本回合内等到结束再写报告。单步 30 分钟无进展就停下并写报告。
- 汇报：先结论后例子；数据写入 result.md 新章节并给链接。
