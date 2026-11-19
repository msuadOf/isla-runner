# v3正式实验冻结

2026-11-16：两子句、随机初值42／314159、B0／B1／B2／T首请求全部逐字段一致；小跑16组×4例=64有效例完成，完整DAG judge、L1及独立重放保留。探针各128/128目标路径judge与L1通过。门槛证据见analysis-smoke/summary.json和admission-summary.json。

正式使用同一3c缓存、原抽样corpus（LOAD648／STORE438，非全守卫类集合）、相同非对齐关闭的平台、同一v3编译程序和共同输入域。每子句每随机初值一个任务，内顺序跑四臂，每臂2000例，目标16组32000例。T、B2、留出信号沿用小跑确定的同一选择；信号与平台、修复版／未修版emu、NEMU和观察器另存frozen-assets，避免排队期间外部构建覆盖。

全部队列显式nodes=[public-4090server]、每任务12h，T32、生成batch32、硬件并发4、24GiB内存scope与禁swap；节点准入只由共享scheduler决定。完整judge／L1不跳过，基础设施失败不占有效预算或反馈；新分歧签名继续独立重放，已在初始corpus确认的R-XS-001计case0。旧正式部分数据独立保留，不混入曲线或方差。

选择保持原四臂顺序与T32，避免同时改变调度及取点协议；不为缩短墙钟降低每臂预算、跳过初始观察或拼接重启片段。实验源码以旧正式source加本目录source为准，源提交及冻结时刻在frozen.json，程序为本目录isarch。不提交、不merge，不改其他工作树、T1或scheduler，不算新哈希。

## 用户授权的节点变更（覆盖上述原单节点定义）

用户已直接修改共享队列：LOAD314159、STORE314159限定preston，STORE42限定public-4090server，LOAD42仍在4090原次运行。不得再改这些nodes，也不得重复提交。这里只读确认并保存user-node-steer.json，不改队列。输入、随机流、预算、各任务12h外限及四臂内部顺序保持；按例数比较覆盖与跨初值差异，节点与初值相绑定的限制明确列入报告，不能把跨节点耗时当反馈加速比。原queue-formal.json及frozen.json的单节点字段保留为首次提交记录，实际节点以后者用户变更与scheduler结果为准。

## 运行中进度核实

preston本地stream.log停留在初始观察entry540，但只读远端产物确认648个initial-observation.json均已生成，B0已进入正式执行（首次核实64例）。因此不能仅用本地stream.log最后一行或log_idle_seconds判断30分钟无进展；须结合任务实际curves.csv／summary.json等记录。此前按本地日志描述的preston停滞已修正，未因此取消任务、修改节点或重复提交。诊断见preston-initial-batch-diagnostic.txt和preston-actual-progress.txt。不修scheduler，继续回合内等结果。
