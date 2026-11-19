## 共享终态保存历史语义签收

**2026-11-18：6ff879d5 通过本轮有限语义签收，缓存往返检查通过。** PMP=2 两输入的接纳、唯一性、148 个前态／147 个后态寄存器、前后内存、终态、result、ret_val、isa_state 与 `fe2c9e08` 本机已签收结果逐字段一致；sample0 未接纳、sample1 唯一接纳。默认分批 judge 完成全部 2911 条保留路径，scope 峰 **4.763 GiB**、OOM=0。另复用现有非空合并记录缓存回归，实际 **1 项通过**，记录数 **1→1**。探索仍 partial，本轮不签完整 DAG 或全域等价，不执行 Git 提交／合并／push。

### 版本、输入与预算

- 受测树 `.worktree/isla-nosmt-mem-20261118`，分支 `perf/nosmt-memory-20261118`，HEAD `6ff879d59c7669c8ea644eebe5b7536bf45ddd22`；开始与结束均仅有原未跟踪 `target-nosmt-mem/`。未修改源码、模型、IR 或基础配置；只新增本轮调度配置副本与证据。现有 release 构建时间早于提交，无法直接证明对应版本，故保守重建，不用旧 PASS 代替本轮验证。
- 独立 `target-nosmt-mem`；Rust 1.93.1，`RUST_MIN_STACK=67108864`，官方 Z3 d6c9b4fbb／5.4.0，`ldd` 已确认依赖。构建命令 `cargo build --release --locked --bin isarch -j 8`，2m46s 完成；使用 `CARGO_TARGET_DIR=target-nosmt-mem` 及指向官方 Z3 lib 的 `LIBRARY_PATH`／`LD_LIBRARY_PATH`。[来源](raw/nosmt-mem-signoff-20261118/provenance.json)、[构建日志](raw/nosmt-mem-signoff-20261118/build.log)。
- 完全沿用 `raw/owed-verify-20261118/local-task.json` 的模型功能参数：原 `exp/cache/inputs/rv64d.ir`、原 PMP=2 scenario／base-frozen.toml、两份完整 r4 输入；defer/lazy/witness 与原诊断开启，**不开 no_smt**，默认 judge batch_size=T=32。实际输入链接内容及 argv 与原任务核对一致，身份核对只作来源记录，语义由 judge 与逐字段比较确认。[输入检查](raw/nosmt-mem-signoff-20261118/input-check.json)、[任务](raw/nosmt-mem-signoff-20261118/local-task.json)。
- **提交前预算：T32、逐路径30秒、程序900秒、scheduler外限1000秒，本机 public-Super-Server，scope 96 GiB、swap=0。** 沿用原 scheduler.conf/batch 写法、nodes 白名单；带 `--continue-on-timeout --continue-on-error`。缓存回归程序60秒、外限90秒，也通过 scheduler 本机执行，cores 预约仍为32；夹具内部原有单线程执行参数保留，不用于性能对照。没有选择 preston 或调整模型线程数。

正式 judge 调度命令（仓库根目录）：

```sh
python3 scheduler/scripts/run_remote.py \
  --config agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/nosmt-mem-signoff-20261118/scheduler.conf \
  --batch agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/nosmt-mem-signoff-20261118/batch-r2.json \
  --run-dir agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/nosmt-mem-signoff-20261118/scheduler-run-r2 \
  --continue-on-timeout --continue-on-error
```

缓存正式补跑使用同一命令入口、同一 config，将 batch 换为 `cache-batch-r3.json`、run-dir 换为 `scheduler-run-r3`，都在本回合轮询到退出。

### 两输入逐字段结果

| 项目 | 本轮 6ff879d5 本机 |
| --- | ---: |
| 探索墙钟 | 328.396 s |
| 保留路径／完成批次 | 2911／91 |
| 路径×两输入 bind | 5822 |
| 恢复累计墙钟／judge累计墙钟 | 31.283／35.943 s |
| resident总墙钟（含释放等） | 79.257 s |
| 同时驻留solver峰值 | 32 |
| scheduler确认任务耗时 | 424.193 s |
| scope峰值／上限 | 4.763／96 GiB |
| scope OOM／oom_kill／oom_group_kill | 0／0／0 |
| 逐路径 execution-timeout／模型异常路径 | 376／3 |
| 探索状态／程序返回码 | partial／1 |

