# 块 3 复测：多随机初值、单臂 20 分钟

背景与二进制：读 `raw/initobs/code-done.md`、`result-initobs.md`、`raw/initobs/tasks/` 里已成功的任务当模板（冻结任务定义不要改）。代码已提交在 `.worktree/fuzz-feat-initobs-20261119`（分支 fuzz/feat/initial-observation-reuse-20261119，提交 1509b7a5），二进制是其独立 target 目录里的 release/isarch。
目标：用已有的 `raw/initobs/cache/`（LOAD、STORE 各 64 条）复用，各子句 B0/B1/B2/T 四臂，随机初值 314159、42、7 各一遍，单臂程序限时 1200 秒、scheduler 外限 1260 秒，-T 32。若换初值导致缓存条件不符（初始 corpus 随初值变），则对该初值先做 prepare_only 准备。
约束：只经 scheduler 放到 public-4090server 和 preston（显式 nodes，两台尽量均分，不在本机跑任何实验）；总时限 3 小时，超出就砍掉靠后的初值并写明；不提交 Git；不起脱离进程；daemon 已在跑，不要重启；不要删队列引用的文件；不要轮询，用后台等待。
交付：`raw/initobs-long/`（任务、队列、fetched 数据、results.json）、`result-initobs-long.md`（结论先行：每个子句/臂/初值的有效 mutant 数、尝试数、留出签名数、corpus 新增、是否被限时截断；跨初值的均值与范围；是否出现独立新分歧）、并在 `status.md` 补一段摘要。只陈述数据，不对 3 个初值以内的差异下反馈优劣结论。
