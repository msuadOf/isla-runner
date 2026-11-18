# LOAD / STORE 缓存 v2 结果

**结论：已有二进制缓存读写且读取能跳过探索，但没有“从缓存独立枚举初始 corpus”的入口；补齐需要改 Rust，按 brief 的明确停止条件结束，本轮未生成 LOAD / STORE 缓存。**

## 现行命令与二进制

[计划](plan.md) 给出实际执行的命令全文、参数理由和 Sv39 配置方向；[能力表](inputs/cli-audit.json) 与六份 `*-help.txt` 保存实际程序证据。没有照抄 campaign 或旧 step7 命令，没有使用 CLI 具体前态、固定指令编码、workaround 配置、GPR 地址约束或 PPN 偏好。

| 程序（仓库根相对路径） | 字节数 | 实际帮助退出码 | 二进制缓存读写 |
| --- | ---: | ---: | --- |
| `.worktree/isla-randfill-20261112/target/release/isarch` | 130906536 | 0 | 无 |
| `.worktree/isla-testcase-20261112/target/release/isarch` | 137373296 | 0 | 无 |
| `.worktree/pathmerge-cache-all-20261110/bin/isarch` | 145937560 | 0 | 有 |
| `.worktree/integration-bin-loopregion-20261111/isarch-integration-round9` | 147810840 | 0 | 有 |
| `.worktree/primop-bin-20261112/isarch-primop34-replay` | 147387824 | 0 | 有 |
| `.worktree/primop-bin-20261112/isarch-primop34-deps` | 147133624 | 0 | 有 |

所查程序中 deps 构建时间最新；R9 是已验收集成版本。[原语最新记录](../../../pathmerge_remote_20261110/primitive-impl-results.md)已将 deps 重放／依赖投影实验退役，不能因文件时间较新就代替现行主线；本轮对它仅作帮助和参数负例核查。两个对应源码树均以 `31a36d2f10ca6a52d2e380640075f35ecadc91d5` 为 HEAD，包含各自未提交修改。缓存适配、fuzz 选项／会话／分类／corpus、样本会话共六份源码逐文件一致，见 [源码比较](inputs/cache-source-comparison.json)；这不代替整个二进制与构建源码对应关系的验收。

## 做了什么与阻塞证据

读了主线 `src/isarch/fuzz/{mod,options,dag,io}.rs`，testcase／randfill 的 README 与 CLI 规范，架构、DAG、第 1–8 步及原生闭环记录，并核对独立集成树当前缓存实现。Python 旧流程只按历史说明理解，没有执行或扩展。

问题在读取后的工作流，不是缺少二进制文件格式：

1. `src/isarch/samples.rs::SampleOptions::validate` 明确要求缓存读取使用 fuzz，拒绝普通 solve-state 和样本检查组合。
2. `src/isarch/exec.rs::run_symbolic_execute_with_target` 的缓存读取分支先 `load`、恢复 Target，再调用 `fuzz::run` 并提前返回；它位于创建探索求解器及执行任务之前，**源码确认会跳过探索**。本轮没有实际缓存可供运行验证此性质。
3. `src/isarch/fuzz/options.rs::Options::parse` 强制要求已有 `--fuzz-corpus`；`mod.rs::Session::new` 立即加载该文件并拒绝空 corpus。它不支持“只有缓存，还没有 corpus”的启动。
4. `fuzz/classifier.rs::run` 恢复检查点、分析事实、认证 `session.corpus`，再进入 campaign 或 replay；没有调用守卫类枚举，也没有将恢复路径交给 `samples.writer`。
5. `fuzz/corpus.rs::Directory::reconfirm` 从传入 corpus 的判定结果建立目录；`classified.jsonl` 是这些输入的判定／变异结果。把现场 corpus 原样读入再导出，不能证明读取路径执行了 `class_cap=1` 的完整类枚举；该参数的正常入口在 `exec.rs` 的终态收集器中，缓存分支提前返回绕过它。

两次实际有效负例分别运行 R9 和最新 deps，均给出 `fuzz 需要 --fuzz-corpus`、退出 1，耗时 **0.08946 / 0.08898 秒**；没有创建输出目录。完整 argv、时间及 stderr 见 [negative-cli.json](inputs/negative-cli.json)。首次两个探针漏写全局必需 `-A`，仅证明参数缺失，已另存原记录；补全后才得到上述有效证据。

直接对应 brief 的要求是“用缓存启动一次（跳过符号执行）并导出 class_cap=1 的初始 corpus”。现有读入再认证可以验证给定输入，但不能完成这里的缓存枚举导出。根据“需要改 Rust 源码时停下写报告，不要自己改”，本轮不先投入两次长探索，也不以回写现场样本替代该项。

