# 任务：LOAD/STORE 全符号 DAG 缓存——定位成本并从根上让 pathmerge 符号执行跑完

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。本版取代 `brief-v1-superseded.md`（"逐级放开、不收敛就停在上一级"的做法作废）。

## 用户要求（硬约束）
LOAD/STORE 的 DAG 缓存里，**指令字、satp（MODE/ASID/根 PPN）、特权级、mstatus 全位、PMP（cfg/addr）、clint 等都不准钉死，全部符号**；不准 `--prestate`；不准放宽成具体化。要想办法让 pathmerge 把它符号执行完。不收敛时不是停在上一级，而是**找到拖慢的具体环节并从根上解决**，做法和 T1 一致：Isla 通用手段；**不用执行次数/时间限制、不硬编码模型函数名、不改 Sail 标准行为**；每项改动写清它为什么是 Isla 通用语义。

## 工作树与边界
- 在新工作树 `.worktree/isla-fullsym-20261113` 里改代码：从 `.worktree/isla-cachefuzz-20261112`（cache-fuzz 任务的树，**只读，那个 Codex 还在用，不要改它**）`cp -a` 一份（可排除 `target/`，在新树里重新 cargo build --release），作为起点。
- 写报告/脚本/日志：`agents/fuzz_strategy_20261112/exp/ladder/`。其余仓库（scheduler/、T1 运行目录、emu、其他 `.worktree/`）不改；不做 git 写操作。
- 参考（只读）：`.worktree/primop-20261112`、`agents/pathmerge_remote_20261110/primitive-impl-results.md`（clmul/查表/prefix 原语的做法）、`.worktree/wmvv-20261112`（整数乘法降宽、WMVVTYPE 修复）、`agents/fuzz_strategy_20261112/exp/cache-fuzz/result.md`、`.worktree/isla-randfill-20261112/output/pathid-free-x1/{sv39.toml,run.py}`（E-cfg 基线与 export 命令形态）。
- 资源：本机探索 `-T 4`（cache-fuzz 任务同机在跑，记录负载）；长时间求解优先派到 4090：用 `remote-run` skill / `scheduler/scripts/run_remote.py`（临时 isarch 二进制优先放 4090 跑，本机只编译）。远端可写目录 `~/isla-runner/fullsym-20261113/`。

## 第一步：先分清成本在哪
已知：符号 PMP 的 LOAD 枚举 7.5 小时才导出 7.1 万个代表且仍在增长；缓存写出在"终态类枚举之后"。怀疑瓶颈是**终态类目录枚举**，而不是符号执行本身。先测：只做 pathmerge 符号执行并先把 DAG 落盘（不做类枚举），在全符号配置（上述全部不钉）下要多久、多少路径、峰值内存。
- 若需要，改代码：DAG 先落盘；类枚举改为之后按需/增量/惰性（按需求解），`class_cap` 保留作导出采样而不是探索限制。
- 这一步也要与 E-cfg 基线对照（用同样方法跑 E-cfg，看符号执行本身 vs 类枚举各占多少）。

## 第二步：符号执行本身的瓶颈，按环节处理
候选环节：PMP 64 项循环匹配、页表 walk 各级（符号 satp 根 PPN 使每级读地址符号）、特权级/mstatus 分支、指令译码分支。候选办法：区域合并边界覆盖这些循环/分级；循环模拟的位运算/匹配原语化（参考 T1 的 clmul/查表/prefix 原语）；整数乘法降宽；SMT 查询分解。每个环节用数据（路径数、求解耗时、merge 拒绝原因）说明为何选这个办法。

## 第三步：梯度只用来定位成本
五级（①指令字段 ②mstatus SUM/MXR+特权级 ③satp ASID+根 PPN ④PMP ⑤全部含 clint）可以逐级放开来**定位**哪一级把时间拖垮，但**目标是全部符号、每级 ≤2h 跑完**。每级记表：收敛/耗时/路径/类/峰值内存/拖慢环节/采用的修复。LOAD 先、STORE 后。

## 交付
`result.md`：先给「符号化程度—耗时—路径数—类数—峰值内存—拖慢环节—采用修复」表和结论（全符号能否跑完、瓶颈到底在枚举还是符号执行、做了哪些通用改动），再方法与局限；改动文件清单与相关单测结果。单步 30 分钟无进展（输出不增长）则停下查原因，不要空等；遇到需要用户/架构决策的方向问题，写进 result.md 的"待决"，不要自行放宽成具体化或加执行限制。
