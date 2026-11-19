# STORE 64GiB 本机单次运行

沿用旧 STORE 冻结输入、T32 和诊断；依最新简报改派 public-Super-Server，并只为该任务设置 64 GiB RSS／scope 上限、MemorySwapMax=0。本机节点未启用 scheduler 自动 scope，故沿用 mem-run 的显式 systemd-run 包装，并用 jobs 覆盖避免默认 32 GiB RSS 轮询提前结束。未改通用默认。

程序限时7200秒，原 timeout 包装7200秒／TERM／5秒强杀；scheduler 外限7500秒。只提交一次。本回合轮询至结束；足以判断时提前定向取消。单步30分钟无进展、节点失联或物理内存不足时停止。

本机预检247.443GiB物理内存、201GiB以上可用、128核，实测空闲122.85核、scheduler准入113.84核。共享daemon两个continue开关已确认。仅新建数据与追加报告，不提交Git。

首次提交r1仅0.285秒、127退出：local模式不铺设inputs，本轮忘记准备launch.sh链接，STORE未启动。保留失败证据，在独立r2目录准备全部输入符号链接后再提交；不算重复执行STORE。未改程序、IR或配置。

r2在0.284秒内被systemd-run拒绝：旧mem-run包装的MemoryOOMGroup=yes不是本机支持的scope属性，STORE仍未启动。r3去掉该可选属性，使用当前scheduler原生scope同样的MemoryMax=68719476736／MemorySwapMax=0；不降低内存保护，不改共享配置。
