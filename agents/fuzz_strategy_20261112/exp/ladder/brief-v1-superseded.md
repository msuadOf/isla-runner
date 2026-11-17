# 任务：LOAD/STORE 探索的符号化梯度（逐级放开，记录收敛性）

中文，先结论再数字（GPT_SAY.md）；术语 corpus / corpus entry / mutant。写目录：`agents/fuzz_strategy_20261112/exp/ladder/`（报告、脚本、日志、各级配置与输出）。二进制与基线场景只读使用：`.worktree/isla-randfill-20261112/target/release/isarch` 与 `.worktree/isla-randfill-20261112/output/pathid-free-x1/{sv39.toml,run.py}`（已跑通 LOAD 590/STORE 592 类的 E-cfg 场景和 export 命令形态；先读 run.py 和 sv39.toml，弄清哪些量被钉死以及用什么配置项钉的）。不改 Rust、不动 scheduler/、其他 `.worktree/`、emu；不做 git 写操作。不要 `--prestate`；所有放开都用场景配置（`symbolic_registers.*`、pin_mask 等现有配置项），不新增 CLI 钉死。

## 背景
当前 E-cfg 钉死了：指令字（LOAD 0x0000b103 / STORE 0x0020b023，`--instruction-bits`）、satp（MODE/ASID/根 PPN）、特权级=S、mstatus 全位、PMP 全许可、clint_enabled=false，另有 class_cap=1 / path_cap=4 的采样上限。用户要求 DAG 缓存尽可能符号化、全面求解。

## 做法
从 E-cfg（LOAD 先行，STORE 随后同样做）逐级放开，**每级单独跑一次，硬上限 2 小时**，每级 `-T 4`、枚举线程 4（同机另有任务在跑，线程别加；记录同机负载）：
0. 基线：E-cfg，采样上限放开（class_cap/path_cap 不设或足够大，同时限制到能在 2h 内结束），与原 class_cap=1/path_cap=4 的类集合对比——**采样是否掩盖了类集合**（类数、守卫向量集合的差）。若放开采样本身 2h 不收敛，记数据并仍用原上限继续后面各级，注明。
1. 指令字段（rd/rs1/偏移/宽度）符号化：去掉 `--instruction-bits`，指令字改为只固定 opcode 的符号化编码（用现有的指令符号化机制，先读 isarch 现行用法；不新增 Rust）。
2. 在 1 的基础上：mstatus 的 SUM/MXR 与特权级（M/S/U）符号化。
3. 在 2 的基础上：satp 的 ASID 与根 PPN 符号化（MODE 仍固定 Sv39）。
4. 在 3 的基础上：PMP 符号化。
能收敛的保留并继续下一级；不能收敛的记数据并停在上一级，**不要放宽成具体化**，也不要为了收敛偷偷加限制。

## 每级记录（表格）
符号化程度 — 是否 2h 内收敛 — 耗时 — 路径数 — 类数 — 峰值内存（`/usr/bin/time -v`）— 把时间拖垮的具体环节（求解超时数、路径爆炸点、内存、merge 拒绝等，看 stderr/统计）。收敛的级别保存导出的 samples/corpus 到该级目录，最后一个收敛级别标明为"推荐缓存场景"。

## 交付
`result.md`：先给一张「符号化程度—收敛时间—类数」表和结论（停在哪一级、为什么、采样是否掩盖类集合），再方法与局限。耗时单步 30 分钟无任何进展（无输出增长）则判定卡死并停下记录。
