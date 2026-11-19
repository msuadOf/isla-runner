# 受测版本与输入

- Isla 基线 `966486b7140dff4a49876f6872d8b4680cba3dfb`。基线默认行为样本复用相同版本的 `raw/sail-revert-20261118/tools/isarch-fixed`，其来源见该任务 `plan.md` 和 `isarch-build.log`。
- 真实实验冻结同一候选二进制 `target/official/release/isarch`，构建见 `release-final.log`。它含有限域结构层、执行器与诊断。现行源码另补重复绑定守卫，现实验继续按先前二进制完成。仅含重绑守卫的阶段回归见 `rebind-green.log`、`test-final-*.log` 和 `release-rebind-final.log`。
- Cargo 与 rustc 1.93.1，官方 Z3 5.4.0.0（`d6c9b4fbb`）；release 使用 `--locked --bin isarch --features smt-thread-interrupt`。单元测试通过 `LIBRARY_PATH` 与 `LD_LIBRARY_PATH` 链接同一官方库，所用测试线程栈 64 MiB。实验功能开关由 CLI/TOML 设置，运行器用显式加载器和其库路径。
- 默认 IR 为 `exp/cache/inputs/rv64d.ir`。还原 IR 为另外任务的 `raw/sail-revert-20261118/trial/rv64d.ir` 的冻结副本，来源见其 `trial/provenance.txt`。LOAD 配置主体来自原 whole-clause 的全部前态与平台配置，试验只补 path merge、solver、diagnostics 表和枚举布尔 CLI。
- 指标按 `merge_timing_summary` 的最后累计快照读取全部已完成区域根结果，按 `PATH_CACHE_TERMINAL` 统计实际记录的正常与 Sail 异常终态。枚举实际 SMT check 只指 `fork_symbolic_value` 已返回调用内的求解器 check；排除模型求值和入口之外的原语／前缀查询。远端原始数据用 scheduler 的 `manage_data.py fetch` 读取已确认的 attempt，未重新执行。

- 追加验证使用同基线、包含有限域条件剪枝与派生值投影的最终候选 `target/official-final/release/isarch`。构建见 `release-addition.log`，实际任务参数见 `batch-addition-30.json` 和各项 `task.json`。当天旧的 12 个请求全部沿用各自已冻结版本。
