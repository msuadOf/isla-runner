# 路径合并校准第 0 阶段结果

## 场景结果总表

每格依次为 off／recursive／flat；P=PASS、X=XFAIL、F=FAIL、T=TODO；括号是正常完成路径数，— 表示没有结果。诊断计数及每次运行日志见验收目录的 `results.json` 和各场景子目录。

| 场景 | 缺省 B64 | 缺省 B129 | 长跑 B64 | 长跑 B129 |
| --- | --- | --- | --- | --- |
| A1-concrete-diff-bits | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A10-struct | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A11-vector | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A12-list | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A13-option-tag | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A14-union-equal | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A15-union-payload | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A16-union-tag | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A17-union-width | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A18-union-string | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A19-enum | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A2-equal-int | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A20-init-slot | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A21-mixed-int | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A22-equal-symbol | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A23-symbolic-level-mask | P(1) / P(1) / P(1) | P(1) / P(1) / P(1) | P(1) / P(1) / P(1) | P(1) / P(1) / P(1) |
| A24-symbolic-bitwidth-abstract | P(4) / P(4) / P(4) | P(4) / P(4) / P(4) | P(4) / P(4) / P(4) | P(4) / P(4) / P(4) |
| A3-concrete-diff-string | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A4-distinct-int | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A5-equal-string | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A6-two-symbols | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A7-mixed-bits | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A8-boolean | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| A9-distinct-width | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B1-nested-diamond | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| B10-unequal-loops | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B11-assert-leaf | P(1) / P(1) / P(1) | P(1) / P(1) / P(1) | P(1) / P(1) / P(1) | P(1) / P(1) / P(1) |
| B12-caught-exception | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B13-loop-early-store-return | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| B14-bounded-loop-common-tail | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| B15-transparent-exception-wrapper | P(3) / X(3) / X(3) | P(3) / X(3) / X(3) | P(3) / X(3) / X(3) | P(3) / X(3) / X(3) |
| B2-diamond | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B3-implicit-else | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B4-three-match | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| B5-one-inner | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| B6-early-return | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B7-pure-call | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B8-write-call | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| B9-read-call | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C1-same-register-diff-value | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C10-load-conditional | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C11-memory-order | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C12-local-reassign | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C13-let-scope | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C14-register-order | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C15-unreachable-reset | P(2) / X(2) / X(2) | P(2) / X(2) / X(2) | P(2) / X(2) / X(2) | P(2) / X(2) / X(2) |
| C16-shared-fault | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| C2-different-memory-events | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C3-symbolic-memory-read | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C4-disjoint-writes | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C5-register-read | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C6-store-same | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C7-store-address | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C8-load-same | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| C9-load-address | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| D1-four-fragments | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| D2-five-fragments | T(—) / T(—) / T(—) | T(—) / T(—) / T(—) | T(—) / T(—) / T(—) | T(—) / T(—) / T(—) |
| D3-i64-bridge | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| D4-union-bridge | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| D5-overlap | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| D6-four-register-reads | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| D7-five-labels | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) |
| D8-permute-five | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) |
| D9-union-other-tree | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| E1-match-width | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| E2-mapping-width | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| E3-extend-width | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| E4-vpn-index | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| E5-translate-result | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) | P(5) / P(1) / P(1) |
| E6-two-consumers | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| F1-union-width-tag | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) |
| F2-union-width-append | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| G1-affine-slice | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| G2-chosen-slice-size | P(8) / P(1) / P(1) | P(8) / P(1) / P(1) | P(8) / P(1) / P(1) | P(8) / P(1) / P(1) |
| G3-descending-index | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| H1-symbolic-read-size | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| H2-symbolic-write-size | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| H3-symbolic-store-or-device | P(6) / P(1) / P(1) | P(6) / P(1) / P(1) | P(6) / P(1) / P(1) | P(6) / P(1) / P(1) |
| H4-translate-store-exit | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) | P(4) / P(1) / P(1) |
| H5-split-store-loop | P(3) / P(1) / P(1) | P(3) / P(1) / P(1) | P(3) / F(—) / F(—) | P(3) / F(—) / F(—) |
| I1-two-level-inner-incompatible | P(3) / P(2) / P(2) | P(3) / P(2) / P(2) | P(3) / P(2) / P(2) | P(3) / P(2) / P(2) |
| I2-four-level-middle-incompatible | P(5) / P(2) / P(2) | P(5) / P(2) / P(2) | P(5) / P(2) / P(2) | P(5) / P(2) / P(2) |
| I3-fewest-paths-equivalent-fragments | P(4) / P(2) / P(2) | P(4) / P(2) / P(2) | P(4) / P(2) / P(2) | P(4) / P(2) / P(2) |
| I4-no-over-merge-distinct-labels | P(4) / P(3) / P(3) | P(4) / P(3) / P(3) | P(4) / P(3) / P(3) | P(4) / P(3) / P(3) |
| I5-prefix-kept-after-midregion-failure | P(3) / P(2) / P(2) | P(3) / P(2) / P(2) | P(3) / P(2) / P(2) | P(3) / P(2) / P(2) |
| I6-coi-independent-assertion | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| I7-overlay-vector | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) | P(2) / P(1) / P(1) |
| I8-sequential-top-level-product | P(4) / X(4) / X(4) | P(4) / X(4) / X(4) | P(4) / X(4) / X(4) | P(4) / X(4) / X(4) |

