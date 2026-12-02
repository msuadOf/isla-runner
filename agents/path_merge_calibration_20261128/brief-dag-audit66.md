# 简报：SD／LOAD 已交付 DAG 的形状与完整性抽样核对（astra high，总时长上限 4 小时，不得产生二级子代理，2026-12-02）

> 上一个 sol 会话在本工作树做了约 5 分钟（已解码部分 DAG，产物在 `codex-out/`），可直接复用。另有一个 Claude 审计员在别的工作树独立做同一项核对，两边互不依赖，不要去读对方的工作树。

## 工作环境（受限写权限模式）

- **工作树**：`/data1/baiyifan/workplace/isla-runner/.worktree/isla-dag-audit-20261201`，分支 `audit/sdload-dag-20261201`，基于 isarch `e91f33ee`，Claude 已建好。
- **可写范围**：只能写这个工作树、它的分支和 `scheduler/runtime/`。主仓库只读，不要设法绕过。
- **报告与产物**：一律写进工作树的 `codex-out/`。
- **构建或运行前**：在同一条命令里先 `export TMPDIR=$PWD/codex-out/tmp`。
- **禁止**：使用 `/dev/shm`；使用 shell 的 here-document；修改 Isla 源码、提交到 isarch、合并。只为审计写的小工具或诊断补丁可以放在本分支。

## 目标

用户要求核对两版已交付的 SD／LOAD DAG：一是形状是否正确，二是 DAG 是否完整，也就是全部前态都被某条路径覆盖、没有缺损。核对方式是抽样，不要求形式化证明全部。

## 受审对象

四份 DAG 都在 `output/seg-growth54-20261201/` 下，只读：

| 版本 | SD（STORE `0x0020b023`） | LOAD（`0x0000b103`） |
| --- | --- | --- |
| `d77c384c`（与 T1 首次通过的 arm-error-fix48 同一主线） | `baseformal/sd/cache/STORE/` | `baseformal/load/cache/LOAD/` |
| `174c3f1e`（seg-growth54 候选） | `formal/sd/cache/STORE/` | `formal/load/cache/LOAD/` |

- **输入**：同一份冻结 IR `output/join-2h13-20261129/f41ed31b/sd-run/rv64d.ir`；SD、LOAD 各用一份 TOML，即同目录下的 `sd-run/scenario.toml` 和 `load-run/scenario.toml`。
- **manifest 现状**：四份 manifest 都是 `completeness=complete`、1 条正常路径、3 个 segment、`certification=checked`，各类错误计数均为 0。
- **arm-error-fix48 那次 4090 正式运行**：DAG 原件在 `/dev/shm`，已经丢失，只剩 `output/arm-error-fix48-20261201/final-evidence/` 下的 manifest、日志和 `pte-failure-leaves.tsv`。它用的二进制与 `d77c384c` 同树，本次用 baseformal 代替。

Claude 已核过：两版的命令行与 TOML 都没有开启任何探索限制。步数、嵌套和 fork 上限均为缺省不限，没有设置 region fork limit，`filter_*` 也没有过滤掉任何路径（计数为 0）。这些不必重复核对。

## 要做的

1. **读出形状**：用 `--path-cache-read` 加 `--path-cache-export-dag`，或现有的读取代码，把四份 DAG 解成可读形式。
   - 说明 3 个 segment 各对应哪段 Sail 执行，用函数名加源码行表示，例如取指／译址／PMP／访存／写回；
   - 列出各段的守卫结构、访存与寄存器事件、出口种类，包括正常写回，以及经 trap 进入的各类异常；
   - 逐项对照两版形状是否一致；有差异的，指出差异并判断是否属于语义等价。
2. **按语义列出期望的结果类别**：根据 Sail 模型（`sail-riscv` 的 `vmem`、`pmp`、`pma`、`mem` 相关代码）和这两份 TOML，列出 SD 和 LOAD 在全符号前态下应可达的结果类别。例如：
   - 正常完成；
   - 地址非对齐（RAM 按 `no_fault` 处理，MMIO 按 `access_fault` 处理）；
   - 访问错误（PMA 空洞、PMP 拒绝）；
   - Sv39／Sv48／Sv57 各类页错误（含 PTE 非法、权限、A/D 位、非规范地址）；
   - Bare 模式；
   - 各特权级与 `MPRV`。

   逐类说明在 DAG 中由哪个守卫或分支承载。缺失的类别要说明是模型或配置使它不可达，还是 DAG 漏掉了。
3. **覆盖性核对（无缺损）**：
   - 用 Z3 检查"前态约束 ∧ ¬(所有路径守卫的析取)"是否为 `Unsat`；若不是，给出反例前态；
   - 对 segment 之间的接续也做同样的检查：前一段的每个出口，都必须有下一段的入口接住；
   - 局部判死的错误叶（`pte-failure-leaves.tsv` 记录的 21 条，以及 baseformal／formal 日志中对应的局部判死）用原生 Z3 逐条复核为 `Unsat`。这一步核对 Splr 局部证明有没有误删可达路径。
4. **具体前态抽样**：每份 DAG 抽 200 个以上满足 TOML 约束的具体前态，并保证覆盖第 2 步的每个可达类别，每类至少 5 个。
   - 抽样时有意覆盖各特权级、`satp` 各模式、PMP 开关与命中边界、RAM／MMIO／空洞地址、非对齐、PTE 各种合法与非法组合。
   - 对每个前态，用一个**独立于 DAG 的参照**算出期望后态：Isla 在全具体前态下关闭 path merge 直接执行同一条指令。
   - 先看清 `--check-samples` 和 `fuzz --fuzz-mode judge-only --fuzz-certify-all` 的期望值从哪里来，见 `agents/findings.md` 第 2758 和 3662 行附近。期望若取自 DAG 本身，就属于循环论证，不能作为参照。
   - 再核对 DAG：恰好有一条路径接纳该前态，且后态（寄存器、访存事件及其地址／数据／字节序、异常原因、`mtval`／`stval`、`pc`）与参照一致。
   - 逐条记录：不一致、无路径接纳、或多条路径同时接纳。
5. **结论**：对每份 DAG 分别给出四项判断：形状是否正确、是否完整、抽样是否全部一致、两版是否等价。有问题的，给出最小反例。

## 规则

- 长任务交给 scheduler，节点优先 4090，不指定 preston，`-T 32`。不留脱离会话的进程，在本回合内等到结果，结束前确认 controller 都已退出。
- 单步 30 分钟没有进展就停下汇报。定位问题的探针先用 30 秒、1–2 分钟的档。
- 不重算或核对文件哈希，有效性只按语义判断。
- 报告写到 `codex-out/result-dag-audit66.md`，中文，专业词汇保留英文。先写结论，再写形状说明、结果类别对照表、覆盖性检查、抽样统计和反例，最后给出证据位置。
