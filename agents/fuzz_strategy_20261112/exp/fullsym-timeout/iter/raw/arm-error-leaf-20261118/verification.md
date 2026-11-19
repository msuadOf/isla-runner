# 限定验证

受测基线 fc7cc763、分支 perf/arm-error-leaf-20261118，加未提交增量。官方 Z3 d6c9b4fbb；独立 target-arm-error，cargo release/-j8；无需环境变量，用 cargo --config build.rustflags 传链接路径与 rpath。实际命令记录在 checks.json，原始日志在指定树 output/arm-error-leaf-20261118。

红阶段实际出现缺少 Terminal::ExecutionError、LocalFrame.arm_error 的 E0599，后实现。合成原语因不在原语效应表而panic的中间测试，已改用现有not_bool的真实Type错误；不为测试放宽效应检查。最终定向5项通过，7个隔离子测试由父测试逐一启动（单独默认忽略）；覆盖三模式、关闭、结构确定死亡、上层拒绝取消发布、守卫与正常域隔离、周期恢复、义务不得自证、互斥兄弟寄存器事件排除。

最终区域122通过、12忽略，其中7项为上述隔离子入口；去重义务18、共享历史5、配置55通过。isla库新增缓存/CLI2、CLI全4、缓存读+resident配置1通过；JSON/bin两格式错误终态往返及未认证隔离已覆盖。一次误用 --bin isarch arm_error_leaf 筛选0项，未记为验证，已改为 -p isla --lib 后实际2项通过。cargo fmt --check、git diff --check、release isarch构建通过；原有警告保留。

简报的区域137项对应其它候选线；本任务严格从fc7cc763出发，以本树实际可用套件为准，不借入平铺合并等无关源码以凑项数。不跑全仓make solve或重复扩大测试。真实性能、完整DAG与PMP两输入语义门另外记录。

## 实测启动缺陷与 v2

首轮开启 LOAD/STORE 在约22/20秒因 `StatsForkSink` 要求 Fork 事件而panic，全部八请求退出确认；首轮性能无效。v2 在错误点把完整活动守卫保存为快照里的符号，把原错误位置装入既有 `Task.fork_cond`，外层提交统一分配fork编号；继续前沿不会引用失败快照专有符号。区域测试用真实 StatsForkSink 验证发布状态。

另补一个出口证明缺口：如果内层失败以后，外层的继续臂判死，既有保存点回滚会撤掉内层义务。此时在根出口对原失败快照单独判定；SAT/Unknown均拒绝，不用后来正常域排除此错误。新增“外层回滚后仍可证可达”的合成回归。最终v2定向6项／7个隔离子入口、release、fmt与diff均通过；正式性能用isarch-final-v2。

## 同步 isarch 后复验

五分钟试验结束且确认全部请求退出后，将受测 v2 源码提交为 WIP `847ed6a1`。工作树干净后执行 `git merge isarch`，固定另一父为 `ef5e571b`，合并提交 `07aa32fa`。冲突只有 `region_merge_tests.rs` 和 `deferred_assertions.rs`。前者合并两组互补夹具，后者保留上游可选查询接口并补外层回滚后的冻结义务。新增判定使用 `Option<SmtResult>`，结构不确定和无 SMT 未查沿 `None` 传递。根调用从实际 `Some(Unsat)` 取得认证，真实 `Some(Unknown)` 保持拒绝。去重判定、深度与步数默认值来自上游。

`RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1`，使用独立 target、官方 Z3 5.4.0 链接参数。125 通过、12 忽略，共匹配 137，其中 7 个子进程模式由父测试执行。按同版本跑去重 22、共享历史 5、配置 56、区域错误定向 6、isarch 错误叶子缓存和 CLI 2、CLI 组 4、resident 组合 1，全部通过。cargo fmt/diff 检查及 isarch release 构建通过。准确计数与命令见 [checks.json](checks.json)，原日志留在指定工作树。合并前性能记录归 WIP，合并后未重做性能和真实 judge。