共 88 个场景、1056 格：通过 1016、预期失败 24、失败 4、TODO 12、意外通过 0。原有 79 个场景中 D2 是既有 TODO，其余在本矩阵均通过；E5 的长跑局部覆盖见下。

## 新增预期失败与失败

- B15：两种位宽、两套配置的 recursive／flat 均为 XFAIL；实测 3 个正常叶和 1 个未捕获 F 终态，目标是 1 个正常组加独立 F。构造子、载荷、处理器写和先前事件仍逐输入核对。
- C15：两种位宽、两套配置的 recursive／flat 均为 XFAIL；实测 2 叶，`do_write@6` 对同函数不可达的 `reserved@15` 在准入阶段报 `StateEffect`，目标 1 叶。可达不可回滚回调另有 Rust 负例。
- I8：两种位宽、两套配置的 recursive／flat 均为 XFAIL；实测 4 叶，目标在第二个字符串仍活跃的续点按 `a=b`／`a≠b` 交付 2 组。
- H5：两种位宽下长跑 recursive／flat 均为 FAIL，均触及 30 秒外限，未得到完成路径；通用缺省及长跑 off 通过。原基点的失败表现为退出 -6，简报记录其原因是“长跑配置下延后义务前缀逐条重拼全部断言，debug 构建中途退出；修复见 perf/deferred-prefix-20261128”。当前基点已包含增量化修复，此次超时原因尚未定位，不能推定与旧崩溃相同。
- D2 是基点已有 TODO，12 格未执行，不能计为通过。
- Force／Adaptive 恒定信息夹具作为已忽略红测保留：既有红测日志显示 Force 预检先填时 `NoJoin`，普通入口得到 1 叶而预检先填得到 2 叶；修复属于后续阶段。可达回边负例正常执行。

## 入口有效配置差异

| 配置 | property B64 | property B129 | isarch solve-state 符号 DAG |
| --- | --- | --- | --- |
| 启用来源 | 场景按模式指定 enabled；支持命令行开启 | 同 B64 | 缺省开启，可由配置、命令行和局部规则控制 |
| 循环分析 | 跟随合并开关 | 同 B64 | 跟随合并开关 |
| region_global_state | false | false | 跟随合并开关，参与区域访问记录初始化 |
| 求解器选项 | 配置复制 incremental_choice_dag、coi_query_slicing，其余求解器缺省 | 同 B64 | 完整求解配置，包括无 SMT、有限域和改写策略 |
| 断言及过滤 | 悲观断言；plain 配置；按场景观测异常 | 同 B64 | 乐观断言；按配置过滤模式匹配失败和指定模型异常，支持局部规则 |
| 顺序 RAM | 场景启用时使用 64 位顺序数组，独占写选项 false | 同 B64 | 缺省顺序数组，独占写选项 true；fresh 内存模型关闭数组 |

两套配置均开启十项部分提交和 `width_closed_continuation`；长跑额外开启 `arm_error_leaf`、`defer_exit_check`、`lazy_z3_scope`、`witness_eval`。场景可逐项覆盖。E5 显式将 `defer_exit_check=false`：长跑原值会在 `translate@17` 的断言处报 `SymbolicAssertion` 并交付 5 叶，因此表中 E5 长跑结果仅证明即时认证覆盖，不能证明原始长跑策略不退步。isarch 列是源码配置对照，并非本次 isarch 实测。

## 验证与交付

- 已变基到 `isarch@61993691`，五个功能提交均无冲突。与 `630141d6` 基点完整矩阵逐格对照，状态及正常叶数无变化。
- 本次设置 `TMPDIR=/data1/baiyifan/tmp-codex`、关闭 Cargo 增量编译；矩阵输出与构建目标均位于 `/data1`。完整运行结束，未出现配额错误。

- 完整矩阵：从工作树上层对工作树目录执行 `make -C isla-pm-phase0-20261128 test-path-merge`；该目录即 Isla，本次失败码由上述 H5 已知 FAIL 导致。
- `python3 -m unittest discover -s test/path-merge`：10 项通过。
- `cargo fmt` 已执行；Rust 准入测试 2 项通过、1 项既有红测忽略，循环预算夹具 1 项通过。变基后先发现准入夹具缺少主线新增的原语名称参数；补入 `None` 后通过，上述矩阵执行器不受测试代码修改影响。
- 结果 JSON 中的区域尝试数和原生 Z3 检查数仅作诊断，含完成路径可行性检查，不含 Python／Ruby 重放。
- 原 79 场景与新增 9 场景合计 88；未使用的基点运行器副本未纳入提交。
- WIP 已拆为五个中文功能提交并变基，另补一个夹具兼容提交；未推送、未改子模块指针、未合并 isarch。

结果文件：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-pm-phase0-20261128/artifacts/phase0-rebase-61993691/results.json`。
