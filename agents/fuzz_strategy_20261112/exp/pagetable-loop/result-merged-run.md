# 合并首轮结果

## 结论

共同输入域下，64 类抽样的 LOAD 导出 6 个 corpus entry、STORE 导出 12 个。`domain_witness` 分别救回 2／9 类；LOAD 四臂均完整结束，STORE 只完整结束 B0。三小时总预算（20:50–23:50）到达时取消了 STORE/B1，STORE/B2/T 未启动，故不能比较 STORE 四臂。

LOAD 的 B1、B2、T 都由 `ablation-case lineage` 找到完整闭环；例如 B1 的 **0 → 6 → 162** 表示 mutant 6 入 corpus，随后被选作父并产生经认证、观察的 mutant 162。单一随机初值只报告数据，不比较反馈优劣。

## 导出与同类替代

所有实验为 T32，采用新半开共同输入域、8 字节整槽检查、`class_cap=1`／`path_cap=1`，抽样各 64 类。

| 子句 | original_ok | replaced | empty_in_domain | budget_exhausted | classes_total | corpus entries | 导出秒数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LOAD | 4 | 2 | 55 | 3 | 64 | 6 | 34.80 |
| STORE | 3 | 9 | 47 | 5 | 64 | 12 | 41.32 |

LOAD 的 sampling 阶段为 27.75 秒；STORE 的 scheduler 实际耗时为 43.91 秒。两个导出均自然成功。初始观察复用的实际耗时为 LOAD 77.18 秒、STORE 135.26 秒，分别复用 6／12 条缓存。

## 单臂结果

程序／scheduler 外限均为 1200／1260 秒，随机初值 314159，预算 200。独立新分歧取 `R_XS_001_first`；本轮完成摘要均未记录 R_XS_001，故独立新分歧为 0。lineage 的签名字段把该口径中的 `isla_cause` 写作 `nemu_cause`，下列“旧平台噪声”据 `nemu_cause∈{5,7} && xs_cause=0` 单列，不计为独立新分歧。

| 子句 | 臂 | 有效 mutant／尝试 | 留出签名 | corpus 新增 | 完整 | 独立新分歧 | 旧平台噪声 | lineage 代数；最长链 |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| LOAD | B0 | 200／200 | 28 | 0 | 是 | 0 | 4 | 1:200；`[6,0]`，无接纳项 |
| LOAD | B1 | 200／200 | 23 | 34 | 是 | 0 | 2 | 1:164, 2:36；`[162,6,0]` |
| LOAD | B2 | 200／200 | 26 | 2 | 是 | 0 | 8 | 1:160, 2:40；`[42,8,2]` |
| LOAD | T | 200／200 | 29 | 18 | 是 | 0 | 2 | 1:102, 2:88, 3:10；`[112,93,15,3]` |
| STORE | B0 | 200／200 | 47 | 0 | 是 | 0 | 33 | 1:200；`[12,0]`，无接纳项 |
| STORE | B1 | 170／192 | 32 | 32 | 否，预算时取消 | 0 | 57 | 1:160, 2:10；`[168,12,0]` |
| STORE | B2 | — | — | — | 未启动 | — | — | — |
| STORE | T | — | — | — | 未启动 | — | — | — |

STORE/B1 的部分结果只作截断记录，不和完整项目比较；其 22 条基础设施失败来自取消收尾。

## lineage 证据

- LOAD/B1：mutant **6**（`new_model_coverage`）由初始 entry 0 产生并入 corpus；mutant **162** 以 `parent_entry=6` 产生，守卫、后态、L1 均认证且主观察一致。
- LOAD/B2：mutant **8**（`new_mismatch`）入 corpus；mutant **42** 以其为父，链为 `42 → 8 → 2`。
- LOAD/T：mutant **6**（`new_perf_signature`）入 corpus；mutant **90** 以其为父，完整链为 `90 → 6 → 0`。最长已观测链为 `112 → 93 → 15 → 3`。
- STORE/B1（截断但已认证）：`168 → 12 → 0`；不作为完整 campaign 结论。

## 与 initobs 对照与异常

旧 initobs-long 使用冻结 64-entry corpus、三随机初值；本轮只用新导出的 6／12-entry corpus 和一个随机初值，因此只可对照运行形态：同样复用初始缓存、初始 emu 重放为 0、完整 LOAD 臂都完成 200 个有效 mutant，不可做反馈优劣推断。

首次 r1/r2 导出因远端加载 Z3 4.8.12 失败；改为官方 Z3 5.4 后恢复。r3 曾因无限 `path_cap` 在 120 秒超时，故本轮固定 `path_cap=1`。preston 的 r3 退出码 124 且已确认执行，却被 daemon 长留为 `running`；r4 因此取消，STORE r5 以相同冻结输入改放 4090 成功。没有重启 daemon、删除队列文件或修改 scheduler。

三小时预算到达后，STORE/B1（实际 994.93 秒）被取消，STORE/B2/T 未启动；这是本轮未完成项。归档、任务定义与导出输入均在 `raw/merged-run/`。
