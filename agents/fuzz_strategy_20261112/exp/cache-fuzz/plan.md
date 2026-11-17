# 缓存独立启动 fuzz：实施计划

2026-11-12。任务依据 [brief.md](brief.md)，旧缓存实验与缓存 v2 结论分别保留，不继承其 PASS。

## 目标与范围

在 `.worktree/isla-cachefuzz-20261112` 的 Rust isarch 中，允许 fuzz 只有路径缓存时按现有 `class_cap=1` 策略生成并认证初始 corpus；提供 `--fuzz-corpus` 时复用已有 corpus。沿用 R9 集成版本，不合入 randfill 或 testcase 的 L2/L3。

热点为 `src/isarch/{exec,samples,resident,path_cache}.rs`、`src/isarch/fuzz/`、`isla-lib/src/executor/merge_enumeration.rs` 及并行枚举实现。先核对缓存 trace 能否恢复枚举所需帧信息，再抽取共用入口，禁止伪造执行帧。

## 工作边界与步骤

- 实现 agent：只写新 Isla 工作树；从集成树保留 dirty 生产源码与必要新 Rust 模块，保存来源清单；先红测试、实现、相关单测、格式化、release 构建和本轮差异审查。不再委派。
- 主 agent：负责场景配置、真实探索、缓存启动／类集合比较／judge／约 50 mutant、scheduler 远端加载，以及本目录报告和根状态同步。原树与他人改动保留。
- LOAD、STORE 各探索一次，串行执行，`-T 8`，枚举单线程；同一步连续 30 分钟无进展则停止并报告。输出均在 /data1，记录实际参数和阶段耗时。
- Sv39 通过 `[symbolic_registers.satp]` 仅固定 MODE=8，保留 ASID 与根 PPN 符号。不使用 CLI 具体前态、固定编码、GPR 地址或 PPN 偏好。
- 与现场同次导出的代表比较 `(scenario_config_id,path_signature,guard_vector)`，不以跨探索的不稳定求解顺序代替身份对照。
- 远端只用 scheduler 既有基础设施，目标 public-4090server；不写 SSH 脚本，不接 emu。

## 验证与未决问题

相关 TDD 和一次 LOAD／一次 STORE 真实验证即可，不做全 Clause 回归。完整探索与 partial 缓存、生成代表与 judge 认证分别记录。仍需核实：现行默认 CSR/PMP/PMA 域；缓存 pure_definitions 的来源与等价；全符号 Sv39 的实际路径规模；远端节点 owner 与资源准入。

## 远端目录例外（用户确认）

public-4090server 的 `/data1` 创建被拒绝，已通过 scheduler 固定 worker 探测，证据见 `inputs/remote-data1-probe.json`。用户随后明确允许远端使用 `~/isla-runner/cache-fuzz-20261112/` 下的独立目录存本次必要缓存、运行文件和输出；验证后保留，不删除。本机所有输出仍在 /data1。该确认替代 brief 在远端的目录限制，不改其余执行与资源边界。

## 在途修正

LOAD 启动时记录器误沿用旧 cache-v2 的7200秒整项外层时限；本轮 brief 只有30分钟无进展停止条件。为保留同次探索，已定向暂停仅属于本任务的 timeout 控制进程，isarch 不重启、不改参数继续运行；退出时通过 `/proc/PID/stat` 的真实等待状态留证后回收控制进程。详见 `runs/load-explore/outer-timeout-adjustment.json`。最终报告分别记录控制进程和 isarch 的退出状态，不能把主动回收控制进程的信号算作求解失败。后续任务不再施加这个额外整项时限。

## 现场对照的输出调整（不改程序与输入域）

LOAD已经在同次现场探索中启用完整代表输出，保持该进程运行，不重启。后续STORE现场不设置ISLA_EXPORT_SAMPLES，也不配置样本writer；仍保持Samples模式、class_cap=1，gen JSON保留完整guard_records/guard_classes/guard_assignment和每类一个数值解，照常捕获ResidentPath并写双格式缓存。现场完整类身份集合由这份目录构建；缓存启动侧才输出完整初始corpus并全部judge认证。这样避免STORE在现场和缓存读取两边重复具体化全部前后态，仍满足真实完整类集合对照；并非每路径只取一个类，也不缩小守卫类集合。LOAD与STORE现场命令成本不同，耗时报告须明确区分，不能据此比较两clause性能。

## 当前权威执行决定（用户2026-11-13确认，替代前述预算解释）

用户选择PMP全许可场景：停止符号PMP首轮，原输出保留为未收敛证据；当前采用 `inputs/sv39-pmp-open-proposed.toml`。仅新增PMP默认值，保持GPR、指令字段、satp根PPN符号化。此场景不覆盖PMP配置变化/拒绝相关类，不称为PMP全符号验收。