## 数据与验收状态

| 项目 | LOAD | STORE |
| --- | --- | --- |
| Sv39 探索 | 未执行 | 未执行 |
| 类数、models/errors/timeout | 未测；不填 0 | 未测；不填 0 |
| 二进制缓存／同次可读 DAG JSON | 未生成 | 未生成 |
| 缓存字节数／探索与加载耗时 | 无数据 | 无数据 |
| 现场与缓存守卫类集合比较 | 未执行 | 未执行 |
| corpus entry 的 judge 复核 | 未执行 | 未执行 |
| public-4090server 读取 | 未执行 | 未执行 |

六份实际帮助全部退出 0，两个修正后的有效负例均符合源码所示限制；这只是功能边界核查，不是缓存实验 PASS。Sv48 未执行，没有远端调度、复制、SSH 操作或求解负载；未写 Git、Rust、模型、scheduler 或他人工作树，没有计算来源哈希。

## 最小实现方案（仅方案，未实现）

沿用现有缓存格式和守卫枚举算法，补一个可以没有预存 corpus 的缓存导出入口，不新增 Python fuzz 流程：

| 位置（以下相对 Isla 根） | 最小职责 |
| --- | --- |
| `src/isarch/samples.rs`、`src/isarch/exec.rs` | 允许普通 solve-state 在缓存读取后进入样本导出；恢复 Target 和路径后直接枚举，不创建探索任务。缓存读后的 judge 可复用同一路径，保留历史 partial/errors/timeout。 |
| `isla-lib/src/executor/merge_enumeration.rs` 及其并行实现 | 从依赖 `LocalFrame` 的入口抽取可接收检查点、守卫记录及枚举配置的共用入口；继续使用既有规范守卫和类排序，不用临时帧伪造执行。实施前须核对 `pure_definitions` 等帧信息是否能从完整缓存 trace 推导，不能假设已有数据自动足够。 |
| `src/isarch/samples.rs`／`resident.rs` | 使用 `SamplePath::materialize`、`isa_state` 和已有 `SampleOutputs` 输出每类一个代表；同时输出完整类身份供集合对比。 |
| `src/isarch/fuzz/dag.rs` 的既有导出接口 | 普通缓存读／写路径复用可读 DAG 导出；不要求事先构造 fuzz Session。 |
| 对应现有测试文件与 CLI 文档 | 增加无 corpus 的缓存导出和禁止探索的测试，补命令说明。只有接口确需新开关时再改 `src/isarch_main.rs`／`path_cache.rs`。 |

估计涉及 4–7 份生产文件，生产代码约 150–350 行，另加针对性测试与文档；这是源码调查后的量级估计，若缺少必要帧元数据，须先收窄接口或补最小格式字段再调整估计，不能据此宣称已能实现。

最小验证：先在现有小型夹具中让“读取时调用探索”直接失败，验证二进制读回确实只做枚举；同一夹具现场／缓存导出的规范类身份集合相同，删去旧 corpus 后仍能导出，抽取 corpus entry 经 judge 接纳。JSON/bin 逐字段一致与历史 partial 状态独立核对。通过后才在本 brief 的 Sv39 LOAD、STORE、2h／并发≤8／新增磁盘≤10GB 范围内执行真实实验，最后仅向指定远端提交一次缓存加载。来源哈希只记录，不设接纳门槛。

## 前态、风险与未测

Sv39 不必用 CLI 具体前态：现有 `[symbolic_registers.satp]` 可以只固定 MODE=8，让 ASID 与根 PPN 保留符号。该设置在 `setup_pre_state` 后、保存探索检查点之前注入，执行与样本共用同一符号值。须移除 ISA 配置中同名 `satp` 默认值；配置解析会拒绝二者并存。`page_table_config.mode` 仅指导内存构建器生成页表，不会自动设置执行时 satp。

即使采用该方向，也只能称为“Sv39 场景限定 MODE，其余已审计输入符号化”。GPR 与 clause 字段默认符号化，不表示所有 CSR 也已符号化；旧 E2 配置还固定 mstatus 多数位、U/S 域、PMP、平台功能和设备／内存区域，不能直接复用或称为全符号。本轮在缓存流程缺口处停止，没有完成全部 CSR、PMP/PMA、初始化和 IR 模型域审计，没有生成可运行的最终场景配置，也没有验证 Sv39 全符号探索能否在 2h 内完成。缓存与当前 IR 的语义复核、远端运行库及兼容性全部未测。
