# 向量 segment／整寄存器访存超时诊断

2026-11-12；仅诊断，不修改生产源码、集成树、冻结二进制、IR、配置或主队列文件。

目标：查明 VLSEGTYPE、VLSEGFFTYPE、VLSSEGTYPE、VLXSEGTYPE、VSSEGTYPE、VSSSEGTYPE、VSXSEGTYPE、VLRETYPE、VSRETYPE 的历史停止原因，并区分路径工作量、通用执行瓶颈、单次 SMT 与内存。

1. 从主 final-status、各轮 results、runs、client 日志提取历史数据；核对同类未确认项。
2. 使用冻结 round9、atomic Z3、round2 IR 和原逐项配置，在 `.worktree/seg-diag-20261112/` 独立运行。至少依次运行 VLSEGTYPE、VSSEGTYPE、VLRETYPE、VLXSEGTYPE；default、path-merging、T32，每项外限1800秒。内层保持120m，不新增单次 SMT 设置。
3. 本机启动须 MemAvailable≥60GiB，运行时低于20GiB立即停止本诊断；单项RSS只采样，不套用主队列32GiB上限；空盘低于80GiB停止。初版门槛修订见文末。远端主队列仍在使用时不派发远端。
4. 每5秒采样 RSS、CPU、用例进度及合并／fork 快照；每5分钟调用指定 `gpt-6.1-terra` 只读复核，输出追加独立 monitor.log。不得修改主 STOP、progress 或 remote_driver。
5. 对照冻结 model-source 中 vext_mem_insts、vext_utils_insts、vmem_utils 和翻译／物理访存实现，给出位置与数量；没有逐函数 SMT 计时时不得把 fork 或拒绝次数当作耗时。

验收产物：`seg-diagnosis-report.md` 逐项结论与证据；独立目录保留命令、退出状态、资源曲线、周期复核。2小时能否完成只由完整执行证明，不从30分钟吞吐外推。

启动前核实：九项最后尝试为第75轮、外限1145秒；没有额外同类未确认项。本机内存满足门槛，两远端仍忙。历史第75轮使用 isarch-vstart-domain，须与本诊断 round9 分开记录。

执行修订：初版独立脚本误沿用了主队列32GiB单项上限。前三项未触及且跑满1800秒；indexed短运行已主动取消留证，正式运行移除该上限，按用户指定的MemAvailable<20GiB立即停止。空盘80GiB保护保留，生产和主队列未修改。

实施与验证已收尾：四个正式代表各1800秒，均外限124；indexed短运行主动取消保留，不计超时。最终数据、源码解释、未验证项与后续建议见[报告](seg-diagnosis-report.md)。后台退出核对已完成。
