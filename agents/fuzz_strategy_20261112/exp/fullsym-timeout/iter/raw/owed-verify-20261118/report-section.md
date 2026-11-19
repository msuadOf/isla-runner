## 欠账验证（isarch@fe2c9e08）

**2026-11-18：两项均通过有限语义签收。** 当前基线构建在本机和4090各完成一次PMP=2两输入探索与judge。sample0未接纳，sample1恰好接纳一次，guard_unique／post_unique均为true；148个前态寄存器、147个后态寄存器、前后内存各1项、终态、result、ret_val及isa_state与已签收结果一致。4090的scope峰值为**4.706GiB**，在60GiB上限内完成、OOM=0，补齐“4090／62GiB以内judge”的实测。两侧探索仍partial，完整DAG和全域等价未验证。

### 版本、输入、选择与预算

- 按[简报](brief-owed-verify.md)，只读使用 `.worktree/isla-verify-20261118`，detached HEAD `fe2c9e08ce961cf00b8b35090ad30772dcbf3bbd`；开始和收尾工作树均干净。独立target构建 `cargo build --release --locked --bin isarch -j 8`，Rust 1.93.1、RUST_MIN_STACK=67108864、官方Z3 d6c9b4fbb／5.4.0；构建耗时1m18s，通过ldd确认使用该库。没有改源码、模型、IR或基础配置，没有提交、合并或push。[来源](raw/owed-verify-20261118/provenance.json)、[构建日志](raw/owed-verify-20261118/build.log)。
- 沿用 `raw/resident-batch-20261118/local-task.json` 的功能参数、原IR `exp/cache/inputs/rv64d.ir`、PMP=2的 `raw/lazy-pmp2-judge-20261117/inputs/pmp2.toml`／base-frozen.toml、两份完整r4输入；不改写前态，不增加过滤或workaround。CLI仍开启defer-exit-check、lazy-z3-scope、witness-eval及原诊断，均为当前配置／CLI入口。两侧实际读取的输入、scenario、base配置与原文件内容一致；没有用哈希或字节身份作样本语义门。[本机任务](raw/owed-verify-20261118/local-task.json)、[4090任务](raw/owed-verify-20261118/4090-task.json)、[本机输入核对](raw/owed-verify-20261118/local-input-check.json)、[4090输入核对](raw/owed-verify-20261118/4090-input-check.json)。
- **提交前预算：两项均T32、逐路径30s、程序墙钟900s、scheduler外限1000s。** 分批恢复使用默认batch_size=T=32；本机scope上限96GiB，4090为60GiB，MemorySwapMax=0。4090实读物理内存62.460GiB，60GiB为保留少量余量的保守选择；全部内存值均有实际scope证据。两项都在首个15分钟窗口内完成，无延长或重复运行。
- 共享daemon已退出，因此使用现有scheduler前台批次，带 `--continue-on-timeout --continue-on-error`；两项分别用nodes白名单固定本机／public-4090server，不选preston。只新建本目录的调度配置副本，不修改基础nodes.conf。初始本机owner被另一实验占用，预检暂报Resource temporarily unavailable；等待其释放后自然准入，没有删除锁、抢占或改变T。

实际调度命令：

```sh
python3 scheduler/scripts/run_remote.py \
  --config agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/owed-verify-20261118/scheduler.conf \
  --batch agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/owed-verify-20261118/batch.json \
  --run-dir agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/owed-verify-20261118/scheduler-run \
  --continue-on-timeout --continue-on-error
```

### 实测结果

