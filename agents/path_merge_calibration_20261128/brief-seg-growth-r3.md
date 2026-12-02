# 简报：后续分段增长第三轮（R10）（astra high，2026-12-03）

- **工作树**：`/data2/baiyifan/workplace/isla-runner/.worktree/isla-seg-growth-r3-20261203`，分支 `perf/seg-growth-r3-20261203`，基于 isarch `dff5b8c7`（已建好）。
- **公共规则**：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`，必须遵守。尤其：构建产物、临时文件、日志一律放本工作树内（`CARGO_TARGET_DIR=<工作树>/target TMPDIR=<工作树>/.tmp`），不用 `/tmp`、`/var/tmp`；共享 daemon home `scheduler/runtime/shared-20261203`，条目 id 以 `seg3-` 开头；32 GiB 上限。
- **总时长上限**：5 小时。

## 背景

R10：真实 STORE SD 写根中，每个后续 segment 的写侧 PMP 单次耗时不超过首段的 1.5 倍。

- 第一轮 `seg-growth54`：断言水位已合入（`281b06ac`）。[报告](result-seg-growth54.md)
- 第二轮 `seg-growth-r2-75`：有限域选择图按声明位置识别自由守卫，已合入（`b9814c1b`）。第八段译址的历史布尔声明访问从约 1,030 万次降到 168 次，但 R10 仍未达标：SD 第八段 1.52 倍，最慢的第七段 1.93 倍。报告（只读）：`/data1/baiyifan/workplace/isla-runner/output/worktree-archive-20261202/isla-seg-growth-r2-20261202/codex-out/result-seg-growth-r2-75.md`，同目录有逐段探针 `meter.patch`、`candidate-meter.patch`、`window_report.py`、逐段 TSV。
- 第二轮的分账（SD `8/5` 窗）：5,747 次原生化简累计 7.21 秒，其中**常量绑定首次读取**（`isla-lib/src/smt/const_binding.rs`）累计 7.05 秒；另有约 9.6 秒“其余”未归属（解释执行、节点范围判断、保存点、诊断等），现有探针拆不开。

## 要做的

1. 把第二轮的探针移植到 `dff5b8c7`（只计数，不改执行，独立构建），在冻结 SD/LOAD（`output/frozen-v3-atomic-20261202/` 的 `sd.toml`、`load.toml`、`rv64d.ir`）上逐段量：
   - 常量绑定首次读取：每段次数、每次涉及的节点数，为什么后续段比首段多（是不是每段都在重新读同一批已固化的绑定）；
   - 把“其余”拆开：解释执行步数、保存点建立/回滚、节点范围判断、诊断输出各占多少。
   探针从 120 秒起步，按需放宽到 600、1,800 秒。
2. 挑能让某一项计数或耗时降一个数量级的点实现。例如后续段复用前段已求出的常量绑定，或者避免对已固化前缀重复做范围判断。保持语义不变，不加开关、不加环境变量，不硬编码模型函数名。
3. **验收**：先写红测再改实现；isla-lib 库单测、`make -C <工作树> test-path-merge` 全矩阵 0 FAIL；冻结 SD 后续段与首段之比降到 1.5 以内，做不到就给出剩余分账；LOAD 同时检查；冻结 SD/LOAD 600 秒与 isarch 同机同时对照，不得变慢。

## 报告

写到 `codex-out/result-seg-growth-r3.md`，中文，先写结论（R10 达没达标、各项分账），再写依据（文件:行号）、实现、测试、证据和提交号。一个功能一个提交。单步 30 分钟没有进展就停下汇报；结束前确认队列项全部终结。
