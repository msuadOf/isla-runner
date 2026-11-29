# CLINT 段宽复测与 LOADRES 守卫复用

## 结论

`C_FLD` 和 `C_FSD` 已受现有段宽具体化覆盖。基于 `f41ed31b` 的全符号复测里，`C_FLD` 的 25 次 `clint_load` 和 `C_FSD` 的 5 次 `clint_store` 都收到具体宽度并返回。两项 300 秒到限时都已进入后续 PMP。主实验分支补了 H7 回归。 [读调用](../../output/clint-load18-20261129/evidence/full300-C_FLD/sites.log) · [写调用](../../output/clint-load18-20261129/evidence/full300-C_FSD/sites.log)

`LOADRES` 走另一条路径。`vmem_read_addr` 的通过臂已经成立的对齐条件，在 `split_misaligned` 重算后仍是符号值，段数和段宽随之保留了合并定义。原子访存私有分支复用活动臂保存的原生守卫，12 次 `split_misaligned` 都直接返回段数 1，原指令宽度仍为符号值。相同定向输入下，`clint_load@38` 前 8 次完成尝试的独占耗时合计从 51.55 秒降到 1.42 秒，约为原来的 1/36。两轮在该站点均执行 0 次原生 SAT 检查，整条 clause 仍到限。 [原子基线](../../output/clint-load18-20261129/evidence/loadres-base90/counts.json) · [原子候选](../../output/clint-load18-20261129/evidence/loadres-candidate90/counts.json)

## 全符号复测

冻结筛查用 `d995a40c`。当时 `C_FLD` 的 `clint_load@38` 在 `zero_extend@0`（`prelude/prelude.sail:90`，调用点 `sys/platform.sail:80`）停止，独占耗时 60.53 秒、0 次原生 SAT 检查。`C_FSD` 的终态在途标签指向 `sys/platform.sail:174`；退出诊断记录的是 `clint_store@128` 臂在 `@137` 停止。两者均来自段宽具体化合入前的版本。 [冻结筛查](result-clause-screen2.md) · [段宽修复](result-seg-width7.md)

| Clause | `f41ed31b` 实参和返回 | `@38` 完成计时 | 程序退出 |
| --- | --- | --- | --- |
| `C_FLD` | `clint_load`（`sys/platform.sail:73–80`）25 次，8／4／2 字节分别 21／2／2 次，25 次返回 | 23 次合计 0.540 秒，最长 0.049 秒，0 次原生 SAT 检查 | 302.45 秒，124，1 条路径未完成，0 执行错误。最后的执行停止记录为 `pmpCheck@80` |
| `C_FSD` | `clint_store`（`sys/platform.sail:142–174`）5 次，8／4／2 字节分别 1／2／2 次，5 次返回。存入值为定宽符号值 | 3 次合计 0.254 秒，最长 0.092 秒，0 次原生 SAT 检查 | 302.78 秒，124，1 条路径未完成，0 执行错误。最后的执行停止记录为 `pmpCheck@80` |

读调用计数含页表访存；站点计时只统计实际启动的合并区域。两条探针沿用冻结 IR 和全符号 TOML，程序限时 300 秒，调度外限 330 秒，`-T 32`。先尝试 4090，该节点由其他 controller 占用；本机首次调度也遇到 owner 占用。120／150 秒本机直跑遇到磁盘等待，三项均由外层结束（137），记录到 `C_FLD` 和 `C_FSD` 的段数候选 1、2、4、8。300／330 秒档改用本机调度器和临时目录，两个队列项均确认收尾。另跑 30／45 秒的定向档，两条浮点 clause 各观察到 4 次具体宽度调用及返回。 [4090 预检](../../output/clint-load18-20261129/base120-4090-preflight.json) · [本机预检](../../output/clint-load18-20261129/base120-local-preflight.json) · [队列结果](../../output/clint-load18-20261129/full300-local-results.jsonl) · [读计数](../../output/clint-load18-20261129/evidence/full300-C_FLD/counts.json) · [写计数](../../output/clint-load18-20261129/evidence/full300-C_FSD/counts.json)

## LOADRES 根因与回归

