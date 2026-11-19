# 2026-11-16 用户要求：全符号化完成前，消融在本机只放一个，其余去 preston

由 Claude 代为操作（消融 Codex 当时正在运行，未能事先通知）：
- 取消本机上的 `ablation-formal-load-314159-20261116-r1`（约 1h25m）与 `ablation-formal-load-42-20261116-r2`（约 1h18m），这两个的已跑进度作废。
- 本机保留 `ablation-formal-store-314159-20261116-r1`。
- 以 `...-r3` 重新提交上述两个 LOAD（同一任务配置，新 id、新工作目录、任务 id 末尾 `_R3`），由 scheduler 按空闲节点派发，本机无余量时会落到 preston／4090。

## 补记（03:20）
preston 已在跑消融 `STORE 42`（约 2h40m），所以 314159 的 LOAD 不能再手动放过去；按“本机一个、preston 一个”，消融现为：本机 STORE 314159 + preston STORE 42。314159 的 LOAD 以 `ablation-formal-load-314159-20261116-r4` 重新排队（r3 已取消），42 的 LOAD 为 `...-r3`，二者等 4090 或其他节点有余量。待 scheduler 支持指定节点后，再钉到 4090／preston，避免全符号化完成前落回本机。
