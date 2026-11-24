# LOAD／STORE 的 `empty_in_domain` 调查

**物理地址域解释不了这批空类的数量。** 在原来的 64 类抽样上，去掉允许区间、保留区间和整槽检查后，LOAD 仍有 55 个 `empty_in_domain`，STORE 仍有 47 个。该状态表示 Z3 判定路径约束、守卫类和共同输入域的交集为 UNSAT。现有产物可以按原见证的终态统计这些类，但不足以逐类确定是哪条输入约束造成冲突。

## 已验证的地址域对照

| 子句 | 配置 | original_ok | replaced | empty_in_domain | budget_exhausted | 总类数 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LOAD | 旧域 | 5 | 1 | 55 | 3 | 64 |
| LOAD | 九段 PMA 宽域 | 5 | 1 | 55 | 3 | 64 |
| LOAD | 移除物理地址限制 | 5 | 1 | 55 | 3 | 64 |
| STORE | 旧域 | 3 | 8 | 47 | 6 | 64 |
| STORE | 九段 PMA 宽域 | 3 | 8 | 47 | 6 | 64 |
| STORE | 移除物理地址限制 | 3 | 9 | 47 | 5 | 64 |

复用 `raw/domain-width/` 的旧域任务定义、IR、场景、schema-3 JSON 路径缓存和已用于该批任务的 `fuzz/main@b73f8539` 二进制 `.worktree/target-fuzz-witness-20261119/release/isarch`，使用打包的官方 Z3 5.4。两项均为 `export-corpus`、T32、`class_cap=1`、`path_cap=1`、程序限时 120 秒／scheduler 外限 150 秒。只在新任务配置里清空 `allowed_ranges`、`reserved_ranges` 并关闭 `check_whole_slot`，保留 CSR、特权级、指令宽度、虚拟地址对齐和 testcase 构造检查。任务复用 `t2` 的 4090 优先顺序，LOAD 分到 4090，STORE 分到 preston。两项均返回 0，执行结束已确认，日志和导出文件均已取回。达到本轮对照目标后收尾。 [旧域与宽域结果](result-store-and-domain.md) · [队列定义](raw/empty-in-domain/jobs.json)

| 子句 | scheduler job | 已取回的证据 |
| --- | --- | --- |
| LOAD | `852dbfdfa6d94ae6847ad309750ce7a9` | [日志、守卫与见证](raw/empty-in-domain/fetched/no-address-load/) |
| STORE | `c2084cb333264c81afbd260489809057` | [日志、守卫与见证](raw/empty-in-domain/fetched/no-address-store/) |

这证明取消物理地址过滤也无法降低本轮的空类总数。STORE 的替代见证从 8 个增至 9 个，说明地址过滤仍可能影响已有域内解的类能否在预算内找到可构造见证。本轮确认到计数层面，未逐项签收各配置的守卫类身份相同。

## `empty_in_domain` 的判定

1. `classifier.rs` 按缓存顺序抽取路径，`sampling.rs` 对每条抽中路径枚举一个守卫类。`merge_enumeration.rs` 用每个守卫的父分支活动条件和该类的布尔赋值构造类条件。原见证已经在该路径和守卫类上求得。
2. 原见证违反共同输入域或构造检查时，`generation.rs::replace_witness` 从该路径的求解器 checkpoint 重建求解器，断言类条件，再用共同输入域做一次可满足性检查。求解变量包括指令字段、前态寄存器、内存和执行中的符号值。地址区间约束作用于活动内存事件的物理地址表达式，`aligned` 则检查 `x[rs1] + sign_extend(imm)` 的虚拟地址。域同时要求 `satp.MODE ∈ {8,9}`、`menvcfg.bits = 0`、`mstatus.bits & 0x0000040000020000 = 0`、U／S 态及合法访存宽度，LOAD 另外排除 8 字节无符号形式。
3. 首次交集查询返回 UNSAT 才记 `empty_in_domain`。此时尚未排除原见证，也未加入 testcase 构造检查。超时、资源耗尽或 unknown 记为 `budget_exhausted`。交集为 SAT 后，若替代取点仍未找到可构造见证，也记为 `budget_exhausted`。上述实现可在 Isla 的 `fuzz/main@b73f8539` 查看。 [任务与二进制来源](brief-run-store-and-domain.md)

## 原见证的终态分布

下表按旧域 `domain-witness.jsonl` 中标为 `empty_in_domain` 的原见证计数。代表项给出路径签名，类号均为 0。前态值是这次求解取得的具体值，不能单凭它断定整类都要求该值。

| 原见证终态 | LOAD | STORE | 代表路径与观察 | 是否预期排除 |
| --- | ---: | ---: | --- | --- |
| 页故障 | 25 | 16 | LOAD `9401500773423096760` 的 `satp.MODE=10`，虚拟地址为 `0xfffffffffffff800` | 共同域允许域内页故障。该类的具体冲突待证 |
| 访问故障 | 13 | 17 | STORE `8239829213504556336` 的原前态为 M 态，虚拟地址为 `0x020000c8`，无导出的前态内存字节 | M 态在当前域外。访问故障本身可以是目标用例 |
| 指令成功退休 | 10 | 9 | LOAD `1278741573724479727` 的 `satp.MODE=0`，虚拟地址为 `0x800afffc` | Bare 在当前域外。成功退休本身可以是目标用例 |
| Sail 内部异常 | 7 | 5 | LOAD `11914146067168742` 的原前态为 `VirtualUser`，报告为 hypervisor 相关内部异常。该路径的记录包含 `satpMode_of_bits`、`pmaCheck` 和 `phys_access_check` 的分支 | 当前 U／S 差分测试范围内，模型内部异常应排除 |
| 合计 | 55 | 47 | | |

每项导出的 `initial-corpus-enumeration.json` 给出守卫符号、父分支、布尔赋值和 Sail 位置。它没有给出符号定义及完整 checkpoint 断言。原见证给出可观察的具体值，无法证明全类的可取地址范围或 CSR 取值。因此，上表是可核实的**终态分布**。按 `satp`、`mstatus`、`menvcfg`、特权级、宽度、对齐或这些约束的组合统计互斥原因，仍缺逐类求解证据。也无法据此断定某个访问故障类必须访问哪段 MMIO 或保留区。 [原始见证与守卫导出](raw/domain-width/fetched/)

## 结论与建议

- 对已查询的缓存路径模型和共同域，UNSAT 就是域内不可达。原见证证明这些类在模型中有域外实例。本轮没有发现把 unknown 或构造失败误报成空类的证据。路径模型是否准确表达所有硬件行为，仍是独立问题。
- 如果目标是现有的 U／S、Sv39／Sv48、自然对齐页表闭环，排除与这些条件冲突的类符合预期。页故障和访问故障都可能在该域内出现，应保留能找到域内见证的故障类。
- 保留现有共同域。若以后需要扩展 fault 覆盖，先选一类并逐条放开模式、特权级、CSR 或对齐约束，在同一守卫赋值下确认出现 SAT，再用 judge 和对应平台重放确认。确有设备区访问需求的类可用独立的 fault 输入域验证，并核对触发地址和 testcase 的初始化地址。现有结果不支持把 `reserved_ranges` 整体加入共同域。

本轮只有两项已完成的 scheduler 任务。未改 Isla 源码、scheduler 或冻结域，未提交 Git。
