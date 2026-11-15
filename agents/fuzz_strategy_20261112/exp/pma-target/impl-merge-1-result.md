# PMA 第1、2步已合入本地主线

**已合并：Isla `isarch@1205968e16e60056194c62e58acbf08690afadab`，父仓库gitlink随本报告更新；没有push。** 本次审查未发现致命行为问题；直接修正了通用枚举测试夹具残留的PMA模型名，以及默认size闭区间、测试位置、输出绑定键的过时注释。PMA专属解析和编码已归RISC-V target，旧配置无需改写。

**44项定向、fmt、独立release和真实配置启动全部通过；指定工作树已删除。** 小证据已先保存至 [impl-1-evidence/merge-1/](impl-1-evidence/merge-1/review.md)，其他工作树、T1目录和sail-riscv均未改动。后续禁区及Sail模型语义补全未实施。

## 改变与兼容

以前通用 `isla-lib/src/config.rs` 解析PMA、混合架构的 `target.rs` 编码；现在配置类型、别名、校验、编码、符号size注入集中在 `src/isarch/target/riscv/`。通用层通过LoadedConfig提供同一次includes合并表，Target只暴露通用模型生命周期与标量绑定。

唯一配置入口为永久兼容的 `[[pma_regions]]`；例如旧ram段原样可用，新增 `atomic=false`、`backing="device_bus"` 只保存元数据。别名底座→明细覆盖、rom不可执行、mmio coherent=true、低端no_fault和size闭区间均不变。九段真实配置的编码与迁移前冻结结果逐字段一致，未修改基础配置。

符号size仍在setup_pre_state后、首次SAT及checkpoint前注入；每个clause／hint批保存本批solver绑定。输出 `pma_regions.<name>.size`、cache的 `pma_sizes` 和schema不变。缓存兼容键、既有value_hints token与未改动的历史合成IR夹具仍可出现PMA字样；本轮没有把全仓文本零命中当作迁移目标。

## 审查与修正

只审相对 `a9c1181a` 的本批26件文件，不复审历史提交。通用枚举夹具改为 `nested_enum_tests.rs`，保留原嵌套record／union、两种枚举、九个布尔字段、三个存放入口、回滚及checkpoint重放检查；生产合并逻辑不变。修正几条迁入注释，没有新增生产语义修复。

已核对解析／编码、内部不变量直接panic、IR不兼容明确报错、连续批初始化、includes整表替换、ARM拒绝、旧缓存和输出恢复。RV32 solve-state仍为原先不支持状态。[详细审查](impl-1-evidence/merge-1/review.md)。

## 本轮验证

运行目录为已清理的 `.worktree/isla-pma-target-20261115`；构建目录 `.tmp/pma-target/target`，没有覆盖他人二进制。Rust1.93.1、官方Z3 5.4.0 d6c9b4fbb。统一环境从仓库根设置：

```sh
pma_runner_root="$PWD"
pma_z3_lib="$HOME/.local/opt/z3-official-d6c9b4fbb/lib"
export CARGO_TARGET_DIR="$pma_runner_root/.tmp/pma-target/target"
export RUSTFLAGS="-L native=$pma_z3_lib -C link-arg=-Wl,-rpath,$pma_z3_lib"
export RUST_MIN_STACK=67108864
```

| 命令（cargo在候选树运行） | 结果 |
| --- | --- |
| `cargo fmt --all --check`、`git diff --cached --check` | PASS |
| `cargo test -j 8 -p isla --lib pma_regions -- --test-threads=1` | 16/16 PASS，含九段旧编码 |
| 同上，过滤 `isarch::path_cache::tests` | 6/6 PASS |
| 同上，过滤 `isarch::samples::tests` | 8/8 PASS |
| 同上，过滤 `isarch::value_hints::tests` | 6/6 PASS |
| `cargo test -j 8 -p isla-lib --lib config::tests::config_includes -- --test-threads=1` | 4/4 PASS |
| 同上，过滤 `executor::tests::nested_enum_tests` | 4/4 PASS |
| `cargo build -j 8 -p isla --release --bin isarch` | PASS，187.962秒，本轮一次 |

本轮只做一次真实配置启动，直接使用未改动的主检出配置；候选与主检出的该配置一致。从仓库根执行等价命令：

```sh
timeout 60 .tmp/pma-target/target/release/isarch \
  -A agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir \
  -C isla/configs/riscv64_xiangshan_fullsym.toml \
  -T 1 --tastic default list-instructions
```

退出0，10.563秒，347个clause／743条指令。启动中的既有 `No primop` 提示保留，未视为这些primop能力已验证。没有全库测试、长探索、大型旧缓存judge或性能实验。[结构化命令／退出码／耗时](impl-1-evidence/merge-1/verification.json)；同目录保存本轮日志，原始日志在 `.tmp/pma-target/merge-1/`。

## 提交与清理

合入前主线与候选起点均为 `a9c1181adf2259add982b36e7f271f98fc395940`，没有主线前进，无冲突；候选提交后以 `--ff-only` 快进isarch，没有重写他人历史。使用原Git身份 `msuad <1445617868@qq.com>`，中文提交说明有前后对比例子，并含指定Claude共同署名。

父仓库以独立索引只提交gitlink、本报告、小证据及共享文档的本轮增量，随后只给这些实际索引项补上本轮内容；原有无关暂存／未暂存内容保留。PMA子议题status只提交本轮摘要，原来未提交的设计／探针记录仍在工作区。

证据复制完成、确认候选干净且提交可由isarch到达后，已删除 `.worktree/isla-pma-target-20261115`；它是detached HEAD，没有关联分支需删除。其他worktree登记逐项不变，独立release程序保留，无新scheduler任务或遗留本轮进程。[清理记录](impl-1-evidence/merge-1/cleanup.json)。

AMO无可用atomic_support、SC写回丢StoreConditional、普通非对齐先拆分再查PMA的模型缺口仍未修复；atomic/backing不据此过滤testcase或改变期望异常。第3–6步禁区另做，本轮不宣称模型能力或全输入域等价通过。
