# 从缓存独立启动 fuzz：E-cfg实验

**用户指定E-cfg场景的双缓存与全部缓存验收已完成：LOAD582类、STORE584类的现场／缓存／judge身份一致，初始corpus全部认证，各50个mutant全部接纳并认证；public-4090server完成一次复用corpus的加载／认证，退出0且无新探索。** 本轮只验收用户指定的限定场景；两份缓存均保留来源场景的68条排除内容区错误，manifest为partial，不称完整Sv39覆盖。

## 场景与实现

配置原样复制自 `.worktree/isla-randfill-20261112/output/pathid-free-x1/sv39.toml`，IR按原run.py的ecfg4b来源；具体范围见[配置审计](inputs/config-audit-ecfg.md)、[来源](inputs/ecfg-source.json)、[来源命令](inputs/pathid-free-x1-run-reference.py)。satp固定0x8000000000080200、Supervisor和mstatus合法域、PMP全许可；GPR仍符号化。LOAD指令字0x0000b103、STORE指令字0x0020b023选择该形态。没有CLI具体前态、x1钉值或PPN偏好，不再运行全开配置。

T4／枚举4线程、qfaufbv、SMT5秒、class_cap=1／path_cap=4／stride1；每项探索外层7200秒硬限。冻结缓存程序没有randfill的samples-random-seed选项，首次仅参数解析退出1后省略该选项，未开始探索；记录保留 `runs/load-ecfg-cli-rejected/`。其余场景／IR／枚举上限按来源命令，fuzz-seed42。源程序590/592类不作为本轮计数或有效性门槛。

实现位于 `.worktree/isla-cachefuzz-20261112`，R9 dirty基线＋本次23文件未提交增量；没有改原集成树，没有合入randfill或testcase L2/L3。共享MergeEnumeration，缓存schema2补存pure_definitions范围，不从trace等式猜测或伪造LocalFrame。fuzz读缓存时省略 `--fuzz-corpus` 即生成class_cap=1初始corpus并完整judge；提供该选项则跳过生成，认证后复用。普通缓存读取也可导出/check。来源、补丁、版本、24项限定测试见[全开轮历史报告的实施部分](result-full-open.md)及[本次增量](inputs/cache-fuzz-increment.patch)。生产代码和冻结程序本次接续未再修改，未Git提交。

## 数据与验证

| 项目 | LOAD | STORE |
| --- | --- | --- |
| 探索整项墙钟 | 903.652秒，退出1，未超时 | 535.402秒，退出1，未超时 |
| 完成路径／已导出类 | 148／582 | 148／584 |
| bin数据＋manifest | 7.528 MiB | 7.559 MiB |
| JSON数据＋manifest | 72.088 MiB | 72.103 MiB |
| 来源错误／执行超时／SMT超时／未完成路径 | 68／0／0／0 | 68／0／0／0 |
| 现场／缓存／judge类身份 | 582／582／582，逐项相同 | 584／584／584，逐项相同 |
| 初始corpus judge | 582/582认证 | 584/584认证 |
| mutant小冒烟 | 50/50接纳、50/50认证，0耗尽 | 50/50接纳、50/50认证，0耗尽 |
| 读缓存验证整项墙钟／退出 | 3272.035秒／0 | 2384.947秒／0 |

两项各自的三份类集合 `(scenario_config_id,path_signature,guard_vector)` 完全相同，差集为空，见[LOAD核对](inputs/load-ecfg-class-comparison.json)与[STORE核对](inputs/store-ecfg-class-comparison.json)。完整judge认证接纳路径、规范守卫与后态，未靠文件哈希或二进制身份判定有效。

LOAD的缓存阶段至DTO恢复为1.293秒（JSON/bin交叉核对及DTO一致），初始corpus枚举2912.126秒、完整认证286.625秒，到loop内部阶段计时3204.349秒；50个mutant loop64.458秒。恢复后探索耗时0，未重新执行符号探索。首次启动包括生成和judge，不能用1.293秒代表完整启动；当前逐路径串行生成corpus比本次现场并行导出慢。此处只记录实测成本，不宣称全流程加速。具体阶段见 `runs/load-ecfg-cache/fuzz/path-cache-stages.jsonl` 与 `timing.json`。

STORE缓存阶段至DTO恢复1.175秒，初始corpus枚举2004.498秒、完整认证298.633秒，到loop内部计时2309.390秒，loop70.893秒。两项读缓存均保持探索耗时0。相关命令／日志／阶段见 `runs/{load,store}-ecfg-cache/`。

## 远端验证与证据

