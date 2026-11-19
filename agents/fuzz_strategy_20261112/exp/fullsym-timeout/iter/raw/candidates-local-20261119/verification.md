# 复现与测试记录

Isla 工作树为 `.worktree/isla-load-dag-20261119`。原始日志、构建日志、诊断补丁、输入副本、逐次参数和退出码在该树的 `output/candidates-local/`。仅将处理后的对照数据写入报告目录。

## 输入与构建

- LOAD IR 为 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`，SHA-256 为 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`，用于追溯来源。
- PMP=2 的配置从 `raw/lazy-pmp2-judge-20261117/inputs/base-frozen.toml` 继承，只覆盖 `sys_pmp_count`。使用同目录 `judge-input-complete-r4.jsonl` 的两份前态和指令 `0x00008103`。
- 使用 Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）及 `smt-thread-interrupt`。构建入口是 `cargo build --locked --release --features smt-thread-interrupt --bin isarch`。使用 Z3 链接路径和 64 MiB Rust 栈。功能开关均由 TOML 或 CLI 提供。
- 裁剪对照使用 `b0a01fe0` 和只在 judge 接纳后打印守卫与证明结果的临时诊断。该补丁留在运行目录，生产源码已还原。错误叶子与具体值合并分别由各自受测树构建。

## 命令口径

PMP=2 使用本机 T32。单路径 30 秒、进程 600 秒、外限 615 秒。两边分别计入探索与 resident judge，外限仅包住收尾。

```sh
isarch -A rv64d.ir -C pmp2.toml -T 32 --tastic default \
  --instruction-bits 0x00008103 --timeout 30s --path-merging \
  --region-defer-exit-check=true --region-lazy-z3-scope=true \
  --region-witness-eval=true --memory-stats \
  --judge-resident judge-input-complete-r4.jsonl --judge-resident-out judged.jsonl \
  solve-state --clause=LOAD
```

裁剪运行两次，显式设 `--prune-constant-branches=false/true`。错误叶子开启 `--arm-error-leaf=true`，保留裁剪开启并加 `--merge-diagnostics summary`。具体值 judge 在错误叶子设置上增加 `--merge-concrete-values=true`。历史 4090 记录只作来源参考。

具体值短测使用原配置 PMP=64 与全符号 LOAD，在同一二进制、同一线程数下切换具体值合并。裁剪和错误叶子均关闭，以隔离这个候选。依次为 30 秒和 120 秒，各有 15 秒外层收尾时间。

```sh
isarch -A rv64d.ir -C base-frozen.toml -T 32 --tastic default --timeout "${window}s" \
  --path-merging --finite-domain-enumeration=true --no-smt=true \
  --prune-constant-branches=false --arm-error-leaf=false --merge-concrete-values="$enabled" \
  --path-cache-only --path-cache-write cache --path-cache-format bin \
  --merge-diagnostics summary --memory-stats solve-state --clause=LOAD
```

## Rust 验证

| 验证 | 结果 |
| --- | --- |
| Isla 错误叶子候选 `cargo test --locked --features smt-thread-interrupt -p isla-lib --lib region -- --test-threads=1` | 259 通过，20 忽略。错误叶子父测试执行 8 个模式，其中递归和平铺分别检查正常与失败前沿的访存地址 |
| 错误终态 `cargo test --locked --features smt-thread-interrupt -p isla --lib arm_error_leaf -- --test-threads=1` | 1 通过，检查 schema 4、JSON/Bin 往返及正常终态计数 |
| 合并具体值 `cargo test --locked --features smt-thread-interrupt -p isla-lib --lib region_concrete_values -- --test-threads=1` | 8 通过，覆盖比较、算术、返回、打印、嵌套消费者、冻结守卫与缓存 |
| 组合树 `cargo test --locked --features smt-thread-interrupt -p isla-lib --lib arm_error_leaf -- --test-threads=1` | 2 通过，8 个子进程入口由父测试调用 |
| CLI 区域配置测试、`cargo fmt --all --check`、`git diff --check` | CLI 9 项通过，格式及差异检查通过 |

错误叶子红测捕获了缺少功能以及提交前失败任务泄漏到正常队列的中间错误，最终回归包含该情形。具体值迁移复用了旧候选的合成用例，初始移植的编译失败已修，结论以最终受测树的测试为准。
