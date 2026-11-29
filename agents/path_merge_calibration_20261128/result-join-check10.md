# 冻结 SD／LOAD 的整组汇合复验（2026-11-29）

## 结论

`a491b13c` 在本轮限时内还没有到达两条指令的整组出口。**SD** 写完 `n=8` 前五段，第六段在译址入口计算有效特权级时到限。**LOAD** 读完 `n=8` 前三段，第四段在第二笔页表项的 PMP 检查中到限。两项都完成了 `n=1/2/4` 的单片汇合，整组区域提交和提交后耗时均缺测。 [SD 计时](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-timings.json) · [LOAD 计时](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-timings.json)

| 输入 | 单片出口时刻 `n=1 / 2 / 4` | 整组出口 | 程序限时／退出用时 | 错误／未完成路径 | 峰值 RSS |
| --- | --- | --- | --- | --- | --- |
| SD | 48.20／143.29／634.45 秒 | `vmem_write_addr@298` 未到达 | 1800／1813.41 秒，退出 124 | 0／1 | 5.73 GiB（6,003,896 KiB） |
| LOAD | 46.88／130.49／690.35 秒 | `vmem_read_addr@277` 未到达 | 1200／1214.87 秒，退出 124 | 0／1 | 4.70 GiB（4,933,120 KiB） |

单片出口由带具体段数的 `ls_fragment_end` 确认。整组提交需要对应出口的 `ls_region_delivery` 记录，因为该事件在区域交付完成后发出。两项都没有该事件，也没有这两个访存函数返回外层调用者的 `ls_caller_resume`。isarch 输出均为 `partial / program-timeout`，SMT 和路径执行超时计数均为 0。两项 scheduler 包装器均退出 0，并确认进程已退出。 [SD 程序摘要](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-run-log-cap/candidate/output/rv64_zSTORE.json) · [LOAD 程序摘要](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-run-log-cap/candidate/output/rv64_zLOAD.json) · [队列终态](../../../../tmp-codex/join-check10-20261129.UnrlGU/scheduler-local-final.json)

### 到限时的在途站点

- **SD，`n=8` 第 6 段。** 第 5 段于 1791.21 秒写入 RAM，第 6 段于 1792.06 秒进入，尚未读出首笔页表项。终止时 `effectivePrivilege@17`（`sys/sys_control.sail:12`）的区域历时 **7.13 秒**，其中 `privLevel_bits_forwards@22` 区域历时 **3.71 秒**，最内层停在生成的 IR `@72`。该指令紧接在比较 `0b01` 之后，下一条带源位置的 `@73` 指向 `core/types.sail:75` 的 `Supervisor` 映射臂，调用点是 `sys/sys_control.sail:13`。3.71 秒是生成映射区域从进入到因到限退出的测量值。生成指令 `@72` 的单步时长缺测。 [到限窗口](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-near-stop.jsonl) · [SD 原始日志](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-run-log-cap/candidate/raw.log)
- **LOAD，`n=8` 第 4 段。** 1142.09 秒进入，1186.28 秒读出第一笔页表项，1197.18 秒进入第二笔页表项的 `pmpCheck`（调用 99410）。1199.15 秒仍在 `pmpCheck@80`（`pmp/pmp_control.sail:123`），到限诊断也指向该站点。该区域在到限退出前历时 **2.03 秒**。第二笔页表项和本段的数据 RAM 读取均未完成。 [到限窗口](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-near-stop.jsonl) · [LOAD 原始日志](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-run-log-cap/candidate/raw.log)

两个访存循环均恢复出 `n=1/2/4/8`，对应的段宽为 8／4／2／1 字节。日志里的段号在到限前持续推进，未观测到次数不明的循环。

## 逐片逐段计时

表中时刻以首条探针事件为零点，括号内是本阶段耗时，单位为秒。译址返回沿用 seg-width7 的口径，从段入口量到 `pt_walk` 返回 `translate_TLB_miss`。译址侧 PMP 记录 `translateDataAddr@35` 下的调用，实际访存 PMP 记录数据读写由 `checked_mem_read`／`checked_mem_write` 发起的检查。第一行的入口是公共首段入口，后续片的第 1 段入口是该片从共享前缀恢复的时刻。

### SD（RAM 写入）

