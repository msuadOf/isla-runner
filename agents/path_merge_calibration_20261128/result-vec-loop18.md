# vec-loop18 向量循环诊断

## 结论

三个代表的循环都有有限上界。Isla `f41ed31b` 的 30 秒探针显示，`RIVVTYPE` 和 `MVVMATYPE` 每轮仍用符号上界做比较，`VAESDM` 的起点和上界都是符号值。三项均未出现循环入口拆片或具体值装入记录。

`RIVVTYPE` 最值得先做的是复用现有 `isla_init_mask`，目标是把逐元素掩码的数百次查询和区域合并降为每个形状一次构造。`MVVMATYPE` 应优先消掉逐元素乘积截取和掩码写回的重复范围证明。`VAESDM` 的主要成本是循环区域在 `set_V_bits` 拒绝并分叉，优先让寄存器写回在守卫下完成。以下收益是局部计数目标，整条 clause 的加速尚无实测。

## 循环入口和每轮合并

源码行号以冻结 IR 对应的 Sail-RISC-V `2edce019` 为准。探针只读比较指令的操作数槽。“符号”表示进入比较时槽中仍为符号值。可达域来自冻结配置及源码守卫。

| Clause | 循环位置 | 上界推导 | 30 秒档实测 | 每轮的数据 |
| --- | --- | --- | --- | --- |
| `RIVVTYPE` | `vext_utils_insts.sail:434` `init_masked_source`；`vext_red_insts.sail:57` `execute` | `vext_control.sail:292–297` 的 `128 × 2^max(0, LMUL_pow) / SEW` 由 `vtype` 决定，进入循环的域为 4、8、16、32、64、128。`vl`、`vstart` 决定掩码，`vl=0` 在进入前返回 | 掩码循环头 598 次、归约循环头 180 次。两处均从具体计数器和符号上界执行 | `init_masked_source:438` 按守卫合并掩码位，完成 550 次。归约在 `vext_red_insts.sail:62` 调用 `masked_add`，以带掩码的位向量表达式续接累加值 |
| `MVVMATYPE` | `vext_arith_insts.sail:1686` `execute` | 同一 `get_num_elem`，域为 2、4、8、16、32、64、128。`vl`、`vstart` 进入 `init_masked_result` 的掩码 | 循环头 982 次，计数器均具体，上界均符号 | `vext_utils_insts.sail:394` 先构造掩码，`vext_arith_insts.sail:1687` 用 `masked_select` 合并新的元素值和旧值 |
| `VAESDM` | `zvkned_insts.sail:95–98` `execute` | `SEW=32` 时冻结配置给出 `vl≤32`、`vstart≤127`。因此 `vl/4≤8`、`vstart/4≤31`，每条路径最多 8 轮 | 循环头 39 次，两侧操作数均为符号值。循环头发生 32 次分叉 | 循环区域 32 次在 `vext_regs.sail:244` 的 `set_V_bits` 被拒绝，未完成整轮守卫汇合。内层 `execute@45263` 仍成功合并 33 次 |

## 计数与耗时

下表使用 `f41ed31b` 短档。同站点累加各 worker 的记录，时间可超过整场墙钟。区域独占墙钟与求解查询的计时口径各自列出。

| Clause | Sail 文件、站点与函数 | 次数 | 累计秒 | 口径 |
| --- | --- | ---: | ---: | --- |
| `RIVVTYPE` | `vext_utils_insts.sail:438:11`，`init_masked_source@58` | 550 | 104.48 | 成功区域独占墙钟，其中实际 SMT 184 次、1.61 秒 |
| `RIVVTYPE` | `vext_control.sail:289:2`，`masked_add` | 52 | 74.67 | 范围证明 |
| `RIVVTYPE` | `vext_utils_insts.sail:434:2`，`init_masked_source` | 598 | 34.24 | 循环头布尔证明 |
| `MVVMATYPE` | `core/arithmetic.sail:93:12`，`mult_to_bits_half` | 819 | 100.03 | 低半截取范围证明 |
| `MVVMATYPE` | `vext_utils_insts.sail:393:11`，`init_masked_result` | 11 | 76.00 | `num_elem >= real_num_elem` 布尔证明，最慢 10.53 秒 |
| `MVVMATYPE` | `vext_control.sail:281`，`masked_select` | 764 | 63.10 | 两个按位与的范围证明合计 |
| `VAESDM` | `zvkned_insts.sail:98:2`，`execute@45240`，拒绝点为 `vext_regs.sail:244:30` 的 `set_V_bits` | 32 | 38.14 | 拒绝区域独占墙钟，区域内实际 SMT 0 次 |
| `VAESDM` | `vext_utils_insts.sail:258`，`get_velem_quad` | 160 | 5.76 | 四个下标的范围证明合计 |
| `VAESDM` | `vext_control.sail:418:12`，`write_single_element` | 81 | 4.37 | 写回子范围证明 |

旧 `d995a40c` 补测中，`MVVMATYPE` 134.06 秒完成，`mult_to_bits_half:93` 记录 1,680 次范围证明、339.22 秒。`VAESDM` 180.68 秒完成，循环头同一写回拒绝 45 次、69.30 秒。`get_V_bits`（`vext_regs.sail:233:75`）是旧 120 秒档的在途快照，短档分账将最大的可计量站点定位到循环区域的写回拒绝。 [旧筛查与完成结果](result-clause-screen2.md)

## 候选

