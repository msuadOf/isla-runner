# 简报：zero_extend@0（prelude.sail:90）solver_unknown（续 ones-shift）
上一轮已合入 isarch：七个 LOAD 长根都通过 sail_ones 的 zeros(shift)，随后全部在 zero_extend@0（prelude/prelude.sail:90）记录 solver_unknown 被拒。证据见 result-ones-shift.md。
目标：消除这一处 solver_unknown（通用推导，不加限制、不改模型、不屏蔽）。
路径：新分支 perf/zero-extend-20261123（工作树 .worktree/isla-zero-extend-20261123，基于 isarch 当前 HEAD）。先定位是哪个宽度/长度表达式判定 Unknown（参照 01849c22、ones-shift 的修法），红测试→修→新旧对照；再用 LOAD 600 秒 -T 64 探针（scheduler，public-Super-Server，RSS 64 GiB）验证，报告之后的下一个阻塞或汇合情况。
规矩：中文；cargo fmt；输出放数据盘；不留脱离进程；不自己 commit；结果写 result-zero-extend.md（先结论后例子）；回合内等 scheduler 结果。
