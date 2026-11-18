# 只读核对：生产构建是否启用 SMT 1 分钟超时

只读咨询：不改任何文件（除追加报告）、不跑 cargo build、不跑 isarch、不提交 scheduler 任务。预计 20 分钟内完成。

## 背景
用户要求单次 SMT 查询预算 1 分钟，超时即超时。之前长测里最慢查询约 73 秒、timed_out=0。已知（上轮只读结论）：`--smt-timeout` 参数被解析，但 Cargo 默认 features=[]，没有开 `smt-thread-interrupt` 时没有看门狗；10 分钟阶梯运行的命令没带 `--smt-timeout`，且那个二进制把超时编成 panic 分支；SLOW_SMT 只计 C API 时间，不含 Rust 侧装配。

## 要查清（每条给文件:行号与命令证据）
1. 生产/实验用的 isarch 二进制（scheduler 实际用的那个，查 scheduler 配置里的二进制路径与构建命令）是用哪些 Cargo features 构建的？`smt-thread-interrupt` 是否开启？
2. 不开该 feature 时，`--smt-timeout 1m` 到底有没有效果？（读 isla-lib/src/smt.rs、z3_timeout.rs 与相关 cfg）超时发生时是返回 ExecError::Timeout，还是 panic，还是静默无效？
3. isarch 子命令（src/isarch_main.rs 与 isarch/exec.rs）如何把 `--smt-timeout` 传到 solver？区域合并里的各类查询（分支可行性、布尔证明、臂关闭、出口义务）是否都受同一上限，有没有独立路径绕过？
4. scheduler 提交长测时的命令模板里有没有 `--smt-timeout`？列出各模板。
5. 给出结论：用户要求的"单次 SMT ≤1 分钟"在目前长测里是否真的被执行；若没有，最小修正是什么（只描述，不实施）。

## 规则
中文；先结论后证据；写明未验证项；报告追加到 /data1/baiyifan/workplace/isla-runner/agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/smt-timeout-build-check.md（新文件）；不留脱离进程；不用 workaround。
