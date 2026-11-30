# 向量循环内的重复范围证明（2026-12-01）

RIVVTYPE 和 MVVMATYPE 在本机分别用 44.02 秒和 18.01 秒写出完整 DAG，路径数分别为 32 和 72。RIVVTYPE 的目标原生查询由 720 次降到 16 次，MVVMATYPE 的 Low 切片由 1,680 次降到 48 次，两处掩码宽度查询各由 840 次降到 0。

## 定位

| Sail 位置 | 核对的条件 |
| --- | --- |
| `masked_add`，`vext_control.sail:289:2` | 加法的两个操作数同宽。 |
| `masked_select`，`vext_control.sail:281:3` 和 `:281:2` | 左侧 AND 的数据与扩展掩码同宽，以及外层 OR 的两个操作数同宽。 |
| `mult_to_bits_half`，`core/arithmetic.sail:93:12` | Low 臂切片满足 `0 <= low <= high < length`，其中 `low=0`、`high=SEW-1`。 |

复测采样中，循环轮数已经具体化，宽度计算仍会跨汇合以符号值传递。元素数据逐轮变化，位宽和切片关系一再重建。MVVMATYPE 探针的 12 份 Low 反例目标只有 3 种原生表达式，唯一自由位向量来自 VTYPE。既有结构判定返回未决，联合有限域投影在 10 份上排除了反例，另 2 份未决。反例目标在日志里展开很大，逐元素进行联合投影还要处理当前路径前缀，因此本轮选用已证结论复用。 [探针日志](../../output/vec-proofs46-20261201/MVVMATYPE-probe.log.gz)

`c1e042ae` 的替换体只由仓库的 `riscv64_xiangshan_fullsym.toml` 装载。retest42 冻结的全符号 `scenario.toml` 没有 `[function_replacements]`，执行的是原 IR 中的 Low 臂。High 臂的切片在第 92 行。两边完整对照按相同冻结 TOML 执行，以便单独度量通用修法。 [冻结配置](../../output/ir-regen27-20261130/VSXSEGTYPE/scenario.toml) · [此前的 Low 替换](result-vec-fp-fix22.md)

## 实现

