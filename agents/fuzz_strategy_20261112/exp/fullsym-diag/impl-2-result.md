# 通用合并第 2 块：实现完成，触发路径数停止条件，未验收

**第一阶段代码已完成，14 项定向测试及一次 release 增量构建通过；本块未验收。** E-cfg LOAD 正常路径从 **146 条变成 20 条**，普通 fork 从 145 次降至 19 次。按照 [任务简报](brief-impl-2.md) 第 4 步“若变化，停下分析原因”，已停止后续运行，没有启动改后全符号诊断，没有修改验收条件，也没有把路径减少直接签成语义类等价。

**已定位的原因是索引枚举及其后续分叉减少。** 旧缓存中有 132 条已更新向量路径，新缓存中对应形态有 6 条；另 14 条未更新路径前后相同。新表示能用一个符号向量保存多个具体更新位置，因此解释器路径数可以减少。合成测试证明了所测表示的更新／读取等价，但尚未逐条证明真实 E-cfg 的完整输入域、全部终态及守卫类等价。

## 源码与交付边界

- 工作树：`.worktree/isla-genmerge-20261114/`；分支：`feat/generic-merge-20261114`；HEAD：`31a36d2f10ca6a52d2e380640075f35ecadc91d5`，保留第 1 块完成后的全部继承修改。
- 实施前复制第 1 块实际源码与可执行程序，作为本轮比较基线；未提交、推送或移动 gitlink。
- 仅修改指定树内 6 个源码文件及本文。根 `isla/` 仍干净；未修改其他树、T1 目录／进程、模型、IR、配置、scheduler、根状态表或发现表。
- [独立增量补丁](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/implementation.patch) 相对第 1 块完成后的实际状态生成；不包含继承增量。[文件清单](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/changed-files.json) 及 `baseline-source/` 保留比较依据。
- 补丁通过 `git apply --reverse --check`；工作树通过 `git diff --check`。只做集中自查，未另派 agent、未跑全库。

## 实现

| 文件（相对候选树） | 修改 |
| --- | --- |
| `isla-lib/src/primop_util.rs` | 新增纯结构准入检查；按字段、向量元素、标量 sort／位宽及共享构造子的载荷递归核对；复用既有联合值 ITE |
| `isla-lib/src/primop.rs` | 符号下标读／写先检查整次操作，再生成条件标签及载荷；不支持时沿原有唯一索引／索引重试路径处理 |
| `isla-lib/src/smt.rs` | 复用现有只读 `scalar_sort`，补齐已注册枚举 sort 的识别，无求解查询 |
| `isla-lib/src/smt/smtlib.rs` | 为现有 `Ty` 派生相等比较，供准入检查使用；不改类型变体或编码 |
| `isla-lib/src/executor.rs`、`executor/tests/union_vector_tests.rs` | 注册并新增 7 项通用测试；执行器生产求值逻辑未改 |

例如，向量元素为 `Empty(Unit)` 与 `Item(Struct)` 时，不同标签的载荷分别保存；两臂都包含 `Item` 时，才递归检查并选择其记录字段。更新位置为 `i` 时，第 `k` 个元素的标签与共享载荷都按 `i == k` 选择。符号下标读取沿用逐元素折叠选择，具体下标读取直接取出对应元素。

记录字段集合、位宽或同标签载荷结构不同，以及无法选择的字符串等，均不强行合并。不补零、不加任意输入约束、不使用新 `Val` 变体或全局延迟载荷表。上下界查询保持原样；真实标签错误仍由既有 `Kind`／`Unwrap` 检查保留。所有新增规则与测试只使用通用类型、值结构和构造子编号，不识别具体模型名称。

Z3 继续使用既有 BV32 标签与载荷 ITE；路径缓存编解码文件没有修改。实测前后 manifest 均为 schema 3、`complete`；新值仍是已有 `SymbolicCtor`，没有缓存表示迁移。

## TDD 与定向验证

先写测试再实施。修正测试的事务 API、迹比较和模型生命周期用法后，旧实现实际运行 5 项测试：2 通过、3 失败。失败分别是可表示的更新仍返回 `SymbolicLength`、无法进入更新后的回滚检查，以及字段集合不一致未被完整结构检查拒绝。见 [红灯日志](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/tdd-red.log)。

