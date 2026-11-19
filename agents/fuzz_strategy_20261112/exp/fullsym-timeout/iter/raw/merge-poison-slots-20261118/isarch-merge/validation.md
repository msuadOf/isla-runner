# 合入前验证命令

`37f56282` 先合并 `f983744c` 并解决三处冲突为 `5961614e`。验证准备期间，上游推进到 `bebb68fd`，继续合并得到最终候选 `fe60a503`。以最新上游单独构建默认样本基线。`region_merge.rs` 和 `flat_region_merge.rs` 与该上游一致。

所有最终 Rust 验证使用指定工作树和 `fe60a503`。Cargo 使用锁定依赖、本机同版 Z3，以及 64 MiB 测试线程栈。构建基线时在同一工作树暂时检出 `bebb68fd`，构建结束后返回候选。

```text
cargo test --locked -j 8 -p isla-lib --lib region_merge -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib region_merge -- --test-threads=8
cargo test --locked -j 8 -p isla-lib --lib nested_merge_failure -- --test-threads=1
cargo test --locked -j 8 -p isla --lib finite_domains -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib dedup -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib shared_history -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib config:: -- --test-threads=1
cargo test --locked -j 8 -p isla --lib region_options -- --test-threads=1
cargo build --locked --release -j 12 --bin isarch
cargo fmt --all --check
git diff --check bebb68fd HEAD
```

共享判定接入前，新的矩阵测试有 2 项按预期失败。接入后 4 项通过，每项覆盖递归、平铺有序、平铺无序。最后的串行和 8 线程区域组复验该矩阵。带模型的验收使用独立的 `task.json` 和既有 scheduler，详见 [预算](budgets.md)。
