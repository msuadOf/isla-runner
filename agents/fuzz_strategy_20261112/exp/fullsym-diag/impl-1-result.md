# 通用合并第 1 块：实施与验证结果

**本块完成，未提交／推送，停在第 1 块。** 新候选树已继承 v13，完整移除旧实验打点，并增加默认关闭的 `--merge-diagnostics off|summary|detail`。3 项定向测试通过；完整 release 构建通过。最终 E-cfg LOAD 在本机 T32、DAG-only 下完整结束，20.260 秒、退出 0、146 条路径，错误与未完成均为 0。

**实测把 78 次 `incompatible_state` 分成了 72 次具体缺臂和 6 次向外传播。** 主要失败槽是 `pmaCheck@3` 的 `$3`：一臂存在 `Struct`，另一臂根本没有该槽。另 2 次 `union_payload` 对应 `pt_walk@345` 的 `$13`：原始一臂 `Uninit`，正常初始化后，在联合载荷的 `ppn` 字段遇到 `Poison` 对符号 `BV44`。这证明了具体失败形态，没有证明这些槽可以安全删除。

## 源码与边界

- 新树：`.worktree/isla-genmerge-20261114/`；分支：`feat/generic-merge-20261114`；基点：`31a36d2f10ca6a52d2e380640075f35ecadc91d5`。
- 按诊断树实际 `git diff HEAD --binary` 和全部未跟踪源码复制 v13 修改；随后完整反向应用 `inputs/instrument.patch`。没有保留 `fullsym_diag` 模块或调用。
- 原诊断树的 tracked diff 与进入本块时一致；根 `isla/` 仍为干净的 `a38c5e0232d721da46bc80b230e9eeff274c57ee`。没有操作 T1 目录、进程、scheduler 或模型。
- [继承补丁](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/baseline.patch)、[本块独立增量](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/implementation.patch)、[本块文件清单](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/changed-files.json) 分开保存。继承的未跟踪源码另保存在候选树及 `impl-1-evidence/baseline-source/`，没有把继承功能计成本块新增。
- 按 brief 的可写范围，只修改新树和本文；未同步根状态表或发现表。

## 实现

`executor/stats/merge_diagnostics.rs` 承载诊断与有界计数；`region_merge.rs` 接入变量、let、寄存器及执行臂的原始拒绝点；`primop_util.rs` 在既有递归返回错误时保存首个字段／元素／构造子路径。`src/isarch_main.rs` 注册 CLI，`specs/isarch-cli.md` 说明用法。

- `off` 是默认值。不创建诊断路径、值形态或汇总键，不获取诊断锁；热路径只增加开关判断。
- `summary` 收尾时按位置、槽、两侧形态和差异类别输出 JSONL。`detail` 另输出有界细节：每键最多 3 条、全进程最多 1000 条、每行最多 4096 字节、路径最多 8 层。
- 汇总最多 4096 个键，每键最多 1024 字节；超出进入 `other`。生产收尾逐键输出，不建立完整键数组。截断／抑制另有计数。
- 原始 `UVal` 与正常初始化后的形态分开保存；没有进入值合并的缺臂，初始化后形态和底层值合并错误为 `null`。符号只取已有 ID、sort、位宽；不求模型、不声明符号、不额外发 SAT 查询。
- 尝试栈、递归路径和首个失败保存在当前线程；外层传播使用 `propagated_from`，不重复计为槽根因。诊断不参与事务回滚或路径缓存。
- 本块采用拒绝处的有界全局汇总锁，未实现方案建议的线程局部批量汇总；开关关闭时不加该锁，开启后的额外开销未单独测量。

只观察既有拒绝，不增加类型准入规则，不改变容器遍历、原错误映射或合并顺序。新增诊断实现和测试不硬编码任何具体模型函数、寄存器或设备名称；实测中的名称全部由 IR 解码取得。

## 定向验证

| 项目 | 实际命令／结果 |
| --- | --- |
| TDD 红灯 | 先写形态与限额测试；缺少诊断模块时编译失败，见 `impl-1-evidence/tdd-red.log`。随后修正测试导入和求解器初始化，补齐实现与执行对比 |
| 最终测试编译 | `cargo test -p isla-lib --lib merge_diagnostics --no-run -j 8`，通过 |
| 最终测试执行 | 使用同批官方 Z3 和系统 loader 运行生成的测试程序，过滤 `merge_diagnostics --test-threads=1`：3 passed，0 failed，0 ignored；0.79 秒 |
| 完整 release（展示修正前版本） | `RUSTFLAGS="-L native=$GENMERGE_Z3_LIB" cargo build --release --features smt-thread-interrupt -j 8`，通过，3 分 37 秒 |
| 展示修正后增量构建 | 同一环境 `cargo build --release --bin isarch --features smt-thread-interrupt -j 8`，通过，1 分 35 秒 |
| 格式／差异检查 | 执行 `cargo fmt --all`；还原两份继承文件的纯格式变化；`git diff --check` 通过。没有把继承的未格式化文件改成本块增量 |