第一轮实现后，6 项测试中 5 项通过；剩余测试错误地要求可表示更新立即返回具体构造子。随后将该项改成真正不兼容的同标签异宽载荷，验证原有唯一索引路径，而不是要求符号表示与具体值的 Rust 结构相同。另补嵌套联合值与枚举 sort 检查。历史日志保留，没有将早期失败改写成通过。

最终 7 项新增测试覆盖：

- 64／128 位更新下标；连续两次更新，具体与符号下标读取；具体／符号旧标签、空构造子与带记录构造子、任意符号载荷。
- 对所有合法下标组合，用具体下标枚举结果作对照，逐项证明标签或载荷不一致不可满足，同时确认合法输入仍可满足，并检查最终模型具体化结果。
- 同标签异宽、字段集合不一致、向量长度不一致、不支持的载荷；直接结构检查不留下部分定义，索引不唯一时继续重试，唯一时使用原路径。
- 空向量、负数／超宽具体下标、全部越界与域内／越界混合条件；保留原有错误和重试，不暗加域内断言。
- 错误解包的成功／错误输入域；嵌套联合值、向量、枚举载荷及 `Kind` 的“标签不匹配”语义。
- 推演更新后因终态不兼容被拒绝：帧、原向量、迹、事务深度及输入条件恢复；独立检查回滚后新标签符号不再留在声明表。

| 检查 | 最终结果 |
| --- | --- |
| 测试编译 | `cargo test -p isla-lib --lib union_vector --no-run -j 8`，通过 |
| 测试执行 | 同批官方 Z3／系统 loader；7 项新增＋7 项相关回归，**14 passed、0 failed**，0.44 秒；未运行其他 915 项 |
| release 增量构建 | `RUSTFLAGS="-L native=$GENMERGE_Z3_LIB" cargo build --release --bin isarch --features smt-thread-interrupt -j 8`，通过，1 分 51 秒；本块只执行这一次 release 构建 |
| 格式化 | 执行 `cargo fmt --all`，恢复两份继承文件的纯格式变化；本块补丁不含这些变化 |

[最终测试日志](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/tests-final.log)、[测试实参](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/tests-final-command.json)、[构建日志](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/build-release.log)、[工具版本及构建环境](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/validation-command.json)、[恢复的格式变化清单](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/fmt-restored.json)。首次命令准备阶段的重复 CLI 参数与 loader 实参错误也保留日志，均未计作模型结果或最终测试结果。

## E-cfg LOAD 前后对照

相同 `exp/cache/inputs/rv64d.ir`、本目录 `inputs/ecfg.toml`、固定指令 `0x0000b103`、T32、default、path merging、DAG-only、双格式缓存、`--merge-diagnostics summary`。本机直接前台执行；`timeout` 在 355 秒发 TERM，另留最多 5 秒强制回收，总外限 360 秒；未走 scheduler。

| 指标 | 第 1 块完成后基线 | 本块实现后 |
| --- | ---: | ---: |
| 耗时（秒） | 21.306 | 15.016 |
| 退出码／manifest | 0／complete | 0／complete |
| normal 路径 | **146** | **20** |
| 模型异常路径 | 0 | 0 |
| 普通 fork | 145 | 19 |
| 区域调用／成功／拒绝 | 1922／1834／88 | 347／322／25 |
| `state_effect` 拒绝 | 8 | 8 |
| `incompatible_state` 拒绝 | 78 | 15 |
| `union_payload` 拒绝 | 2 | 2 |
| 错误／执行超时／SMT 超时／未完成／遗漏 | 均 0 | 均 0 |

耗时是共享机上的单次观测，不构成独立加速归因；没有枚举守卫类，不能据 manifest 错误为 0 就宣布完整语义等价。

[基线命令](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/before-ecfg-load/command.json)、[基线汇总](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/before-ecfg-load/summary.json)、[改后命令](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/after-ecfg-load/command.json)、[改后汇总](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/after-ecfg-load/summary.json)。各目录保留 `raw.log`、`execution.json`、诊断 JSONL 和缓存。

