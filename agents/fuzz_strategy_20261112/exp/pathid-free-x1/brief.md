# 任务：查清并修复"x1 完全符号时 corpus 重新认证因路径编号不一致退出"

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。只在 `.worktree/isla-randfill-20261112` 里改（上一个变异器简化任务已结束，该树现已空闲）；不动主工作区、其他 `.worktree/`、scheduler/、emu。不做 git 写操作。不过度测试：相关单测 + 一次真实复现与修复后验证即可。同一步 30 分钟无进展停下写报告。

## 问题
上一任务（`agents/fuzz_strategy_20261112/exp/mutator-simplify/result.md`，也见该树 `output/mutator-simplify/`）里：Sv39 LOAD、x1 完全符号（无任何 `--prestate`、不钉 x1）的场景，导出 class_cap=1 的 corpus 后，fuzz 在 corpus 重新认证阶段因"路径编号不一致"退出，没进入变异；因此只能把 x1 限制在同一虚拟页 512 个对齐地址的小范围里做冒烟。完全符号 x1（以及去掉 `--prestate` 的全符号前态）是后续所有实验的前提，必须解决。

## 要做
1. **复现**：用该树 release `isarch`，沿 `output/mutator-simplify/` 里的命令与场景（去掉 x1 的 pin_mask/pin_value，保持无 `--prestate`），导出 corpus，再进 fuzz，复现退出，保存完整命令、报错、涉及的类/路径签名。
2. **定位根因**：是哪个"路径编号"（`path_signature`、符号变量编号 `next_var`、检查点重放后的编号、`class_id`、还是 DAG 守卫坐标），在什么两处比较时不一致；为什么 x1 钉死时一致、完全符号时不一致（例如枚举/随机填值/并行导致符号声明顺序不同，或检查点重放时符号编号偏移）。读 `src/isarch/fuzz/{corpus,classifier,mod}.rs`、`src/isarch/resident.rs`、`isla-lib/src/executor/` 里导出与重放路径身份的代码。
3. **修复**：从根因修，**不要放宽或绕过路径身份检查**；若是编号来源不稳定（如依赖线程调度/并行顺序），让它确定且与重放一致。先写失败测试再修。
4. **验证**：x1 完全符号（无 `--prestate`）的 Sv39 LOAD：corpus 重新认证全部通过，再跑 ~50 个 mutant（A/B 各半）全部 judge 认证命中目标类；同样对 STORE 做一次（若成本低）。记录修复前后对比。
5. 在 `agents/fuzz_strategy_20261112/exp/pathid-free-x1/result.md` 写 ①一句话结论 ②根因 ③修复 ④数据 ⑤风险/未测。最终回复 ≤ 10 行。