| 片 `n` | 段 | 段入口 | 译址返回 | 译址侧 PMP 返回 | 实际访存 PMP 返回 | RAM 读写 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 6.80 | 34.95（28.14） | 40.61（5.00） | 47.15（5.34） | 47.90 |
| 2 | 1 | 48.20 | 共用 | 共用 | 54.33（5.38） | 55.19 |
| 2 | 2 | 55.42 | 123.19（67.77） | 132.15（6.08） | 141.47（6.67） | 142.53 |
| 4 | 1 | 143.29 | 共用 | 共用 | 150.31（5.96） | 151.03 |
| 4 | 2 | 151.28 | 220.77（69.50） | 231.70（7.74） | 242.54（7.74） | 243.49 |
| 4 | 3 | 243.75 | 348.24（104.49） | 362.09（9.59） | 373.34（7.23） | 374.35 |
| 4 | 4 | 374.62 | 513.28（138.66） | 527.13（8.42） | 595.72（63.73） | 632.70 |
| 8 | 1 | 670.58 | 共用 | 共用 | 734.28（57.13） | 735.52 |
| 8 | 2 | 735.93 | 850.96（115.03） | 865.05（8.60） | 878.74（8.93） | 880.05 |
| 8 | 3 | 880.45 | 1044.18（163.72） | 1060.30（9.22） | 1076.16（9.89） | 1077.65 |
| 8 | 4 | 1078.11 | 1460.46（382.35） | 1480.34（10.56） | 1498.72（10.37） | 1500.54 |
| 8 | 5 | 1501.09 | 1742.40（241.31） | 1767.33（13.23） | 1789.15（11.80） | 1791.21 |
| 8 | 6 | 1792.06 | 到限（0 笔 PTE） | — | — | — |
| 8 | 7–8 | 未进入 | — | — | — | — |

### LOAD（RAM 读取）

| 片 `n` | 段 | 段入口 | 译址返回 | 译址侧 PMP 返回 | 实际访存 PMP 返回 | RAM 读写 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 6.65 | 34.15（27.49） | 39.49（4.71） | 45.98（5.36） | 46.59 |
| 2 | 1 | 46.88 | 共用 | 共用 | 53.49（5.98） | 54.21 |
| 2 | 2 | 54.51 | 112.48（57.96） | 121.10（6.44） | 129.03（5.78） | 129.81 |
| 4 | 1 | 130.49 | 共用 | 共用 | 136.95（5.65） | 137.58 |
| 4 | 2 | 137.84 | 204.87（67.04） | 214.45（6.87） | 225.32（7.49） | 226.21 |
| 4 | 3 | 226.52 | 319.34（92.82） | 329.75（6.68） | 342.87（8.67） | 344.00 |
| 4 | 4 | 344.48 | 538.54（194.06） | 675.47（129.74） | 687.85（7.67） | 688.75 |
| 8 | 1 | 690.35 | 共用 | 共用 | 700.33（7.48） | 701.36 |
| 8 | 2 | 701.81 | 818.53（116.73） | 832.58（8.49） | 845.77（8.66） | 846.89 |
| 8 | 3 | 847.40 | 1007.51（160.11） | 1023.31（9.32） | 1140.22（111.39） | 1141.56 |
| 8 | 4 | 1142.09 | 到限（1 笔 PTE） | — | — | — |
| 8 | 5–8 | 未进入 | — | — | — | — |

## 与 seg-width7 同输入对照

两轮长档都在本机 `public-Super-Server` 以 `-T 32` 运行。基线为 `fd0a2cf2` 加探针，SD／LOAD 程序限时为 1200／600 秒。本轮启动时节点 1 分钟负载为 47.06／52.42，基线报告记录了同机还有其他任务。共享节点负载会影响墙钟，表中的差异对应这两次实测。 [seg-width7 报告](result-seg-width7.md)

| 同输入站点 | seg-width7 秒 | 本轮秒 |
| --- | ---: | ---: |
| SD `n=1` 单片出口 | 59.05 | 48.20 |
| SD `n=2` 第 2 段译址用时 | 125.09 | 67.77 |
| SD `n=2` 第 2 段 RAM 写入时刻 | 240.73 | 142.53 |
| SD `n=4` 第 4 段 RAM 写入时刻 | 1100.57 | 632.70 |
| SD `n=8` 首段 RAM 写入时刻 | 1180.55 | 735.52 |
| LOAD `n=1` 单片出口 | 69.41 | 46.88 |
| LOAD `n=2` 第 2 段译址用时 | 98.25 | 57.96 |
| LOAD `n=2` 第 2 段 RAM 读取时刻 | 224.25 | 129.81 |
| LOAD `n=4` 第 2 段 RAM 读取时刻 | 468.79 | 226.21 |

