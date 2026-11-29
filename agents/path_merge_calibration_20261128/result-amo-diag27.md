# AMO 内存诊断

## 结论

`AMO` 的首个可见增长发生在 `pt_walk` 读取页表项时的物理访存检查（`sys/vmem.sail:103` → `sys/mem.sail:221`）。在 `79d97c83` 的 120 秒档，活动事务中的事件缓冲从 0 增至 132 万条、946 MiB，事件守卫另占约 146 MiB，Z3 全进程分配估计增加约 245 MiB。期间固定为 32 个活动任务、132 个排队任务，保留路径为 0。120 秒档采样峰值约 3.77 GiB。

旧 `d995a40c` 600 秒档的第一次持续增长也出现在 PMP／页表遍历。最快的一段在根区域开始后约 172–187 秒，RSS 从 10.43 增至 15.78 GiB。此时在途站点同时包含译址返回、`pmpCheck`（`pmp/pmp_control.sail:123–124`）和 `read_ram`（调用点 `sys/mem.sail:228`）。旧日志只能量出其中的 Rust 容器和检查点增长。最快这一段的其余分配仍待归因，120 秒档尚未到达这段。

每条 `AMO` 路径最多调用一次 `translateAddr`。译址成功后，读和条件写沿用所得物理地址，分别进入物理检查。它和 `LOAD`／`STORE` 共享页表遍历、PMP 及其事务开销。普通访存由 `vmem_read_addr` 或 `vmem_write_addr` 的分段回边重新译址，`AMO` 的调用链上没有该回边。已核对的 `AMO` 热点循环都有可证的上界。

## RSS 和内存计数

各档从启动 isarch 进程起每秒采样 RSS。30 秒档在工作树文件系统运行，60 和 120 秒档在本机 tmpfs 运行。三档均为 `-T 32`，均以程序限时退出，未完成路径各 164 条、执行错误 0 条。30 秒档的 44.91 秒包含初始化和写盘收尾。共享机负载可能影响耗时。

| 程序限时／外限 | 进程用时 | 10 秒 | 20 秒 | 30 秒 | 60 秒 | 90 秒 | 120 秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 30／55 秒 | 44.91 秒 | 0.77 GiB | 1.55 GiB | 1.58 GiB | — | — | — |
| 60／85 秒 | 60.84 秒 | 0.81 GiB | 1.54 GiB | 1.79 GiB | 2.48 GiB | — | — |
| 120／145 秒 | 120.87 秒 | 0.83 GiB | 1.55 GiB | 1.73 GiB | 2.50 GiB | 3.08 GiB | 3.77 GiB |

[30 秒 RSS][rss30] · [60 秒 RSS][rss60] · [120 秒 RSS][rss120] · [120 秒退出记录][exit120]

下表按最老活动根区域的耗时排列。RSS 为快照当时值，容器样本最多滞后约 15 秒。Rust 容器按容量和载荷估算，事件及守卫包含各自的表达式，跨活动任务可能重计共享对象。Z3 列为 `Z3_get_estimated_alloc_size()` 的全进程估计。RSS、Rust 估算和 Z3 估算的计量口径各异。

| 根区域耗时 | RSS | Rust 活动求解器容器 | 缓冲事件条数／占用 | 事件守卫 | 有限域前缀索引 | Z3 分配估计 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8.27 秒 | 1.55 GiB | 2.7 MiB | 0／0 MiB | 0 MiB | 1.2 MiB | 641.5 MiB |
| 23.28 秒 | 2.11 GiB | 403.0 MiB | 328,675／231.0 MiB | 35.3 MiB | 30.5 MiB | 664.0 MiB |
| 38.29 秒 | 2.14 GiB | 803.5 MiB | 659,722／465.4 MiB | 71.9 MiB | 56.1 MiB | 693.8 MiB |
| 68.32 秒 | 2.61 GiB | 958.9 MiB | 997,434／551.8 MiB | 106.0 MiB | 81.1 MiB | 748.7 MiB |
| 98.34 秒 | 3.37 GiB | 1,597.9 MiB | 1,323,395／946.4 MiB | 146.4 MiB | 120.9 MiB | 887.0 MiB |

98.34 秒快照中，活动帧 19.6 MiB，检查点 10.9 MiB，逻辑臂表 54.4 MiB，已提交事件缓冲 1.0 MiB。模型缓存从 0 增至 32 个引用后持平，模型的 Z3 分配只计在全进程估计内。缓存清单为部分结果，路径和片段磁盘条目均为 0。独立表达式 DAG 节点的字节数尚无实测。 [120 秒逐快照明细][memory120] · [缓存清单][manifest120] · [统计探针][patch]

