# 2026-11-29 STORE、LOAD 两小时长跑

**两场都跑满 7200 秒，仍为 `partial / program-timeout`。** 相比 `e80727c4`，LOAD 的缓存新增 task 275 双编码入口的成功返回和访存异常，仍有 3 条 `ProgramStop`。STORE 到限只发布了 SB、SH 的结果。基线也发布了 SD、SW 的成功返回和访存异常，因此本轮 STORE 在同一预算内的交付范围缩小。 [LOAD 基线][load-base] · [STORE 基线][store-base] · [LOAD manifest][load-manifest] · [STORE manifest][store-manifest]

**分段循环之外，下一处大耗时是访存返回后的结果分支查询。** STORE 的 SH 在 `execute` 的 `Ok(_)` 分支上有一次 5,071.4 秒的可行性查询，LOAD 的 task 275 在 `Ok(data)` 分支上有一次 2,469.7 秒的同类查询。STORE 到限的 SD、SW 仍在分段写根里，最后都卡在旧热点 `clint_store` 的 MSIP 分支准入。LOAD 最后一个在途合并根停在 PMA 范围判断。 [STORE 查询][store-result-check] · [LOAD 查询][load-result-check] · [STORE 在途根][store-live] · [LOAD 在途根][load-live]

**探索阶段两场均无执行错误、panic、栈溢出、OOM 或逐路径超时丢弃。** LOAD 峰值 RSS 为 17.74 GiB，较基线上升 9.3%。STORE 为 13.88 GiB，下降 30.7%。两个缓存均已读回并确认 `dto_equal=true`。 [调度退出][sched] · [LOAD 探索退出][load-exit] · [STORE 探索退出][store-exit]

## 完成性和返回语义

| 指令／提交 | `completeness` | `stop_reason` | 正常路径 | 执行错误路径 | 模型异常路径 | `category_counts` | 峰值 RSS（GiB） |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: |
| LOAD `e80727c4` | partial | program-timeout | 6 | 0 | 0 | `{"ProgramStop":3}` | 16.23 |
| LOAD `d995a40c` | partial | program-timeout | 12 | 0 | 0 | `{"ProgramStop":3}` | 17.74 |
| STORE `e80727c4` | partial | program-timeout | 23 | 0 | 0 | `{"ProgramStop":6}` | 20.03 |
| STORE `d995a40c` | partial | program-timeout | 2 | 0 | 0 | `{"ProgramStop":2}` | 13.88 |

- LOAD 发布的 12 条正常路径为 8 条 `Retire_Success` 和 4 条 `Memory_Exception`。按缓存签名对到 `PATH_ACCOUNT`，基线 task 276、277 的 6 条均保留。新增为 task 275（编码入口 1 和 4）的 4 条成功返回和 2 条访存异常。task 274、278 到限仍有未完成路径。 [LOAD 返回值][load-returns] · [LOAD 逐路径时间][load-analysis]
- STORE 的 SB（task 276）和 SH（task 275）各发布一条正常路径，其符号返回值均同时包含 `Retire_Success` 与 `Memory_Exception`。SB 的异常标签含访问错误与页错误，SH 还含地址不对齐。基线单独发布了 SD、SW、SH、SB 的两类返回；本轮 SD、SW 到限时尚未发布对应终态。这里的 `Memory_Exception` 是指令返回值，计入 `normal_paths`。上述比较以已认证缓存的编码入口与返回构造子为准，语义等价范围未做逐输入复验。 [STORE 返回值][store-returns] · [STORE 基线逐叶表][store-base-leaves]
- 两个当前 manifest 的认证均为 `checked`，`errors`、`execution-timeouts`、`smt-timeouts`、`omitted-cases` 均为 0。调度器确认两场以 124 退出、无外部信号。LOAD 的 scope 记录 `oom=0`、`oom_kill=0`，STORE 未触发 RSS 终止。表中 RSS 统一按退出记录的 `maxrss_kib / 2^20` 换算，基线报告的 17.02／21.00 来自同一原始记录的十进制转换。 [LOAD 基线退出][load-base-exit] · [STORE 基线退出][store-base-exit] · [调度退出][sched]

| 运行 | 程序墙钟（秒） | 7200 秒后首次见 manifest（秒） | 二进制缓存读回 |
| --- | ---: | ---: | --- |
| LOAD | 7209.58 | 8.02（基线 7.10） | 第 4.93 秒确认 `dto_equal=true`，12 条路径、37 个段 |
| STORE | 7219.77 | 18.01（基线 13.65） | 第 2.23 秒确认 `dto_equal=true`，2 条路径、8 个段 |

两个读回命令均完成缓存校验和 DTO 重建。之后 LOAD 的读回命令触发 120 秒程序限时，第 159.09 秒退出 124。STORE 在第 150 秒触发读回外限，宽限后于第 160.08 秒退出 137。两次的 DTO 等值结果均在触发限时前发布。 [LOAD 读回][load-read] · [STORE 读回][store-read]

