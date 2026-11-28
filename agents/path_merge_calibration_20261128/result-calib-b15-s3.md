# B15 与 S3 校准结果

B15 的 8 个合并格均由 XFAIL 转为 PASS。普通返回与已捕获的 E 在 `catch_e` 汇合，未捕获的 `F(0xF3)` 保持独立。S3 的新场景 H6 在基点和候选均通过 12 格，两种读取宽度共用一次尾段推演。

基点为 `be425348`。两项分别提交到 `perf/calib-b15-s3-20261128`。

## B15 透明异常转发

- **基点行为**。输入 0、1、2、3 分别形成四组，前三组正常完成，输入 3 以 `F(0xF3)` 终止。B64 缺省递归的逐区域诊断显示，`dispatch@16` 的子区域 `@28` 到 `dispatch@56` 时拒绝 `Arbitrary`。随后重试的 `dispatch@28` 和 `@44` 在同一出口拒绝。IR 中 `wrapper@1` 检查异常，异常侧原样到 `wrapper@5`，再经 `catch_e@3` 进入真正的捕获处理。原捕获点查找只检查直接调用者。找到外层捕获后，同一调用中的子区域还需把异常出口交给父区域。 [基点诊断][red]
- **修复**。沿实际调用栈查找捕获点。透明层须把调用结果写入返回槽，两臂只经前向跳转分别到 `End` 和 `Arbitrary`。各层复用实际调用返回和原臂事务。同一调用内汇向函数出口的子区域继承父区域的异常返回作用域。 [exception_continuation.rs:14][find] · [exception_continuation.rs:147][finish] · [region_merge.rs:1491][inherit]
- **汇合**。`catch_e@30` 收到普通返回、已清除异常的 E，以及在 `catch_e@29` 重新标记为活动异常的 F。仅移除经 CFG 活跃性证明已无后续使用的调用结果临时槽，让带 `Poison` 的异常返回与普通返回在此汇合。活动的 F 延续保留自己的构造子、载荷、来源以及抛出前的 RAM 写。 [exception_continuation.rs:220][slot] · [region_engine.rs:807][active]
- **验收**。B64、B129 的缺省和长跑配置下，递归及平铺均得到守卫组 `{0,1,2}` 和独立组 `{3}`。逐输入规格验证输入 2 的处理器写入和输入 3 的未捕获 F，两者都保留先前对 `0x6000` 的写入。原形状和逐输入规格沿用。提交 `01b9f4ef`。 [修复后诊断][green] · [原场景规格][b15]

## S3 多个正宽回到共同后续

H1 已覆盖一或两字节的读和定宽扩展，H2–H4 覆盖不同写宽及相应事件。选择新增 H6，直接检查读原语把 1、2 字节展开后，在公共尾段调用前重新汇合。读取在 `prop@33`，扩展在 `prop@38`，唯一的尾段调用在 `prop@40`。场景同时核对全域守卫与尾段调用次数，合并关时调用两次，打开时调用一次。 [H6 场景][h6] · [基点定向结果][h6-base]

| 输入 | 读取 | 尾段返回值 | 按顺序发生的写入 |
| --- | --- | --- | --- |
| 0 | 从 `0x7000` 读 1 字节 | `0x0034` | `0x7000` 写 2 字节 `0x1234`，随后 `0x7002` 写 1 字节 `0x00` |
| 1 | 从 `0x7000` 读 2 字节 | `0x1234` | `0x7000` 写 2 字节 `0x1234`，随后 `0x7002` 写 1 字节 `0x12` |

H6 为已通过的能力回归，提交 `fa6e757f`。

## 验证

- 从独立工作树的上层执行 `make -C isla test-path-merge`，退出 0。B64、B129 均覆盖缺省与长跑配置，各含关闭、递归、平铺模式。89 个场景共 1,068 格，1,048 PASS、8 个既有 I8 XFAIL、12 个既有 D2 TODO。B15 的 8 个合并格由 XFAIL 转为 PASS，H6 新增 12 个 PASS，其余 1,048 个基点格逐格一致。逐格比较使用状态、完成路径记录和守卫形状结果。运行器还核对每个输入的返回值、寄存器和访存事件。 [候选矩阵][candidate] · [逐格对照][compare]
- 基点第一次全跑在外限内未交付矩阵，随后用相同基点二进制将运行器输出移到内存文件系统。完整基点矩阵中 E1 的 Sail 编译记录为 FAIL，日志为空。原配置定向复测 E1 的 12 格全过，逐格对照采用这些复测结果。 [基点矩阵][baseline] · [E1 复测][e1]
- 库测试执行 `cargo test --locked -p isla-lib -- --skip primop::tests::i128_to_i64_uses_known_arithmetic_domain_without_a_solver_check`，退出 0。1,519 项单元、54 项集成、3 项文档测试通过，27 项按既有标记忽略。筛除项是简报指定的单个已知失败。 `cargo fmt`、`cargo fmt --check` 和 `git diff --check be425348..HEAD` 通过。 [库测试日志][rust]
- 本地验收使用 Sail 0.20.1（`446fb477`）、Rust 1.93.1、官方 Z3 构建 `d6c9b4fbb`。场景运行器保持单程序 30 秒外限，最终矩阵外限 25 分钟。构建缓存和矩阵工作目录使用内存文件系统，以减少共享盘拥堵造成的超时，验证摘要保存在工作树的 `output/calib-b15-s3/verification/`。

[red]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/b15-baseline-detail.log
[green]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/b15-candidate-detail.log
[h6-base]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/h6-baseline.json
[find]: ../../.worktree/isla-calib-b15-s3-20261128/isla-lib/src/executor/region_merge/exception_continuation.rs#L14
[finish]: ../../.worktree/isla-calib-b15-s3-20261128/isla-lib/src/executor/region_merge/exception_continuation.rs#L147
[slot]: ../../.worktree/isla-calib-b15-s3-20261128/isla-lib/src/executor/region_merge/exception_continuation.rs#L220
[inherit]: ../../.worktree/isla-calib-b15-s3-20261128/isla-lib/src/executor/region_merge.rs#L1491
[active]: ../../.worktree/isla-calib-b15-s3-20261128/isla-lib/src/executor/region_engine.rs#L807
[b15]: ../../.worktree/isla-calib-b15-s3-20261128/test/path-merge/scenarios/B15-transparent-exception-wrapper.sail
[h6]: ../../.worktree/isla-calib-b15-s3-20261128/test/path-merge/scenarios/H6-positive-width-common-tail.sail
[baseline]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/baseline-matrix.json
[e1]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/baseline-e1-retry.json
[candidate]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/candidate-matrix.json
[compare]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/matrix-comparison.log
[rust]: ../../.worktree/isla-calib-b15-s3-20261128/output/calib-b15-s3/verification/cargo-test.log
