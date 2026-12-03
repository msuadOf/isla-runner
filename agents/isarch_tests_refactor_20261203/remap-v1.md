# path-merge 场景重映射表（草稿 v1，2026-12-03，待 Astra 审核）

**原则**
- 目录表示“测什么能力”，不表示期望；合并与否看场景里的 `must_merge`、`must_not_merge`。
- 撤销按批次建立的 `merge-failures`、`merge-everything`、`incompatible`、`global-state`、`state-events`、`symbolic-width`、`width`、`control`、`join-grouping`，按能力重分为 9 组。
- 成对场景（原 `X` 与 `X-merges`）改成“同一主干加区分后缀”，后缀说明两个变体差在哪里。例如 `symbolic-read-address`／`symbolic-read-address-merges` 改为 `read-address-symbolic`／`read-address-constant`：前者读地址是符号值，后者把读地址换成常量作对照。
- 未改名的场景保持原文件名；`.shape`、`.off.shape`、`.long.shape` 随 `.sail` 一起搬。

**9 组定义**

| 目录 | 能力 |
| --- | --- |
| `branches` | 分支与汇合结构：if/match、嵌套、多臂分组、汇合次序、调用不影响汇合 |
| `terminals` | 非正常出口与正常路径的汇合：提前返回、exit、异常、断言失败、无返回调用 |
| `loops` | 循环：有界展开、提前退出、拆片后再合并、循环内的终态 |
| `values` | 值类型的合并：整数、布尔、枚举、结构体、列表、向量、option、union 标签与载荷、undefined |
| `strings` | 字符串与格式化：标签汇合、格式化符号位、打印 |
| `widths` | 位宽：切片宽度、符号位宽、映射出的宽度、union 载荷宽度 |
| `references` | 寄存器引用：按引用读写、引用下标、union 携带引用 |
| `registers` | 寄存器与局部状态：写入次序、读事件、局部变量、周期计数、打印类效应 |
| `memory` | 内存访问：读写事件、地址、访存宽度、设备、零字节写、访问次序 |

| 新目录 | 场景数 |
| --- | ---: |
| `branches` | 24 |
| `terminals` | 28 |
| `loops` | 34 |
| `values` | 21 |
| `strings` | 19 |
| `widths` | 20 |
| `references` | 18 |
| `registers` | 16 |
| `memory` | 28 |
| 合计 | 208 |