| 项目 | 本机 | 4090 |
| --- | ---: | ---: |
| 探索墙钟 | 444.467s | 347.366s |
| 保留路径数 | 3618 | 2847 |
| 完成批次 | 114 | 89 |
| 路径×两输入bind次数 | 7236 | 5694 |
| 累计恢复墙钟 | 49.516s | 43.303s |
| 累计judge墙钟 | 55.935s | 23.565s |
| resident总墙钟，含释放等开销 | 125.151s | 73.125s |
| 同时驻留solver峰值 | 32 | 32 |
| scope峰值／上限 | 5.112／96GiB | 4.706／60GiB |
| scope OOM／oom_kill／oom_group_kill | 0／0／0 | 0／0／0 |
| scheduler确认任务耗时 | 599.614s | 431.370s |
| 逐路径execution-timeout | 292 | 395 |
| 模型异常路径 | 3 | 3 |
| 探索状态／程序返回码 | partial／1 | partial／1 |

两侧全部保留路径均恢复，且每条路径对两输入完成bind；没有首次接纳后跳过剩余路径。恢复、judge及批次释放全部完成，分批solver峰值32符合预期。scope峰值取内核memory.peak，不是轮询最大值；memory.max实读分别为103079215104／64424509440字节，swap.max=0，memory.events的max计数也为0。[本机汇总](raw/owed-verify-20261118/local-summary.json)、[4090汇总](raw/owed-verify-20261118/4090-summary.json)、[本机scope终值](raw/owed-verify-20261118/local-work/scope-final.json)、[4090scope终值](raw/owed-verify-20261118/4090-work/scope-final.json)。

两侧程序返回1、scheduler outcome=error均保留：探索partial及路径超时不构成整条LOAD通过；两输入judge报告已经完整输出。不同节点、保留路径数与探索前缀不同，本表不推版本加速比或内存缩放公式。

### 语义签收口径与证据

两侧都只输出sample1一行，接纳报告均为sample0=0、sample1=1、inconsistent=[]。对关闭侧、历史普通执行模型、此前lazy签收、共享历史签收及resident-batch结果分别比较完整执行状态和唯一性，均一致。

对四份合并执行参照，还核对相同path_signature、99位guard_vector、守卫数量及按各自行guard_order排列后的赋值，均一致。历史普通执行模型采用不同路径形状，其path_signature／守卫结构不作执行状态的语义门；完整差异仍保存在对照JSON中。两节点guard_order的全局记录编号不同，但按顺序对齐的赋值相等，全部Sample字段也相等。这延续此前“记录编号不稳定”的发现，**没有补签旧任务要求的真实同批路径全量／分批逐字节验收**。

[本机逐字段对照](raw/owed-verify-20261118/local-field-comparison.json)、[4090逐字段对照](raw/owed-verify-20261118/4090-field-comparison.json)、[两节点对照](raw/owed-verify-20261118/cross-node-comparison.json)、[只读分析入口](raw/owed-verify-20261118/analyse.py)。每项12个检查全部满足，分别通过有限两输入签收。原始日志、输出行、scope统计和任务参数集中在 `raw/owed-verify-20261118/`；远端通过manage_data fetch取回，另读实际输入链接目标核对内容，归档不保留下载包中的二进制／IR副本。

### 退出与未验证范围

两项均execution_confirmed=true；本轮两个isarch PID均已不存在，两scope均inactive、ControlGroup为空，监督器证据无剩余进程组清理标记。受测源码HEAD与干净状态保持不变。[退出审计](raw/owed-verify-20261118/exit-audit.json)。

运行中另一Codex会话向同一scheduler追加了 `nosmt_mem_load_long_20261118`。本轮两项已全部收尾，无本轮模型进程残留；controller仍为该会话任务服务，未停止controller或取消他路，不能把“本轮结束”写成“整个共享scheduler已退出”。[调度交接](raw/owed-verify-20261118/controller-handoff.md)。

结论仅适用于当前构建、原PMP=2配置、两份具体输入及各自窗口内保留路径。sample0零接纳不证明全域不可达；超时路径、完整PMP=64、STORE、fast模式、任意路径规模的62GiB保证、完整DAG和全域等价均未验证。旧310秒未进入judge和旧96GiB／32GiB失败保留其原版本与窗口，现行基线这两项欠账已补齐。