public-4090server通过scheduler显式command_task验证LOAD读缓存，独立目录为 `~/isla-runner/cache-fuzz-20261112/` 下scheduler attempt。当前复用尝试仅声明19份必要文件，包含程序及运行库、IR、E-cfg、枚举配置、LOAD双格式缓存、现场类目录、已认证的582份corpus及验证入口；不传STORE或原工作树。文件与输出保留不删，本机输出全在/data1。按项目[remote-run skill](../../../../.claude/skills/remote-run/SKILL.md)执行，不自写SSH脚本。

首次远端完整bootstrap重复了本机已完成的corpus生成，运行过长，已按不过度测试的约束主动取消：5464.637秒、退出143、非超时、退出已确认、预约归零，输入／日志／部分输出保留，不算PASS。随后使用同一缓存和已认证corpus，通过正式 `--fuzz-corpus` 入口完成一次完整的加载／认证：717.895秒，Isarch／验证包装器／调度任务均退出0；582类与现场身份一致、582份corpus完整judge通过、1个mutant接纳且认证，exploration_seconds=0。两者各T4时总并发≤8。包装器在派发复用尝试前已修正为成功CLI预期0；旧尝试未执行到最终判定，不能说实际发生退出2，见[修正与取消记录](inputs/remote-wrapper-review.md)。


远端成功job为 `14a3b3ad8b414d3a984b06b640b1a509`，attempt为 `e4a856dbe02a4b67a1cce0c353b4d3f5`；完整文件留在上述独立目录的 `scheduler/runtime/native/jobs/` 下。主控已退出、预约归零。两次远端尝试分别记录：一次冗余bootstrap主动取消，一次复用入口完整成功，不把取消计为PASS；没有重新探索。

[远端结果核对](inputs/remote-ecfg-assessment.json)、[原始调度结果](runs/remote-ecfg-scheduler-reuse/results.jsonl)、[已结束／预约释放](runs/remote-ecfg-scheduler-reuse/status.json)、[复用任务与输入清单](inputs/remote-ecfg-reuse-task.json)、[首次取消原始结果](runs/remote-ecfg-scheduler/results.jsonl)。

## 复现与交付入口

- 缓存：[LOAD manifest](load/manifest.json)、[STORE manifest](store/manifest.json)；同目录保留二进制与可读JSON，[文件大小明细](inputs/ecfg-cache-sizes.json)。
- 实际探索命令：[LOAD](runs/load-ecfg-explore/command.json)、[STORE](runs/store-ecfg-explore/command.json)；实际缓存生成corpus命令：[LOAD](runs/load-ecfg-cache/command.json)、[STORE](runs/store-ecfg-cache/command.json)。各目录保存stdout／stderr与真实退出状态，不用旧轮命令代替。
- 初始corpus：`runs/{load,store}-ecfg-cache/fuzz/initial-corpus.jsonl`；完整judge、类目录、mutant及分阶段耗时在同一fuzz目录。以后可用 `--fuzz-corpus` 复用并重新认证；该入口已在本次远端实际验证。
- [结构化最终汇总](inputs/ecfg-final-summary.json)同时保存两项完整计时、类集合对照、corpus认证、50个mutant统计和远端原始指标，`all_requested_cache_checks_passed=true`仅指上述限定场景的缓存检查，不改变来源partial标记。

## 已知局限

- 两份缓存为partial，仅验收148条已捕获路径及path_cap=4实际导出的582/584类；不推论未截断的全部守卫类覆盖。68条排除内容区错误在来源export中也存在；本轮执行／SMT超时、未完成路径为0，不能把partial改成整项探索PASS。
- satp、PMP、mstatus、当前特权级及指令形态按E-cfg固定；PMP配置变化／拒绝、其他根PPN／特权组合不在本轮覆盖范围。缓存judge验证恢复路径，不代替跨IR／配置语义版本复验。
- **PMP 符号化时枚举 7.5 小时仍未收敛，未产出缓存**；首轮71,891条部分代表和日志保留。随后PMP全许可但开放satp根PPN／GPR的LOAD也在7200.254秒超时（124），无缓存。全开方向未收敛，已依用户决定停止，不再重跑；两轮证据与未知最终计数见[历史未完成报告](result-full-open.md)。
- 上述探索预算包含终态枚举，缓存写出需等collector结束；不能仅由超时断言纯符号执行本身超过2h。首次缓存启动的串行corpus导出是已观察到的性能限制，本轮未优化。
- 本轮executor=model，没有接emu，没有新增硬件差异测试结论。