### `branches/`（24）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `values/callee-result-match` | `branches/callee-result-match` | 调用方匹配被调函数汇合后的结果 |
| `control/comparison-guarded-merge` | `branches/comparison-guarded-merge` | 位向量比较作为区域入口守卫 |
| `merge-everything/conditional-branch-announcement` | `branches/conditional-branch-announcement` | 单臂公告分支目标后汇合 |
| `control/diamond` | `branches/diamond` | 单菱形的共同后继 |
| `join-grouping/five-fragments` | `branches/five-fragments` | 五个深浅不一、效应各异的片段在同一汇合点合为一组 |
| `join-grouping/five-labels` | `branches/five-labels` | 五个叶子的三个不同字符串合成一组 |
| `join-grouping/five-leaves-ready-order` | `branches/five-leaves-ready-order` | 改变五片段到达次序后守卫分组一致 |
| `join-grouping/four-fragments` | `branches/four-fragments` | 四个片段按兼容性汇合 |
| `incompatible/four-level-middle-incompatible` | `branches/four-level-middle-incompatible` | 四层嵌套，中间层失败，内外两侧都有已合并内容 |
| `join-grouping/four-register-reads` | `branches/four-register-reads` | 四个结果组各自读取 R |
| `join-grouping/i64-bridge` | `branches/i64-bridge` | 三个 I64 片段 3、符号值、7 |
| `control/implicit-else` | `branches/implicit-else` | 单臂赋值 |
| `control/nested-diamond` | `branches/nested-diamond` | 合并两层菱形分叉 |
| `control/one-inner` | `branches/one-inner` | 只在外层一臂再分叉 |
| `join-grouping/overlap` | `branches/overlap` | 外层两臂的标签集合分别是 {b,c} 和 {c,d} |
| `control/pure-call` | `branches/pure-call` | 单臂调用纯函数 |
| `control/read-call` | `branches/read-call` | 臂内调用读寄存器函数 |
| `incompatible/sequential-top-level-product` | `branches/sequential-top-level-product` | 两个顺序区域汇合时复用相同的 s2 取值 |
| `merge-everything/six-branches-carry-state` | `branches/six-branches-carry-state` | 六个分支逐次更新同一组数据 |
| `control/three-match` | `branches/three-match` | 三路 match 共用后继 |
| `incompatible/two-level-inner-incompatible` | `branches/two-level-inner-incompatible` | 内层不能合并，外层仍合并 |
| `join-grouping/union-bridge` | `branches/union-bridge` | P(\"a\")、Q(())、P(\"c\") 的分组 |
| `join-grouping/union-other-tree` | `branches/union-other-tree` | P(\"a\")、Q(())、P(\"c\") 的分组 |
| `control/write-call` | `branches/write-call` | 臂内调用写寄存器函数 |

### `terminals/`（28）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `merge-failures/symbolic-assertion-in-arm` | `terminals/arm-assertion-symbolic`（改名） | 分支内断言仍依赖符号输入 |
| `merge-failures/symbolic-assertion-in-arm-merges` | `terminals/arm-assertion-true`（改名） | 分支内断言仍依赖符号输入的合并对照 |
| `merge-failures/nonreturning-call` | `terminals/arm-call-nonreturning`（改名） | 分支调用无正常返回的函数 |
| `merge-failures/nonreturning-call-merges` | `terminals/arm-call-returning`（改名） | 分支调用无正常返回的函数的合并对照 |
| `merge-failures/arbitrary-exception-return-merges` | `terminals/arm-exception-removed`（改名） | 异常占位返回的合并对照 |
| `merge-failures/arbitrary-exception-return` | `terminals/arm-exception-uncaught`（改名） | 异常占位返回 |
| `merge-failures/direct-exit-branch` | `terminals/arm-exit`（改名） | 一臂直接退出 |
| `merge-failures/direct-exit-branch-merges` | `terminals/arm-exit-removed`（改名） | 一臂直接退出的合并对照 |
| `control/assert-leaf` | `terminals/assert-leaf` | 失败断言是独立错误出口 |
| `merge-everything/assertion-with-normal-join` | `terminals/assertion-with-normal-join` | 臂内符号断言失败与正常路径汇合 |
| `merge-failures/exception-check-after-call` | `terminals/call-exception-raised`（改名） | 调用后的异常检查 |
| `merge-failures/exception-check-after-call-merges` | `terminals/call-exception-removed`（改名） | 调用后的异常检查的合并对照 |
| `control/caught-exception` | `terminals/caught-exception` | 调用方捕获臂内异常 |
| `merge-everything/caught-exception-at-caller` | `terminals/caught-exception-at-caller` | 调用方捕获异常后汇合 |
| `incompatible/coi-independent-assertion` | `terminals/coi-independent-assertion` | 出口保留独立断言 |
| `control/early-return` | `terminals/early-return` | 臂内提前返回 |
| `merge-everything/early-return-or-call` | `terminals/early-return-or-call` | 提前返回与调用后返回 |
| `merge-everything/early-return-with-state` | `terminals/early-return-with-state` | 显式分支中提前返回并写寄存器 |
| `merge-failures/exit-after-inner-join` | `terminals/exit-after-inner-join` | 汇合内层分支后退出 |
| `merge-everything/exit-with-normal-join` | `terminals/exit-with-normal-join` | 显式退出与三个正常臂共享分支 |
| `merge-everything/guarded-assertion-with-normal-join` | `terminals/guarded-assertion-with-normal-join` | 分支将断言失败输入隔离成叶子 |
| `merge-everything/mixed-terminal-guards` | `terminals/mixed-terminal-guards` | 三类错误终态与两个正常分支共用入口 |
| `merge-everything/nested-early-return` | `terminals/nested-early-return` | 嵌套分支从内层提前返回 |
| `merge-everything/nonreturning-call-with-normal-join` | `terminals/nonreturning-call-with-normal-join` | 不返回的调用与三个正常臂共享分支 |
| `merge-failures/exit-after-inner-join-merges` | `terminals/return-after-inner-join`（改名） | 汇合内层分支后退出的合并对照 |
| `width/translate-result` | `terminals/translate-result` | 从 Bare 提前返回到翻译结果 |
| `control/transparent-exception-wrapper` | `terminals/transparent-exception-wrapper` | 透明包装转发异常，祖先只捕获 E |
| `merge-failures/unsatisfiable-region-exit` | `terminals/unsatisfiable-region-exit` | 互斥假设使区域出口不可满足 |

### `loops/`（34）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `loops/bounded-early-exit` | `loops/bounded-early-exit` | 三级上界、按数据提前退出（pt_walk 形状）：不拆、出口合并 |
| `control/bounded-loop-common-tail` | `loops/bounded-loop-common-tail` | 零至三次迭代之后执行公共尾段 |
| `merge-everything/bounded-loop-writes-ram-prefix` | `loops/bounded-loop-writes-ram-prefix` | 有界循环改写 RAM 前缀 |
| `loops/control-and-data` | `loops/control-and-data` | 段数与写入数据同时不同：只按段数拆，数据仍合并 |
| `loops/decided-merge-condition` | `loops/decided-merge-condition` | 按结果标签分支后，已定的成功／失败合并条件不再留在 RAM 里 |
| `loops/finite-recursion` | `loops/finite-recursion` | 有限深度的递归展开与出口汇合 |
| `loops/fixed-loop-body-merge` | `loops/fixed-loop-body-merge` | 常量四轮循环，每轮内的分支照常汇合 |
| `merge-failures/loop-arm-arbitrary` | `loops/loop-arm-arbitrary` | 循环内未捕获异常到达占位返回 |
| `merge-failures/loop-arm-explicit-exit` | `loops/loop-arm-explicit-exit` | 循环内显式终止 |
| `merge-failures/loop-arm-nonreturning-call` | `loops/loop-arm-nonreturning-call` | 循环内调用无正常返回的函数 |
| `loops/loop-early-exit-late-write` | `loops/loop-early-exit-late-write` | 循环提前退出与第三轮寄存器写入 |
| `loops/loop-early-exit-ram` | `loops/loop-early-exit-ram` | 逐轮写 RAM 并按位提前退出 |
| `control/loop-early-store-return` | `loops/loop-early-store-return` | 两次迭代的循环里任一次可提前返回 |
| `loops/loop-exit-ram-tail` | `loops/loop-exit-ram-tail` | 循环退出后共用 RAM 回读尾段 |
| `merge-everything/loop-first-set-return` | `loops/loop-first-set-return` | 循环按最低置位提前返回 |
| `loops/loop-local-table-proof` | `loops/loop-local-table-proof` | 各轮独立的表读与有限比较 |
| `loops/loop-register-readback` | `loops/loop-register-readback` | 逐轮写后读与循环寄存器后态 |
| `loops/loop-split-descending-first-read` | `loops/loop-split-descending-first-read` | 倒序首笔地址不同的两片保留各自读取 |
| `loops/loop-split-shared-exit` | `loops/loop-split-shared-exit` | 循环拆片后的提前退出与跨段 RAM 读写 |
| `loops/loop-split-shared-first-read` | `loops/loop-split-shared-first-read` | 升序拆片共用首笔表读取 |
| `loops/nested-inner-count` | `loops/nested-inner-count` | 外层常量两轮，内层次数由每轮一个输入位决定 |
| `merge-failures/no-join-unreachable-loop` | `loops/no-join-unreachable-loop` | 不可达的无出口循环挡住静态汇合 |
| `loops/prior-write-controls-exit` | `loops/prior-write-controls-exit` | 下一轮读上轮写入的数据，据此提前退出 |
| `loops/reassigned-loop-control` | `loops/reassigned-loop-control` | 首轮改写剩余次数，后轮按新取值退出 |
| `loops/register-index-rounds` | `loops/register-index-rounds` | 按寄存器组下标拆片，三轮读写共用一个选择 |
| `loops/reused-control-and-exit-data` | `loops/reused-control-and-exit-data` | 同一个段数控制两个循环，并在出口作为写入数据 |
| `loops/round-guard-no-growth` | `loops/round-guard-no-growth` | 四轮“检查→写→读表”，任一轮检查失败即退出：每轮守卫精确包含前轮检查 |
| `loops/same-control-diff-data` | `loops/same-control-diff-data` | 四个 arm 控制结构相同、只差写入常量：合并成一条，不拆 |
| `loops/shared-flag-value-arms` | `loops/shared-flag-value-arms` | 多轮标志值共享上一轮结果 |
| `loops/shifted-bounds-share-iterations` | `loops/shifted-bounds-share-iterations` | 相同轮数的不同起点共享一次展开 |
| `loops/split-count-then-remerge` | `loops/split-count-then-remerge` | 段数由地址低位决定：入口按段数拆开，出口再合并 |
| `control/unequal-loops` | `loops/unequal-loops` | 两臂执行不同次数的有界循环 |
| `loops/unsigned-field-endpoint` | `loops/unsigned-field-endpoint` | 无符号字段控制循环轮数 |
| `loops/while-zero-repeat-first` | `loops/while-zero-repeat-first` | 同一界限下，while 可零轮而 repeat 先执行一轮 |

### `values/`（21）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `values/boolean` | `values/boolean` | 读回不同布尔值 |
| `values/distinct-int` | `values/distinct-int` | 读回不同具体整数 |
| `values/enum` | `values/enum` | 比较不同枚举成员 |
| `values/equal-int` | `values/equal-int` | 读回相同具体整数 |
| `values/equal-symbol` | `values/equal-symbol` | 复用同一个符号值 |
| `merge-failures/incompatible-union-payload` | `values/incompatible-union-payload` | 同一联合标签的不可合并字符串载荷 |
| `values/list` | `values/list` | 读取等长列表的首项 |
| `merge-failures/live-undefined-value` | `values/live-value-undefined`（改名） | 汇合后仍读未指定值 |
| `merge-failures/live-undefined-value-merges` | `values/live-value-zero`（改名） | 汇合后仍读未指定值的合并对照 |
| `values/mixed-int` | `values/mixed-int` | 读回具体与符号整数 |
| `values/option-tag` | `values/option-tag` | 辨别 Some 和 None |
| `incompatible/overlay-vector` | `values/overlay-vector` | 符号下标向量跨分支读写和寄存器出口 |
| `values/struct` | `values/struct` | 读取结构体的两个字段 |
| `values/two-symbols` | `values/two-symbols` | 区分两个符号表达式 |
| `values/union-equal` | `values/union-equal` | 区分 union 的相同标签与相同负载 |
| `values/union-payload` | `values/union-payload` | 区分 union 的相同标签与不同负载 |
| `values/union-tag` | `values/union-tag` | 区分 union 的不同标签与单位负载 |
| `values/value-concrete-diff-bits` | `values/value-concrete-diff-bits` | 合并两个不同的等宽位向量 |
| `values/vector` | `values/vector` | 读取定长向量的元素 |
| `merge-failures/symbolic-vector-index-merges` | `values/vector-index-constant`（改名） | 向量原语消费符号下标的合并对照 |
| `merge-failures/symbolic-vector-index` | `values/vector-index-symbolic`（改名） | 向量原语消费符号下标 |

### `strings/`（19）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `values/concrete-diff-string` | `strings/concrete-diff-string` | 合并后继续消费不同的具体字符串 |
| `values/equal-string` | `strings/equal-string` | 比较相同具体字符串 |
| `incompatible/fewest-paths-equivalent-fragments` | `strings/fewest-paths-equivalent-fragments` | 字符串最后一次使用后合并结果 |
| `merge-failures/deferred-symbolic-format-merges` | `strings/format-after-inner-join-constant`（改名） | 内层汇合后格式化符号位的合并对照 |
| `merge-failures/deferred-symbolic-format` | `strings/format-after-inner-join-symbolic`（改名） | 内层汇合后格式化符号位 |
| `merge-everything/format-merged-symbolic-bits` | `strings/format-merged-symbolic-bits` | 格式化合并后的符号位向量 |
| `merge-failures/incomplete-format-domain-merges` | `strings/format-width-constant`（改名） | 格式化需要完整的具体值候选的合并对照 |
| `merge-failures/incomplete-format-domain` | `strings/format-width-symbolic`（改名） | 格式化需要完整的具体值候选 |
| `merge-everything/formatted-string-predicate` | `strings/formatted-string-predicate` | 按格式化字符串的相等条件分组 |
| `merge-everything/inner-live-string-labels` | `strings/inner-live-string-labels` | 内外分支的字符串汇合后共用续接 |
| `merge-everything/nested-live-string-labels` | `strings/nested-live-string-labels` | 四层分支的字符串汇合后共用续接 |
| `incompatible/no-over-merge-distinct-labels` | `strings/no-over-merge-distinct-labels` | 标签两两不同的片段不得过度合并 |
| `incompatible/prefix-kept-after-midregion-failure` | `strings/prefix-kept-after-midregion-failure` | 内层汇合后格式化已约束的符号位，整体合并为一条路径 |
| `merge-everything/print-concatenated-symbolic-string` | `strings/print-concatenated-symbolic-string` | 拼接并打印符号字符串 |
| `merge-everything/reverse-string-mapping` | `strings/reverse-string-mapping` | 符号名字作为反向映射输入 |
| `merge-everything/sequential-live-string-labels` | `strings/sequential-live-string-labels` | 顺序区域传递字符串后共用续接 |
| `merge-everything/three-live-string-labels` | `strings/three-live-string-labels` | 三种字符串标签汇合后共用续接 |
| `incompatible/top-level-dead-string-split` | `strings/top-level-dead-string-split` | 顶层区域汇合后立即覆盖字符串 |
| `values/union-string` | `strings/union-string` | 比较同一标签的不同字符串 |

### `widths/`（20）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `width/affine-slice` | `widths/affine-slice` | 层号乘加得到同宽切片 |
| `width/chosen-slice-size` | `widths/chosen-slice-size` | 独立选择层号与每级位数 |
| `width/descending-index` | `widths/descending-index` | 层号递减时的组合下标 |
| `values/distinct-width` | `widths/distinct-width` | 辨别不同位宽 |
| `width/extend-width` | `widths/extend-width` | 按映射位宽切片并比较两种扩展 |
| `width/integer-slice-symbolic-width` | `widths/integer-slice-symbolic-width` | 以符号位宽切片有符号整数 |
| `width/mapping-width` | `widths/mapping-width` | 直接返回 mapping 正向映射的整数 |
| `width/match-width` | `widths/match-width` | 直接返回 match 选出的整数 |
| `values/mixed-bits` | `widths/mixed-bits` | 区分常量位和符号位 |
| `width/prefix-count-symbolic-width` | `widths/prefix-count-symbolic-width` | 以前缀置位数构造两种宽度的向量元素 |
| `values/symbolic-bitwidth-abstract` | `widths/symbolic-bitwidth-abstract` | 抽象调用的变长实参随守卫交付 |
| `values/symbolic-level-mask` | `widths/symbolic-level-mask` | 超级页层级决定掩码位宽 |
| `width/two-consumers` | `widths/two-consumers` | 同一个宽度同时用于切片和整数比较 |
| `merge-everything/union-guarded-payload-width` | `widths/union-guarded-payload-width` | 同一 union 构造子汇合后保留载荷位宽 |
| `merge-failures/union-payload-width` | `widths/union-payload-width-distinct`（改名） | 同一 union 构造子的不同载荷位宽 |
| `merge-failures/union-payload-width-merges` | `widths/union-payload-width-same`（改名） | 同一 union 构造子的不同载荷位宽的合并对照 |
| `values/union-width` | `widths/union-width` | 读取同一构造子的负载宽度 |
| `width/union-width-append` | `widths/union-width-append` | 检查负载长度，再拼接和扩展 |
| `width/union-width-tag` | `widths/union-width-tag` | 调用者只检查 Ok 标签 |
| `width/vpn-index` | `widths/vpn-index` | 按模式选择 VPN 每级位数后切片 |

### `references/`（18）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `merge-failures/distinct-register-references` | `references/arm-reference-distinct`（改名） | 两臂在汇合点保留不同的寄存器引用 |
| `merge-failures/distinct-register-references-merges` | `references/arm-reference-same`（改名） | 两臂在汇合点保留不同的寄存器引用的合并对照 |
| `global-state/callee-indirect-register-write` | `references/callee-indirect-register-write` | 经调用写入寄存器引用 |
| `merge-everything/early-return-guarded-reference-format` | `references/early-return-guarded-reference-format` | 提前返回、寄存器引用和符号字符串组合 |
| `merge-everything/early-return-reference-width-format` | `references/early-return-reference-width-format` | 提前返回与按输入位宽格式化引用读值 |
| `merge-everything/guarded-register-reference-read` | `references/guarded-register-reference-read` | 活跃寄存器引用汇合后读取 |
| `merge-everything/guarded-register-reference-write` | `references/guarded-register-reference-write` | 活跃寄存器引用汇合后写入 |
| `values/indexed-reference-caller` | `references/indexed-reference-caller` | 按下标选择引用后只进入一次读者 |
| `merge-everything/indirect-write-in-callee` | `references/indirect-write-in-callee` | 分支内调用经引用写寄存器的函数 |
| `merge-failures/symbolic-register-reference-index-merges` | `references/reference-index-constant`（改名） | 符号下标选择不同的寄存器引用的合并对照 |
| `merge-failures/symbolic-register-reference-index` | `references/reference-index-symbolic`（改名） | 符号下标选择不同的寄存器引用 |
| `merge-failures/indirect-register-write-merges` | `references/register-write-direct`（改名） | 经寄存器引用间接写的合并对照 |
| `merge-failures/indirect-register-write` | `references/register-write-indirect`（改名） | 经寄存器引用间接写 |
| `values/scoped-register-reference-read` | `references/scoped-register-reference-read` | 内层局部引用解引用后汇合 |
| `merge-everything/scoped-register-reference-write` | `references/scoped-register-reference-write` | 分支内引用失活后汇合 |
| `merge-everything/union-guarded-register-reference` | `references/union-guarded-register-reference` | union 汇合同时保留标签和引用载荷 |
| `merge-failures/union-register-reference` | `references/union-reference-distinct`（改名） | 同一 union 构造子的不同寄存器引用 |
| `merge-failures/union-register-reference-merges` | `references/union-reference-same`（改名） | 同一 union 构造子的不同寄存器引用的合并对照 |

### `registers/`（16）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `merge-failures/branch-cycle-effect` | `registers/arm-cycle-advance`（改名） | 分支内推进外部周期 |
| `merge-failures/branch-cycle-effect-merges` | `registers/arm-cycle-pure`（改名） | 分支内推进外部周期的合并对照 |
| `global-state/cycle-count-survives-fork` | `registers/cycle-count-survives-fork` | 普通分叉保留入口周期数 |
| `state-events/disjoint-writes` | `registers/disjoint-writes` | 两臂写不同寄存器 |
| `global-state/event-only-conditional-write` | `registers/event-only-conditional-write` | 没有 RAM 回调的条件写 |
| `merge-everything/guarded-cycle-count-progress` | `registers/guarded-cycle-count-progress` | 跨分支累加并读回完整周期数 |
| `state-events/guarded-vector-read-assertion` | `registers/guarded-vector-read-assertion` | 通过检查的寄存器向量写入保持读取断言 |
| `values/init-slot` | `registers/init-slot` | 单臂初始化寄存器 |
| `state-events/let-scope` | `registers/let-scope` | 分支内同名 let |
| `state-events/local-reassign` | `registers/local-reassign` | 覆盖局部变量 |
| `merge-everything/opposite-register-write-order` | `registers/opposite-register-write-order` | 交换独立寄存器写序 |
| `merge-failures/reached-print-in-arm` | `registers/reached-print-in-arm` | 实际到达打印效应的分支 |
| `state-events/register-order` | `registers/register-order` | 交换两个独立寄存器的写入次序 |
| `state-events/register-read` | `registers/register-read` | 从两臂读取不同寄存器 |
| `state-events/same-register-diff-value` | `registers/same-register-diff-value` | 同一寄存器接收两种值 |
| `state-events/unreachable-reset` | `registers/unreachable-reset` | 具体为假的条件短路掉有状态原语 |

### `memory/`（28）

| 原路径 | 新路径 | 标题 |
| --- | --- | --- |
| `symbolic-width/device-access-width` | `memory/device-access-width` | 符号访存宽度下的设备读写 |
| `state-events/different-memory-events` | `memory/different-memory-events` | 保留不同数量的访存事件 |
| `state-events/load-address` | `memory/load-address` | 两臂从不同地址读取 |
| `state-events/load-conditional` | `memory/load-conditional` | 只在一个分支读取 |
| `state-events/load-same` | `memory/load-same` | 两臂从同地址读取 |
| `state-events/memory-order` | `memory/memory-order` | 两笔写的顺序相反 |
| `merge-everything/overlapping-writes-readback` | `memory/overlapping-writes-readback` | 重叠写按字节保序后共用读回 |
| `symbolic-width/positive-width-common-tail` | `memory/positive-width-common-tail` | 按正字节宽度读取后回到公共尾段 |
| `merge-failures/symbolic-read-address-merges` | `memory/read-address-constant`（改名） | 活臂按符号地址访存的合并对照 |
| `merge-failures/symbolic-read-address` | `memory/read-address-symbolic`（改名） | 活臂按符号地址访存 |
| `merge-failures/symbolic-read-width-merges` | `memory/read-width-constant`（改名） | 活臂读取一或两字节的合并对照 |
| `merge-failures/symbolic-read-width` | `memory/read-width-symbolic`（改名） | 活臂读取一或两字节 |
| `state-events/register-ram-order` | `memory/register-ram-order` | 两臂读回同一 RAM 初值并写入各自地址 |
| `state-events/shared-fault` | `memory/shared-fault` | 物理检查失败与设备拒绝返回同一错误 |
| `symbolic-width/split-store-loop` | `memory/split-store-loop` | 按地址低位拆成 1、2、4 次子写的循环 |
| `state-events/store-address` | `memory/store-address` | 不同地址写相同字节 |
| `merge-failures/zero-byte-store-merges` | `memory/store-one-byte`（改名） | 分支内出现零字节写的合并对照 |
| `state-events/store-same` | `memory/store-same` | 同地址写不同字节 |
| `merge-failures/zero-byte-store` | `memory/store-zero-byte`（改名） | 分支内出现零字节写 |
| `state-events/symbolic-memory-read` | `memory/symbolic-memory-read` | 保留符号访存读值 |
| `symbolic-width/symbolic-read-size` | `memory/symbolic-read-size` | 读取一或两字节 |
| `merge-everything/symbolic-read-width-high-byte` | `memory/symbolic-read-width-high-byte` | 读取不同位宽的高字节 |
| `symbolic-width/symbolic-store-or-device` | `memory/symbolic-store-or-device` | 区域内按符号写宽写 RAM，另一臂写寄存器 |
| `symbolic-width/symbolic-write-size` | `memory/symbolic-write-size` | 写入一或两字节 |
| `symbolic-width/translate-store-exit` | `memory/translate-store-exit` | 译址 Err 提前返回，Ok 臂按符号写宽写内存 |
| `merge-failures/symbolic-write-width-merges` | `memory/write-width-constant`（改名） | 活臂写入一或两字节的合并对照 |
| `merge-failures/symbolic-write-width` | `memory/write-width-symbolic`（改名） | 活臂写入一或两字节 |
| `merge-everything/zero-byte-store-preserves-ram` | `memory/zero-byte-store-preserves-ram` | 零字节写保留 RAM 旧值 |

