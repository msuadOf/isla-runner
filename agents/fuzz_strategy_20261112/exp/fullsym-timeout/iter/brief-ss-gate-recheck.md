# 简报：SS 整场停止的 60 秒发布门槛复验（只跑实验，不改代码）

背景：SS（整场停止可打断化简并发布 partial 缓存）已合入 `isarch@c06bd9a4`，现主线 `isarch@832598ef`。900 秒 LOAD 实测到限后 11 秒发布 partial manifest；合并后复验一次 82 秒、一次卡在文件系统同步（btrfs 写入慢）。需要在磁盘当前状态下复验“到限后 60 秒内完成发布”。见 [result-stop-simplify.md](../../../../../.worktree/isla-stop-simplify-20261125/result-stop-simplify.md)（只读它的结论与复现命令）。

做法：
1. 在工作树 `.worktree/isla-ss-gate-20261126`（`isarch@832598ef` 的分离头）里 `cargo build --release` 得到 isarch。如构建慢，复用已存在的 `.worktree/isla-overlay-reg-20261126/target/release` 里同提交的二进制亦可（该提交为 `isarch` 合并前的 OV2 分支，不同，故优先自己构建）。
2. 用 SS 报告里的复现方式，经 scheduler 在本机各跑 LOAD 与 STORE：`--program-timeout 300`、`-T 64`，到限后记录从到限时刻到 manifest 写完、进程退出的秒数；各跑 2 次（一次日志写 /dev/shm 再收回，一次直接写 /data1），共 4 场，可两两同时。磁盘卡住导致收尾缓慢，重试一次即可。
3. 报告：每场的到限秒、发布完成秒、总退出码、manifest 是否可读回（`--check-samples` 或报告里的读回命令）、最慢的阶段（用 `strace -f -tt` 或日志时间戳定位；若有卡在 D 状态的线程，记下栈）。结论只能是：（a）四场均 ≤60 秒；（b）有超过 60 秒的场次，列出原因（磁盘还是代码）和最小复现；（c）数据不足，说明还需要什么。

规则：中文；只读，不改代码、不提交、不改 STATUS.md；输出放 /data1；不要留脱离会话的进程，长任务交 scheduler 并在本回合内等到结果；报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-ss-gate-recheck.md`，先结论后例子。
