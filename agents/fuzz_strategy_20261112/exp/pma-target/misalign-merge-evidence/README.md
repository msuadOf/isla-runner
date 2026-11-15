# 本轮合入验证证据

`generation.json` 保存新严格 IR 的命令、耗时和 164 份 Sail／project 输入逐文件对照；模型源为 `517a3d1c`，与合入后的 Sail `bddb0d29` 文件树一致。`verification.json` 保存 30 份原场景和 2 份逆序场景的新样本完整 judge。`reverse-red.json` 记录旧候选漏掉高地址访存的预期失败；其包装进程退出 0 只代表结果已保存。

`check_reverse.py` 只编排 Rust 夹具的 export／judge 并核对内存记录，不实现 fuzz。逆序配置相对原定向配置只增加 `[const_primops] sys_misaligned_order_decreasing = true`。实际 STORE 的高地址字节为 0x22，随后低地址设备报 7；LOAD 先读取高地址字节，再报 5。

本轮夹具继续用原验收 rlib，通过 `rustc --edition 2021 -C panic=abort` 编译新增场景，未改生产 Rust。编译参数与原[复现记录](../misalign-evidence/README.md)一致，源路径仍是指定工作树，输出改为 `output/misalign-merge-20261115/runner`。本轮执行 `cargo fmt --manifest-path .worktree/misalign-20261115/isla/Cargo.toml --all -- --check`，退出 0。

严格生成和回归全部交共享 scheduler，实际批次为 `output/misalign-merge-20261115/{red,ir,retry,green}-batch.json`。本轮小任务 priority=1，节点由 scheduler 选择；20 请求均确认退出，详见 `scheduler-final.json`。首两个请求因本机任务目录缺输入退出 2，补齐输入后各重排一次；不计验收 PASS。没有启动第二个 daemon 或脱离会话的进程。

IR、二进制、样本与原日志只保留在根目录 `output/misalign-merge-20261115/`，不提交。哈希仅记录 IR 来源，不作样本有效性门槛。
