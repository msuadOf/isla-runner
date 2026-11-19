# PMA 迁入 RISC-V target：第1、2步交付

**按用户后续决定，当前候选只使用 `[[pma_regions]]`。** `atomic`、`backing` 是同表可选字段，旧配置无需修改；命名空间和双写逻辑已删除。迁移结构、LoadedConfig、Target 接口和缓存兼容保持不变。**本轮44项定向测试、fmt、全二进制编译检查、一次release构建和未改动真实配置的启动检查全部通过。** 九段 PMA 编码与迁移前逐字段一致。未提交、未合并、未 push。

首轮含命名空间的结果保留在 [历史证据](impl-1-evidence/initial-namespace/README.md)，不作为当前实现的验收。后续禁区改为复用现有内存数组约束与配套配置，不再需要调用前置条件接口，本轮不实施。

任务：[brief-impl-1.md](brief-impl-1.md)；计划：[impl-1-plan.md](impl-1-plan.md)；本次改动自查：[impl-1-review.md](impl-1-review.md)；[逐项测试证据](impl-1-evidence/tests.md)、[结构化结果](impl-1-evidence/summary.json)。

## 版本与工作树

- 基线：接手时 `isla` 的 `isarch@a9c1181adf2259add982b36e7f271f98fc395940`，工作树 `.worktree/isla-pma-target-20261115`，detached HEAD 加本轮未提交改动。主检出仍保持原提交和干净状态。
- 独立构建目录：`.tmp/pma-target/target`。Rust／Cargo 1.93.1，官方 Z3 5.4.0、提交 `d6c9b4fbb31cb76e35cc325dd7e64b7c26c7d70f`。
- 当前复验日志、启动输出：`.tmp/pma-target/single-table/`；首轮原始日志保留在 `.tmp/pma-target/`。小证据保留在本目录 `impl-1-evidence/`；原始日志没有删除。
- 没有改 Sail、IR、基础配置、T1、其他工作树或他人的二进制；没有提交 scheduler 作业，没有遗留本轮运行进程。

## 改了什么

以下源码路径相对候选工作树：

| 位置 | 实现 |
| --- | --- |
| `src/isarch/target/riscv/pma.rs` | 五类 PMA 配置类型、旧别名、解析／溢出／重叠校验、IR 编码和符号 size 注入；新增可选 `atomic`／`backing` 元数据 |
| `src/isarch/target/riscv/platform.rs` | `RiscvPlatformConfig::from_merged_toml`，具体默认值装配、执行期装配、模型绑定恢复校验 |
| `src/isarch/target/riscv/mod.rs` | 承接已有 RISCV／RV32／RV64；实现模型配置、执行初始化和标量绑定接口；没有顺带迁整个 CSR／PMP／页表实现 |
| `src/isarch/target.rs` | 保留通用 Target／PreStateCtx，原路径 re-export RISCV／RV32／RV64；接口不再暴露 `PmaRegionConfig`；isa-state 直接使用完整输出键 |
| `isla-lib/src/config.rs`、`src/opts.rs` | 移除通用配置内的 PMA 类型／字段／解析；新增 `LoadedConfig` 和 `ISAConfig::from_file_with_merged`；旧 `from_file` 复用同一次 includes 装载，哈希输入方式不变；公开复用整数解析和字段校验工具 |
| `isarch_main.rs`、`exec.rs` | CLI 调 target 准备模型默认值，执行入口在 setup_pre_state 后、首次 SAT 与 checkpoint 前调用 target 初始化；每个 clause／hint 批只保留本批符号绑定 |
| `path_cache.rs`、`samples.rs`、`value_hints.rs` | 更新类型引用和标量绑定；cache 读写边界兼容历史 `pma_sizes` region 名，Manifest 字段、schema 和输出键均不变 |
| 其他 CLI／测试 runner／通用枚举夹具 | 适配共享结构；通用执行器夹具直接构造原有 IR 值，不依赖 RISC-V 配置类型 |
| `README.md` | 只使用根表，说明同表可选元数据；更正旧 size 默认范围注释为闭区间，代码取值不变 |

目录结构采用设计的 `pma.rs`、`platform.rs`、`mod.rs`；测试和冻结的旧编码值放在 `pma/` 下。没有新增 fuzz 策略或内存模型重构。

## 配置怎么用

```toml
[[pma_regions]]
name = "ram"
base = "0x80000000"
size = "0x7ff80000000"
attr = "ram"
atomic = true
backing = "memory"
```

