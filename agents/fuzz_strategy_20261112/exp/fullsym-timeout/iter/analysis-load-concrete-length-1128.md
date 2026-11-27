# LOAD 长根具体化入口分析与方案（Claude，2026-11-28）

数据来源：[result-concrete-length-inner.md](result-concrete-length-inner.md)（600 秒 LOAD，测量提交 `f62a2c12`）；源码 `.worktree/isla-load-long-20261126/isla-lib/src/smt/finite_domain.rs`。

## 数据说了什么

- 三个长根的 71 次入口合计 488 线程秒，**最慢 5 次占 70.6%（345 秒）**。这 5 次全在同一处：`vmem_utils.sail:193`，`data[(8 * (offset + 1) * bytes) - 1 .. 8 * offset * bytes] = v`，即按符号写宽把读到的值拼回 `data`。task 275 的同一符号 `94376` 在三个世代各进一次，每次 60–80 秒。
- 每次入口约 2,550 个候选，调用 `project_finite_definition` 1,265 次，**累计展开 3,527 万次定义，但去重后只有 28,247 个符号、91,490 个 AST 节点**。每次调用都把目标的整条定义链（约 2.8 万个定义）从头走一遍，重复约 1,250 倍。
- 前 5 次的独占时间：定义展开 51.6%，Z3 化简 15.0%，未归因的“其他”33.2%。原生 Z3 检查 0 次。

## 原因（对照源码）

`project_finite_values` 对每个候选新建 `projected = {source: candidate}`，再调 `project_finite_definition(target, …)`（约 `:658`）。这个函数从 `target` 出发，用栈把定义链上**所有**输入都访问一遍，再逐个 `Project`。可是一个定义只有在它的输入链上能走到 `source` 时，代入结果才会变（`Project` 里 `changed` 为真）；走不到 `source` 的定义，代入后一定还是 `None`。`bytes`、`offset` 是区域汇合后的值，带着译址的大守卫，所以目标的定义链里有约 2.8 万个定义，其中真正依赖候选锚点的应该只有写宽算式那一小撮。

“其他”这 33% 我推断主要来自同一循环里的第二处全量扫描：每个候选都把 `prefix.assertions()` **全部**断言 `map_var` 一遍再翻译（约 `:986` 起），而只有提到被代入符号的断言 `changed` 才为真。

## 方案（精确等价，不改语义）

在一次 `project_finite_values` 调用内（`source` 固定），惰性计算并缓存“这个符号的定义链能否走到 `source`”：

1. `depends(s)`：`s == source`，或 `s` 有定义且某个输入 `depends` 为真；用 `HashMap<Sym, bool>` 记忆，迭代实现（定义链很深，不能递归），遇环沿用现有 `assert!`。
2. `project_finite_definition` 的 `Visit`：对 `depends(input)` 为假的输入，直接 `projected.insert(input, None)`，不压栈。`depends` 表通过参数传入，`project_order_guard` 等其他调用方共用同一张表。
3. 断言扫描：一次调用内只算一次“提到 `depends` 为真的符号”的断言子集，每个候选只扫这个子集。

为什么等价：`Project` 只有在某个输入的投影为 `Some` 时才产生新值。投影为 `Some` 的只能是 `source` 本身，或依赖它的定义。所以不依赖 `source` 的定义，投影一定是 `None`，跳过访问不改变结果。断言同理，没提到这些符号的断言，`changed` 一定为假。

预期：前 5 次的定义展开从约 1,265 × 2.8 万次降到 1,265 × |依赖子链|，独占 178 秒应降到 1 秒以内。若“其他”主要是断言扫描，也会同步下降。按测量报告的上界，只消掉展开和化简最多 3 倍；要到 10 倍，“其他”必须一起降下来，所以要分开计量。

## 验证

- 单测：构造定义链，一边是大块不依赖 `source` 的守卫子图，一边是依赖它的写宽算式。断言新旧实现在随机候选上逐个返回相同值；`project_order_guard` 路径同样对比；计数断言不依赖 `source` 的定义一次都不被访问。
- 同一 600 秒 LOAD 窗口，复用测量版的逐次入口记录：对比最慢 5 次的墙钟、展开次数、“其他”秒数；逐根结果、拒绝原因、发布路径签名与 `f62a2c12` 一致。
- 若前 5 次降到 1/10 以内，再跑 LOAD 2 小时，看三个长根能否走完。
