# 块 1 原地址页表构造记录

已交付 Rust isarch 的构造记录。定向单测 6 项通过，本地 filter 接纳 r5 的 4 条指定样本。4 条生成结果的 `initial_memory`、完整 `program.S` 和链接脚本均与 r5 归档逐字节一致。

Isla 工作树为 `.worktree/fuzz-feat-ptrecord-20261119`，分支 `fuzz/feat/pt-construction-record-20261119`，受测基线为 `1509b7a5` 加 3 个源码文件的未提交改动。期望结果仍取自已由 judge 认证的样本。

## 四条归档样本

| 样本 | filter 记录 | 字节和数据核对 |
| --- | --- | --- |
| STORE `3474` | L2 槽 `0x91e3a000` → L1 槽 `0xee081000` → L0 槽 `0xe5980000`，叶 PA `0xab4f864c`，cause `0` | VA `0x64c`，4 字节核对为 `true`。数据槽 `0xab4f8648` 有 4 字节反填、4 字节补零，初值为 `0xffffffff00000000`。三个页表槽每槽有 8 个求解字节，相邻诱饵每槽 8 字节。 |
| LOAD `6186` | L3 槽 `0xce000000` → L2 槽 `0xd3dc7000`，叶值 `0x300000fb`，1 GiB 巨页的最终 PA 为 `0xc0000348`，cause `0` | VA `0x348`，地址和单字节宽度一致。槽内求解字节 `0x26`，其余 7 字节补零。目的寄存器为 `x0`，无写回可对照，`expected_bytes_match=null`。 |
| LOAD `6206` | L2 槽 `0xbc223000` 命中叶项，PA `0x100000000`，保留模型 cause `5` | 只生成页表槽和相邻诱饵。样本预期异常，`data=null`。 |
| STORE `3479` | VA `0x1080000000092` 在查表前判为 `non_canonical`，cause `15` | `walk`、`bytes` 和 `initial_memory` 均为空。 |

归档输入取自 r5 的 B0／314159。STORE 用认证文件第 2、7 行，LOAD 用第 4、24 行，按嵌套样本的 `sample_id` 核对。[归档入口](design.md#二三个-r5-样本)

## 实现口径

- `Generated.construction` 随原遍历收集原始槽值、级别、下级表基址和停止原因。按初始化槽记录已知求解字节、未知旧值反填、补零和诱饵。既有真 S 态入口合成的取指槽使用可选 `instruction_fetch` 计数，以便每个初始化槽的来源计数合计为 8。
- 样本 v1 将访存合并为稀疏字节。普通成功叶用页表槽之外的一段连续字节核对首址、宽度和数据，无法区分单次数据访问时记录原因。遇到缺槽，`prepare` 的结构化错误包含 `MissingBytes`、层级和槽地址。filter 的 `rejected.jsonl` 沿用原有拒绝协议，`summary.json` 的新增 `construction` 数组逐条记录接纳样本及其 cause，`candidates.jsonl` 仍是样本 v1。
- 原入口的分页模式门槛生效。`NoTranslation` 用于原本跳过数据页表遍历的情况。本轮验证范围为翻译开启、MPRV 入口及相应故障路径。真 S 态取指来源计数未做额外运行验证。

## 验证命令和范围

在指定 Isla 工作树中运行，Rust 1.93.1，官方 Z3 5.4.0（`d6c9b4fbb`）。

```bash
export CARGO_TARGET_DIR=../target-fuzz-ptrecord-20261119
z3_lib_dir="$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
export RUSTFLAGS="-L native=$z3_lib_dir -C link-arg=-Wl,-rpath,$z3_lib_dir"
cargo fmt --check
git diff --check
cargo test --release --lib fuzz::testcase -j 8
cargo build --release --bin ablation-case -j 8
timeout 45s "$CARGO_TARGET_DIR/release/ablation-case" filter \
  target/ptrecord-r5/samples.jsonl \
  ../../agents/fuzz_strategy_20261112/exp/ablation/raw/runtime/local.json \
  target/ptrecord-r5/out-filter
```

- 格式、diff 检查和 release 构建通过。4 项新增单测和 2 项既有单测全部通过，包括缺字节保留拒绝、非规范空表、巨页低位虚拟页号拼接，以及初始化清单与内联字节常量对照。
- filter 退出 0，`total=4`、`kept=4`、`rejected=0`、`is_model_certification=false`。复用已有本机 runtime。它引用的平台 JSON 与 r5 冻结版本经 `cmp` 确认为同一内容。另直接调用同版本的 `testcase::generate`，将四个样本生成的清单、汇编和链接脚本与归档逐字节比较。
- 本轮范围为本机构造检查。未运行 judge、emu、硬件或 scheduler，未提交或合并 Git。