- `sys/vmem_utils.sail:156` 和 `:84` 对同一输入调用 `is_aligned_vaddr`（`sys/mem.sail:44–45`）。基线在第二次调用生成新的符号条件，8 次 `split_misaligned` 都返回符号段数和段宽，8 次保留读以符号宽度进入 `clint_load`。30／45 秒档在 `zero_extend@0` 复现到限，8 次 `clint_load@38` 未完成。 [短档停止位置](../../output/clint-load18-20261129/evidence/LOADRES/sites.log) · [基线调用序列](../../output/clint-load18-20261129/evidence/loadres-base90/sites.log)
- Isla 在延迟布尔证明入口比较目标的否定和惰性作用域已保存的原生守卫。两者相同即可判目标不可满足，路径认证仍由原出口完成。红测在重算后得到符号值，候选能得到活动臂对应的布尔值。回归同时检查真假两臂、回滚和 0 次原生查询。`smt::dedup::tests` 27 项通过。 [红测](../../output/clint-load18-20261129/atomic-red-r2.log) · [绿测](../../output/clint-load18-20261129/atomic-green.log)
- 配对用同一 IR、Z3 和定向 TOML，只把 `satp.MODE` 固定为 Bare，使探针尽早进入目标调用，CLINT 地址和原指令宽度保持符号。两轮均在本机以 `-T 32`、程序限时 90 秒、外限 110 秒运行。基线 90.83 秒退出，9 条路径未完成。候选 100.60 秒退出，4 条路径未完成。两者退出码均为 124，执行错误均为 0。比较使用同站点的前 8 次完成尝试。两个 release 构建的调试信息设置不同，共享机器负载会波动。候选到限时在 `read_ram@16`／`phys_access_check@15`，全符号候选的整条完成性未验证。 [定向约束](../../output/clint-load18-20261129/targeted-bare.diff) · [候选调用序列](../../output/clint-load18-20261129/evidence/loadres-candidate90/sites.log) · [候选退出](../../output/clint-load18-20261129/evidence/loadres-candidate90/screen-result.json)
- H7 固定了 4 个输入的返回值、寄存器和 RAM 写事件。B64／B129、default／long 的 12 格都通过，关闭合并各 4 条完成路径，递归和平铺各 1 条。H7 保护主实验分支已具备的读写行为，原子修复的独立红绿证据为上述 Rust 测试。 [H7 结果](../../output/clint-load18-20261129/h7-pass.json)

## 复现与提交

冻结输入来自续筛清单。IR SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`，全符号 TOML SHA-256 为 `4f487dd664d64fc566a8beab47cebbc580695720d1bc455b16fce01b4556a623`，Z3 为 `5.4.0 d6c9b4fbb`。 [输入清单](../../output/clause-screen2b-20261129/provenance/sha256.txt)

用 `git -C isla worktree add <目录> <提交>` 检出受测版本。在工作树运行对应的构建和测试命令。

```bash
cargo build --offline --locked --release --bin isarch
cargo test --offline --locked --config profile.test.debug=0 -p isla-lib smt::dedup::tests
make test-path-merge PATH_MERGE_FILTER='^H7-'
```

用例目录按任务清单的输入名链接冻结文件，将受测二进制链接为包装器使用的 `isarch-d995a40c`。全符号档用任务清单中的包装器，原子配对用带对齐观测的包装器和上述 Bare 约束。 [全符号任务清单](../../output/clint-load18-20261129/evidence/full300-C_FLD/task.json) · [原子配对包装器](../../output/clint-load18-20261129/loadres-screen.py)

```bash
timeout --signal=TERM --kill-after=8s 110s /usr/bin/python3 ./screen.py LOADRES 90 "$(sha256sum isarch-d995a40c | cut -d' ' -f1)"
```

全符号档的调度命令和有效参数见队列记录。该档提交时使用 [批次清单](../../output/clint-load18-20261129/full300-local.json)，以 `scheduler/scripts/run_remote.py --node public-Super-Server --workspace /tmp --batch <清单> --run-dir <新目录> --continue-on-error --continue-on-timeout` 启动。包装器命令及依赖见 [队列结果](../../output/clint-load18-20261129/full300-local-results.jsonl)。

| 私有分支 | 提交 | 工作树 |
| --- | --- | --- |
| `perf/clint-load18-20261129` | `23b2a381` `test(path-merge): 固定设备读写的逐输入宽度结果` | `.worktree/isla-clint-load18-20261129` |
| `perf/clint-load18-atomic-20261129` | `256e098e` `perf(smt): 复用惰性作用域的重复布尔条件` | 临时工作树 `isla-clint-load18-atomic-20261129`，在 NVMe 临时目录构建 |

两个工作树验证后移除，提交保留在各自分支。原子提交留待手工审查。