在范围查询的目标化简之后，以持有引用的 Z3 AST 为键，记录本求解器最近排除的 32 个反例。缓存只接收普通路径已实际证为 `Unsat` 的目标。当前绑定变化后，表达式以新的 AST 查表。事务和可回退的工作线程入口仍执行原查询，`Sat` 和未决结果继续按原流程处理。缓存仅改变查询次数，回放检查点时重新建立。 [查询入口](../../.worktree/isla-vec-proofs46-20261201/isla-lib/src/smt.rs#L4300) · [定向测试](../../.worktree/isla-vec-proofs46-20261201/isla-lib/src/smt/query_tests.rs#L387)

## 验证和交付


### 完整 DAG 与范围查询

本机完整对照沿用 retest42 的 IR 和全符号 TOML。历史基线为 isarch `7c61e199`，程序限时／外限 600／660 秒。候选为 `08b90df8`，本机探针 45／75 秒。两边使用 `-T 32 --tastic default --path-merging --path-cache-only`，本机共享负载与磁盘状态会影响计时。IR 为 `output/ir-regen27-20261130/rv64d.ir`，VLEN 128、ELEN 64，Rust 1.93.1、Z3 5.4.0.0。 [IR 来源](result-ir-regen27.md) · [历史完整基线](result-retest42.md) · [候选本机证据](../../output/vec-proofs46-20261201/candidate-probe)

| Clause | 完整用时（秒） | 正常路径 | 错误／未完成 | RSS 峰值（GiB） |
| --- | ---: | ---: | ---: | ---: |
| RIVVTYPE | 342.51 → 44.02 | 32 → 32 | 0／0 → 0／0 | 4.34 → 3.61 |
| MVVMATYPE | 445.92 → 18.01 | 72 → 72 | 0／0 → 0／0 | 3.04 → 2.85 |

| 站点 | 原生查询次数 | 累计线程秒 | 最长一次（秒） |
| --- | ---: | ---: | ---: |
| RIVVTYPE `masked_add` 的加法 | 720 → 16 | 939.74 → 9.58 | 10.94 → 1.41 |
| MVVMATYPE `mult_to_bits_half` 的 Low 切片 | 1,680 → 48 | 326.58 → 6.11 | 1.30 → 0.47 |
| MVVMATYPE `masked_select` 的 AND | 840 → 0 | 137.84 → 0 | 1.33 → — |
| MVVMATYPE `masked_select` 的 OR | 840 → 0 | 139.28 → 0 | 2.06 → — |

另做了同源基线 600／660 秒对照。其 release 二进制来自 `3526bcbe`，源码树与 `cde7f92a` 一致，`a316974b` 的后续差异仅用于测试。两项在本机均到程序限时，已发布 26／69 条正常路径，各剩 6／3 条未完成。已发布路径签名都在候选内。到限前 RIVVTYPE 的目标原生查询已有 477 次，MVVMATYPE 的 Low、AND、OR 分别已有 1,549、757、756 次。取得这些数据及两份候选完整 DAG 后，取消额外的 900 秒基线补跑。首次调度提交修正了任务 ID 与本机输入物料，启动失败的两项未计入对照。 [同源对照](../../output/vec-proofs46-20261201/short-comparison.json)

再用 scheduler 跑 600／660 秒档。RIVVTYPE 在 4090 用 72.13 秒，MVVMATYPE 在本机用 232.35 秒。两项均退出 0，写出完整 DAG，错误与未完成路径均为 0。目标查询仍为 16／48／0／0，累计分别为 17.57／6.60／0／0 线程秒。两场与本机短测的路径签名逐条相同。RIVVTYPE 的跨节点耗时单列，本机计时有明显波动。 [完整复测对照](../../output/vec-proofs46-20261201/comparison.json) · [调度终态](../../output/vec-proofs46-20261201/queue-final.json)

### 路径与逐输入核对

两条指令的完整 DAG 路径签名多重集合与 retest42 的完整基线一致。两边各从每条路径导出一份代表，用另一边的完整 DAG 执行 `--check-samples`。RIVVTYPE 两方向各 32 份通过，MVVMATYPE 各 72 份通过。每份输入均由一条路径接纳，后态一致。RIVVTYPE 按 16 份分组，程序限时／外限 45／55 秒。MVVMATYPE 按 18 份分组，45 秒首轮到限，100／115 秒复跑全组通过。回放从本机内存文件系统启动以避开共享调度等待，各进程均已结束。这是对每条路径代表输入的核对。 [逐份回放](../../output/vec-proofs46-20261201/crosscheck/summary.json)

### 回归

`cargo test --locked --offline --target-dir target/test-build -j 12 -p isla-lib` 使用缺省并发，1,606 项单测、54 项集成测试和 3 项文档测试通过，27 项按仓库标注忽略。定向测试覆盖守卫退出、增强前缀后复用和符号改绑。release 构建、`cargo fmt --check`、`git diff --check` 均通过。 [库测试](../../output/vec-proofs46-20261201/lib.log) · [定向测试](../../output/vec-proofs46-20261201/range-regression.log) · [构建](../../output/vec-proofs46-20261201/build-candidate.log)


全矩阵未取得结果。作业提交后等待超过 30 分钟，转入 T1 会话后仍未启动。同期本机资源扫描有 `du` 超时，调度状态将本机标为不可用。按简报取消该作业，本任务在途与待派项均为 0。本机调度恢复后可重新提交保留的 `make -C isla test-path-merge` 作业。 [矩阵命令](../../output/vec-proofs46-20261201/matrix/run.sh) · [资源事件](../../output/formal-2h35-20261201/scheduler/infrastructure-events.jsonl) · [本任务调度终态](../../output/vec-proofs46-20261201/queue-final.json)

交付分支为 `perf/vec-proofs46-20261201`，最终提交 `1f5ce802`，父提交是 isarch 最新头 `c6febf46`。实测与库测试使用变基前的 `08b90df8`，基于 `a316974b`。`git range-diff` 确认变基前后补丁相同，变基后通过格式和 diff 检查，最新组合的库测试与整条指令实测待复验。