[最终测试结果](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/tests-final.log)、[完整构建日志](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/build-release.log)、[最终增量构建](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/build-release-final.log)、[构建参数及工具版本](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/build-command.json)。链接产物使用 `libz3.so.5.4`，测试使用同批官方 Z3；没有让 cargo 自身 preload 新版 Z3。

3 项测试内部覆盖常量对符号值、同类型不同具体值、向量长度差异、嵌套构造子／字段、原始 Uninit、寄存器、传播去重，以及默认关闭、summary、采样与键上限。不同构造子本来可由现有合并表示的情况必须成功，不能因诊断制造拒绝。

合成执行对比实测：`off` 与 `detail` 的返回值、最终变量、拒绝理由／次数、全部 SMT／可观察事件轨迹及真实求解查询次数一致。查询计数扩展只有 `cfg(test)`，不进入 release。关闭模式的计数器不返回任何诊断输出；没有另跑一轮真实模型的关闭模式逐字节对照。

## 最终 E-cfg LOAD 实测

沿用 `exp/cache/inputs/rv64d.ir`，场景为本目录 `inputs/ecfg.toml`；固定指令 `0x0000b103`。T32、default、DAG-only、双格式缓存、不枚举 testcase；新增参数仅 `--merge-diagnostics detail`。前台运行，外层 355 秒，强制收尾另留最多 5 秒，未使用 scheduler 或脱离进程。

本机时间 2026-11-14 11:58:18–11:58:38。实际参数、退出及统计见 [command.json](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/ecfg-load-final/command.json)、[execution.json](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/ecfg-load-final/execution.json)、[处理后结果](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/ecfg-load-final/summary.json)、[完整诊断 JSONL](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/ecfg-load-final/diagnostics.jsonl)、[原始日志](../../../../.worktree/isla-genmerge-20261114/impl-1-evidence/ecfg-load-final/raw.log)。

| 口径 | 最终结果 |
| --- | --- |
| 进程／缓存 | 退出 0，20.260 秒，manifest `complete`，146 条 normal 路径 |
| 错误／执行与 SMT 超时／未完成 | 均为 0；模型覆盖仍为 `not-measured` |
| 区域合并 | 1922 尝试，1834 成功，88 拒绝 |
| 旧拒绝分类 | `state_effect=8`、`incompatible_state=78`、`union_payload=2` |
| 新增根因分类 | `missing_arm=72`、`init_mismatch=2`，共 74 条根因事件 |
| 传播 | 6 次；74 + 6 = 78 + 2，不重复称作新的槽根因 |
| 采样／限额 | 5 条根因细节、6 条传播细节；69 条细节抑制；2 个汇总键，`other=0`、`oversized=0` |

实际例子，省略无关字段：

```json
{"at":{"function":"pmaCheck","pc":3},"slot":{"space":"vars","name":"$3","decl_type":"struct PMA","base_present":false,"drop_eligible":false},"left":{"raw":"Init","shape":"Struct"},"right":{"raw":"Missing"},"after_init":{"left":null,"right":null},"difference":"missing_arm","error":null,"reason":"incompatible_state"}
```

另一个根因的原始左臂为 `Uninit`，初始化后两臂都是 `SymbolicCtor`；实际失败位置继续深入至 `<Ok<…>>.tuple#%struct zPTW_Output_%unit0.ppn`，叶子为 `Poison` 对 `Symbolic(BV44)`。因此不能仅看到初始化后的两个 `SymbolicCtor` 就说原始两臂都已初始化。

最终合并统计与既有 E-cfg 的完整统计一致。本轮只确认该配置下的行为与具体拒绝形态，不把墙钟差异当性能收益，也不外推全符号 LOAD／STORE 的完整覆盖或优化收益。

## 同轮修正与交付状态

第一次短诊断 39.712 秒、退出 0，也得到相同的 146 条路径及拒绝统计；原文保存在 `impl-1-evidence/ecfg-load/`。该版缺臂日志把不存在的初始化后值误标为 Uninit，并填入尚未发生的值合并错误。修正为 `null` 后，重跑相关测试、增量编译及同一短诊断；最终测试与短诊断 PASS 使用修正后版本；完整构建日志属于修正前版本，修正后另完成相关库及 isarch 增量构建。没有静默改写第一次日志。

最终进程核对未发现本块 payload，外层进程已回收。未跑全库测试，未实现后续联合值向量、常量传播或查询复用，未做提交／推送。下一块由 Claude 按已批准顺序另派。
