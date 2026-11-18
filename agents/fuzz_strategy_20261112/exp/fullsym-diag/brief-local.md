# 续作简报：全符号诊断 10 项在本机直接跑（用户一次性例外）

先读同目录 brief.md、plan.md、result.md、source-analysis.md、inputs/batch.json（上一个会话已写好，别重做）。上个会话因 scheduler 被 T1 占满，10 项 0 实测。

用户明确指示：这 10 项先在本机直接跑，不走 scheduler（仅对本批例外，其余任务仍走 scheduler）。

做法：
- 按 inputs/batch.json 每项命令在本机起进程；每项 -T 32（用户指定，替换 batch.json 里的 -T 4）、同时最多 2 个、外层 timeout 360 秒；
- 跑前后各记一次 uptime；结果写回各自 runs/ 目录（用已有目录名，如 runs/<项名>/）；
- 不用 nohup/setsid/& 等脱离进程，所有进程本回合内等到结束；不碰 T1 的目录和进程；
- 单项 30 分钟无进展就停下并记录。

收尾：完成 result.md 问题 1–5 与 (a)/(b)/(c) 归因及改进排序（把“待实测”换成实测数据，区分实测与历史证据），更新 agents/findings.md。
硬规矩：中文、先结论后例子、数据放数据盘、git 写操作不做、不改已提交的 isla/ 内容和 T1 目录。不要过度测试。

补充（用户指示）：-T 32 重新跑。上一轮 -T 4 的未完成运行已被我中止并移到 runs-T4-aborted/，仅作参考，不计入结果；runs/<项名>/ 已清空为需要重建的目录（若 driver 需要的 bench/command/scenario 文件在其中丢失，从 runs-T4-aborted/<项名>/ 复制，把 -T 4 改成 -T 32）。inputs/run-local.py 与 analyze-local.py 是上一轮 Codex 写的，可复用，改线程数即可。