## 配置与执行

- 受测提交为 `d995a40c230502f07ee4cfa539d1a6cc2668c449`。通过 `git archive` 取该提交，在独立 `/tmp` 目录执行 `cargo build --release --locked --bin isarch -j 8`。数据盘的冻结 ELF Build ID 为 `8781316d5b49759723367badb27942822c511bfb`。4090 提交前核对 ELF 和动态加载器，启动后两边从进程映射核对实际加载的 isarch 和 Z3。 [构建日志][build] · [4090 提交前核对][preflight] · [LOAD 进程核对][load-id] · [STORE 进程核对][store-id]
- 两场沿用 11 月 27 日的冻结 RV64D／VLEN128／ELEN64 IR 和逐字节相同的场景 TOML。IR SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`，TOML 为 `f65d46bba4647cad690d5aebb2dfebcd0186373be5f9fca3687dc98875a90484`。两侧实际加载同一份官方 Z3 5.4.0（`d6c9b4fbb`）。 [LOAD 实参][load-cmd] · [STORE 实参][store-cmd]
- 延续基线节点分配便于比较，LOAD 在 4090（scheduler 申报 48 核，沿用 emu loader 和 32 GiB 内存限制），STORE 在本机（申报 64 核，scheduler RSS 上限 32 GiB）。两边实际均为 `-T 64`，程序限时 7200 秒，逐路径限时 `7200s`，scheduler 外限 7500 秒，栈软限 64 MiB。使用 `--path-cache-only --path-cache-write` 写二进制缓存。本机同期还有 scheduler 的短项，共享机负载会影响墙钟。
- 共享 daemon 已退出，复用现有前台 scheduler 批次。LOAD 的前两次启动检查因远端 Python 3.10 缺少 `hashlib.file_digest` 及本轮按路径复用旧包装器而退出，均发生在 isarch 启动前。改用分块计算摘要、独立任务路径后，LOAD 与 STORE 各执行一次探索。 [调度退出记录][sched]

## 到限位置与耗时分账

表中 `@` 后是冻结 IR 的指令编号。函数位置映射到 `sail-riscv/model`。每个根的经过时间和最后登记距快照的时间取自 `merge_inflight`，各线程可并行。SD、SW 的 CLINT 准入时间是同一嵌套尝试在最后快照的已观测下界。 [逐根、逐路径和查询数据][store-analysis] · [LOAD 对应数据][load-analysis]

| 未完成项 | 合并根入口 | 最后可定位位置 | 实测耗时（秒） |
| --- | --- | --- | --- |
| STORE SD，task 273，根 114700 | `vmem_write_addr@106`，`sys/vmem_utils.sail:239` | `clint_store@18`，`sys/platform.sail:144`（按地址及宽度判断 MSIP）；内层 `@38` 仍在该分支准入 | 根已运行 5,668.2；本次 CLINT 准入至少 974.4 |
| STORE SW，task 274，根 114532 | `vmem_write_addr@106`，`sys/vmem_utils.sail:239` | 同一 CLINT 条件，内层 `@38` 仍在准入 | 根已运行 5,671.8；本次准入至少 118.0，该根更早一次同位置准入至少 916.0 |
| LOAD task 278，根 193076 | `vmem_read_addr@149`，`sys/vmem_utils.sail:183` | 页表读取里的 `matching_pma_bits_range@22`，`sys/pma.sail:112–114`；内层 `pmaCheck@3` 正准入 | 最后快照 1,265.4，停止汇总 1,280.1；末次采样间隔 23.0，同根曾在该 PMA 位置停留至少 129.9 |
| LOAD task 274，合并根已返回 | 此前 `vmem_read_addr@149`，`sys/vmem_utils.sail:183` 已成功提交 | 最后内存快照显示 task 274 已在合并区外。同窗结尾唯一登记为被整场停止打断的区域外查询在 `execute LOAD`，`extensions/I/base_insts.sail:292` | 已提交根 4,270.8；到限查询返回 `unknown` 前耗时 498.0，日志未携带 task，按快照时间对应 |
| LOAD 另 1 条 `ProgramStop` | 到限前仅剩 1 个可见的独立合并根 | 最后内存快照记录 3 个活动执行范围，仅采到了上述两个 task；剩余路径的函数和源码行无法从现有记录确定 | 无可归属的逐路径计时 |

- **合并区外的分支查询。** STORE SH 的最后路径累计活跃 7,030.2 秒，已返回 SMT 调用 5,474.9 秒，其中 `execute STORE` 在 `extensions/I/base_insts.sail:324` 的 `Ok(_)` 可行性查询单次用时 5,071.4 秒。LOAD task 275 有一条完成路径活跃 3,781.0 秒，已返回 SMT 2,627.8 秒，其中 `execute LOAD` 在同文件第 292 行的 `Ok(data)` 检查用去 2,469.7 秒。两处都在访存函数返回后判结果；LOAD 此时尚未写目的寄存器。 [STORE 路径计时][store-sh-cost] · [LOAD 路径计时][load-275-cost] · [Sail 指令定义][exec-source]
- **分段路径内的账。** 在 3,600 秒活跃时间附近，SD／SW 的求解器准备与状态操作（`solver_setup`）分别累计 2,789.0／2,771.7 秒，已返回 SMT 检查分别 5.8／1.8 秒。LOAD task 274／278 对应采样为 2,421.9／2,646.0 秒和 22.4／12.4 秒。该分类包括检查之外的求解器工作，CLINT 准入的整段停留只能用快照计时。最终统计中，已返回 SMT 检查合计为 STORE 5,699.1 线程秒（区外 5,688.4），LOAD 7,937.1 线程秒（区外 7,890.1）。逐查询日志在约 1,525／1,054 秒达到记录上限，后段以上述汇总、`PATH_ACCOUNT` 和 `depth0_check` 为准。 [STORE 分账][store-analysis] · [LOAD 分账][load-analysis]
- **已推进的旧热点。** LOAD 基线在 `vmem_read_addr@149` 到限时有 3 个根。本轮 task 274、278 的较早长根分别用 4,270.8 和 3,527.8 秒完成该区域。task 278 随后有一段单独登记的 `translateAddrWithPBMT@13`（`sys/vmem.sail:388–391`），耗时 926.9 秒，期间多次等待同一 PMA 范围判断，最终提交后继续分段读。STORE 的旧 CLINT 热点仍在，但本轮定位到了它反复阻塞的 MSIP 分支准入。 [LOAD 逐根数据][load-analysis] · [STORE 基线定位][store-base-leaves]
- 观察到的分段次数有上界。Sail 将访存宽度限制为 1、2、4、8 字节，`split_misaligned` 的段宽为正且段数不超过访存宽度，`misaligned_order` 每轮向末段移动一格。PMP 的场景配置固定为 64 项，页表遍历递归每次降低层级。现场未发现次数为不透明符号且无法证明有限的循环。 [访存宽度][width] · [分段与次序][split] · [PMP 循环][pmp] · [页表递归][ptw]

## 原始数据

- LOAD 为 4090 的 scheduler 任务 `a89abb97bc9a404dbdbb4d1fb13bca18`，已通过 scheduler 取回原始输出。 [原始日志][load-raw] · [逐分钟采样][load-monitor] · [读回][load-read] · [远端归档][load-fetch]
- STORE 为本机 scheduler 任务 `85ba088607d648d9ad443de6fbeb54cb`。 [原始日志][store-raw] · [逐分钟采样][store-monitor] · [读回][store-read]
- 两个长任务均已确认退出并释放预约。共享批次同期接收的其他短项继续由 scheduler 管理。 [调度退出][sched] · [调度批次][queue]

[load-base]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-1127.md
[store-base]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md
[store-base-leaves]: ../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-leaf-inventory.md
[load-base-exit]: ../../.worktree/isla-load-long-20261126/artifacts/merge2h-load/exit.json
[store-base-exit]: ../../.worktree/isla-load-long-20261126/artifacts/merge2h-store/exit.json
[width]: ../../sail-riscv/model/core/types.sail#L143
[split]: ../../sail-riscv/model/sys/vmem_utils.sail#L82
[pmp]: ../../sail-riscv/model/pmp/pmp_control.sail#L118
[ptw]: ../../sail-riscv/model/sys/vmem.sail#L128
[exec-source]: ../../sail-riscv/model/extensions/I/base_insts.sail#L285
[build]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/build.log
[preflight]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/preflight-4090.txt
[sched]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/scheduler/results.jsonl
[queue]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/scheduler/queue-status.json
[load-id]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/identity-observed.json
[store-id]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/identity-observed.json
[load-cmd]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/command.json
[store-cmd]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/command.json
[load-manifest]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/cache/LOAD/manifest.json
[store-manifest]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/cache/STORE/manifest.json
[load-exit]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/exit.json
[store-exit]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/exit.json
[load-returns]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-cache-results.json
[store-returns]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE-cache-results.json
[load-analysis]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-analysis.json
[store-analysis]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE-analysis.json
[load-result-check]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/raw.log#L295331
[store-result-check]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L340855
[load-275-cost]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/raw.log#L295882
[store-sh-cost]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L341412
[load-live]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/raw.log#L333426
[store-live]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log#L343403
[load-raw]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/raw.log
[store-raw]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/raw.log
[load-monitor]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/monitor.jsonl
[store-monitor]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/monitor.jsonl
[load-read]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/readback/result.json
[store-read]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/STORE/readback/result.json
[load-fetch]: ../../../../tmp-codex/c-2h-d995a40c.PbbpfP/LOAD-verified/remote-results.tar.gz
