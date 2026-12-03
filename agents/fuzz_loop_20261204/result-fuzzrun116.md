# fuzzrun116：Rust fuzz loop 本机验收报告

> 主会话更正（2026-12-04）：共享 scheduler daemon 并未退出（00:17:58 起一直运行）。“daemon 已退出”（含 R-FUZZ-116-004）是受限沙箱里 `sched_ctl.py status` 连不上 systemd 用户总线造成的假阴性。续跑见 [brief-fuzzrun117.md](brief-fuzzrun117.md)。

## 结论

本轮**未能跑通**现行 Rust `isarch fuzz` 的 emu campaign 闭环，因此没有有效的吞吐、判定分布、30 分钟数据或 R-XS-001 阳性对照数据。已完成 release 构建、fuzz CLI/资产核验、历史受限 corpus 的兼容性认证探针，以及完整 schema-9 LOAD 缓存的恢复探针。

最大瓶颈是两层串联阻塞：

1. 历史 `sv39-load` corpus 的 `pma_regions` 是旧 10 字段结构；当前原子化 IR 要求 11 字段，认证阶段在 `isla-lib/src/executor/samples.rs:257` 直接断言失败。这不是 emu 判定结果，尚未启动任何 ELF 或 emu。
2. 以当前二进制读取完整 LOAD schema-9 缓存时，缓存读取和 DAG 重建在 6.39 秒内完成，但 30 秒探针内没有导出任何初始 corpus entry。该行为与已知完整 DAG 守卫类过大、重放/枚举无法在短时完成的风险一致。

共享 scheduler 的 `shared-20261203` daemon 在构建重试期间终止；首次任务因 scope 缺少 Cargo 默认 PATH 退出 127，绝对路径重试任务收到 TERM（143）。按照任务简报“不要自行起 controller 或 daemon”的约束，未重启它，也未遗留本任务队列项。因而没有安全、带 32 GiB 内存保护的长时执行通道，30 分钟 campaign 和随后的 5/10 分钟对比均未运行。

在现状下不能估算 2–3 小时可跑例数；把历史数据外推为当前数据会掩盖 schema 迁移和空初始 corpus 问题。恢复共享 scheduler 后，优先收益排序为：

1. 用当前原子化 IR 和受限 Sv39 LOAD 前态重新生成一个小而兼容的缓存/corpus，并先验证单条 corpus 能完成认证和一例 emu。
2. 修正或显式拒绝旧 10 字段 corpus 的前置兼容性检查，避免 worker thread panic；不要通过补默认 PMA 字段伪造语义兼容。
3. 对完整 LOAD 缓存以 10 分钟、再 30 分钟的 scheduler 探针量化初始 corpus 枚举；若仍为 0，停止把它作为 campaign seed。
4. 闭环后再依次执行 4 例冒烟、30 分钟主档、并发 4/8 与 batch 256/小批对比，最后做 10 分钟未修复 emu 阳性对照。

## 资产与基线

修复版 emu 和 NEMU 都从任务指定的 `/data1` 只读来源复制到 `codex-out/assets/`，SHA-256 与历史 `profile.json` 的 `env` 记录一致：

| 文件 | SHA-256 | 结果 |
| --- | --- | --- |
| `emu` | `aef1fbaff6d4f867c0668f9c3598bc9a2b8c82372f7d6a9b085c901c71f8d809` | 与记录一致 |
| `riscv64-nemu-interpreter-so` | `9188e7dda30709962f0bfbc1dd87cea73d88a18c92c30892f93ed529c22def43` | 与记录一致 |
| 当前源码编译的 `nemu_native_observer.so` | `69db2d3153cb3645430556a4bc9b653c2ab44b07491980aa84ed32e059a79030` | 供本轮使用 |

`profile.json`、`profile.lock.json` 和受限 Sv39 LOAD corpus 来自既有 `rust_testcase_20261112/campaign-20261112/sv39-load/`；完整缓存来自指定的 `vmem108r2/.../LOAD/cache/dag`，并保留在 `codex-out/fuzzrun116/full-load-cache/`。

## 实测数据