SD 基线止于 `n=8` 第 2 段，本轮推进到第 6 段。LOAD 基线止于 `n=4` 第 3 段，本轮推进到 `n=8` 第 4 段。后几段仍有长窗口，例如 SD 的 `n=8` 第 4 段译址用时 382.35 秒，LOAD 的 `n=8` 第 3 段实际访存 PMP 用时 111.39 秒。

## 配置与原始数据

- 两项均构建自 Isla `a491b13c584750e4f0974c1d2cca0e353d9b4d52`，复用 seg-width7 的 `probe-465.patch`。构建命令为 `cargo build --release --locked --bin isarch -j 4`，Rust 1.93.1，运行时 Z3 5.4.0 `d6c9b4fbb`。正式二进制 SHA-256 为 `c5883af713002843f935b0f63f437982e2a37f5c87dcf1f3a2c85598ef9b5d03`。两项均在启动前核对文件内容，运行后以进程的可执行映射路径及 inode 核对实际载入的文件。 [构建日志](../../../../tmp-codex/join-check10-20261129.UnrlGU/build-log-cap.log) · [二进制来源](../../../../tmp-codex/join-check10-20261129.UnrlGU/binary-log-cap.sha256) · [SD 映射](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-log-cap-executable-mapping.json) · [LOAD 映射](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-log-cap-executable-mapping.json)
- SD 使用 `STORE / 0x0020b023`，LOAD 使用 `LOAD / 0x0000b103`。两项均为 `-T 32`、`--path-merging --merge-diagnostics detail --path-cache-only`，IR 与各自 TOML 逐字节沿用 seg-width7。两份 IR 的 SHA-256 均为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。SD 程序限时／调度外限为 1800／1860 秒，LOAD 为 1200／1260 秒。 [输入来源](result-loop-split-pending.md) · [输入指纹](../../../../tmp-codex/join-check10-20261129.UnrlGU/input.sha256) · [SD 实际命令](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-run-log-cap/candidate/execution.json) · [LOAD 实际命令](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-run-log-cap/candidate/execution.json) · [本机清单](../../../../tmp-codex/join-check10-20261129.UnrlGU/batch-log-cap.json)
- 4090 预检返回节点正被另一控制器占用。两个远端条目在开始执行前取消，正式运行交给本机现有共享队列，优先级沿用 seg-width7 的 `-10`。队列按已有资源门槛派发，两个正式进程同时运行了一段时间。 [4090 预检](../../../../tmp-codex/join-check10-20261129.UnrlGU/4090-occupied.json) · [4090 队列终态](../../../../tmp-codex/join-check10-20261129.UnrlGU/scheduler-4090/queue-status.json) · [本机队列终态](../../../../tmp-codex/join-check10-20261129.UnrlGU/scheduler-local-final.json)
- SD 先用原探针跑了一次，早期事件速率显示后几段可能超过原有 250,000 条日志上限。取消该 SD 与尚未启动的 LOAD 条目后，临时构建仅将通用探针事件上限提高到 1,000,000，测量站点和执行语义沿用原探针。正式 SD／LOAD 分别记录 232,419／187,305 条探针事件，实际均在原上限内。两项正式运行均保留自然退出，便于测量汇合后的耗时。构建结束后按新规定将独立构建目录迁到数据盘，核对队列无旧引用并确认旧目录已移除。 [原探针](../../../../tmp-codex/join-check10-20261129.UnrlGU/probe-465.patch) · [日志上限补丁](../../../../tmp-codex/join-check10-20261129.UnrlGU/probe-log-cap.patch) · [迁移后的构建目录](../../../../tmp-codex/join-check10-20261129.UnrlGU/build-dir.txt)
- 全量证据保存在数据盘，计时提取脚本可对 raw.log、站点记录和 isarch 摘要复算表格。 [SD 原始日志](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-run-log-cap/candidate/raw.log) · [LOAD 原始日志](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-run-log-cap/candidate/raw.log) · [SD 计时](../../../../tmp-codex/join-check10-20261129.UnrlGU/sd-timings.json) · [LOAD 计时](../../../../tmp-codex/join-check10-20261129.UnrlGU/load-timings.json) · [计时提取脚本](../../../../tmp-codex/join-check10-20261129.UnrlGU/segment-times.py)
