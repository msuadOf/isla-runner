# 2026-11-29 其余 345 个 clause 短档筛查

**实跑 40／345 项。28 项生成完整 DAG，3 项到限，4 项出错，5 项在冻结配置下无可编码输入。** 已跑项目未见 panic、栈溢出、OOM 或次数为不透明符号且无法证明有限的循环。11:37:26 收到最后一项结果后，筛查连续 30 分钟没有获得新的调度槽位。12:08:14 按简报停止，取消本批 305 项未派发任务。

## 与主题 A 无关的问题

| 问题 | clause | 首个出错位置和实测结果 | 最小复现 |
| --- | --- | --- | --- |
| 配置缺少常量原语 | BITYPE | `hartSupports(Ext_Zibi)` 在 `core/extensions.sail:75:41` 调用 `sys_enable_experimental_extensions`。冻结 TOML 的 `[const_primops]` 缺少该项，isarch 报 `Function sys_enable_experimental_extensions does not exist`，自身退出码 1。 | `repro BITYPE` |
| 跳转目标对齐断言 | BTYPE、C_BEQZ、C_BNEZ | `jump_to` 在 `extensions/I/base_insts.sail:59:2` 报 `Assertion failure`。断言要求目标 bit 0 为零，冻结场景保留符号 PC。三项程序退出码均为 0，manifest 均为 partial，错误由 `checked / arm-error-leaf` 诊断确认。 | `repro BTYPE` |

BITYPE 的监督器退出码为 143。isarch 已先把启动错误写入结果，采集器记录的 isarch 自身退出码是 1。源文件行按冻结 IR 及 Sail-RISC-V `2edce019` 核对。 [BITYPE 实测](../../../../tmp-codex/clause-screen-20261129/cases/SCREEN120_BITYPE/screen-result.json) · [BTYPE 求解摘要](../../../../tmp-codex/clause-screen-20261129/cases/SCREEN120_BTYPE/output/rv64_zBTYPE.json)

## 到限位置

三项都由 120 秒程序限时触发，之后在 150 秒调度外限内收尾。位置取最后一份在途快照，表示当时观测到的执行位置。三个到限项均有主题 A 之外的具体位置。

| 位置归类 | clause | 最后观测到的 Sail 函数与位置 | 程序总耗时 | 复现 |
| --- | --- | --- | ---: | --- |
| 原子操作的物理访问检查 | AMO | `phys_access_check`，`sys/mem.sail:182:14`。AMO 在模型中要求地址对齐，并直接调用 `translateAddr` 和物理读写入口。 | 122.49 秒 | `repro AMO` |
| CSR 名称转换 | CSRImm | `hex_bits_12_forwards`，`sail/lib/hex_bits.sail:80:46`。同一在途任务仍有 `csr_name_map_forwards` 的区域。 | 130.31 秒 | `repro CSRImm` |
| CSR 名称转换 | CSRReg | `csr_name_map_forwards@4422`。该 IR 指令省略 Sail 位置，相邻映射项在 `extensions/Zicntr/zicntr_control.sail:37:41`，同一在途任务也有 `hex_bits_forwards`。 | 135.18 秒 | `repro CSRReg` |

这 3 项的最后在途采样没有落到已知的 `vmem_read_addr`／`vmem_write_addr` 分段循环作用域。600 秒补测未派发。已跑的到限样本只有 3 项，两类均已有定位，第一档仍有 305 项缺结果。 [逐项采样和位置](../../../../tmp-codex/clause-screen-20261129/results.tsv)

## 清单与判据

- 清单来自 Isla `d995a40c` 的 `scripts/run.mk` 中的 `ALL`。347 个唯一 clause 与 11 月 12 日实测总清单的键逐项相同，移除 LOAD 和 STORE 后为 345 项。 [Make 清单](../../isla/scripts/run.mk) · [历史清单](../../.worktree/integration-run-20261110/final-status.json) · [本轮清单](../../../../tmp-codex/clause-screen-20261129/clauses.txt)
- 完成要求程序退出 0，manifest 为 `complete / checked`，且无执行错误、超时或未完成路径。28 项完成耗时 7.63–23.32 秒，中位数 8.92 秒。AES32DSI、AES32DSMI、AES32ESI、AES32ESMI 和 C_FLW 的求解摘要均为 `no-encoding-in-current-config`。前四项的编码守卫要求 `xlen == 32`，C_FLW 所需的 `Ext_Zcf` 同样要求 XLEN 32。 [全表](../../../../tmp-codex/clause-screen-20261129/results.tsv) · [C_FLW 求解摘要](../../../../tmp-codex/clause-screen-20261129/cases/SCREEN120_C_FLW/output/rv64_zC_FLW.json)

