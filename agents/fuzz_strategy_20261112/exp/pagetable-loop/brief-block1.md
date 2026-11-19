# 块 1：原地址页表构造记录（Rust isarch，实现 + 单测 + 本地 filter 核对，不跑硬件）

## 范围与分支
- 工作树：`.worktree/fuzz-feat-ptrecord-20261119`，分支 `fuzz/feat/pt-construction-record-20261119`（基于块 3 的提交 1509b7a5）。**只在该工作树改，不合并到 isarch 主线，不提交 Git（由 Claude 审查后提交），不动主工作区和其他工作树。**
- 只改 `src/isarch/fuzz/testcase.rs`、`src/isarch/fuzz/testcase/sample.rs`、必要时 `ablation-case filter` 的输出处（`ablation.rs` 里 filter 入口，只加字段）。不改 isla-lib，不动 `value_features.rs`。
- 术语：corpus / corpus entry / mutant；不写"种子"；Isla 代码、日志、测试里不出现具体指令集名（用"模型""页表遍历""根""叶"等通用说法；已有硬编码按设计文档"通用性边界"保持现状，本块不重写，但新增代码只能接收字段引用、级别、区间、原始字节，不新增硬编码名）。

## 背景（读 `agents/fuzz_strategy_20261112/exp/pagetable-loop/design.md` 第一、二、五节）
`testcase/sample.rs::prepare`（约 :190）把求解给出的 `pre_memory`（稀疏字节，物理地址为键）整理成 `initial_memory`（8 字节槽清单）并写入 `Generated`（`testcase.rs:60`）。页表遍历在 `testcase/sample.rs:190–344` 左右：按 satp MODE 取 Sv39/Sv48，从根按各层 9 位 VPN 找 8 字节槽，遇叶或无效项停。当前遍历只用来定位 PTE，没有留下"每个槽是什么、为什么停、哪些字节是求解给的、哪些是补的"的记录，也没有核对叶翻译出的最终 PA 与数据事件一致。

## 要实现
1. 新数据结构（`testcase.rs`，serde::Serialize，随 `Generated` 导出并写入 filter 输出 JSON）`Construction`：
   - `walk: Vec<WalkSlot>`，每项 `{level, slot_pa, pte_value: Option<u64>, source: SlotSource, next: Option<u64>}`；`level` 沿用遍历的层号。
   - `stop: StopReason`：枚举 `Leaf{level, pa}`、`Invalid{level}`、`NonCanonical`（VA 不规范，查表前终止，允许空表）、`MissingBytes{level, slot_pa}`（应读槽缺字节）、`HoleExpectedFault`（沿用现有"整项缺失 + 地址在 hole + 预期 cause 5/7"提前终止条件）、`NoTranslation`（translation 模式关闭或无数据访问）。
   - `data: Option<DataCheck>`：普通成功叶（Leaf 且预期无异常）时记录 `{va, leaf_pa, width, expected_bytes_match: Option<bool>}`；核对叶拼出的 PA（按叶级别拼低位 VPN 与页内偏移）是否等于样本数据事件首字节的物理地址、宽度是否一致、样本字节是否与 `initial_memory`/期望一致。信息不够判定时填 `None` 并在 `undetermined: Vec<String>` 写原因（例如"目的寄存器无写回可核对""无数据事件"），**不得把"没发生数据事件"当成"缺数据"报错**。
   - `bytes: Vec<ByteOrigin>` 按 8 字节槽汇总：每个槽的原地址、字节来源计数 `{solved, unknown_old_filled(用 post_byte^0xff 初始化的), zero_padded(槽内未记录补零), decoy(0xa55a… 诱饵)}`。
2. 在 `prepare` 现有写入清单与遍历的同一处填充，**不能改变既有 `initial_memory`、program.S 的内容与顺序**（现有 testcase 快照/断言测试必须不变）。遍历逻辑只抽一份，构造记录与原逻辑共用，不要写第二套遍历。
3. `ablation-case filter` 输出 JSON 新增 `construction` 字段（保留 `is_model_certification=false` 等现有字段）。期望结果仍取 judge，本块不重新判定模型语义。

## 不变量与禁止
- `initial_memory`、`program.S`、链接脚本、`Generated` 现有字段的序列化结果逐字节不变（只新增字段）。
- 不把叶挪回旧 RAM、不重定位任何页、不改 PTE 位。
- 不新增环境变量开关；不改默认行为。
- 禁止为"核对"算哈希。

## 测试清单（`cargo test --release --lib fuzz::testcase`，用官方 Z3 的构建环境，见 `exp/fuzz-loop/raw/initobs/code-done.md` 的命令；目标目录用 `../target-fuzz-ptrecord-20261119`）
单测用小的人工 `Sample` fixture（不依赖 r5 归档），覆盖：
- 三级页表成功（对应 STORE 3474：根 `0x91e3a000`→L1 `0xee081000`→L0 `0xe5980000`→数据页 `0xab4f8000`，VA `0x64c`）：walk 3 槽，stop=Leaf{level 0, pa 0xab4f864c 所在页}，data 核对通过。
- Sv48 在第三层命中 1 GiB 巨页（对应 LOAD 6186：叶项 `0x300000fb`，页基 `0xc0000000`，VA `0x348` → `0xc0000348`）：walk 2 槽，叶级别正确。
- 叶 PA 位于旧模型 RAM 上界之外（对应 LOAD 6206：叶 PA `0x100000000`）：记录原样保留故障预期，不改写，stop 反映叶，data 核对标记为无法确认或不一致原因。
- 非规范 VA 且 `initial_memory` 为空（对应 STORE 3479）：接受空表，stop=NonCanonical，不报错。
- 缺字节：应读槽缺已知字节时 stop=MissingBytes，记录地址和级别。
- 诱饵/补零/反填：槽内 bytes 来源计数与 `initial_memory` 对得上。
- 回归：既有 testcase 单测全部通过；`initial_memory` 对既有 fixture 与改动前逐字节相同（可在测试里内联期望常量）。
另用既有 `ablation-case filter samples.jsonl runtime.json out-filter`（见 design.md 第五节 1 行）在本机**只做不涉及硬件的构造检查**，对 r5 的 `certified.jsonl`（路径见 design.md 第二节链接，在 `exp/ablation/raw/v3-r5/x-*/…/B0-seed-314159/certified.jsonl`）里 3474、6186、6206、3479 四个样本核对记录；若 filter 入口需要的 runtime/platform 文件找不到，写明缺什么，不要自己编造。本机构建与 filter 属轻量检查，不跑 emu 与 judge。

## 交付
- 工作树内改动（未提交）；`agents/fuzz_strategy_20261112/exp/pagetable-loop/result-block1.md`：结论先行（做了什么、四个样本的核对结果、测试命令与结果、没做的/未验证的）。
- 不要过度测试：上面清单过了、四个样本能解释即可；发现的旁枝问题列为后续，不展开。
