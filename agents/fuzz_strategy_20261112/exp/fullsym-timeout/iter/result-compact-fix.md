# `prefix_compact` 小修结果

两处小修已实现。循环历史直接共享入口记录，累计退出的 ID 索引在压缩后按可见后缀重建。开关缺省关闭。三条入口记录的首匹配扫描夹具中，4 轮和 16 轮在旧帧退出后均保活 33 个段、23 个槽位。两种轮数下，开关两侧的可达输入和返回值关系均等价。

| 轮数 | 修复前可见记录／存活段／保活槽位 | 修复后可见记录／存活段／保活槽位 |
| --- | ---: | ---: |
| 4 | 8／87／55 | 8／33／23 |
| 16 | 8／435／271 | 8／33／23 |

红测先通过了返回关系和父臂检查，再因 4 轮与 16 轮的保活量不同而失败。绿测在相同夹具通过。计数以终态历史仍能触及的唯一分段为准，槽位取分段内记录向量和已建立连续视图的容量之和。该指标覆盖记录槽位，实际 LOAD／STORE 的载荷字节和进程 RSS 仍待实测。 [红测日志](target/compact-fix-logs/red.log) · [绿测日志](target/compact-fix-logs/green.log)

## 实现

- `compact_completed_loop_history` 从 `original_base.region_merge_records` 克隆共享前缀并追加汇总根。调试构建比较该前缀与待压缩历史的记录及父臂元数据。根继续汇总原有的符号、带守卫的读取和访存载荷。 [循环压缩](isla-lib/src/executor/region_merge.rs#L1701)
- 累计出口收敛为一个帧时，从该帧压缩后的可见后缀重建 `exit_ids`。下次折叠借用同一个集合为 `previous_ids`，用它判断需要重编号的重复记录。 [出口索引](isla-lib/src/executor/region_merge.rs#L2074)
- 回归测试保留分段历史到执行返回后再计数，检查三条入口记录仍共享原对象、可见 ID 唯一、父记录存在，并用 SMT 比较首次命中或全未命中的完整返回关系。 [回归测试](isla-lib/src/executor/tests/region_loop_segment_tests.rs#L537)

## 版本和验证范围

分支 `fix/prefix-compact-20261123` 的起点是 Isla `880a12f5`，即父仓 `083b4b55` 固定的 Isla 版本。沿用简报指定的独立工作树。受测版本为该起点加本工作树改动，使用 Rust 与 Cargo 1.93.1、Z3 4.13.3。简报把 Git 写操作交给 Claude。

用 `cargo test -j 12 -p isla-lib --lib <筛选> -- --test-threads=1` 跑红测和三组回归。绿测指定同一用例的完整路径并加 `--exact --nocapture`，记录分段和槽位。

| 验证 | 结果 | 日志 |
| --- | --- | --- |
| 新增回归 | 修复前按预期失败，修复后 1 项通过 | [红测](target/compact-fix-logs/red.log) · [绿测](target/compact-fix-logs/green.log) |
| `loop` | 54 项通过，1 项忽略 | [日志](target/compact-fix-logs/loop.log) |
| `merge_diagnostics` | 8 项通过 | [日志](target/compact-fix-logs/merge_diagnostics.log) |
| `region` | 325 项通过，22 项忽略 | [日志](target/compact-fix-logs/region.log) |
| `cargo build --release --bin isarch -j 12` | 通过，退出 0 | [日志](target/compact-fix-logs/release.log) · [isarch](target/release/isarch) |
| `cargo fmt`、`git diff --check` | 通过 | |
