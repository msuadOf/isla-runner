# 离线分析：每次 Z3 查询前精简约束项（相关性切片）是否有用

只读 + 离线：不改仓库文件、不跑 isarch、不提交 scheduler。只用本机单线程 z3，总 CPU ≤4 线程。临时脚本放 /tmp/claude-1005/-data1-baiyifan-workplace-isla-runner/cfc038e5-351c-4076-90fd-16e275549fa3/scratchpad/slicing/ ，最终报告写到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/slicing-offline-result.md。

## 背景（已核实）
- 主 solver 是增量的，每次查询都带着全部累积断言。现有 isla-lib/src/smt/dependencies.rs 的 smt_for_inputs 只在"辅助求解"里删无关 define，仍保留全部断言；主查询路径没有按断言相关性切片。
- 之前离线结论：循环内查询随轮数变慢，来自累积前提（共享 addr 耦合），不是目标表达式变大；每轮前提 +4 项。
- 另一位评审做过一个小测：把 dump 前提里"前序各轮"的合取项直接去掉，92 份 dump 耗时持平但全是 SAT。直接丢项对 UNSAT 查询不安全，所以不能当作切片结论。
- 严格正确的切片：把"路径条件 ∧ 目标"按变量共享做连通分量（需把 define-const 展开到依赖变量），只保留与目标所在连通分量相交的断言。其余分量变量互不相交，且路径条件已知可满足，所以对 SAT/UNSAT 结果都保持等价。

## 要回答
1. 在已有 dump（iter/offline-replay/ 与 iter/raw 里第 2/4/6/8 轮及晚轮 dump，需包含 UNSAT 与 SAT 两类若有）上，目标所在连通分量占全部断言的比例是多少？随轮号怎么变？（若接近 100%，则切片无用，因为 addr 耦合把前序各轮都连上了。）
2. 在能切出更小分量的 dump 上，z3 用切片后公式 vs 原公式：结果是否一致（必须一致），耗时差多少？每次 `-T:20 smt.threads=1`，命令形态沿用 offline-replay。
3. 用"变量共享 + 展开 define-const"和"仅按断言文本引用符号"两种口径各算一次，看差别。
4. 估算在线实现代价：每次查询做一遍连通分量（并查集，增量维护）是否会比省下的 Z3 时间贵；增量 solver 复用（学到的子句）是否会因为切片而丢失——参考之前"每轮重新起 solver 无改善"的记录（iter/result.md 约 923 行）。
5. 结论：值不值得做在线原型？如果值得，给最小原型与停止判据；如果不值得，说清楚为什么（用数据）。

## 规则
中文，先结论后数据，区分实测/推断；每个小测写明命令、输入、输出数字；不要过度分析；不用 workaround；不删文件；不留脱离进程。
