# 表达式化简与共享

目标：评估 fe2c9e08 的通用 SMT 化简与共享是否仍有实际收益；有收益才实施默认关闭候选。
源码范围仅 `.worktree/isla-ast-simplify-20261118`，Git 写操作留 Claude；不合并。
新增配置如需实施放 `[execution_limits]` 顶层并配同名 CLI，已有 region_options 不搬迁。

步骤：核对 Exp::eval、DefineConst、翻译、Z3_simplify 与 Z3 AST 共享；LOAD/STORE T32 各120秒采样、包装120秒、scheduler150秒、4090；离线同库重放测树/DAG与规则化简，先每次2秒，再必要的10/30秒。
同输入同T32的在线A/B与区域120/5忽略、去重义务18、共享历史4回归仅在实测支持实施时执行；提议合并才做PMP=2 judge。
所有计算走已有scheduler共享队列，不新启controller，不干预他路。单步30分钟无进展或内存保护触发即停止；报告保留未测项。

离线提交预算：首份pilot逐check 2s/包装55s/scheduler65s；五份×四变体逐check2s/包装80s/scheduler90s；LOAD/STORE代表原式与default正反顺序各两次逐check10s/包装110s/scheduler120s。只在2s不足时升级后者，不扫更多参数。

10秒档STORE三项Unknown，补STORE一份 default/original：逐check30s、包装70s、scheduler80s，完成总耗时比较后即收尾。