- `atomic` 为可选 bool，省略表示未声明；不会根据 ram／mmio 别名补值，不编码成不存在的 Sail 字段。
- `backing` 可省略或取 `memory`、`device_bus`、`denied`，本阶段不据此创建设备、限制探索或过滤 testcase。
- 明细覆盖和 `size="symbolic"`／`size_bounds` 用法原样保留；旧默认 size 范围仍为闭区间 `[0x1000,0x80000000000]`。
- 唯一入口为 `[[pma_regions]]`，既有配置不改一个字就能使用。includes 对 PMA 数组整体替换，不按名称合并，显式空数组也会覆盖父文件中的整张表。
- ARM target 明确拒绝 RISC-V 配置。RV32 solve-state 沿用原先不支持状态，没有据此声称完成 RV32 验收。

ram／rom／mmio／hole 的全部旧属性、别名底座→明细覆盖顺序、rom 不可执行、mmio coherent=true、低端显式 no_fault 都没有改变。

## 验证与证据

迁移前先复制旧 parser／编码／符号注入测试并引用尚不存在的新模块，编译因找不到 `riscv` 失败（`tdd-red.log`，退出101）。随后临时用旧 parser 和编码器取得真实九段配置的规范化编码值，基线测试1项通过；结果冻结为候选 `src/isarch/target/riscv/pma/original-nine-regions.json`。迁移后的测试比较解析结果和每个编码字段，不靠哈希。

本轮复验日志位于 `.tmp/pma-target/single-table/`，结果如下；首轮44项结果已单独归档。

| 本轮定向命令 | 结果 |
| --- | --- |
| `cargo test -p isla --lib pma_regions -- --test-threads=1` | 16/16 PASS：单一根表、九段旧编码、元数据编码等价、includes整表替换、ARM、IR类型、checkpoint／输出／恢复及连续批初始化 |
| `cargo test -p isla --lib isarch::path_cache::tests -- --test-threads=1` | 6/6 PASS，保留双格式缓存及 `pma_sizes` 兼容检查 |
| `cargo test -p isla --lib isarch::samples::tests -- --test-threads=1` | 8/8 PASS，保留旧符号size输出键 |
| `cargo test -p isla --lib isarch::value_hints::tests -- --test-threads=1` | 6/6 PASS |
| `cargo test -p isla-lib --lib config::tests::config_includes -- --test-threads=1` | 4/4 PASS |
| `cargo test -p isla-lib --lib executor::tests::pma_enum_tests -- --test-threads=1` | 4/4 PASS |
| `cargo check -p isla --bins` | PASS |
| `cargo fmt --all --check`、`git diff --check` | PASS |
| `cargo build -p isla --release --bin isarch` | PASS，本轮仅一次，1分22秒 |

运行目录为候选树；统一环境如下（从仓库根开始）：

```sh
pma_runner_root="$PWD"
pma_z3_lib="$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
export CARGO_TARGET_DIR="$pma_runner_root/.tmp/pma-target/target"
export RUSTFLAGS="-L native=$pma_z3_lib -C link-arg=-Wl,-rpath,$pma_z3_lib"
export RUST_MIN_STACK=67108864
cd .worktree/isla-pma-target-20261115
```

本轮真实启动检查直接使用未改动的候选 `configs/riscv64_xiangshan_fullsym.toml` 和同一份 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，release程序运行 `-A IR -C CONFIG -T 1 --tastic default list-instructions`，外限60秒，退出0、10.309秒。stdout与首轮未改动配置的输出完全一致，列出347个clause／743条指令；仅查询目录，没有运行347项solve。IR初始化的 `No primop ...` 提示仍存在，本轮不扩展为模型能力验收。

不再构造或启动第二种配置入口；本轮启动的命令、运行目录、退出码和耗时保存在 `impl-1-evidence/summary.json`，原始输出位于 `.tmp/pma-target/single-table/smoke.*`。

首轮开发期失败没有记作 PASS（历史记录见首轮证据）：首次符号测试误连旧 Z3 5.3.4，换成当前5.4.0后复验；IR缺字段测试先失败后加错误检查；枚举夹具原有 `Jump(true)` 被现行常量剪边折叠，改夹具使用真实符号条件后4项通过。没有修改生产合并器。详细失败与最终结果见测试证据。

## 遗留与交付边界

没有本轮阻塞问题。Sail 的 atomic 支持级别、cacheable／coherent 执行效果仍有能力缺口；模型侧建议是后续独立补齐语义，本轮仅记录元数据，不改 Sail。后续禁区复用既有内存数组约束与配套配置，调用前置条件接口已撤出方案；禁区和 corpus／变异接纳尚未实施。

缓存验证限当前定向双格式恢复及格式不变检查，没有重新跑大型旧缓存、corpus judge 或性能实验。当前交付是未提交候选，供 Claude review 后决定合并；没有改主线或更新父仓库 gitlink。
