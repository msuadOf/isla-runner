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
