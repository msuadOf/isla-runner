# 简报：真实 SD 写根段数域认证失败的定位与修复（sol high，2026-11-28）

## 背景

- 入口拆片已在 `perf/loop-split-20261128`（`.worktree/isla-loop-split-20261128`，最新 `a1a79fbc`）实现，L2、L4、L5、L10、L12、L13 转 PASS。[实施报告](result-loop-split-impl.md)
- 真实 SD（`--instruction-bits=0x0020b023`，冻结 IR 与配置见报告“真实 SD 短测”节）到达写根 `vmem_write_addr` 的段数站点：`Order { pc: 49, function: zmisaligned_order, slot: zz418 }`，循环头 `@72`、回边 `292→72`、汇合 `@298`；日志报 `loop_control_unproven`，依赖符号 469，`reason: finite_domain_unproven`，于是没有拆片、退回原执行。证据：`.worktree/isla-loop-split-20261128/artifacts/evidence/sd-600-loop-control.log`。
- 段数在 Sail 里来自 `split_misaligned`（`sail-riscv/model/sys/vmem_utils.sail` 约 78–111 行），取值实际只有 1、2、4、8，是有限的；所以这里是**认证没做出来**，不是无界循环。

## 目标

让真实 SD 写根在该站点把段数认证为有限域并按 `n=1,2,4,8`（以当前前缀下实际可行的子集为准）拆片，各片按具体轮数执行，在 `@298` 汇合。

## 步骤

1. **定位**：在定域路径（`isla-lib/src/executor/region_merge/loop_control.rs` 候选域，以及它调用的 `compute_finite_domain` 等现有有限域函数）加诊断日志，记录符号 469 的定义形状（ITE 树、叶子、是否经过 `count_trailing_zeros` 这类 Sail 循环函数的返回值）、走到哪一步失败：结构穷尽失败、上界证明失败、候选在前缀下的可行性查询 Unknown／超时、还是别的。用冻结 IR 短测：程序限时 120 秒起、外限 150 秒，看不到再 300／330 秒；`public-4090server`、`-T 32`，走 scheduler。拿到失败原因即取消。
2. **修复**，按失败原因选：
   - 结构穷尽失败（例如叶子经过了别的变量或函数返回）：沿定义链继续追溯，复用现有到达定义／ITE 叶子收集代码，不另造。
   - 求解器查询因前缀过大而 Unknown／慢：查询只带符号 469 定义锥相关的约束，复用 `coi_query_slicing` 与出口义务依赖锥切片（isarch `6926a0e0`）的做法。
   - 需要引入新的数值门槛（例如“上界不超过 K 才枚举”）才能认证：**不要实现**，把原因与候选方案写进报告后结束，由 Claude 定。
3. 写定向单测（先红后绿）：用与真实形状同构的最小 Sail／IR 片段，覆盖定位到的失败形状。
4. 复验：真实 SD 短测 600／630 秒，确认日志出现该站点的拆片记录（各片的控制值和守卫），并看各段写侧 PMP 耗时（入口 `pmpCheck@0` 到返回）。L 组 `make -C isla test-path-merge PATH_MERGE_FILTER='^L'` 不退步；`cargo test -p isla-lib`（跳过已知 `i128_to_i64` 一项）；`cargo fmt`。不跑全矩阵，除非改动触及区域推进主路径。

## 规则

- 只在本工作树和分支 `perf/loop-split-20261128` 上改；不改 isarch、STATUS.md、子模块指针，不 push、不 merge；按功能中文提交。
- 不加开关、环境变量或探索限制；不写函数名／PC 白名单；不改 Sail 模型。
- 判据不看成功根、路径、终态、叶的数量。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。
- 若发现真正符号次数、无界的循环，立即写进报告首段并结束。

## 汇报

`agents/path_merge_calibration_20261128/result-loop-split-domain.md`，中文：先结论（是否拆开、各段写侧 PMP），再写失败原因、修复（文件:行号、测试）、提交号。
