# F_MADD_TYPE_D 的 accrue_fflags 慢查询

**慢在 Z3 展开三次 FMA，再判定 5 位 `fflags` 会不会变化。** 4090 的 60 秒档记录到 15 次原生查询，11 次返回 SAT，累计 296.90 秒，占该档停止前已记录 Z3 查询时间的 98.7%。另有 4 次随程序到限中断。建议先让符合合并条件的两臂带守卫汇合。该档同一分支已有 20 次成功汇合，区域内累计 0.302 秒，原生查询为 0。 [计数与耗时][summary] · [60 秒原始日志][log60]

## 查询规模

| 4090 程序／外限，均为 `-T 32` | 进入原生查询 | 返回 SAT／到限中断 | SAT 累计／最长 | 成功汇合，区域内原生查询 |
| --- | ---: | ---: | ---: | ---: |
| 30／55 秒 | 15 | 1／14 | 17.48／17.48 秒 | 10 次，0 查 |
| 60／85 秒 | 15 | 11／4 | 296.90／47.17 秒 | 20 次，0 查 |

两档进入原生求解的目标都是 `old != (old | flags)`。两种取值都可通过原语的求解与已有见证检查，这两档原生调用只观测到不等侧。15 次调用都在事务深度 0，完整条件装入独立 solver，无额外 assumption。60 秒档两份探针公式有 85 条原生断言。目标为 **910／900** 个唯一 AST 节点，前缀为 **492／492** 个，合计 **1,400／1,390** 个。每次原生查询展开后 Z3 记录了 **18.74–18.80 万**个 SAT 变量。线程计时累加，程序分别于 33.06／61.27 秒退出 124，路径缓存为 `partial`，执行错误路径为 0。 [原生探针][log60] · [30 秒终态][run30] · [60 秒终态][run60]

- `softfloat_symbolic_f64.sail:74–78` 的 `riscv_f64MulAdd` 生成一次 FP64 FMA。 `ieee_fp_exceptions.sail:698–710` 的 `ieee_fma64_exceptions` 再用 FP128 向下、向上各算一次 FMA。 `ieee_f64_rounded_exceptions` 用两个宽结果比较溢出和微小量阈值，并与扩宽后的 FP64 结果比较是否精确。逐位投影显示 OF 依赖两次 FP128 FMA，UF／NX 依赖全部三次，NV 来自分类，DZ 恒无变化。两个查询前缀均没有 FMA。 [FP64 调用][sailwrap] · [FP128 调用][wide] · [阈值比较][round] · [两份公式统计][formula]
- 同版 Z3 对两个快照冷重放，单查限时 8 秒，外限 10 秒。原式两份到限。只把两次 FP128 FMA 结果换成新鲜符号，SAT 变量降至约 5.1 万，两份仍到限。只抽象 FP64 FMA，变量约 15.7 万，一份到限、一份 4.95 秒返回 SAT。三次结果都抽象后，变量约 1.33 万，两份分别 0.078／0.083 秒返回 SAT。对照保留各自的路径前缀，新鲜符号放宽了约束，这组数据用于定位成本。 [原式与单宽度对照][replay] · [三次全部抽象][replay_all]

## 条件为何被查，哪些地方可省

`fdext_regs.sail:523` 是显式 `if`。冻结 IR 先在比较位置调用 `neq_bits`，然后以返回值执行 `Jump`。 `equal_bits` 经 `try_concretize_bool_exp` 尝试证明比较恒真或恒假，两侧都可达时返回符号值。写入 `fcsr[FFLAGS]` 及调用 `dirty_fd_context_if_present` 在真臂。到达共同出口时，两臂都调用 `fflags` 和 `fcsr` 回调。脏状态更新和 `mstatus` 回调仍受真臂及 `hartSupports(Ext_F)` 守卫。 [Sail 分支][branch] · [脏状态写回][dirty] · [比较原语][primop] · [布尔具体化][proof]

有限域和结构判定能证明局部情形。比较等价于 `(~old & flags) != 0`，旧位全为 1 或新增位全为 0 时恒假。两份快照里，前缀均不引用旧 `fflags` 的来源符号，因此已有满足前缀的见证可取旧位全 1 来见证相等。不等侧仍需要某个异常位为 1 的真实浮点输入。枚举旧域的 32 个取值只解决掩码，当前的有限域处理无法因此判定这些浮点谓词。这与上轮只改旧位试值仍触发慢查询的结果一致。 [位投影与前缀][formula] · [上轮见证试改](result-vec-fp-fix22.md)

## 候选

