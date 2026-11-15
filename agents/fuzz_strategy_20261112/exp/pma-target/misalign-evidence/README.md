# 验证证据与复现

所有仓库路径以根目录为基准。`verification.json` 保存实际运行参数、退出码、耗时、期望结果及完整 judge 摘要；远端路径已去掉 attempt 的主机前缀。

`generation.json` 保存最终严格 IR 的实际参数、模型差异和来源。IR／二进制／原始样本留在任务工作树的数据目录，没有提交到此目录。哈希只标识来源；样本有效性由 judge 确认。

本轮回归夹具复用已有 Isla 库，最终实际编译命令为：

```sh
Z3_PREFIX="$HOME/.local/opt/z3-official-d6c9b4fbb"
rustc --edition 2021 -C panic=abort \
  .worktree/misalign-20261115/isla/test/isarch/misaligned_access/runner.rs \
  -o .worktree/misalign-20261115/output/misalign/misalign-runner-r2 \
  -L dependency=.tmp/pma-target/target/release/deps \
  --extern isla=.tmp/pma-target/target/release/deps/libisla-47c15ef1731a60bc.rlib \
  --extern isla_lib=.tmp/pma-target/target/release/deps/libisla_lib-abc671ba3dd80768.rlib \
  -L native="$Z3_PREFIX/lib" -C "link-arg=-Wl,-rpath,$Z3_PREFIX/lib"
```

新环境应使用已登记的 `cargo build -p isla --release --example misaligned-access`，不依赖以上缓存文件名。夹具使用方法见 `isla/test/isarch/misaligned_access/README.md`。

`build_ir.py` 是通用命令任务的生成包装，输入为冻结模型、工具包、配置和可选查询缓存；`run_case.py` 顺序运行 Rust 的 export／judge 并检查预期。二者均不自行选择节点或实现 fuzz 流程；任务经 scheduler `append_queue.py` 提交。

`scheduler-final.json` 记录本轮全部请求的最终状态。包装命令退出 0 仅表示记录已写出，不能代替 `generation.json.exit_code` 或各场景的 `pass`；验收采用后两者。
