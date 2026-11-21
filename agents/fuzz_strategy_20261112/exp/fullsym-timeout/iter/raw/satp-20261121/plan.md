# SATP 与页表遍历查因

使用独立 Isla 工作树 `.worktree/isla-satp-20261121` 固定 `isarch@78278ac6`。复算第三轮 LOAD／STORE 最后一份区域快照，并用根事件检查第一处失败及调用点。还原版 IR 与原场景保持冻结。无 SMT 配方仅增加 `solver.no_smt = true`，原生 Z3 仍用官方 5.4.0。选择本机是因为简报指定且能直接使用冻结输入。

先验证 30 秒窗口，按需要扩至 120、300 秒，程序限时外留 15 秒退出。逐路径 1,200 秒，T32。根据首发原因选择独立候选。对 `translationMode@56` 还原标签公式并检查原生查询数和当前默认开关。保留失败的实验及未验证项。

实际选择两个独立候选。无 SMT 的采样集中在有限域断言代入，先复用无关断言的化简。带 SMT 的首发停在切片越界反例检查，另用原有范围义务入口延后证明。候选分别使用同模式的基线，未叠加两个改动。全符号窗口沿用 `probe-load.sh` 保存的 `argv.txt`，独立采样从基线 30 秒的实参启动并在第 20、26 秒附加调试器。

构建使用 `cargo build --locked --release --bin isarch --features smt-thread-interrupt`，`ISLA_Z3_PREFIX` 指向官方 `z3-official-d6c9b4fbb`，基线与候选分别留在独立工作树。有限域测试用 `cargo test --locked -p isla-lib --lib finite_domain -- --test-threads=1`，切片测试同一入口改过滤为 `subrange`。离线公式用同版 `z3 -smt2 translation-mode.smt2`。 [执行脚本](probe-load.sh) · [采样脚本](profile.py) · [计数脚本](summarize.py)
