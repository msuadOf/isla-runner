# 块 3 复测补跑：收数据与汇总

背景：上一轮 daemon 在 14:27 因 controller 的 sqlite "database is locked" 崩溃（scheduler 缺陷，非实验问题；见 scheduler/runtime/daemon/run/controller.log）。我已用 --continue-on-timeout --continue-on-error 重启 daemon，并把 42 的 B1/B2/T 与初值 7 的全部共 14 项以 `-r2` 后缀新 ID 追加到队列（raw/initobs-long/queues/rerun-r2.json，任务定义沿用 raw/initobs-long/tasks/ 原目录，不要改）。
你要做的：只等待这 14 项在 daemon 中结束（后台等待，不要轮询、不重启 daemon、不取消、不另起 controller、不在本机跑实验）。预计 LOAD 在 4090 约 18 分钟一项、STORE 在 preston 约 7 分钟一项，总预算 3 小时；到点未完成的项写明为未完成。
结束后：按 raw/initobs-long/collect.py、analyze.py 的既有做法用 manage_data.py fetch（目的路径必须是新路径）收集 -r2 项的数据，把它们并入 raw/initobs-long/results.json 和 result-initobs-long.md（结论先行，三个初值 × 子句 × 臂的表格，跨初值均值与范围，是否被限时截断，是否有独立新分歧），在 status.md 更新摘要。只陈述数据；三个初值不足以下反馈优劣结论时明确说明。不提交 Git。
若 daemon 又退出：只记录错误和 controller.log 末尾，不要自行重启，写明已完成项并结束。