1. **优先让可合并的分支带守卫进入区域。** 对能静态确认比较结果只流入合格 `Jump` 的情形，保留符号布尔值，跳过原语的恒值证明及入口逐臂可行性查询。否则慢查询会从原语移到 `Jump`。两臂分别保留条件及其否定作为守卫，合在一起仍覆盖原前缀。沿用现有事务、写回及出口认证，保留 `fcsr`、`mstatus` 的条件事件、回调顺序和可达断言的守卫。 `fcsr` 的合并值可以直接用 `old | flags`，因为假臂此前提下该值等于 `old`。按同一进度，目标为每 15 次同形比较至多 1 次原生查询，并检查耗时是否转移到出口认证或见证生成。现行执行已有 20 次成功汇合，尚未验证先准入的收益。 [Jump 可行性检查][jump] · [出口认证][exit]
2. **若出口或见证仍被浮点公式拖住，再做共享乘积和舍入的精确原语。** `fp_fma` 已经直接接入 `Z3_mk_fpa_fma`，热点是 `ieee_fma64_exceptions` 为异常位重复计算宽 FMA。候选是用来自 FP64 输入的 53×53 位尾数乘积、对阶和粘滞位，统一推导结果与 OF／UF／NX，避免把两次宽 FMA 和一次窄 FMA 各自展开。保留 NV 的输入分类，验证五种舍入方式、临界值、消去、次正规数和所有异常位。首轮验收目标是同一快照的 SAT 变量由约 18.8 万降至 1.9 万以下，并复测原站点。仅抽象 FP128 仍到限，因此原语候选需要同时压低剩余 FP64 展开成本。 [原生 FMA][native] · [离线诊断][replay]

## 复现

基点为建工作树时的 isarch `79d97c830292aa01f88ac0840ab652ed144d7a5c`。短测期间主线推进到 `89b0135e`，本轮保留原基点以便同输入分析。Sail `446fb477`、Sail-RISC-V `2edce019` 的冻结 RV64D IR 和原 TOML 沿用 clause-screen2。使用 Rust 1.93.1、Z3 5.4.0.0 `d6c9b4fbb`。30 秒版只采原生计时和统计，原始快照的枚举与变量名冲突。60 秒版用现有命名式重放取可解析公式，同时直接统计真实查询的 AST。两组探针仅增加观察，生产修复尚未实施。 [输入版本][inputs] · [30 秒补丁][initial] · [60 秒补丁][patch]

从仓库根目录执行。使用新的批次名，以保留本轮证据。 [运行脚本][script] · [60 秒参数][argv] · [统计脚本][analyze] · [重放脚本][replay_script]

```bash
evidence="$PWD/output/fflags-diag27-20261130"
tree="$PWD/.worktree/isla-fflags-diag27-20261130"
tag="repro-$(date +%s)"
git -C "$tree" apply "$evidence/probe.patch"
(cd "$tree" && cargo --config "env.ISLA_Z3_PREFIX=\"$HOME/.local/opt/z3-official-d6c9b4fbb\"" \
  --config profile.release.debug=0 build --offline --locked --release --bin isarch -j 12)
python3 "$evidence/prepare.py" "$tag" 60 85 public-4090server
python3 scheduler/scripts/run_remote.py --execution-backend process --node public-4090server \
  --run-dir "$evidence/scheduler-$tag" --batch "$evidence/$tag/batch.json" \
  --continue-on-error --continue-on-timeout
python3 "$evidence/retrieve.py" "$evidence/scheduler-$tag" "$evidence/$tag"
python3 "$evidence/summarize.py" "$evidence/$tag"
python3 "$evidence/z3-bindings.py" "$(realpath ../../z3-src-d6c9b4fbb)" \
  "$HOME/.local/opt/z3-official-d6c9b4fbb" "$tree/target/z3py"
/usr/bin/python3 "$evidence/analyze.py" "$evidence/$tag"
python3 "$evidence/replay.py" "$HOME/.local/opt/z3-official-d6c9b4fbb/bin/z3" "$evidence/$tag"
git -C "$tree" apply -R "$evidence/probe.patch"
```

[summary]: ../../output/fflags-diag27-20261130/summary.jsonl
[log60]: ../../output/fflags-diag27-20261130/probe-60-4090/observed.log
[run30]: ../../output/fflags-diag27-20261130/probe-30-4090/result.json
[run60]: ../../output/fflags-diag27-20261130/probe-60-4090/result.json
[formula]: ../../output/fflags-diag27-20261130/probe-60-4090/formulas.jsonl
[replay]: ../../output/fflags-diag27-20261130/probe-60-4090/cold-replay.jsonl
[replay_all]: ../../output/fflags-diag27-20261130/probe-60-4090/cold-replay-no-fma.jsonl
[sailwrap]: ../../sail-riscv/model/extensions/FD/softfloat_symbolic_f64.sail#L74
[wide]: ../../sail-riscv/model/core/ieee_fp_exceptions.sail#L698
[round]: ../../sail-riscv/model/core/ieee_fp_exceptions.sail#L294
[branch]: ../../sail-riscv/model/extensions/FD/fdext_regs.sail#L521
[dirty]: ../../sail-riscv/model/extensions/FD/fdext_regs.sail#L110
[primop]: ../../isla/isla-lib/src/primop.rs#L1141
[proof]: ../../isla/isla-lib/src/primop.rs#L145
[jump]: ../../isla/isla-lib/src/executor.rs#L2793
[exit]: ../../isla/isla-lib/src/executor/region_merge.rs#L1122
[native]: ../../isla/isla-lib/src/smt.rs#L1814
[inputs]: ../../output/clause-screen2b-20261129/provenance/sha256.txt
[initial]: ../../output/fflags-diag27-20261130/probe-initial.patch
[patch]: ../../output/fflags-diag27-20261130/probe.patch
[script]: ../../output/fflags-diag27-20261130/run.py
[argv]: ../../output/fflags-diag27-20261130/probe-60-4090/argv.json
[analyze]: ../../output/fflags-diag27-20261130/analyze.py
[replay_script]: ../../output/fflags-diag27-20261130/replay.py
