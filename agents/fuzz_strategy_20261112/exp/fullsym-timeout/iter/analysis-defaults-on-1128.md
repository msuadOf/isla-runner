# 开关缺省开：判断（Claude，2026-11-28）

数据：[result-defaults-on.md](result-defaults-on.md)（`e80727c4` 基点，本机 T64、600 秒，LOAD／STORE 各四臂；同机另有 LOAD 探针，负载均值 42–71）。

- **A 组（十项 `partial_commit_*`）：合入。**
  - 2 小时长跑场景本来就把十项全写成 `true`，改缺省等于让代码缺省与实际用的配置一致，生产行为不变。
  - 新增 7 项失败里有 6 项是测试写死了旧缺省：断言“关闭时拒绝或整根重放”，其中一个测试名就是 `prefix_disabled_by_default_replays_the_root`；另有 `region_util_depth_above_sixteen` 合并后路径数变为 1，而逐输入等价检查已通过，属于合并更彻底。这 6 项应改为在测试里显式关闭开关，或改断言新行为。
  - 剩下 1 项是手工夹具在 `separate_nested_fragments` 触发祖先臂不变量的 panic，需要确认这个状态在真实执行里是否可达。全开 A 组的多次 2 小时长跑没出现过这个 panic，所以先按夹具问题处理，但必须给出代码依据。
  - MRET 的样例次序与 `vl` 变化需要确认只是模型取值不同。
- **B 组（`width_closed_continuation`）、C 组（`incremental_choice_dag`、`coi_query_slicing`）：暂不合入，带数据问用户。**
  - 600 秒窗口里 STORE 成功根 67 降到 59（B）和 56（C），CPU 分别多 7.5% 和 14.7%；LOAD 根数相同，B 墙钟多 9.6%，C 的 CPU 少 2%。全开时 LOAD CPU 少 7%，STORE 少 7 个根。
  - 这些差异都在共享机约 100% 的计时噪声内，但 STORE 的方向一致不利。
  - B 属于“合并能力”，按“能合并就合并”的原则倾向缺省开；C 是查询优化，没有收益证据。

**修订（同日）：B 组也合入。** 按“能合并就合并，缺省开，不按短测指标关”的原则，B 是合并能力，600 秒的不利差异在噪声内，不构成不开的依据。C 组不是合并能力，又没有收益证据，保持缺省关。