| 阶段 | 命令外限 | 墙钟 | RSS | 结果 |
| --- | ---: | ---: | ---: | --- |
| release build | scheduler 30 分钟 | 二进制已生成 | 受 32 GiB scope 保护 | 成功生成 `target/release/isarch`；随后 fuzz 单测因 scheduler 终止未完成 |
| 历史 corpus 认证探针 | 120 秒 | 9.82 秒 | 345,476 KiB | 探索/DAG/restore 完成后，旧 PMA 10 字段触发断言；0 emu |
| 完整 LOAD 缓存读取 | 30 秒 | 达到外限前持续枚举 | 未取得可靠最终值 | 读取/校验/DTO 完成 6.39 秒，初始 corpus 0 条；0 emu |

完整缓存阶段明细（秒）：

| `cache_manifest` | `cache_read_bin` | `cache_validate` | `dto_rebuild` |
| ---: | ---: | ---: | ---: |
| 0.706 | 1.309 | 0.723 | 3.576 |

判定统计：`agree=0`，`diverge=0`，`timeout=0`，`生成失败=0`，`worker-error=0`；原因是两次探针均未进入差分执行器。新增 corpus entry：0。

## 复现命令

构建使用共享 scheduler 的通用任务，节点固定 `public-Super-Server`、4 核、外限 30 分钟；其任务定义和队列批次在 `codex-out/fuzzrun116/build/`。本机资产、旧 corpus 认证及完整缓存探针的完整 argv 分别保存在：

- `codex-out/fuzzrun116/smoke/stderr-retry.log`
- `codex-out/fuzzrun116/full-cache-probe.stderr.log`
- `codex-out/fuzzrun116/full-cache-probe/run/path-cache-stages.jsonl`

核心 cache probe 形态为：

```sh
target/release/isarch -A codex-out/assets/rv64d.ir -C codex-out/assets/E2-campaign.toml \
  -T 4 --path-merging --path-cache-read codex-out/fuzzrun116/full-load-cache/cache/dag \
  --path-cache-encoding bin fuzz --clause=LOAD --fuzz-mode campaign \
  --fuzz-scenario fuzzrun116-full-load --fuzz-budget 4 --fuzz-control-percent 0 \
  --executor difftest --difftest-workers 4 --difftest-profile codex-out/assets/profile.json \
  --difftest-lock codex-out/assets/profile.lock.json --difftest-files codex-out/assets/files.json \
  --difftest-observer codex-out/assets/nemu_native_observer.so
```

实际命令还显式保留任务书指定的 `x1`、`satp`、`menvcfg`、`senvcfg`、`mseccfg` 前态和固定 LOAD 编码，完整文本见上述 stderr 证据。

## 问题清单

| 编号 | 问题 | 影响 | 建议 |
| --- | --- | --- | --- |
| R-FUZZ-116-001 | `options.rs` 的 difftest 默认资产根仍硬编码旧 `/data1/.../replay-p0/...` | 新工作树不传 `--difftest-*` 时不可运行 | 默认改为要求显式路径或基于当前工作树的可验证配置；为无默认资产的报错补单测 |
| R-FUZZ-116-002 | 旧 corpus 的 PMA 结构与当前原子化 IR 不兼容，在线程中断言 | campaign 在 emu 前 abort | 重生成 corpus；在入口做版本/字段预检并给出迁移指引，不合成默认字段 |
| R-FUZZ-116-003 | 完整 LOAD DAG 在 30 秒内未能导出初始 corpus | 无法作为 campaign seed | 在 scheduler 下完成 10/30 分钟定量探针；若无产出改用受限前态缓存 |
| R-FUZZ-116-004 | `shared-20261203` daemon 已退出 | 阻塞所有带 32 GiB 保护的长时测量 | 由 scheduler 所有者恢复 daemon 后再续跑；本任务未越权重启 |
| R-FUZZ-116-005 | 历史命令含已移除的 `--samples-random-seed` | 直接参数解析失败 | 从现行复现命令中删除该 flag |

## 改动、验证与提交

只新增 `codex-out/` 下的资产、scheduler 任务定义和运行证据；未修改 Rust 源码，因此未新增测试或提交。`cargo fmt` 不适用（无 Rust 源码改动）。

已确认本任务的两个 scheduler 队列项均为终态：`fuzzrun116-build`（127）和 `fuzzrun116-build-retry`（143）；没有 queued 或 running 的 `fuzzrun116-*` 项。提交号：无。
