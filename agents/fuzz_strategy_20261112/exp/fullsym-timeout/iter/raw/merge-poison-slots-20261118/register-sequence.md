# clint_store 的寄存器访问偏序

冻结证据为整合第二轮加掩码 STORE 120 秒。其还原 IR 的 `clint_store` pc 92 是 `sys/platform.sail:162:9` 的 `MTIMECMP_BASE_HI && width == 4` 跳转。

| 路径 | dispatch 前 | dispatch 的共同部分 |
| --- | --- | --- |
| 高半字 `mtimecmp` | 读 `mtimecmp`，保留其低半字，写 `mtimecmp` | 读 `mip.bits`，读当前 `mtimecmp` 和 `mtime`，更新 `mip.MTI` |
| 后续 `mtime` 子臂 | 宽度 8 时直接写 `mtime`，宽度 4 时更新半字并保留另一半 | 读 `mip.bits`，读 `mtimecmp` 和当前 `mtime`，更新 `mip.MTI` |
| 非映射子臂 | 返回访存异常 | 无 dispatch |

两条 dispatch 后续还可读 `menvcfg` 和 `stimecmp` 并更新 `mip.STI`。访问主体分别见还原 IR 的 `clint_store` pc 281 起、各 `MTIME` 目标和 `clint_dispatch` pc 0 起。

isarch 的前态足迹去掉同臂写后的内部读取，合并首次读取时以（寄存器，字段路径）为节点。高半字 `mtimecmp` 路径创建 `mtimecmp → mip.bits` 的先后关系。执行 `mtime` 子臂则从 dispatch 对 `mip.bits` 的读开始，再读尚未改写的 `mtimecmp`，形成 `mip.bits → mtimecmp`。因此两臂共同图无法拓扑排序。高半字臂的写序为 `mtimecmp → mip`，`mtime` 臂为 `mtime → mip`，这组写边可共存。根诊断的 `register_sequence` 行共用一个标签，未输出具体边。这一读环是按 IR 和当前足迹算法重建的证据。

## 可选方案与影响

优先选择把已有平铺 `ordered_events=false` 的守卫足迹规则提成共用策略，再让递归显式选择。保持两臂自身执行与 SMT 定义顺序，用完整臂守卫保存各自的前态读足迹和写回，输出顺序只规定稳定遍历。默认保留有序规则。另一个选择是按寄存器及字段路径单独比较顺序。这个选择也会移除跨寄存器先后边，并且需要单独定义跨寄存器事件的消费者约定。

| 消费者 | 可能的输出变化 | 需要检查 |
| --- | --- | --- |
| 路径缓存 | `Event` 和条件前态读取可重排，合并分段与路径签名可变化 | 冻结输入分别建缓存、读回、重放事件和写回 |
| 路径 DAG／枚举 | 合并点、守卫顺序与编号、依赖边、覆盖类和代表样例可重新分布 | 对照到达域、各守卫关系和可达覆盖 |
| judge | 恢复的路径数、守卫分配及事件顺序可变化，输入接纳与后态仍须一致 | 用相同输入逐字段比较返回值、寄存器、访存和异常 |
| `--check-samples` | 样例可能走不同缓存签名或守卫，读取足迹需带正确条件 | 用开启候选后的缓存和现场分别确认样例 |

精确事件回放或依赖跨寄存器先后做分析的调用方风险较高。只消费带守卫前态并集与最终后态的调用方可以在语义验证后采用无序模式。本轮没有更改访问规则。已有验收边界见 [平铺第三轮](../flat-merge3-20261118/design.md)。
