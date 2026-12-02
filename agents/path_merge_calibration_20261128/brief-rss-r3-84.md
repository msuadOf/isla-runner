# 续跑 rss-16g73：第二轮（新基线上的 VITYPE、FWFTYPE、AMO、STORECON）

你的两个提交已合入 isarch，合并提交为 `e6ccc523`。isarch 现在还包含原子功能，PMA 改为 11 字段，旧 IR 不能再用。

1. 在你的工作树执行 `git merge --no-ff isarch`，跟进到 `e6ccc523`。
2. 输入改用新冻结 IR：`output/frozen-v3-atomic-20261202/rv64d.ir`。
   - 全符号 TOML 以 `output/frozen-v3-atomic-20261202/rmvvtype-fullsym.toml` 为模板，迁移脚本见同目录的 `prepare-solve.py`；
   - 按各 clause 的需要换掉 clause 和指令编码。
3. 目标：峰值 RSS 降到 16 GiB 以下，追求数量级的下降。
   - **VITYPE**：仍撞 32 GiB，压力来自活动事务事件和表达式。找出这些事件为何持续累积，例如分叉 145 条各自保留的事件是否能共享或提前释放。
   - **FWFTYPE**：仍是 15.6 GiB，看能否继续降。
   - **AMO、STORECON**：原子合入后首次测，先在新基线上跑 300 秒拿到峰值和分账，超过 16 GiB 的就定位并优化。
4. 规矩同前：
   - 先红后绿；
   - 不加开关；
   - 合入前跑全矩阵，以及冻结 SD/LOAD 600 秒对照（用 frozen-v3 的 `sd.toml`、`load.toml`）；
   - 改用 `/var/tmp/codex-scratch/isla-rss-16g-20261202/` 作构建目录；
   - 一个优化一个提交。
5. 结果追加到 `codex-out/result-rss-16g73.md` 的新一节，先写结论。