### 为什么从 146 条变成 20 条

停止后仅分析已有日志、缓存和源码，没有再运行模型或调整条件。

1. 普通 fork 中，IR 解码得到的 `add_to_TLB` 更新位置由 63 次变成 0；其后的 `pmaCheck` 位置由 68 次变成 5；其余位置计数相同。两处各少 63 次，合计 126，等于终态路径减少数。
2. 读取缓存的联合值向量后态：旧版 14 条为 64 个空元素，132 条为“63 个空元素＋1 个记录载荷”；新版前者仍 14 条，后者变成 6 条“64 个条件构造子”。这些条件构造子按同一个下标选择更新位置，并不表示同时更新全部元素。
3. 旧版记录载荷出现在第 0 槽的路径有 6 条，其他 63 个槽各有 2 条：`132 = 2 × 64 + 4`。新版保留 6 条带条件标签的路径，故计数恰为 `14 + 6 = 20`。这支持“两个展开为 64 个位置的路径组被条件值承载”的解释；该分组解释仍是根据计数及表示作出的推断，不是逐路径终态关系证明。

[处理后的形态统计](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/path-shape-analysis.json) 由候选树内 `impl-2-evidence/analyze-path-shapes.py` 只读生成，按数据中的向量字段发现目标，没有硬编码寄存器或模型函数名。

因此，“取消可表示下标的枚举”和“解释器路径仍固定 146 条”在本轮实现下没有同时成立。**未通过原验收口径；未把 20 条改写成 146 个语义类，未恢复无意义分叉凑数，也未声称真实模型终态已经全量等价。** 后续需先明确这项计数要求的含义，再决定是否对真实模型补完整输入／终态关系检查及守卫类对照。

## 全符号 LOAD：只取得改前基线

为准备同版本对照，实施前已沿 `inputs/batch.json` 的 `fullsym_load` 声明取得一次基线；仅把 T4 改为 T32、使用第 1 块程序及 summary 开关，未固定指令。355 秒 TERM＋最多 5 秒回收，实际 355.954 秒，退出 124，无完整 DAG。

| 指标 | 改前基线 | 改后 |
| --- | ---: | --- |
| 普通 fork（末快照） | 6149 | **未运行：触发第 4 步停止条件** |
| 区域调用／成功／拒绝（末快照） | 76043／62482／13490 | 未测 |
| 在途尝试（同一末快照差额） | 71 | 未测 |
| 拒绝分类 | incompatible_state 10635；region_escaped 1523；state_effect 1136；union_payload 196 | 未测 |
| 最终日志已收集 normal／异常终态 | 3774／183 | 未测 |

快照统计与最终终态使用各自口径；超时样本不代表完整路径数，不能填写未完成为 0，也不能给本块全符号 fork 或合并趋势。[基线命令](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/before-fullsym-load/command.json)、[基线汇总](../../../../.worktree/isla-genmerge-20261114/impl-2-evidence/before-fullsym-load/summary.json)。

## 收尾

所有本块模型进程已回收，无脱离进程；没有单步 30 分钟无进展。代码与证据保留在候选树，未提交／推送，未移植到根 `isla/`。当前交付状态为：**实现及定向验证完成；146 条路径要求未通过；真实全量终态／守卫类等价未签收；改后全符号诊断按停止条件未执行。**


### 2026-11-14 第 2b 块补验订正

原“解释器路径必须仍为 146 条”的验收口径作废，改以守卫类语义覆盖及双向 judge 为准，以上原始停止记录保留。依据 [第 2b 块完整结果](impl-2b-result.md)：旧 582/582 份 corpus entry 被新 DAG 接纳且后态一致，新导出的 71/71 个类代表通过新 judge 并全部被第 1 块 baseline judge 接纳；旧代表在新 DAG 中命中 78 类，8 类各承载 64 个具体更新位置，另 7 类只是未被 path_cap=4 导出选中。**订正后的交付状态：实现及定向验证完成，本轮 E-cfg LOAD 按守卫类覆盖与双向 judge 判据验收通过；不是全部输入域的等价证明，改后全符号诊断仍未执行。**
