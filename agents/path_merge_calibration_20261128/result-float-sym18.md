# float-sym18 浮点 clause 到限诊断

**两个向量代表主要消耗在逐元素推演、汇合及出口认证。标量 `F_MADD_TYPE_D` 主要消耗在 `accrue_fflags` 的 Z3 查询。** 向量 `FVFMATYPE` 的 30 秒档记录到 853 次 `fp_fma` 构图，累计约 0.093 秒。两条向量的 60 秒档中，逐元素出口认证重放累计 72.82／35.07 秒。在标量的 30 秒档中，`accrue_fflags` 单站点占已记录 Z3 查询累计时间的 98.7%。 [分站统计][sites] · [任务简报](brief-clause-fix18.md#float-sym18浮点-18-项与待定位-5-项到限sol-high先诊断)

优先候选是把向量循环不变的控制量在入口分片，把逐元素认证改成复用片入口前缀的批量认证。标量单独验证延后 `fflags` 更新条件的可行性查询。下文的 10 倍是局部目标，整条 clause 的收益待实测。

## 三处热点

秒数为各工作线程实测墙钟的累计值，可超过程序限时。汇合计时扣除了嵌套区域计时，仍包含区域自身的推演及认证。到限中的记录为停止前已花的时间，两类计时不相加。 [分站统计][sites]

| Clause | Sail 位置与函数 | 次数 | 累计秒数 |
| --- | --- | ---: | ---: |
| `FVFMTYPE` | `vext_fp_vm_insts.sail:137`，`execute@36527` 的运算选择区域；在途样本见 `fp_gt`（`vext_fp_utils_insts.sail:258`） | 256 次完成汇合，另 32 次因到限停止 | 完成 **213.95**，停止前 **1,102.12**。这些区域内部记录的实际 Z3 check 时间为 0 |
| `FVFMATYPE` | `ieee_fp_exceptions.sail:56`，`ieee_operand_invalid@2` 的 NaN 条件汇合 | 5,232 次完成汇合 | **313.27**，区域内部记录的实际 Z3 check 时间为 0 |
| `F_MADD_TYPE_D` | `fdext_regs.sail:523`，`accrue_fflags` 的布尔证明 | 9 次已返回的 Z3 check | **123.01**，单次最长 **19.11**。原 120 秒档 15 次累计 **423.74**，最长 **79.10** |

`FVFMATYPE` 的 `execute@29580`（`vext_fp_insts.sail:1089`）另有 214 次成功汇合累计 195.41 秒、32 次在停止前累计 510.61 秒。60 秒档两条向量总共记录到 2,006／1,583 次 Z3 check，累计 18.51／14.87 秒。旧 600 秒档的 `finish_arrivals` 采样在 `riscv_f64_result_bits`（`softfloat_symbolic_f64.sail:12`）、`riscv_f16MulAdd`（`softfloat_symbolic_f16.sail:43`）及 `fp_ge`（`vext_fp_utils_insts.sail:270`）分别有 8／8／11 个任务编号，最大快照年龄为 189.26／183.52／146.87 秒。快照年龄是距最后更新的时间。60 秒探针未记录到耗时 ≥10 毫秒的 `JoinPlan::prepare`，长档快照所示等待仍缺子阶段计时。 [分站统计][sites] · [旧档位置](result-clause-screen2.md#600-秒补测)

### 逐元素出口认证

| Clause 与 Sail 位置 | 60 秒档认证次数 | 每批最多义务 | 总计（秒） | 前缀重放（秒） | 认证查询全过程（秒） |
| --- | ---: | ---: | ---: | ---: | ---: |
| `FVFMATYPE`，`execute`，`vext_fp_insts.sail:1081` | 214 | 24 | 108.34 | 72.82 | 33.75 |
| `FVFMTYPE`，`execute`，`vext_fp_vm_insts.sail:131` | 256 | 23 | 49.09 | 35.07 | 13.45 |

两站点单列出的查询目标化简分别累计 0.0052／0.0065 秒。另在 `FVFMTYPE` 的一份 22 秒调用栈快照中，16 个线程出现 `Z3_simplify`，其中 9 个堆栈经过出口义务检查，7 个经过有限域上界检查。单次栈采样只用于定位调用链。认证计时包括定义重放及其内部化简，表中数字可用于判断重放开销。 [分站统计][sites] · [调用栈][stack] · [出口认证实现](../../isla/isla-lib/src/smt/deferred_assertions.rs#L565)

### 控制量与循环

- `FVFMATYPE` 的 `get_num_elem`（`vext_control.sail:257`）在 30 秒档的 24 次调用均收到具体 SEW（16／32／64，各 8 次）与符号 LMUL。所记录的 80 次 `read_vreg` 仍收到符号 `num_elem`。`FVFMTYPE` 对应 18 次（每个 SEW 各 6 次）及 36 次。`vl`／`vstart` 在两条向量的掩码准备中仍以符号值读入。本轮未见这些控制量的循环入口分片记录。元素循环上界取自 `num_elem`，冻结 VLEN=128 下，SEW 16／32／64 的最大元素数为 64／32／16。`vl`／`vstart` 决定其中哪些元素活动。 [向量循环](../../sail-riscv/model/extensions/V/vext_fp_insts.sail#L1053) · [掩码准备](../../sail-riscv/model/extensions/V/vext_utils_insts.sail#L325) · [调用日志][logs]
- `FVFMATYPE` 的 30 秒档，`riscv_f16MulAdd`／`riscv_f32MulAdd`／`riscv_f64MulAdd` 的 67／70／156 次可见调用全部收到符号 RM。`FVFMTYPE` 在入口检查 RM 合法性，逐元素比较没有 RM 参数。`F_MADD_TYPE_D` 记录到 36 次 `riscv_f64MulAdd`，其中 20 次 RM 为具体值（0 至 4 各 4 次），16 次为符号。传给 `accrue_fflags` 的 24 次参数都包含符号位。两条向量的调用记录达到 10 万行上限，以上调用数统计到日志截断处。完整短档的区域和查询计数另行记录。 [RM 来源](../../sail-riscv/model/extensions/FD/fext_insts.sail#L51) · [调用日志][logs]

## 建议验证的候选

1. **循环入口一次分片，逐片复用认证前缀。** 在 `execute` 的向量元素循环前，以共同前缀按可达的 `(SEW, LMUL)`、有效 `vl/vstart` 区间及运算枚举分片。对 `FVFMATYPE` 再按合法 RM 分片，片内保留元素数据、活动掩码和异常事实的守卫。出口认证先尝试证明与数据无关的下标及宽度条件，其余义务保留各自的守卫和前序条件，按同一片的前缀批量重放。候选目标为相同轮次下两份逐元素重放次数 **214 → ≤21**、**256 → ≤25**。循环不变的运算枚举在满片上最多由 64 次分派降至 1 次，需同时核对分片数和共享前缀的开销。 [循环](../../sail-riscv/model/extensions/V/vext_fp_insts.sail#L1080) · [认证位置](../../isla/isla-lib/src/smt/deferred_assertions.rs#L510)
2. **保留 NaN 分类的守卫，复用纯谓词求值。** 在相同宽度、相同输入表达式及适用守卫下复用 `ieee_operand_invalid` 中的 `ieee_is_nan/ieee_is_snan`，重点核对广播的标量源跨元素及运算枚举的重复。目标先量化 5,232 次汇合中实际可共享的比例，直接成本降到约 1/10 再接受该候选。 [分类位置](../../sail-riscv/model/core/ieee_fp_exceptions.sail#L53)
3. **保留 `fflags` 更新守卫，以同一前缀认证代替逐臂高代价证明。** 在一般区域准入中试验对满足副作用合并条件的分支先提交带守卫的状态更新，再在既有认证边界检查；保留 CSR 回调和脏状态更新的原守卫。分别比较 RM 已具体与动态 RM，目标是按相同进度把 `fdext_regs.sail:523` 的本机 30 秒档累计查询由 **123 秒压到约 12 秒**。原 `fflags` 输入与新生成的异常位保留为数据，避免额外枚举 32 个 `fflags` 值。 [分支](../../sail-riscv/model/extensions/FD/fdext_regs.sail#L521) · [区域准入](../../isla/isla-lib/src/executor/region_merge.rs#L321)

## 待定位五项与覆盖范围

| Clause | 定位 | 证据 |
| --- | --- | --- |
| `F_MADD_TYPE_D` | `accrue_fflags`，`fdext_regs.sail:523` | 30／55 秒档，9 查累计 123.01 秒 |
| `MVVMATYPE` | 向量整数范围证明，`core/arithmetic.sail:93`、`vext_control.sail:281` | 原 600 秒档 134.06 秒完成。两站各 1,680 查，累计 338.26／285.22 秒 |
| `MVXMATYPE` | 向量整数范围证明，`core/arithmetic.sail:93`、`vext_control.sail:281` | 原 120 秒档分别 1,600／1,519 查，累计 295.89／238.40 秒 |
| `WMVXTYPE` | `execute`，冻结 IR 的 `vext_arith_insts.sail:2501–2504`，范围证明 | 当前 30／50 秒档共 263 查，累计 259.83 秒。当前 Sail checkout 对应 2470–2473 行 |
| `VGMUL_VV` | `get_velem_quad`，冻结 IR 的 `vext_utils_insts.sail:258`；`execute`，`zvkg_insts.sail:81` 循环内寄存器写回 | 当前 30／50 秒档前者 72 查累计 2.45 秒；后者有 11 次 `UnknownDeferredMode` 拒绝，累计 8.81 秒。冻结 IR 已将 `gf2_poly_mul_mod` 调用接入 Isla 原语（`zvkg_insts.sail:86`）；下一候选优先核对组下标的具体化与写回 |

浮点 18 项中，新跑代表为 `FVFMATYPE`、`FVFMTYPE`。其余 16 项沿用短档位置作为线索，热点归因仅签收上述代表。 [120 秒全表](../../output/clause-screen2b-20261129/results.tsv) · [600 秒全表](../../output/clause-screen2b-20261129/results-600.tsv) · [分站统计][sites]

## 复现与执行记录

- 当前基点 `f41ed31b35f6b8bb6ae9dc3ac90953580cffac03`。三条浮点 probe 使用临时只读计时补丁，ELF Build ID 为 `6107e1f836b93db47c1edf80eee3d71ad6726b82`。另两条 stock 和调用栈采样使用同基点的 `join-2h13` 冻结探针 `7dd3e0bf…f45bb634`。冻结 RV64D IR 为 `94c807fa…646922f`，Z3 5.4.0.0（`d6c9b4fbb`），Rust 1.93.1。冻结 TOML 仅在调度探针副本开启现有 `call_census`。 [冻结来源](../../output/clause-screen2b-20261129/provenance/sha256.txt) · [补丁][patch] · [构建日志][build] · [实际参数](../../output/float-sym18-20261129/FLOAT_SYM18_probe_FVFMATYPE_60/argv.json)
- 4090 调度节点已有持锁会话。本轮复用本机 scheduler，在 `-T 32`、`--tastic default` 下先做 30 秒档，再将两条向量扩到 60 秒以捕捉后续轮次。程序限时／外限为 30／50（stock）、30／55（probe）、60／85 秒（probe），另外三次本机调用栈采样为 30／50 秒。调度七项均确认程序返回 124、缓存为 `partial`、执行错误路径数为 0。七项均已退出。共享机负载与诊断日志会影响墙钟，调用栈采样也会停住进程。 [调度终态](../../output/float-sym18-20261129/scheduler-final.json) · [调用日志][logs]
- 临时构建工作树为 `.worktree/isla-float-sym18-20261129`，私有分支 `perf/float-sym18-20261129`。调度任务退出后已移除工作树和其中的构建缓存。诊断补丁保存在证据目录，生产修复留待确定方案。本次新增提交数为 0。

从仓库根目录构建并复现 60 秒档。使用同一版本输入时，给 `prepare.py` 传一个新批次标签，避免覆盖证据目录。按节点可用性提交生成的批次。 [运行脚本][run] · [制单脚本](../../output/float-sym18-20261129/prepare.py) · [本机批次](../../output/float-sym18-20261129/batch-probe-60.json)

```bash
evidence="$PWD/output/float-sym18-20261129"
tree="$PWD/.worktree/isla-float-sym18-20261129"
inputs=$(realpath ../../tmp-codex)
git -C isla worktree add "$tree" perf/float-sym18-20261129
git -C "$tree" apply "$evidence/probe.patch"
cargo build --release --locked -j 8 --bin isarch --manifest-path "$tree/Cargo.toml"
python3 "$evidence/prepare.py" repro "$tree/target/release/isarch" 60 85 FVFMATYPE FVFMTYPE
python3 scheduler/scripts/run_remote.py \
  --config "$inputs/clause-screen2-20261129/nodes-local.toml" \
  --workspace "$inputs" --node public-Super-Server \
  --batch "$evidence/batch-repro-60.json" \
  --continue-on-error --continue-on-timeout
python3 "$evidence/summarize.py" "$inputs/float-sym18-20261129" \
  "$inputs/clause-screen2-20261129/inputs/rv64d.ir"
```

[sites]: ../../output/float-sym18-20261129/sites.tsv
[logs]: ../../../../tmp-codex/float-sym18-20261129/
[stack]: ../../../../tmp-codex/float-sym18-20261129/stack-evidence/FVFMTYPE/stack-22.txt
[patch]: ../../output/float-sym18-20261129/probe.patch
[build]: ../../output/float-sym18-20261129/build.log
[run]: ../../output/float-sym18-20261129/run.py
