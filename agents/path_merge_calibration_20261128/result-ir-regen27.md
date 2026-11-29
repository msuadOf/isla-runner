# 全符号 RV64D IR 重生成与复测（2026-11-30）

新 IR 已生成。120 秒短测中，`VSXSEGTYPE` 和 `VLSEGTYPE` 各少了 4 个 `assert_nfields` 错误叶。`VLSEGTYPE` 仍有 24 个已检查的模型断言失败叶。冻结 SD 和 LOAD 的拆片入口、目标出口和四个段数与旧 IR 一致。两项执行到限时均已进入 `n=1` 和 `n=2`，后两片和整组出口尚未观测。 [调度终态](../../output/ir-regen27-20261130/scheduler-verify-4090/queue-status.json) · [冻结观测](../../output/ir-regen27-20261130/frozen-observations.json)

## 四项复测

四项均在 `public-4090server` 用 `-T 32` 运行，程序限时 120 秒、调度外限 150 秒。前态 TOML 按原场次逐字节复用，逐路径限时沿用 7,200 秒。表内为 isarch 墙钟耗时，四项均达到程序限时并写出部分结果，退出码均为 124。调度器确认进程退出，四项均未触发内存保护。 [批次参数](../../output/ir-regen27-20261130/verify-batch-4090.json) · [验证脚本](../../output/ir-regen27-20261130/verify.py)

| clause | Sail 文件与行号、函数 | 旧 IR → 新 IR | 耗时 |
| --- | --- | --- | ---: |
| `VSXSEGTYPE` | `extensions/V/vext_control.sail:82:9`，`assert_nfields` | 错误叶 4 → 0 | 121.913 秒 |
| `VLSEGTYPE` | `extensions/V/vext_control.sail:82:9`，`assert_nfields`；`extensions/V/vext_mem_insts.sail:96:2`，`execute` | `assert_nfields` 错误叶 4 → 0，`execute` 已检查断言失败叶 24 → 24 | 122.097 秒 |
| `STORE`（冻结 SD `0x0020b023`） | `sys/vmem_utils.sail:228:28`，`vmem_write_addr` | 入口 `@49`、目标出口 `@298`、`n=1/2/4/8` 一致。共享前缀 41.920 秒，`@95` 实际进入 2 片，错误叶 0 | 121.320 秒 |
| `LOAD`（冻结 `0x0000b103`） | `sys/vmem_utils.sail:173:28`，`vmem_read_addr` | 入口 `@94`、目标出口 `@277`、`n=1/2/4/8` 一致。共享前缀 43.224 秒，`@138` 实际进入 2 片，错误叶 0 | 121.270 秒 |

[VSXSEGTYPE 摘要](../../output/ir-regen27-20261130/VSXSEGTYPE/evidence/summary.json) · [VLSEGTYPE 摘要](../../output/ir-regen27-20261130/VLSEGTYPE/evidence/summary.json) · [SD 摘要](../../output/ir-regen27-20261130/SD/evidence/summary.json) · [LOAD 摘要](../../output/ir-regen27-20261130/LOAD/evidence/summary.json)

新 IR 的 `encdec_nfields_backwards` 和 `encdec_nfields_backwards_infallible` 都在入口保留了 `nf > 0` 与 `nf <= 8`。新旧 IR 的 `vmem_write_addr` 和 `vmem_read_addr` 函数体逐行一致。 [IR 函数对照](../../output/ir-regen27-20261130/ir-function-comparison.txt)

4090 首轮验证脚本重复创建调度器已建好的 `evidence/`，四项在 isarch 启动前退出。修正后有一次调度控制器启动失败，重启本任务的批次后，四项均在 4090 完成上述短测。 [首轮终态](../../output/ir-regen27-20261130/scheduler-verify/queue-status.json) · [控制器启动记录](../../output/ir-regen27-20261130/scheduler-verify-retry-console.log)

## IR 来源与复现

RV64D、VLEN 128、ELEN 64，开启 `SYMBOLIC`。保留冻结版 Sail 和 Sail-RISC-V 提交、配置与生成参数，插件用任务启动时的 `isarch` 提交 `79d97c83`。运行期间主线推进到 `89b0135e`，两提交的 `isla-sail/` 内容一致。本机构建和生成，Sail 生成用时 671.55 秒、退出 0。生成与 Rust 构建的程序限时／调度外限分别为 1,800／1,830 秒、900／930 秒。 [冻结生成配方](../../.worktree/isla-sail-revert-recheck-20261119/experiments/sail-revert-recheck-20261119/generate.sh) · [新生成实参](../../output/ir-regen27-20261130/provenance.txt) · [构建与生成终态](../../output/ir-regen27-20261130/scheduler-prepare/queue-status.json)

| 组件 | 提交或来源记录 |
| --- | --- |
| Sail 0.20.1 | `446fb477c508853595ccc937ed60765aa685ae31` |
| Sail-RISC-V | `2edce019b471854b118ea68c5a62202fa1ff6a61` |
| Isla 插件和 isarch | `79d97c830292aa01f88ac0840ab652ed144d7a5c` |
| Z3 5.4.0 | `d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f` |
| 新 IR SHA-256 | `9df191a643bd5b8dee7a13086d81469534a5a7ed95a9c4be3d5eca1ac0b5cd27` |
| 冻结 IR SHA-256 | `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f` |

[新 IR](../../output/ir-regen27-20261130/rv64d.ir) · [生成时间](../../output/ir-regen27-20261130/generation-time.txt) · [构建日志](../../output/ir-regen27-20261130/build-isarch.log)

从仓库根目录复现。生成批次首次运行时 Sail 求解缓存为空。SHA-256 用于追溯来源。

```bash
out=output/ir-regen27-20261130
python3 scheduler/scripts/run_remote.py --batch "$out/prepare-batch.json" \
  --node public-Super-Server --run-dir "$out/scheduler-prepare-repro" \
  --continue-on-error --continue-on-timeout
python3 scheduler/scripts/run_remote.py --batch "$out/verify-batch-4090.json" \
  --node public-4090server --run-dir "$out/scheduler-verify-repro" \
  --continue-on-error --continue-on-timeout
```