旧 600 秒档在根区域约 6、37、82、142、157、172、187 秒的 RSS 分别为 1.96、2.90、5.03、6.72、8.64、10.43、15.78 GiB。最后的 Rust 活动求解器容器估计为 4.86 GiB，内含约 1.35 GiB 缓冲事件和 1.39 GiB 事件守卫，活动检查点约 313 MiB。排队任务和保留路径数仍为 132 和 0。旧档进程启动后 204.52 秒触发 RSS 保护。 [旧档内存快照][oldmemory] · [旧档终止证据][oldrun]

## Sail 热点与循环边界

120 秒档的第一对快照中，在途根区域从 `checked_mem_read`（`sys/mem.sail:222`）20 次、`mem_read_priv_meta`（`sys/mem.sail:251`）10 次，推进到 `pmaCheck`（`sys/mem.sail:83`）22 次、`phys_access_check`（`sys/mem.sail:181–183`）8 次。第二个快照同时有 33 个在途 `pt_walk@236` 区域（`sys/vmem.sail:124`），38.29 秒时已有 65 个。第一次增长可定位到这一段，快照粒度只能定位到调用区间。

下表为 120 秒档结束后累计的区域独占线程墙钟，扣除嵌套区域时间。各线程并行，表中秒数会超过进程墙钟。到限中止的区域也计入。

| Sail 站点 | 函数 | 次数 | 独占线程墙钟 | 同站点记录的 SMT 时间 |
| --- | --- | ---: | ---: | ---: |
| `sys/vmem.sail:126` | `pt_walk@535` | 64（到限中止） | 991.03 秒 | 0 秒 |
| `sys/vmem.sail:124` | `pt_walk@236` | 131（到限中止） | 941.08 秒 | 0 秒 |
| `sys/mem.sail:182` | `phys_access_check@9` | 265（成功） | 274.13 秒 | 0 秒 |
| `pmp/pmp_control.sail:123` | `pmpCheck@80` | 136（成功） | 165.44 秒 | 0 秒 |

旧档完成的同两处 `pt_walk` 区域分别为 `@535` 64 次、846.97 秒和 `@236` 160 次、1,441.97 秒。旧档在 `translateAddrWithPBMT`（`sys/vmem.sail:388`）另记录 9 次出口义务求解，共 48.73 秒。旧档完成的 42 次出口义务检查，最大前缀含 47,271 个定义事件、628,920 个展开计数的定义表达式节点。 [当前热点][hot120] · [旧档热点][oldhot]

- `AMO` 在 `extensions/A/zaamo_insts.sail:84` 调用 `translateAddr`，在同文件第 96、123 行分别调用 `mem_read` 和 `mem_write_value`。后两者分别经 `sys/mem.sail:221`、`sys/mem.sail:286` 做物理检查。页表项读取也经 `sys/vmem.sail:55` 进入同一个物理读检查。因此单看停止点 `pmpCheck@83`，读侧、写侧和页表项读仍需用调用上下文区分。
- `LOAD`／`STORE` 的每段译址分别位于 `sys/vmem_utils.sail:181–182`、`sys/vmem_utils.sail:237–238`。对应重复体位于第 178、234 行，终止度量位于第 209、283 行。
- `pmpCheck` 从 0 遍历到 `sys_pmp_count - 1`（`pmp/pmp_control.sail:118`），冻结配置为 64。120 秒档记录 2,154 次 `pmpCheck@80` 回边折叠，包括 32 次调用各完成 63 条回边、1 次记录 32 条回边和 106 次各记录 1 条。单次折叠最多记录 669 条续接记录，旧档最多 1,114 条。
- `pt_walk` 每次递归减一（`sys/vmem.sail:126–128`），终止度量为 `level`（第 174 行），初始上界为 4（第 294 行），最多访问 5 层。`matching_pma_bits_range` 每次用列表尾递归（`sys/pma.sail:108–115`），冻结配置 9 个区域。`lookup_TLB` 用一次索引（`sys/vmem_tlb.sail:116–127`）。

## 修法候选

