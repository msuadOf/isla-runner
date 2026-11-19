# 调查：全符号 LOAD 在原 IR 上 `translateAddr` PC 13 处的 `smt_error`（本机直接运行，不使用 scheduler）

## 规则
实验在本机直接运行（`-T 32`，30 秒/1–2 分钟起步再放宽，外限只比程序限时多收尾时间），**不要用 scheduler**；本机同一时间只跑一个重实验。中文、cargo fmt、输出放数据盘、不留脱离会话进程、单步 30 分钟无进展停下。遵守 `isla/agents/guides.md`（模型通用、无环境变量、有/无 Z3 共用逻辑、无任何数量上限）。不改 Sail 标准行为。

## 背景
前态全符号的 LOAD 经 Isla isarch 路径合并执行。原 IR 的前段问题（模型异常过滤、match 失败出口过滤、有限域枚举）都已在 isarch 提供（`filter_model_exceptions`、`filter_match_failures`、有限域枚举，缺省关闭，需显式开启）。越过它们之后，下一处失败是 `translateAddr` 的 PC 13 处的 `smt_error`（见 `result.md` 的「异常与 match 过滤」章节与 `raw/region-filtered-exception-20261118`）。

## 任务
1. 工作树 `.worktree/isla-translateaddr-20261119`（分支 `perf/translateaddr-20261119`，基于 isarch `c652949e`）。
2. 复现：用上述章节记录的 LOAD 命令，开启三项过滤/枚举，30 秒起，拿到 `smt_error` 的完整上下文（是哪个 SMT 操作、哪个函数、Z3 返回什么、涉及的表达式形状、是 Unknown/超时还是类型/宽度错误还是 Isla 自身的断言）。
3. 写出最小例子并判定类别：（a）Isla 通用能力缺口，（b）模型语义差异，（c）求解器问题。（a）直接在 Isla 实现并加测试；（b）按保留值原则（手册明确非法→按非法指令建模；未定义→断言；WARL→手册合法化），Sail 改动只放独立分支 `fix/sail-*`，不并入主线，报告里写明；（c）给出重写/简化方案（保持等价）。
4. 修复后复测，继续向前推：每遇到下一个首发失败，重复 2–3，直到整条根区域合并成功，或遇到必须由用户决策的问题（写清决策点）。每个修复一个提交；PMP=2 judge 语义签收（per-path `--timeout` ≥120 s）。
5. 每推进一步把进展追加到 `$D/result.md` 新章节「translateAddr 调查」，最后汇报：首发失败是什么、已提交的修复、最新探针（根成功数、内存、墙钟）、距 2 小时预算的差距估计。不合入主线。
