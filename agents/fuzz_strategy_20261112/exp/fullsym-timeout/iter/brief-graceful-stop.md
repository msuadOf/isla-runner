# 简报：整场到限（或收到 SIGTERM）时协作停止并发布 partial 缓存

## 背景
[result-long-1125.md](result-long-1125.md)「到限行为与 partial 缓存」：当前 `isarch solve-state` 收到 SIGTERM 只补写诊断然后终止，**整场到限没有发布缓存**（`cache/LOAD` 未创建）。上次放宽超时的 2 小时 LOAD、这次长测都因此留不下 bincode；T2 要用 LOAD／STORE 的 bincode 做 fuzz，长测永远拿不到。`--timeout`（单路径限时）和 `--on-path-timeout dead` 只管单条路径。现有发布器已能写 `completeness: partial`：`src/isarch/exec.rs:3046`（探索收尾）、`3129`（缓存入口）、`src/isarch/path_cache/publish.rs:248`（manifest 重命名发布）；信号处理在 `isla-lib/src/executor/stats/merge_diagnostics.rs:1060`（`SnapshotReporter` 只登记信号后恢复默认动作重新投递）；执行器入口在 `isla-lib/src/executor.rs:4049`。

## 要做
1. **整场程序限时与协作停止**：新增 CLI／TOML 的程序级限时（命名对齐现有风格，放在合适位置——它属于运行控制，不要放进 `execution_limits` 的探索限制类里；先看 `isla/specs/isarch-cli.md` 里现有分类再定，说明理由）：`--program-timeout <时长>`（0 或缺省为不限）。到限，以及收到 SIGINT／SIGTERM 时，进入“协作停止”：所有工作线程在下一个安全点（每个区域步或任务边界，参考现有取消机制 `smt-thread-interrupt`、path 超时检查）停止领取新工作并退出；已完成的路径和已发布的区域结果保留；**未完成的工作**（队列里的任务、在途路径）登记为“未完成”（理由类别新增一类“整场限时中止”，进入现有拒绝原因分类和 `category_counts`），不当作错误叶、不 panic、不吞掉；然后走现有收尾，用现有发布器写 `completeness: partial` 的 manifest 和 bincode 分片，退出码有区别于正常完成（建议 124，对齐 `timeout`），并在日志与 manifest 里记录限时原因。
2. **不变量**：停止点绝不能产生不完整或自相矛盾的 DAG 叶；在途路径要么整条丢弃并计为未完成，要么按现有 `partial_commit_prefix` 规则提交已证前缀——沿用现有语义，不新增语义。manifest 的 partial 必须诚实（不能标 complete）。已发布缓存须能被 `--path-cache-read ... --path-cache-encoding bin --path-cache-recompute-facts` 读回并通过 `--check-samples` 抽样；若读回器对 partial 有要求就按其要求。
3. **TDD**：先写红测：小夹具（例如 Sail 夹具 I 系列或区域臂夹具）设极短程序限时，断言：退出码 124、manifest 为 partial、已完成路径可读回、未完成项被记数；SIGTERM 版测试用子进程发信号；限时为 0 时行为与现在逐项一致。再实现。
4. **验收**：isla-lib release 全库（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6、区域臂组、`cargo fmt`、MRET 冒烟；一场本机 `-T 64` 的 LOAD，`--program-timeout 300s`，确认到限后 20 秒内发布 partial 缓存并能读回（读回命令见 specs；缓存放 /data1）。
5. 与在途工作树的冲突：`isla-incr-rewrite-20261124`（W）和 `isla-scalar-persist-20261124`（V）在改 `smt/`；你的改动集中在 `src/isarch/`、`executor.rs` 的停止检查与信号处理，尽量少碰 `smt/`。
6. 不加探索限制；不用环境变量；旧写法不保留兼容；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。报告：`result-graceful-stop.md`（先结论后例子，含新增选项的 specs 说明片段）。