1. 优先评估 `pt_walk`、`pmpCheck` 嵌套区域交付的事件和守卫共享。按父事务复用不可变的有序事件前缀，续接只存增量及守卫引用，回滚按保存点截断引用。保留事件顺序和守卫归属。用事件条数、载荷字节、折叠续接记录数及 RSS 复验。
2. 评估 `execute@1813` 各入口间共享等价的译址前缀。32 个活动根从同一站点进入并重复执行首轮 PMP 折叠。先证明待共享入口的地址、宽度、权限输入、守卫及副作用等价，再测首轮重复计数和 RSS。等价范围由入口实际约束决定。 [120 秒在途与内存明细][memory120]

## 版本与复现

设计基点为任务开始时的 isarch `79d97c830292aa01f88ac0840ab652ed144d7a5c`。三档固定该基点，期间合入的出口认证 `89b0135e` 未纳入受测构建。使用 `clause-screen2` 600 秒档的冻结 RV64D IR 和 TOML，VLEN 128、ELEN 64，Sail `446fb477`、Sail-RISC-V `2edce019`，源码行号按后者核对。IR 来源摘要 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`，TOML 来源摘要 `4f487dd664d64fc566a8beab47cebbc580695720d1bc455b16fce01b4556a623`。构建与执行均使用既有 Z3 5.4.0.0。 [冻结场景来源](result-clause-screen.md) · [续筛配置差异](../../output/clause-screen2b-20261129/scenario.diff) · [构建日志][build]

4090 优先请求遇到其他调度器的节点所有权，未派发即取消。本机调度器启动失败后改用本机前台。首个实际 60 秒档因初始化／写盘停顿，由外限终止，探索计时 0.003 秒。用 tmpfs 重跑该档，并在相同位置执行 120 秒档。生产源码探针仅放在私有 worktree 的未提交 diff 中，沿用现有 `--memory-stats` 入口。 [4090 预检记录][remote] · [本机调度记录][local] · [首个 60 秒档日志][retry] · [探针补丁][patch]

从仓库根目录执行以下命令。前台脚本用独立目录保存每次结果，退出码 124 为到限。

```bash
wt=.worktree/isla-amo-diag27-20261130
p="$wt/artifacts"
(cd "$wt" && cargo build --offline --release --bin isarch)
frozen=../../tmp-codex/clause-screen2-20261129/inputs
runtime=$(mktemp -d /tmp/amo-probe.XXXXXXXX)
mkdir "$runtime/inputs"
cp -L "$wt/target/release/isarch" "$p/run-probe.py" "$runtime/inputs/"
cp -L "$frozen"/{rv64d.ir,scenario.toml,ld-linux-x86-64.so.2,libc.so.6,libgcc_s.so.1,libm.so.6,libstdc++.so.6,libz3.so.5.4} "$runtime/inputs/"
printf '%s\n' "$runtime" > "$p/runtime-dir.txt"
for budget in 30 60 120; do
  probe_status=0
  bash "$p/run-tmpfs.sh" "$budget" "$(date +%s)" || probe_status=$?
  if [ "$probe_status" -ne 124 ]; then exit "$probe_status"; fi
done
```

[tmpfs 运行脚本][run] · [isarch 完整参数与每秒采样][wrapper] · [日志统计脚本][summarize]

[rss30]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-30-local-foreground/rss.tsv
[rss60]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-60-tmpfs/rss.tsv
[rss120]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-120-tmpfs/rss.tsv
[exit120]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-120-tmpfs/result.json
[memory120]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-120-tmpfs/memory-summary.tsv
[manifest120]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-120-tmpfs/manifest.json
[hot120]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-120-tmpfs/hotspots.json
[oldmemory]: ../../.worktree/isla-amo-diag27-20261130/artifacts/history-600/memory-summary.tsv
[oldhot]: ../../.worktree/isla-amo-diag27-20261130/artifacts/history-600/hotspots.json
[oldrun]: ../../output/clause-screen2b-20261129/evidence/SCREEN2_600_AMO/screen-result.json
[patch]: ../../.worktree/isla-amo-diag27-20261130/artifacts/memory-diagnostics.patch
[build]: ../../.worktree/isla-amo-diag27-20261130/artifacts/build.log
[remote]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-30-public-4090server/scheduler/preflight.json
[local]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-30-public-Super-Server/scheduler.log
[retry]: ../../.worktree/isla-amo-diag27-20261130/artifacts/probe-60-local-foreground/raw.log
[run]: ../../.worktree/isla-amo-diag27-20261130/artifacts/run-tmpfs.sh
[wrapper]: ../../.worktree/isla-amo-diag27-20261130/artifacts/run-probe.py
[summarize]: ../../.worktree/isla-amo-diag27-20261130/artifacts/summarize-probe.py
