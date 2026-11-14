# 第4块收尾：计时诊断已合入本地主线

**已合并。Isla主线 `isarch` 为 `2542b1f590accc8ed4ee8b9f2b8ffa134180ce22`，父仓库gitlink随本报告更新；未push。** 本轮只审最终9件文件，没有发现新的阻止合并问题，也没有新增源码修复。上一轮修好的位置缩略名碰撞与计数不变量检查已保留。通用查询复用实验已经撤回，本轮只合入逐区域计时诊断。

**指定检查全部通过，计时工作树已经删除。** 计时2项、诊断6项及单跑的 `merge_diagnostics_tests` 5项均通过，后5项与前6项重叠，共8项不同测试；格式检查、独立target完整release构建通过。小证据先保存到 `impl-4-evidence/`，再移除 `.worktree/isla-timing-20261114`；它原来就是detached HEAD，没有关联分支需要删除。消融工作树及其他工作树保留。

## 本次合入改变什么

以前只有合并次数和拒绝理由，现在开启 `--merge-diagnostics summary|detail` 后，还能看到各区域尝试花了多少时间、其中多少是真实SMT求解，以及区域外求解的成本。例如内层成功、外层最终因 `step_budget` 回滚时，已经花掉的内层成本归到该外层拒绝；不会因为回滚而从诊断里消失。

关闭时，除开关检查外，不增加新时钟、计时锁、线程局部栈访问或计时表分配；未做纳秒级性能测量。查询策略、合并预算、输入前态和保护条件均未改。`query.rs`、`query_tests.rs` 与起点 `4c3557c4` 一致，没有应用 `opt-tracked.patch`。

只审本块7件已有文件增量及2件新模块。已检查嵌套包含／独占／根成本、SMT与模型取值分开、位置溢出、锁顺序、周期快照及信号收尾。新增源码、日志格式和测试中的模型专用名称命中0；中文注释与内部不变量直接失败符合局部规则。[审查记录](impl-4-evidence/merge-4/review.md)。

候选起点和合入前主线均为 `4c3557c443dd6d537d39429a8045fb1179a9e47d`，没有主线前进或冲突。候选提交后正式 `isarch` 直接快进到上述提交，没有重写主线历史。提交使用原git身份 `msuad <1445617868@qq.com>`，说明含前后对比例子及要求的Claude共同署名。

## 验证命令与结果

在原计时工作树执行，独立构建目录为根目录 `.tmp/generic-merge-4/target`：

```sh
export CARGO_TARGET_DIR="$PWD/../../.tmp/generic-merge-4/target"
export RUSTFLAGS="-L native=$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
cargo fmt --all --check
cargo test -p isla-lib --lib --no-run --features smt-thread-interrupt -j 8 --message-format=json
cargo build --release --features smt-thread-interrupt -j 8
```

从cargo JSON定位唯一 `isla_lib` 测试程序，原生执行，不使用显式loader；设置同版Z3的 `LD_LIBRARY_PATH`、`RUST_MIN_STACK=67108864`，分别过滤 `merge_timing`、`merge_diagnostics`、`merge_diagnostics_tests`，均带 `--test-threads=1`。

| 检查 | 本轮结果 |
| --- | --- |
| fmt | PASS |
| 测试程序编译 | PASS，cargo报告1分04秒 |
| 计时2项 | 2通过，0失败 |
| 诊断6项（含真实执行观察性检查） | 6通过，0失败 |
| 诊断模块过滤 | 5通过，0失败；与上行重叠 |
| 全部默认release目标，启用 `smt-thread-interrupt` | PASS，cargo报告3分06秒 |
| 源码与暂存增量空白检查 | PASS |

测试与构建对应的生产代码树与提交一致，只有提交元数据随后变化。编译警告保留，没有扩大范围清理。没有重跑全库、全Clause、两小时探索或18份历史judge。[结构化验证记录](impl-4-evidence/merge-4/verification.json)。原release程序保存在独立target，未覆盖其他二进制。

## 原实验结论与限制

以下来自第4块冻结实验 `impl-4-result.md`，不转署为本轮新测：完整LOAD／STORE的区域外真实求解为24126.295／24460.138线程秒，是最大的共同成本；区域内最大的浪费为 `step_budget`，占根成本39.76%／31.84%。这些是线程累计墙钟，不是进程CPU占比。

通用查询复用冷快照的改法负收益：LOAD诊断1970.572秒complete，候选7320.843秒外限结束、无DAG；STORE区域外SMT由24460.138增至85480.639线程秒。LOAD同节点但时段和负载不同，STORE跨节点，不算纯版本加速比。改法已撤回，不能宣称本轮取得提速。

原每场景6新＋3旧代表共18份完整judge通过，只覆盖那些具体输入；不证明全输入域等价，也不为没有DAG的LOAD失败候选签语义。当前仍需另议区域外求解及大区域回滚成本的优化。

## 父仓库边界与清理

父仓库通过独立索引提交gitlink、本报告、4份共享文档的本轮增量及本轮小型收尾记录；不会把原先已暂存的实验文档、T1状态、scheduler配置等带入。共享文档原有暂存／未暂存内容保留；议题摘要也已同步本轮状态，保留它原先的暂存边界。

计时工作树移除前，已确认干净、提交可由 `isarch` 到达，并保存小于20MB的审查、构建／测试日志及源码补丁；两份新增源码与原 `final-merge_timing*.rs` 证据一致。移除后，其他worktree登记逐项相同，`.worktree/isla-ablation-20261114` 仍在。没有操作T1运行目录或 `sail-riscv`，没有删除其他工作树，也没有新调度任务或留下构建进程。[清理记录](impl-4-evidence/merge-4/cleanup.json)。