LOAD、STORE重新各探索一次，顺序执行，每项严格7200秒整项外限；GNU timeout在7200秒发TERM，最多30秒强制清理。任何探索超时立即停止本轮并写未完成报告，不继续等待、不启动后续探索/验证，也不放宽时限。30分钟无实际进展规则仍适用。两项现场都关闭完整样本writer，保留class_cap=1的完整守卫目录，缓存启动时再输出并认证全部初始corpus；这是输出安排，不改变输入域和类集合要求。

## 本轮收尾（2026-11-13，未完成）

PMP全许可LOAD在7200.254秒触及外层硬限，退出124，未产出缓存；最后已完成终态枚举子集164条路径、11,045个类。wrapper、isarch和记录器均已退出，按上述用户决定停止整轮，STORE及后续真实验证全部未执行。首轮符号PMP的部分输出、两轮命令与日志保留。实现及24项相关测试完成，不代表真实验收完成。

现场终态枚举在collector中进行，缓存写出等待其结束；本次墙钟包含枚举成本。若另行安排下一轮，先明确缓存写出与现场枚举的顺序；本轮不再调整或重跑。最终数据、未知项与PMP覆盖缺口见[result.md](result.md)。前述在途调整仅记录首轮历史，不再适用现行预算。

## E-cfg接续（用户2026-11-13新决定，替代全开方向）

不再探索全开satp根PPN配置。采用用户指定randfill工作树pathid-free-x1的原样Sv39 E-cfg与run.py所指ecfg4b IR；输入配置另存 `inputs/sv39-ecfg.toml`，来源命令另存 `inputs/pathid-free-x1-run-reference.py`。satp固定0x8000000000080200，Supervisor／mstatus合法域及PMP全许可默认值按原配置；GPR仍符号化。LOAD编码0x0000b103、STORE编码0x0020b023用于选择该指令形态，不使用CLI具体前态。

沿用export的qfaufbv、SMT5秒、随机数初值42、T4／枚举4线程、class_cap=1／path_cap=4／stride1。内部预算改为120m，外层严格7200秒；每项超时停止并报告。LOAD、STORE串行，各只探索一次，写双格式缓存并导出现场代表。随后用缓存独立生成初始corpus、完整judge、约50mutant模型执行，比较同一场景／path_cap范围内的完整类身份集合；不是未截断的全守卫类验收。远端仅传必要文件到用户批准的独立目录，走remote-run scheduler加载一次，保留文件。

本轮沿用已完成的缓存入口实现，不合并randfill或L2/L3，不重复构建／单测；若真实验证暴露本次实现问题再做必要修复。全开方向两轮未收敛的记录和证据保留为已知局限。

启动核对：冻结缓存程序没有randfill树的 `--samples-random-seed`，首次仅CLI解析退出1、未开始探索，证据保留 `runs/load-ecfg-cli-rejected/`。接续省略该randfill选项，不合并随机填值改动；场景／IR／class_cap／path_cap不变，fuzz loop仍用 `--fuzz-seed 42`。读缓存使用 `--path-cache-encoding bin`。

双缓存已在2h内落盘，均保留R9的68条排除内容区错误（来源export同样为partial）；不是新增错误或超时。缓存验证阶段允许本机T4和远端T4并行，总求解并发≤8。远端显式command_task声明18份必要文件（约298MB），仅LOAD；helper核对完整类身份、corpus认证、零探索时间和1个认证mutant。缓存来源partial导致isarch预期退出1，helper仅在全部检查通过后返回验证退出0，并同时报告真实isarch退出码和68条来源错误，不能把partial改成完整探索PASS。

远端验证收敛（2026-11-13）：远端首次完整bootstrap在约90分钟后仍重复本机已完成的corpus生成，超过必要验证范围。已通过scheduler定向取消该job，保留日志／部分输出，不算超时或PASS；确认退出和预约释放后，用同一缓存及本机已全量认证的582份corpus走正式 `--fuzz-corpus` 复用入口，完成一次远端加载／完整judge／1个认证mutant。场景、IR和缓存不变，不重做探索；仍使用scheduler和用户批准目录，保留全部文件。先前“不取消或重复加载”是本轮自定安排，现按用户不过度测试的约束调整；只有新尝试完整结果可签收。

## E-cfg最终收尾（2026-11-13，限定缓存检查完成）

LOAD／STORE各148路径、582／584类，探索903.652／535.402秒，两项均在2h内；来源68条排除区错误使manifest保持partial。三份类目录完全一致，初始corpus全部judge，各50/50mutant接纳并认证，缓存执行均退出0、无新探索。远端复用已认证corpus完成一次加载／完整judge／1个认证mutant，717.895秒、582类一致、退出0；主控退出、预约0，输入与输出保留。旧远端冗余生成尝试主动取消5464.637秒／143，不计超时或PASS。实现与24项测试证据不变，未提交Git、未接emu、未全Sv39验收。最终数据、性能限制、全开未收敛及所有证据入口见[result.md](result.md)。
