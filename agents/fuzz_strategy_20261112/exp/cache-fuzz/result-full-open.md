# 全开配置轮次：未完成报告（历史）

适用范围：2026-11-13切换E-cfg之前。以下“未执行”与“停止”只指该轮；E-cfg接续结果见[result.md](result.md)。原结论和证据保留。

**Rust 入口已实现、24项相关测试通过，但真实验收未完成：PMP全许可 LOAD 在7200.25秒触及硬限（退出124），未产出缓存；按用户决定停止，STORE和后续缓存／judge／mutant／远端加载均未执行。**

## 改了什么

新工作树 `.worktree/isla-cachefuzz-20261112`，分支 `feat/cache-fuzz-20261112`，HEAD `31a36d2f10ca6a52d2e380640075f35ecadc91d5`。R9冻结程序来自有未提交修改的集成树，不能只检出HEAD；本轮保留当前R9集成树的dirty生产源码及7份必要Rust文件，[基线来源](inputs/integration-r9-source.json)、[基线补丁](inputs/integration-r9-baseline.patch)与[本次23文件增量](inputs/cache-fuzz-increment.patch)分开保存。不改原集成树，不合入randfill或testcase的L2/L3，没有Git提交。

- `isla-lib/src/executor/`：抽出 `MergeEnumeration`，现场帧与恢复路径共用守卫枚举。缓存补存 `pure_definitions` 符号区间，schema升至2；没有用临时执行帧代替生产路径。
- `src/isarch/{exec,resident,path_cache,samples}.rs`、`fuzz/{options,mod,classifier}.rs`：读取缓存后跳过探索；省略 `--fuzz-corpus` 时生成 `class_cap=1`、`sample_stride=1` 的初始corpus，完整judge认证后进入loop；提供该选项时跳过生成，认证后复用已有corpus。普通缓存读取也可导出和检查样本。
- README／CLI文档：写明两种启动方式、schema及认证边界；旧PPN偏好选项和Python入口已标明历史边界。没有新增Python fuzz实现。

trace不能可靠区分纯原语定义与普通assume，不能凭等式推断 `pure_definitions`。因此必须补存现场范围；旧格式缺此信息，当前reader拒绝schema1。这不是用二进制或文件哈希判已有corpus无效。

## 实施验证与实际命令

先写两项失败测试，再实现并转绿。[红灯](inputs/tdd-red.log)、[绿灯](inputs/tdd-green.log)、[bootstrap夹具](inputs/bootstrap-test.log)、[元数据](inputs/cache-metadata-tests.log)、[格式](inputs/cache-format-tests.log)、[自审](inputs/implementation-review.log)保留完整命令与结果。

| 验证 | 结果与适用范围 |
| --- | --- |
| bootstrap相关测试 | 3/3；合成小模型2类现场／缓存一致，无可执行IR函数仍可导出、完整judge2/2、普通缓存样本检查 |
| 元数据与缓存格式 | 4/4＋17/17；双编码、必要字段、旧schema拒绝及损坏检查 |
| 格式／编译／本次增量自审 | cargo fmt、差异检查、release构建通过；自审未发现严重问题 |
| 真实LOAD／STORE完整验收 | 未通过／未执行；不能用上述夹具代替 |

冻结程序为 `bin/isarch`，实际版本为 `v0.2.0/z3-5.4.0.0 d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f`，见[程序](inputs/isarch-version.txt)和[Z3](inputs/z3-version.txt)版本记录。构建缓存已清理，程序、源码、证据保留，见[保留说明](inputs/artifact-retention.md)。

现行LOAD的[实际argv／环境／cwd](runs/load-pmp-open-explore/command.json)、[启动](runs/load-pmp-open-explore/process.json)、[退出](runs/load-pmp-open-explore/execution.json)为命令权威记录。参数包含 `-T 8 --timeout 120m --path-merging --tastic qfaufbv --path-cache-format both solve-state --clause=LOAD`；外层GNU timeout严格7200秒。没有CLI具体前态、固定指令编码、x1钉值或PPN偏好。现场开启 `class_cap=1` 完整类目录枚举，关闭完整样本writer；这次仍未在预算内到达缓存写出。

