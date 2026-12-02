# 简报：全量重筛 screen6，在新基线和新 IR 上运行（sol high，2026-12-02）

- **工作树**：自己在 isla 仓库新建：`git worktree add -b check/screen6-20261202 /data1/baiyifan/workplace/isla-runner/.worktree/isla-screen6-20261202 isarch`（isarch 当前为 `bfc19ed1`）。只读运行，不改源码，不提交代码。
- **公共规则**：`agents/path_merge_calibration_20261128/brief-common-20261202.md` 必须遵守，尤其是：
  - 共享 scheduler daemon：会话用 `default`，条目 id 以 `screen6-` 开头；
  - 32 GiB 内存上限；
  - 构建目录放 `/var/tmp/codex-scratch/isla-screen6-20261202`。

## 背景

screen5 是在旧主线 `1fcdba53` 上用旧 IR 跑的，报告在 `output/screen5-76-20261202/`。12-02 主线合入了 13 项，原子合入后 IR 也换了。我们需要新基线上的全量数据，用来统一复核回退项，并给超时攻坚定方案。

## 做法

1. **构建**：在本工作树 release 构建 isarch。
2. **输入**：
   - IR 用 `output/frozen-v3-atomic-20261202/rv64d.ir`；
   - 全符号 TOML 以同目录的 `rmvvtype-fullsym.toml` 为模板，迁移脚本见 `prepare-solve.py`；
   - 345 个 clause 的指令编码和清单沿用 screen4/screen5 的来源，见 `output/clause-screen4-20261201/scripts/`（`prepare.py`、`run.py`、`collect.py`、`compare.py`、`repro.py` 等）。
   - 脚本只读，复制到 `codex-out/` 后再改，只改路径和输入。
3. **参数**：沿用 screen5：`-T 32 --tastic default --path-merging --path-cache-only`，程序限时 120 秒，调度外限 165 秒，单路径限时 7,200 秒。
4. **分类口径**沿用 screen5：
   - 完成：manifest 为 `complete` 且未完成路径为 0；
   - 新增一类：manifest 为 `filtered`，表示有可满足的模型异常被过滤，要列出位置；
   - 其余为到限、出错、无编码。
5. **对照**：
   - 与 screen5 逐项对比，列出变化：完成↔到限、出错↔其他、新增 `filtered`；
   - 对“完成→到限”和新增出错的项，按 screen4/screen5 的方法给出首个差异站点；
   - 单列以下 clause 的结果：screen4 定位的 3 项可复现回退（VCLMUL_VX、VMVRTYPE、VSM3ME_VV），screen5 的 7 项（MASKTYPEX、VFWCVTBF16_F_F_V、VXMCTYPE、VXMTYPE、WVXTYPE、ZICBOP、CLMULR），向量密码 13 项，AMO、STORECON、LOADRES。
6. **报告**：写到 `codex-out/result-screen6-89.md`，中文，先写结论。全表写成 `codex-out/results-120.tsv`，对照写成 `comparison.tsv`。

本任务只做筛查与定位，不修代码。