所有保留路径均恢复并完成两个输入的 bind，91 个批次全部测量完毕，没有首次接纳后跳过剩余路径。程序返回1、scheduler outcome=error如实保留：这是带路径超时的 partial 探索，不是整条 LOAD 通过。[汇总及12项检查](raw/nosmt-mem-signoff-20261118/local-summary.json)、[scope终值](raw/nosmt-mem-signoff-20261118/local-work-r2/scope-final.json)、[原始judge输出](raw/nosmt-mem-signoff-20261118/local-work-r2/judged.jsonl)。

复用原 `analyse.py`，仅增加 `owed_local` 直接参照；12项检查均通过。两输入接纳报告为 sample0=0、sample1=1、inconsistent=[]；唯一输出的 guard_unique/post_unique 均为 true。148／147 个寄存器、前后内存各1项以及全部 Sample 字段一致；相同 path_signature、99位 guard_vector、守卫数量与按各自 guard_order 顺序对齐的赋值一致。全局守卫记录编号字面不同，**没有把编号／哈希作为语义门，也没有跳过守卫赋值比较**。

直接参照 `raw/owed-verify-20261118/local-work/judged.jsonl` 与另外五份历史参照的对应语义检查全部满足。普通执行历史模型不要求相同合并路径结构，保持原分析口径。[逐字段对照](raw/nosmt-mem-signoff-20261118/local-field-comparison.json)、[分析入口](raw/nosmt-mem-signoff-20261118/analyse.py)。两次探索的路径数及窗口不同，不由耗时或峰值差计算版本加速比／缩放比例。

### 缓存DTO有限往返

按照简报允许的“沿用现有缓存读回回归”执行，不追加完整路径缓存长测。受测版本的 `isarch::exec::tests::cache_fuzz_restore_enumerates_same_classes_and_judges_without_execute_ir` 使用现有 save/load 入口，含1条路径、1条非空合并记录（record_id=7）；同时保存 JSON/bin，读回 crosscheck 后逐字段断言完整 CachedPath DTO 相等，其中包含 records 数组。三次 `dto_rebuild` 均 `dto_equal=true`，所以记录数保持 **1→1**，字段、顺序和编号均保留；同夹具的两类 corpus entry 重新认证也通过。

库测试构建 `cargo test --release --locked --lib -p isla cache_fuzz_restore_enumerates_same_classes_and_judges_without_execute_ir --no-run -j 8`；调度器实际运行其独立 target 的库测试可执行文件，参数为完整测试名 `--exact --nocapture --test-threads=1`。实际 running 1 test、1 passed、0 failed，测试0.41s，scheduler确认0.813s，scope峰0.093GiB／OOM0。[缓存任务](raw/nosmt-mem-signoff-20261118/cache-task-r3.json)、[完整日志](raw/nosmt-mem-signoff-20261118/cache-work-r3/raw.log)、[记录数与DTO证据](raw/nosmt-mem-signoff-20261118/cache-summary.json)。夹具会删除它创建的临时缓存，因此保留日志、代码入口及处理后证据；本轮不把该有限夹具推广为2911路径的全量缓存发布验收。

### 准备失败、退出与未验证项

首次启动前本机被另一controller占用，scheduler自然等待约5分钟，没有抢锁、改他路配置或取消他路。随后 r1 两项因本机输入链接遗漏退出127，未执行模型／测试；新 r2 目录补齐 inputs 链接后才完成正式 judge。r2 缓存误选 CLI 测试可执行文件，running 0 tests、返回0，**不计PASS**；改为库测试程序后 r3 才实际1项通过。以上失败和0项筛选全部保留，不覆盖旧日志。[首次失败](raw/nosmt-mem-signoff-20261118/startup-failure.md)、[0项说明](raw/nosmt-mem-signoff-20261118/cache-zero-tests.md)。

共5项调度请求全部 execution_confirmed=true，正式模型执行仅1次；模型PID、全部监督器／timeout PID与进程组均已不存在，5个scope均inactive、ControlGroup为空，OOM0。三个本轮controller均已退出，未停止共享controller或他路任务。受测HEAD与起始工作树状态一致，无Git写操作。[逐项退出审计](raw/nosmt-mem-signoff-20261118/exit-audit.json)。

有限结论只适用于本次版本、原PMP=2配置、两份输入与窗口内保留路径。sample0未接纳不证明全域不可达；超时路径、STORE、PMP=64、no_smt模式本身、任意规模内存上界、全量真实路径缓存、完整DAG和全域等价均未验证。本轮不再扩测试，不提交、不合并、不push；候选可交后续合入流程，既有长测结果仍按原版本与窗口解释。