1. **`RIVVTYPE`**。在 `init_masked_source` 复用 `isla_init_mask`，按固定宽度一次构造整个掩码。保留每位的 `vl`、`vstart`、实际元素数和原掩码条件。目标是消除 `:438` 的逐元素合并和 `:434` 的循环比较。已存在的 `init_masked_result:394` 使用同一原语，可作为接入参照。归约本体再按具体形状传递元素数与位宽，复用宽度证据消掉 `masked_add:289` 的重复证明。
2. **`MVVMATYPE`**。按影响位宽及形状的 `(SEW, LMUL_pow)` 分组，传递具体 `num_elem` 和元素位宽。保持 `vl`、`vstart` 和掩码条件在数据表达式中。对 `mult_to_bits_half` 的 Low 臂用同宽原生位向量乘法，低半乘积在相同位宽下与原表达式等价。对 `masked_select` 复用固定位宽，直接构造带守卫的位向量选择。目标是让短档的 819／764 次逐轮范围证明分别至少下降一个数量级；形状确定后再一次证明 `init_masked_result:393` 的关系。
3. **`VAESDM`**。优先让 `write_register_from_vector` 沿索引的窄位向量来源证明范围。此处 `set_V_bits` 把 5 位索引作无符号扩展，32 项寄存器向量覆盖其完整值域。保留其他索引的边界行为。随后按具体寄存器组形状推进最多 8 个具体组下标，使用 `eg_start≤i<eg_len` 保护写回，允许无更新的路径汇合，并保留逐组断言和写回次序。避免枚举每个 `(vl,vstart)` 组合造成重复写回。首个验证目标是把同站点 32 次拒绝降到 3 次以内，再计整条 clause 的耗时。

## 实验与复现

Isla `f41ed31b35f6b8bb6ae9dc3ac90953580cffac03` 加只读比较探针，Rust 1.93.1，Z3 5.4.0 `d6c9b4fbb`。复用 clause-screen2 的冻结 RV64D IR 和场景 TOML。IR 来源 SHA-256 为 `94c807fab1ef35b2e1e5c2a87009c821e8a99123f49ff1a607831c8cb646922f`。初建 `.worktree/isla-vec-loop18-20261129`，数据盘检出缓慢，改在 `/var/tmp` 的同名独立工作树构建。同一基点的两棵工作树均已清理。私有分支 `perf/vec-loop18-20261129` 无新增提交。 [构建日志][build] · [探针补丁][patch] · [冻结来源](../../output/clause-screen2b-20261129/provenance/sha256.txt)

程序限时 30 秒，调度外限 55 秒，三项均为 `-T 32`。4090 的节点 owner 已被占用，三个请求均在启动前取消。转用现有本机队列。队列因一项已结束作业的空目录被移除而拒绝重读，恢复该空目录后重新发布本任务的队列项。本机三项均为 124，DAG 均为 `partial`。调度墙钟分别为 41.51、35.14、61.25 秒。共享机负载会影响墙钟。`VAESDM` 的包装器碰到外限，结果取已落盘的 `raw.log` 最终计数、DAG manifest 与调度终态。短档已覆盖三个目标循环的入口和热点，未发起更长档。 [RIVVTYPE 日志][rivv] · [MVVMATYPE 日志][mvv] · [VAESDM 日志][aes] · [调度终态][queue]

从仓库根目录用 Bash 重建。每个 clause 使用独立目录，复用采集脚本中的实际参数。

```bash
vec_inputs=$(realpath ../../tmp-codex/clause-screen2-20261129/inputs)
vec_repro=$(realpath ../../tmp-codex/vec-loop18-20261129/repro)
vec_run=$(mktemp -d -p /var/tmp vec-loop18-repro.XXXXXXXX)
vec_tree="$vec_run/src"
vec_z3="$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
git -C isla worktree add --detach "$vec_tree" f41ed31b
git -C "$vec_tree" apply "$vec_repro/probe.patch"
(
  cd "$vec_tree"
  CARGO_PROFILE_RELEASE_DEBUG=0 RUSTFLAGS="-L native=$vec_z3 -C link-arg=-Wl,-rpath,$vec_z3" \
    cargo build --offline --locked --release --bin isarch -j 8
)
for clause in RIVVTYPE MVVMATYPE VAESDM; do
  (
    mkdir "$vec_run/$clause"
    cd "$vec_run/$clause"
    for file in rv64d.ir scenario.toml ld-linux-x86-64.so.2 libgcc_s.so.1 libm.so.6 libc.so.6 libstdc++.so.6 libz3.so.5.4; do
      ln -s "$vec_inputs/$file" "$file"
    done
    ln -s "$vec_tree/target/release/isarch" isarch
    timeout --signal=TERM --kill-after=30s 55s /usr/bin/python3 "$vec_repro/run.py" "$clause" 30
  )
done
git -C isla worktree remove --force "$vec_tree"
```

[build]: ../../../../tmp-codex/vec-loop18-20261129/repro/build.log
[patch]: ../../../../tmp-codex/vec-loop18-20261129/repro/probe.patch
[rivv]: ../../../../tmp-codex/vec-loop18-20261129/short-RIVVTYPE/raw.log
[mvv]: ../../../../tmp-codex/vec-loop18-20261129/short-MVVMATYPE/raw.log
[aes]: ../../../../tmp-codex/vec-loop18-20261129/short-VAESDM/raw.log
[queue]: ../../../../tmp-codex/vec-loop18-20261129/repro/queue-final.json
