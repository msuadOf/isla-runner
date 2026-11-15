# 普通非对齐改动合入结果

**已全部合入本地主线并清理指定工作树，不 push。** 父仓库合入提交 `master@1451b51b`、Sail `isarch@bddb0d29`、Isla `isarch@8799be8e`；本报告后续提交仅补收尾记录。审查修复了逆序拆分提前翻译低地址、漏掉部分访存的问题；新严格 IR 下 32/32 样本完整 judge 和区域策略单测通过。T1 与采用新模型的超时攻坚须重新生成自身 IR；消融第一阶段继续冻结旧输入。既有 `No SMT model found` 未修。

## 审查范围与修复

只审查 Sail `12ce9bba..1c44b505`、Isla `56bae3f2..83b66fd8` 和本轮修复。Sail／Isla 主线均未在任务起点后前进；父 master 从 `30f1c50e` 前进到 `870c8b7d`，在独立合入树合并原父提交 `775031d4`。唯一文本冲突在 STATUS 末尾，保留主线 scheduler／超时攻坚条目，再加入本任务结果。

候选在拆分循环外先翻译原始低地址。开启 `order_decreasing` 时，`STORE 0x7fffffff`、宽度 2 原应先写高地址 DRAM，再在低地址设备区报 7；候选提前报错，漏掉部分写入。新夹具在旧候选上 LOAD／STORE 均未记录高地址访问，回归判据为失败。修复 `517a3d1c` 删除提前翻译，各部分按原顺序翻译和检查，普通访问仍携带整条访问的非对齐标志；纯拆分计算不发生访存，区域策略在各部分读写之前生效。此修订替代原交付中“拆分前先翻译并复用”的实现描述。

LR／SC 保留原来的循环内 `translateAddr` 时机、提前对齐检查和 reservation／权限逻辑；SC 已知标准缺口仍未修复。AMO、取指、CBO 的调用接口不变，`translateAddr` 返回的仍是原物理地址与扩展遍历状态。PPN 在 Sv32 为 22 位，其余支持模式为 44 位，具名结构零扩展后按原模式截回，不改变地址位。PBMT 来自原有合法性与权限检查后的页表叶／TLB，Bare 为 00。

Isla 增量只含测试夹具、Cargo example 登记和全符号配置注释；没有在通用执行器加入 RISC-V 特例，TOML 配置值不变。关闭全局非对齐时，原来的提前对齐错误仍优先；默认 PBMT=00 的 DRAM 继续使用既有区域策略。

## 本轮验收

- 严格 IR：`-D SYMBOLIC --strict-var --strict-bitvector --strict-exponentials --require-version 0.20.1 --all-modules`，退出 0，110.904 秒，164 份 Sail／project 输入与 `517a3d1c` 逐文件一致；合入的 `bddb0d29` 与其文件树一致。
- 原场景新模型复验：DRAM、设备区、Sv39 PBMT=NC／IO 的页表遍历与 TLB 命中、PBMT=00 对照，30/30 样本完整 judge 通过；策略单测通过。
- 新逆序回归：旧候选 LOAD／STORE 均失败；修复后两份新样本完整 judge 通过，STORE 确认先写高地址字节 0x22，再报设备区异常。
- `cargo fmt --all -- --check` 与子模块 `git diff --check` 通过。只复用已有 release rlib 编译测试夹具，没有重编译生产 isarch、没有全库回归。
- scheduler 本轮 20 请求均已退出。首两个请求缺本机输入退出 2，补齐后各重排一次，不算功能通过；其余包括预期 RED 的包装结果须以证据内判据为准。

[生成、judge、预期失败和请求收尾证据](misalign-merge-evidence/README.md)。原始实施的 30/30 只署旧候选；本轮在修复模型上重新生成并验收，不把旧 PASS 转署新版本。

## IR 与其他议题

新主线适配 IR 独立放在 `output/misalign-merge-20261115/ir-merge/generated/rv64d.ir`，不替换 `isla/rv64d.ir`、T1 CURRENT 或任何冻结实验输入。严格生成参数、源码逐文件对照及结果见本目录 `misalign-merge-evidence/`。使用主线执行普通访存时，应显式选择这一来源一致的 IR，或从新 Sail 提交重新生成。

