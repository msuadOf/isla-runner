# STATUS 归档：2026-12-02 完成的排期项

从 STATUS.md 排期表移出，按原编号保留。

| # | 事项 | 结果 |
| --- | --- | --- |
| 1 | 过滤臂先认证再计数：SD/LOAD 的 177 条过滤是延迟检查下不可满足的推演臂，属误计。不修的话，完整运行会被标成 `filtered`，两小时验收会判失败 | 已合入 isarch `bfc19ed1`：177 条过滤义务一批认证均为 Unsat（约 42 秒）；完整运行 SD 1,888 秒、LOAD 1,802 秒，manifest complete，过滤 0，RSS 7.2 GiB（`output/filtered-certify85-20261202/`） |
| 2 | 内存第二轮：VITYPE（仍撞 32 GiB）、FWFTYPE（15.6 GiB）、AMO/STORECON 在新基线上首测 | 第二轮已合入 isarch `a3c90cef`：VITYPE 不再撞 32 GiB（300 秒峰值 22.5 GiB），FWFTYPE 11.1、STORECON 11.0 GiB 达标；AMO 20.7 GiB 仍超，主项是 Z3 原生分配，并入 AMO 长查询（`amo-queries86`）一起看；VITYPE 剩余为公式载荷 |
| 4 | isarch crate 库测试 14 项基线失败：7 项缺 `rv64d.ir`，6 项期望符号读，1 项 panic 文本不符 | 已合入 isarch：全是测试过时（缺 IR 夹具、内存读值已具体化、panic 文本），实现无回退；isla 库单测 338 项、isla-lib 1,663 项全过 |
| 10 | 清理已合入的 worktree | 完成：删 71 个 worktree、20 个已合入分支，证据归档到 `output/worktree-archive-20261202/` 等；/data1 可用 451G→537G。保留未合并分支 isla `perf/join-relocate51-20261201`、sail-riscv `fix/sail-reserved-classify-20261117` |
