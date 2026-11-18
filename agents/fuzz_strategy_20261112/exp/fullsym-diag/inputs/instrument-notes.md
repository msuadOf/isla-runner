# 只读诊断打点

源码基于本轮准备时复制的 `.worktree/isla-fullsym-20261113/` v13 dirty 状态，只在 `.worktree/isla-fullsym-diag-20261114/` 增加日志。原树、scheduler、模型和执行／合并判断不改。

## 启用与数据格式

设置 `ISLA_FULLSYM_DIAG=1`。程序每5秒打印一组全量累计数据，正常统计收尾再打印一组；外层强杀仅保证已有完整组。无需设置 `ISLA_STATS`，后者仍可保留旧统计作交叉检查。

- `[DIAG_SITE] {snapshot_id,site}`：按函数编号和当前 IR pc 聚合，site 含解码函数名、branch_pc、source_loc及源码位置。每个出现过的site均打印，不截top。
- `[DIAG_QUERY] {snapshot_id,location,query}`：真实Z3 check入口的累计查询统计，每个出现过的位置均打印。
- `[DIAG_SNAPSHOT] {...}`：本组结束标记，含snapshot_id、elapsed_s、site_count、query_location_count、fast_paths、terminals、expensive_regions及各分桶边界。完整组必须匹配头中的site/query条数。每个site/query单行，避免把整张表塞进远端大行。

`ordinary_forks`来自真实fork提交前的当前frame.pc，覆盖Jump、Monomorphize及操作数重试，每次表示额外提交一个子任务。不是最终终态数，不代表该位置所支配的全部后代路径。`ordinary_two_way_branches`在普通执行已确认两臂可行时计数；`speculative_two_way_branches`单独记录推演内部两臂分叉，禁止与普通fork相加。

`region_calls`在try_region入口计数，包含嵌套、早期循环suspended及静态／缓存拒绝。`nested_region_calls`、`active`单列。`outcomes`区分ok_merged、ok_dead、loop_suspended及reject_原因；`negative_cache_hits`单列。既有execution_stats的attempts在循环suspended之后计数，因此不与region_calls严格相等。`rejection_sites`完整保存实际拒绝函数、pc和位置。

`costs_by_outcome`分别保存区域wall/SMT微秒分布、查询次数分布及总数／最大数、缓存命中数、所有查询断言数之和。断言平均规模可用query_assertions_sum/query_total；此处断言数包含真正传给Z3的已发布断言与assumptions，不是trace事件数。

区域统计使用线程局部单调计数与RAII作用域，保存点回滚不会撤销；失败区域及其嵌套查询均保留。区域成本为**inclusive**：父区包含子区，跨区域相加会重叠。进程全局queries每个真实check只记一次，可作不重叠总量。并发worker的SMT耗时之和也不是墙钟。未完成的区域／查询只计active，成本尚未进入完成分布，外层终止时不可补0。

真实SMT计时覆盖timeout_Z3_solver_check、timeout_Z3_solver_check_assumptions、timeout_Z3_solver_check_deadline三入口，包括watchdog边界；不把cached Sat或constant false计成真实查询。fast_paths区分sat_model_cache、assumption_model_cache、constant_false。SMT时间只含check查询，不含模型求值或AST构造。query计时起点在只读断言数量获取之后。

变量数和AST节点数明确为null。为限制诊断开销，没有逐查询遍历完整表达式DAG。已发布断言数与本次真实assumption数分别保留sum/max，查询总体规模另有6桶直方图。expensive_regions只保留wall最贵20次区域及位置，其余区域仍进入完整计数与分布。terminals按接纳后的SamplePath.terminal的JSON编码分组，保留Normal／SailException和throw_location；只在原collector通过终态SAT后只读计数，不改变接纳判断。

时间分桶（微秒）：[0,1000)、[1000,10000)、[10000,100000)、[100000,1000000)、[1000000,10000000)、[10000000,+inf)。区域每次查询数分桶为0、1、2..9、10..99、100..999、>=1000。查询断言数分桶为0、1..9、10..99、100..999、1000..9999、>=10000。

## 构建与验证

构建目标为独立树target，编译缓存从原target/release作普通副本复用，没有硬链接、没有修改原target。最终二进制为 `bin/isarch-diag`。构建使用cargo rustc单独给二进制传入显式 `-L native`，避免LIBRARY_PATH优先级低于系统旧Z3。命令中的本机依赖目录见实际构建日志和运行任务声明；任务运行使用同一官方Z3 5.4。

```sh
CARGO_TARGET_DIR="$PWD/.worktree/isla-fullsym-diag-20261114/target" \
cargo rustc --manifest-path .worktree/isla-fullsym-diag-20261114/Cargo.toml \
  --release --bin isarch --features smt-thread-interrupt -j 8 -- -L native="$ISLA_DIAG_Z3_LIB"
```

TDD最初两项计数测试先因缺少Histogram/Counters实现编译失败，见 `instrument-red.log`。新增一项真实查询回滚测试，验证事务回滚前后进程级计数不丢，并验证反向条件仍可满足。未跑全库或真实isarch，所有实验交主agent经原scheduler执行。首次测试链接系统Z3 4.13.3被版本断言正确拒绝，见 `instrument-green.log`；首次preload cargo又遇brew旧loader，见 `instrument-green-final.log`，均不算PASS。最终验证结果另追加下文。

cargo fmt --all实际执行，随后还原两份继承文件中的纯格式变化；最终增量只含9个诊断文件。未将原树继承的未格式化测试变成本轮修改。

最终结果：release链接版构建成功（1m31s，`instrument-build-linked.log`），readelf确认`NEEDED libz3.so.5.4`（`instrument-needed.log`）。3项相关测试全部通过，0.04秒（`instrument-tests-pass.log`）。测试产物先由`cargo test --no-run`生成，再使用系统loader、系统基础库及任务同款官方Z3显式preload运行；没有让cargo自身加载新版Z3。最终补丁`instrument.patch`含9文件，只读统计和日志，无模型函数硬编码、无内部执行限制。