## 数据与停止证据

**PMP 符号化时枚举 7.5 小时仍未收敛，未产出缓存。** 用户决定停止该首轮，保留 `runs/load-explore/` 全部原文件及71,891条部分代表。最后输出时间对应27544.36秒（约7小时39分）；该轮没有可靠wait状态和最终摘要，不编造退出码或错误数，见[停止观察](runs/load-explore/user-stop-observation.json)。

随后按用户选择采用[全许可PMP场景](inputs/sv39-pmp-open-proposed.toml)，LOAD于2026-11-13 06:26:50启动，08:26:50触及硬限。wrapper和isarch已确认均退出，见[退出观察](runs/load-pmp-open-explore/exit-observation.json)。没有停用、延长此轮时限，没有重试或继续派发。

| 项目 | PMP全许可LOAD | STORE |
| --- | --- | --- |
| 整项墙钟／退出码 | 7200.254秒／124，外层预算超时 | 未执行 |
| 最后完成的终态枚举计数 | 164条路径、11,045个类；只是已完成子集 | 未测 |
| 完整models/errors/timeout摘要 | 未产生；不能补填0。已确认外层timeout=true | 未测 |
| 二进制DAG／同次可读JSON缓存 | 未生成，大小与加载耗时无数据 | 未生成 |
| 现场／缓存完整类身份集合一致 | 未验证；完整现场目录也未落盘 | 未验证 |
| 缓存生成的初始corpus与完整judge | 未执行 | 未执行 |
| 约50 mutant小冒烟 | 未执行 | 未执行 |
| public-4090server缓存加载 | 未执行；仅先前目录／资源探测完成 | 未执行 |

[最后统计快照](inputs/final-partial-snapshots.json)保留原字段。`truncated_classes=10865` 是每类只取一个数值代表造成的类内截断，不能当作完整守卫类集合；`truncated_paths=0` 也不能说明整项已结束。254次合并拒绝不是254个模型错误；最终错误、遗漏与模型总数均无完整摘要。

源码确认：[exec.rs](../../../../.worktree/isla-cachefuzz-20261112/src/isarch/exec.rs) 的collector在终态调用枚举器（约2023行），`start_multi` 等待collector结束（约2735行），缓存写出在之后（约2820行）。我将现场类目录枚举也放进探索命令，因此本次墙钟包括该枚举成本；超时时尚未到缓存写出。不能由本结果断言纯符号执行本身必然需要两小时以上，也不能把无缓存归因于缓存格式不支持。

## 已知局限与下一步

- PMP全许可是用户批准的场景配置，不是CLI具体前态：64项cfg均0x1f、addr均全1。它不覆盖PMP配置变化／拒绝相关守卫类；符号PMP覆盖缺口明确保留。
- GPR、指令字段和satp根PPN仍符号化；satp只固定MODE=8。其他固定CSR、mstatus合法域、原PMA地图、设备和扩展边界见[配置审计](inputs/config-audit.md)。M/S/U场景也包含不实际走翻译的情况，不称整台机器全符号。
- 补充元数据在小夹具上足以保持枚举和认证一致，但真实IR的缓存恢复尚未验证。缓存judge认证恢复路径，不重新执行当前IR的clause；跨IR／配置／执行语义版本须另行复验，哈希仅作来源记录。
- 本轮未接emu，也未验证真实fuzz loop。远端仅做目录可写／空间探测，没有复制本轮缓存或启动远端计算任务。用户批准的独立目录保留不删；规则见[remote-run skill](../../../../.claude/skills/remote-run/SKILL.md)。

本轮已按超时停止条件结束，不再运行后续步骤。下一轮若继续，应先安排缓存写出与现场类枚举的先后关系，避免缓存写出等待完整终态枚举；再在相同IR／配置下取得独立的现场类目录、读回目录和完整认证证据。该流程调整本轮未实现、未测，不以换名或重新计时规避本次两小时预算。
