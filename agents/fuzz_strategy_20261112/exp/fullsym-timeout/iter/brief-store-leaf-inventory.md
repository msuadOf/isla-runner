# 简报：STORE 2 小时缓存的逐叶清单与分叉树（只导出数据，不改代码）

## 目的

Claude 要逐条判断 STORE 的 29 条路径（23 条已发布正常终态 + 6 条 `ProgramStop`）里哪些本该由 path merge 合并。你只负责把数据导出来、整理成表，**不下“该不该合并”的结论**。

## 输入

- 合入后 `isarch@e80727c4` 的 2 小时 STORE：`.worktree/isla-load-long-20261126/artifacts/merge2h-store/`（`isarch`、`rv64d.ir`、`scenario.toml`、`cache/STORE`、`raw.log`）。
- 读回命令形态见 `isla/specs/isarch-cli.md` 第 44–46 行与第 422–428 行（`--path-cache-read … --path-cache-encoding bin`、样本导出、`--check-samples`）。用同目录里的 `isarch` 二进制，不要重新构建。

## 要交的数据

1. **逐叶表**（23 条已发布叶，每条一行）：所属 task／编码（273 SB、274 SH、275 SW、276 SD，按实际核对）、叶序号、终态类型；若是异常：异常种类与 `mcause`、`mtval`；若成功：写了哪些内存事件（地址表达式是否符号、宽度、次数）、写了哪些寄存器（尤其 CLINT 的 `mtime`／`mtimecmp`／`mip`）；路径上的分叉 ID 序列（缓存里有 64 位 fork ID）与每个分叉点的 Sail 源位置；路径条件大小（断言条数或 AST 节点数）。能导出代表样本的，附一份样本的关键前态（`vaddr` 低位、`satp` 模式、是否落在 CLINT 区）。
2. **6 条 `ProgramStop` 路径**：从 `raw.log` 已有记录（`result-store-write-root-locate.md` 已对上 task／段号／线程）补上各自的分叉 ID 序列与最后位置。
3. **每个 task 的分叉树**：节点为分叉点（Sail 源位置 + 分叉原因：普通分支／区域拒绝后回退／`RetryOperand` 具体化），叶子为上面的叶。用缩进文本或 JSON 表示。
4. 全部 30 次推演拒绝（`[SPECULATION_REJECT_STATS]`，6 个位置）各自落在哪个 task、哪个分叉之后。

导出脚本与中间产物放 `.worktree/isla-load-long-20261126/artifacts/store-leaf-inventory/`。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-store-leaf-inventory.md`，以表格为主，每个数字写来源（文件与行号或命令）；不写合并建议。

## 规则

中文；只读：不改源码、不提交、不改 STATUS.md、不跑 cargo、不提交 scheduler 任务；读回只用已有 `isarch` 二进制在本机前台运行（单次应在几分钟内结束，超过 15 分钟停下写进报告）；不要留脱离会话的进程；单步 30 分钟无进展就停下写进报告；总时长上限 2 小时。