| 使用方 | 后续处理 |
| --- | --- |
| T1（Claude 调度） | 按新 Sail 重新生成自身严格 IR，再用于新的全符号访存运行；旧轮次保留原来源，不能记为已覆盖本次非对齐策略。 |
| 超时攻坚（现有 Codex 会话） | 本轮不改 `.worktree/isla-timeout-20261115`。冻结旧模型的诊断可继续保留；采用本次语义后须更新自身模型／IR并复验，不能把旧性能直接转署新模型。 |
| 消融（现有会话） | 第一阶段按原方案保留 3c 缓存且关闭非对齐，无需中途替换；要比较新主线或开启非对齐时，重新生成 IR／DAG，并用新模型 judge 旧 corpus。不能仅因版本或哈希变化宣告 corpus 整体无效。 |
| 原子分支 | 本轮不合、不改；以后整合时单独处理共享访存文件差异并重生成 IR。 |

全符号 `list-instructions` 的 `No SMT model found` 保留为既有问题，本轮不修、不把旧失败当新启动通过。完整全符号长探索、硬件差分、跨页／PMP 多错误优先级、Sv32／Sv48／Sv57 动态执行仍未验收；逆序新增验证限 Bare 的设备／DRAM 边界。

## scheduler 命令路径修订

经用户本轮明确授权，仅将 `agents/fuzz_strategy_20261112/exp/ablation/raw/scheduler-repro-inputs/task-r2.json` 中唯一的 `"systemd-run"` 替换为 `"/usr/bin/systemd-run"`。替换前后逐字节反向核对相等，其余一字不动。原因是共享 driver 对整个队列校验，消融任务的相对命令触发“通用命令使用绝对路径或 ~/ 路径”，连带阻止本轮回归派发。该运行文件不并入本轮 Git 提交。

## 合入与清理

| 仓库 | 本地合入提交 | 本轮修复提交 |
| --- | --- | --- |
| Sail-RISC-V `isarch` | `bddb0d29a3f8f0f01a97903c00b0bf53627ae966` | `517a3d1cef52ef016265f800ad2fc991c3e5756b` |
| Isla `isarch` | `8799be8ece5e333dfd6202c15ffff279f9b1f0f5` | `6a6f22b3` |
| 父仓库 `master` | `1451b51b8a7513ac237537a200ab832494f9840f` | 本报告的后续提交只补收尾文档 |

三个合入均保留原任务提交历史；新提交沿用用户 Git 身份 `msuad <1445617868@qq.com>`，末尾包含要求的 `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`。没有 fetch 或 push；子模块新提交目前仅在本地，未来发布父仓库前仍须先让子模块提交可从各自记录 remote 获取。

父仓库在独立合入树解决冲突并形成真实双亲合并提交，再逐文件同步 master 的工作区和暂存区；未把主树既有 staged 内容夹入提交。所有本轮合入范围外的暂存条目已核对 mode 与 blob 完全相同；共享文档保留原有未提交文字，只增加本轮结果，STATUS 的本任务候选条目更新为当前状态。

清理前用 scheduler 原有队列锁和原子写入，仅移除本任务 42 个原实施请求及本轮 20 个请求，全部已结束或确认取消；其余 44 个队列条目逐项保持原样。`queue.json` 不再引用待删工作树。本任务历史状态和日志继续保留，没有取消他人任务或停止共享 daemon。见[队列清理记录](misalign-merge-evidence/queue-cleanup.json)。

`.worktree/misalign-20261115` 及三个仓库的 `feat/misalign-20261115` 分支均已删除。先清理两个已合入、干净的子工作树；父工作树只剩已移除子目录的两个 gitlink 删除标记，核对无独有未提交文件后使用 worktree 的强制删除完成。原实施约 1 GiB 原始输出直接移到 `output/misalign-merge-20261115/implementation/`，没有复制或提交二进制／IR。原实施报告中的工作树输出路径属于历史路径，现在从这一保留目录读取；本轮 IR 仍在上文独立生成目录。

原子分支三仓 HEAD 与超时攻坚 HEAD 已核对保持起始值；其他工作树、T1 目录和运行输入未修改。用户额外授权的消融命令路径修订是本轮唯一跨议题文件改动，内容和原因见上节。没有本轮遗留进程，未重跑无关长实验。
