# 修复版 emu campaign

目标：在 3f20ac89e 修复版上完成两组 50 例冒烟、20 例本机／远端等价性、四场景各 1000 个 mutant，并统计三方结果。

范围：只读 randfill 工作树；Rust isarch 导出随机 corpus（class_cap=1，random seed=42），Rust 执行形态 A/B 变异、完整认证和调度。按任务书沿用原 Python worker，不扩展历史 fuzz 实现。反馈 none、编码对照比例 0，不启用 PPN 超宽规避。使用 E2 配置保留 User/Supervisor、SUM/MXR 符号域。

文件：本目录的 drive.py、equivalence.py、运行目录和 report.md；包装脚本在 difftest-xiangshan/remote-emu/emu.py；阶段进展记到上一级 campaign-progress.md。原始命令、退出码和墙钟分别保存在运行目录。

资源：一次只运行一个 isarch，T8；本机 emu 最多 4，4090 最多 16，preston 最多 6。远端只运行 emu，编译在本机。槽位用本机共享 flock；远端任务有独立目录和 100 秒寿命上限，worker 外限 120 秒。无进展 30 分钟或总时长 6 小时即停止并报告。新增占用最多 20GB。

验证：同 20 份 certified.jsonl 双侧回放，比较分类、三方 cause、完整 native NEMU trace 和 ECFG3_REF/GUIDE/NATIVE 观察日志；正式结果保留输入与可复现目录。模型排除区造成的 partial 不记为全域探索成功。

## 冒烟发现与兼容修正

首轮原观察器在 LOAD 20/50、STORE 9/50 个输入上未观测到 payload PC，worker 报错；原件保留。新版 emu 批量推进参考模型时跨过了 payload，--no-squash 诊断也未解决。任务目录保留旧观察器源码的副本，增加 difftest_exec 的逐指令观测钩子，复用原 native()；真实参考执行仍调用原 NEMU，独立子进程不使用 guided_exec。观察器改为按名称链接 NEMU 与 $ORIGIN RUNPATH，消除旧 SO 的本机绝对 DT_NEEDED 路径。原源码、worker、Isla 与判定规则均未改动。先用相同 100 例复跑并对比原本已有的 71 份 native trace，再做远端等价性；不能沿用首轮的观察器失败结果作成功验证。

## E2 配置修正与未完成尝试

旧 E2 副本缺少 cur_privilege.allowed；LOAD 第323号 mutant 为 VirtualSupervisor，被 worker 拒绝。主动取消后 Rust 保留512条记录：465 agree、1 worker-error、46 cancelled，原件在 attempt-legacy-e2/，不并入新正式结果。任务目录 E2-campaign.toml 复用原配置，仅删除具体 cur_privilege 默认值并增加 allowed=[User,Supervisor]；不改 Isla 或 Sail 源码。首次加载时检测到默认值与符号域冲突，失败日志在 attempt-config-conflict/；删除副本中的具体默认值后重新导出。新冒烟用 smoke-corrected/，通过后重新跑四场景各1000例。正式命令使用独立 inputs/ 快照，避免后续元数据更新影响运行记录。

## 执行结论（2026-11-12）

四场景预算均完成，正式 3998 agree、2 次远端超时，独立本机重放 2/2 agree；无语义分歧，R-XS-001 为 0。原 LOAD 接管后完成，其退出码未知；其余三场景由接续驱动取得退出码 0。具体命令、来源、历史失败、资源偏差与模型探索 partial 见 [报告](report.md)，本方案不替代逐次证据。
