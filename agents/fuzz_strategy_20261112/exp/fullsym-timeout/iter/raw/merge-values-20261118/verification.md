# 验证记录

基线 fc7cc763。全部命令在指定独立树执行；官方Z3 5.4.0，cargo通过build.rustflags指定既有库目录及rpath，未设置环境变量。target-dir=target-merge-values，-j8，测试--test-threads=1；命令输出在output/merge-values-20261118/。

先红测：region_concrete_values最初3/3按预期失败，均因没有真实合并记录（red.log）。初版green后6/6通过，包含JSON/bin往返。新增模型冻结检查后7/7通过。新增Jump消费者测试先得到3路径；定位为区域step拒绝重新执行入口，已通过显式retry_entry区分消费者入口，保持原区域节点集不变量。最终结果见下。

历史中间版限定回归：region_merge_tests=127通过/5忽略，dedup=20通过，共享历史5通过，config::66通过。它们不自动转署最后入口修复和审查修订。扣除本轮7项区域新测，指定基线原区域测试121通过/5忽略，并无简报所写137项（该数字来自其它候选树），本任务不引入其它分支凑数。

CLI：第一次--bin isarch region_options筛选0项，无验收效力；随后改正确的--lib region_options，实际6/6通过，包含新开关裸flag/false覆盖与错误TOML位置拒绝。


修订版 v2 最终源码：region_concrete_values 8/8；region_merge_tests 128通过/5忽略；dedup 20/20（含18项SMT去重义务）；shared_history 5/5；config:: 66/66；release二进制构建、cargo fmt --check、git diff --check通过。CLI六项配置覆盖所在源码未再变化。没有运行泛化全量测试或make整条模型任务。

30秒档：本机T32/同冻结二进制，四项程序30秒/外限60秒。全部无panic、RSS约3.1GiB；开启侧创建候选0，性能差异不能归因本机制。为确认是否只是启动窗口太短，继续120秒/外限150秒；仍不依赖其它候选。

120秒档：T32/150秒外限，四项已退出。LOAD关侧唯一具体值拒绝为vmem_read_addr@222的I64，开启侧候选创建2、外部分叉0、区域消费者分裂0；未证明这2次已提交。两个开启侧正常终态/分均低于关侧，曝光很低，不能归因性能退化。多数最深拒绝仍是构造子解包；不临时启用另一候选掩盖独立开关的真实边界。

v2审查修订：去除特例调用的提前整批求值，保持phi按分支惰性读取；根返回先选候选再发返回事件；保留同条指令重试前的表达式结果；Copy写寄存器先拆分。上述改动后的v2重新跑过所列定向与回归。v1短档性能不改署v2。


300秒档：程序300秒／scheduler 330秒，本机T32；2026-11-18 16:07:29提交并接收。16:37:30仍四项queued、无进程，已达到30分钟无进展门。先用reload cancel仅指定四ID，等待项未立即更新；再用共享queue_lock原子将这四条设cancel=true，四项随即显示cancelled，node和return_code均null，无raw.log或run.json。共享controller未关闭，保留其它任务。该档不计作超时实测或RSS失败。
