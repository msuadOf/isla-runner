# 版本与验证命令

独立候选 `37f56282`，基线 `ddddefc8`。整合探针 `fca69a8a`，另一个父提交 `aac06dcc`。整合只用于同二进制关／开对照。IR 文件复用简报指定的 `sail-revert-20261118/final/rv64d.ir`，其来源见同目录记录。Z3 动态库使用整合第二轮同版。

在独立候选树以 64 MiB 测试线程栈运行以下 Cargo 过滤集。构建和执行使用本机整合第二轮的 Z3 动态库搜索路径。

```text
cargo test --locked -j 8 -p isla-lib --lib region_merge -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib region_merge -- --test-threads=8
cargo test --locked -j 8 -p isla-lib --lib nested_merge_failure -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib dedup -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib shared_history -- --test-threads=1
cargo test --locked -j 8 -p isla-lib --lib config:: -- --test-threads=1
cargo test --locked -j 8 -p isla --lib region_options -- --test-threads=1
cargo fmt --all --check
git diff --check
```

新增语义验收先跑 `region_merge_poison_slots`。候选逻辑实现前有两项预期失败。最后版本四项通过，其中有双侧 Poison、嵌套、无条件解包错误、开关缺省、死槽完整覆盖和活槽拒绝。

整合探针构建为 `cargo build --locked --release -j 12 --bin isarch`。探针原始 argv 和 TOML 在每项子目录，控制器的程序外限在各档批次 JSON。
