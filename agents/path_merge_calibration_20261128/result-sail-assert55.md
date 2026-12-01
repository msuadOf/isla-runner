# 七项向量 clause 的 Sail 断言调查

## 结论

七项首报断言均属 **第 1 类，可达的 Sail 错误叶**。即使 `vill=0`，且 `vtype`、`vl` 均符合香山全符号配置，这些断言也可触发。分段访存和 BF16 的断言先于非法指令检查。`VVTYPE` 的断言来自 `vrgatherei16.vv` 对 `vs1` 的一次额外读取。没有依据修改生产 TOML 的前态域。

| clause | 分类 | 触发条件 |
| --- | --- | --- |
| `VLSEGTYPE` | 第 1 类 | 单位步长 load 的 `EMUL_pow` 超出 `[-3,3]` |
| `VLSEGFFTYPE` | 第 1 类 | fault-only-first load 的 `EMUL_pow` 超出 `[-3,3]` |
| `VSSEGTYPE` | 第 1 类 | 单位步长 store 的 `EMUL_pow` 超出 `[-3,3]` |
| `VLSSEGTYPE` | 第 1 类 | 固定步长 load 的 `EMUL_pow` 超出 `[-3,3]` |
| `VSSSEGTYPE` | 第 1 类 | 固定步长 store 的 `EMUL_pow` 超出 `[-3,3]` |
| `VFWMACCBF16_VF` | 第 1 类 | `e16,m8` 令 widening 目的组的 `LMUL_pow` 为 4 |
| `VVTYPE` | 第 1 类 | `vrgatherei16.vv` 的 `vs1=v30` 按索引 EMUL 合法，按数据 LMUL 读取则超过 `v31` |

原 120 秒筛查的七项均以 124 到限退出，并发布已认证的部分路径缓存。筛查脚本把错误叶计数放在到限判定之前，七项因此报为“出错”。旧批次的结果能确认错误叶已交付。整条 clause 的正常路径是否走完，需要看未完成任务计数和缓存终止状态。

## 收尾（Claude，2026-12-01）

Codex 在写证据节时被内容过滤误报打断两次。最后一条消息写明，旧批次的七份 manifest 都记录了已认证的错误叶：

- **正常终态**：其中四项已有正常终态；三项分段 load（`VLSEGTYPE`、`VLSEGFFTYPE`、`VLSSEGTYPE`）在 120 秒内还没交付正常终态。
- **对 Isla 的结论**：无缺陷，不改配置、不改模型。
- **筛查口径**：要改。错误叶是 clause 的合法终态，不能算作"出错"。"出错"只留给执行错误、panic 和保护终止。按这个口径，这七项应按是否到限、是否有未完成路径归类。
- **三项分段 load 未完成**：它们的 `process_vlseg`／`process_vlsseg`／`process_vlsegff` 循环在 `loop-domain50` 的 30 个站点里，由该任务一并推进。