## 冻结配置

- 使用 `d995a40c230502f07ee4cfa539d1a6cc2668c449` release，Build ID `8781316d5b49759723367badb27942822c511bfb`。复用并行长跑从 `git archive` 在独立 `/tmp` 目录执行的 `cargo build --release --locked --bin isarch -j 8`，另存只读副本以免重编译占用内存。40 项均在启动前核对执行文件 SHA-256。本批实际派发均在本机。并行 LOAD 长跑在 4090 上用同一 SHA-256 的二进制启动，其节点日志证实了执行文件和官方 Z3 5.4.0（`d6c9b4fbb`）的来源。 [冻结输入及构建记录](../../../../tmp-codex/clause-screen-20261129/inputs/) · [4090 上的版本核对](../../../../tmp-codex/c-2h-d995a40c.PbbpfP/scheduler/jobs/a89abb97bc9a404dbdbb4d1fb13bca18/stream.log)
- IR 与前态全符号场景 TOML 逐字节复用 11 月 27 日 STORE，并与并行 LOAD、STORE 两项冻结副本比较一致。RV64D，VLEN 128，ELEN 64。IR 来源为 Sail `446fb477`、Sail-RISC-V `2edce019`。使用 `--path-merging`、`--tastic default`、`--path-cache-only` 及二进制缓存，诊断级别采用 `summary`。逐路径预算保留参考命令的 7200 秒。 [STORE 参考运行](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-merge2h-store-1127.md) · [IR 来源](../fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-nosmt-load-probe.md) · [输入摘要](../../../../tmp-codex/clause-screen-20261129/inputs/sha256.txt)
- 第一档 `-T 32`，程序限时 120 秒，调度外限 150 秒，栈软限 64 MiB。复用 LOAD、STORE 的共享 scheduler，允许本机和 4090 自动派发。为给长跑留出资源，给本批设置低优先级及 16 GiB 单任务 RSS 上限。40 项实测峰值最高 5.41 GiB。 [第一档队列](../../../../tmp-codex/clause-screen-20261129/batch-120.json)

## 调度阻塞与剩余项

停止时，4090 的 48 核预约由 LOAD 长跑占用。本机已有 80 核预约，另测得约 38 个外部占用核，余量低于 `T32` 的 16 核准入门槛。本批 305 项仍待派发，已按简报的 30 分钟停止条件取消。可在共享 scheduler 有余量时用新 ID 接续，或在新的 scheduler 批次直接使用剩余清单。 [阻塞快照](../../../../tmp-codex/clause-screen-20261129/blockage.json) · [剩余批次](../../../../tmp-codex/clause-screen-20261129/batch-remaining.json)

## 复现与原始数据

从仓库根目录运行。每次创建独立输出目录，复用本轮入口和冻结输入。

```sh
screen_inputs=$(realpath ../../tmp-codex/clause-screen-20261129/inputs)
repro() (
    clause=$1
    out=$(mktemp -d)
    cd "$out" || exit
    for name in screen.py isarch-d995a40c rv64d.ir scenario.toml ld-linux-x86-64.so.2 libgcc_s.so.1 libm.so.6 libc.so.6 libstdc++.so.6 libz3.so.5.4; do
        ln -s "$screen_inputs/$name" "$name"
    done
    read -r digest _ < "$screen_inputs/sha256.txt"
    printf '证据目录 %s\n' "$out"
    timeout --signal=TERM --kill-after=30s 150s /usr/bin/python3 ./screen.py "$clause" 120 "$digest"
)
```

单项在 `cases/SCREEN120_<clause>/` 留存 `raw.log`、`screen-result.json`、求解摘要及已发布缓存。 [数据目录](../../../../tmp-codex/clause-screen-20261129/) · [345 项全表](../../../../tmp-codex/clause-screen-20261129/results.tsv) · [调度器退出证据](../../../../tmp-codex/c-2h-d995a40c.PbbpfP/scheduler/results.jsonl)
