# X4：corpus / mutant 取值质量与刀锋对离线审计

## ① 一句话结论

审计进行中；尚无质量或刀锋对可解率结论。已读共同规则，本轮 emu 启动 0 次，禁止构建及长时间 isarch 探索。

## ② 做了什么

- 2026-11-12：读取 `../common.md`、根仓入口、术语与表达规则，核对未提交状态。
- 只写本目录；不访问 `.worktree/`。复用 `raw/inventory.json` 前先核对其结构与来源。
- 后续依次记录文件清单、质量统计、子编码覆盖、DAG 求解可行性。

## ③ 数据表

未完成。每一步完成立即更新。

## ④ 例子

待抽取。

## ⑤ 失败／未测／风险

- 本轮不运行 emu；现有输入的当前模型接纳性未重新验证，离线统计不构成 judge / 回放 PASS。
- 现有未提交修改保持原样。

## ⑥ 对相关点子的判断

主动补取值／目标后态求解：证据待统计。

### 阶段 1：文件盘点完成

- 对指定三个目录递归只读盘点，主动排除 `.worktree`：57 个 JSON/JSONL/SMT2/TOML 文件，合计 3,339,055 字节。清单为 `raw/inventory-current.json`。
- 实际 corpus 只有 `difftest-xiangshan/smoke/isarch-fuzz/corpus.jsonl`：20 条，全部 Sv39 STORE。原 README 说明来自 `a8b610dd` 的 smoke 导出；`export.toml` 为 `class_cap=1`。
- 没有找到 mutant、`dag-manifest.json`、`dag/path-*.json` 或 `path-index.json`。step5–8 报告保存了历史统计和接口描述，其引用的输出目录未在本次可读范围保留。
- 保留的 `paths/path-01.smt2` 等 10 份是 PTE 检查函数的简化公式，不是 Sv39 LOAD 完整路径。
- 系统 `python3` 无 z3 模块。先核对现有导出能力；缺数据时不重新探索，也不以手写公式冒充刀锋对实测。

### 本轮恢复：备份盘点完成

共同规则新增只读许可后，已读取指定历史备份；前述“未保留输出”仅适用于上次未获许可的范围，本轮不再适用。完整清单见 `raw/inventory-backup.json`，共 83559 份 JSON/JSONL/SMT2/TOML 文件，18323582957 字节（只读盘点，未整份复制）。开始统计和格式核查；未运行 emu。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv39-load，corpus=1359，mutant=1000，形态 A=498；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv39-store，corpus=609，mutant=1000，形态 A=478；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv48-load，corpus=2074，mutant=1000，形态 A=478；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv48-store，corpus=958，mutant=1000，形态 A=483；详细计数见 `raw/quality.json`。

### 步骤 2：四场景取值统计完成

命令：`PYTHONDONTWRITEBYTECODE=1 python3 audit.py > raw/audit.log 2>&1`。计数见 `raw/quality.json`，形态 A 实际前态差异见 `raw/*-A-fields.json`。耗时 10.535 秒。

| 场景 | corpus / mutant | 正常完成 corpus / mutant | 正常 LOAD rd=0 corpus / mutant | STORE 源数据=0 corpus / mutant |
| --- | ---: | ---: | --- | --- |
| sv39-load | 1359 / 1000 | 270 / 99 | 30/270 / 6/99 | 不适用 |
| sv39-store | 609 / 1000 | 54 / 76 | 不适用 | 609/609 / 984/1000 |
| sv48-load | 2074 / 1000 | 420 / 305 | 90/420 / 22/305 | 不适用 |
| sv48-store | 958 / 1000 | 84 / 85 | 不适用 | 958/958 / 989/1000 |

初步判断：STORE 数据取值偏零严重，值得主动补值；LOAD 不能仅凭全部 rd 为零的比例下结论，多数为异常后 rd 未写。全部 5000 条 corpus 与 4000 个 mutant 经既有标准分页解码器离线解码，与样本结果相符；这不是本轮 Isla judge 或硬件回放 PASS。

- DAG 求解准备遇到并已修正的脚本问题：首轮绑定后态时尚未递归处理 RTLB 向量，断言中止，未产生求解结果。补齐保类型向量／列表递归绑定，不改源 DAG。失败原件见 `raw/blade-first-failure.log`。

### 步骤 4：DAG 单比特输入对实测完成

`python3 blade.py > raw/blade.log 2>&1` 完成 20 类，SAT 20 类；来源为真实 Sv39 LOAD DAG，原定义顺序保留，补枚举声明后使用 Z3 CLI。每对所有前态寄存器相同，整张内存只在叶 PTE 的 V 位相差 1；去掉该变化后正常／异常联合约束应为 UNSAT。逐次耗时与公式见 `raw/blade.json`、`raw/blade/`。本轮未运行 Isla judge 或 emu。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv39-load，corpus=1359，mutant=1000，形态 A=498；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv39-store，corpus=609，mutant=1000，形态 A=478；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv48-load，corpus=2074，mutant=1000，形态 A=478；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv48-store，corpus=958，mutant=1000，形态 A=483；详细计数见 `raw/quality.json`。

### 步骤 3：子编码可观测范围核查完成

命令：`PYTHONDONTWRITEBYTECODE=1 python3 catalog.py`。主统计 5000 个 corpus entry 对应 5000 个不同守卫类，每类恰好一条；LOAD 固定 `0x0000b103`，STORE 固定 `0x0020b023`。向量 nf/eew、AMO aq/rl、FP rm 不在这批输入中，无法给出各类可达子编码总数或漏项比例；分页 count 不回答这些字段。证据见 `raw/subencoding.json`、`raw/export-sets.json`，语义约定见根仓 `isla/agents/path_merge_call_support/enumeration.md`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv39-load，corpus=1359，mutant=1000，形态 A=498；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv39-store，corpus=609，mutant=1000，形态 A=478；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv48-load，corpus=2074，mutant=1000，形态 A=478；详细计数见 `raw/quality.json`。

- 步骤 2 阶段更新：`python3 audit.py` 已完成 sv48-store，corpus=958，mutant=1000，形态 A=483；详细计数见 `raw/quality.json`。
