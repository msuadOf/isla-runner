# 普通非对齐改动合入结果

**子模块已合入本地主线；父仓库合入及清理正在收尾，不 push。** Sail `isarch@bddb0d29`、Isla `isarch@8799be8e`。审查修复了逆序拆分提前翻译低地址、漏掉部分访存的问题；新严格 IR 下 32/32 样本完整 judge 和区域策略单测通过。T1 与采用新模型的超时攻坚须重新生成自身 IR；消融第一阶段继续冻结旧输入。既有 `No SMT model found` 未修。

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
