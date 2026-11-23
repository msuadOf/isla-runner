# 简报：样本缺前态寄存器时不拒收（把"缺失 = 无约束"落成代码）

读 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-sample.md`（已完成的只读调查，结论与行号以它为准）。

## 目标
`--check-samples` 遇到样本缺少某个前态寄存器（如 `mip`）时不再报 `缺少前态寄存器`，而是视为该寄存器无约束，由路径约束的求解模型选值，完整见证里输出该值。保持 Isla 通用：不硬编码寄存器名，不补固定 0/随机值。

## 工作区
`.worktree/isla-sample-missing-pre-20261122`（分支 `fix/sample-missing-pre-20261122`，起点 isla 当前 HEAD；这是 isla 子仓库的 worktree，路径内即 isla 根）。只在这里改；git 写操作由 Claude 做。

## 实现
1. 删除 `isla-lib/src/executor/samples.rs` 约 965–972 行（judge 输出前的 `path.pre.keys()` 完整键集预检）和约 527–540 行 `SamplePath::judge` 内同一检查（以当前文件为准，行号可能偏移）。
2. 保持 `SamplePath::bind`（约 428–485）只约束样例明确给出的寄存器；确认 `concretize_judged`/`materialize` 的 `set_complete_model(true)` 路径会为缺失寄存器输出模型值。
3. 其余调用方若依赖该报错，逐一核对（grep `缺少前态寄存器`）。

## 测试（TDD，先写）
- 把 `samples.rs:1263-1286` 现有"缺键应报错"测试改为：缺键时 bind 成功，完整见证里含该寄存器的具体值，且该值满足路径约束（构造一个路径约束限定该寄存器取值范围的小用例，断言值落在范围内）。
- 再加一个"样例显式给出的寄存器仍被约束、与路径冲突时判不接纳"的用例，确认没有放松已有语义。
- `cargo fmt`；只跑 `cargo test -p isla-lib samples` 相关测试，不跑全量。

## 验证
用 release 构建后，对 `.worktree/isla-long11-20261121/artifacts/B-retry/judge/` 的输入和缓存重跑 `--check-samples`（命令参考同目录 `argv.txt`/`raw.log` 里的读回命令，改用新二进制），记录 judged.jsonl 行数、接纳/不一致数。先短预算（不超过 10 分钟外限），提交走 scheduler（节点固定 `public-Super-Server`，不要派 4090），Codex 在本回合轮询结果；不得用 nohup、setsid、&。

## 规则
中文；输出放数据盘；不删文件；不算哈希；不过度测试；单步 30 分钟无进展停下写明卡点；汇报先结论后例子，结果写入 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-mip-fix.md`。
