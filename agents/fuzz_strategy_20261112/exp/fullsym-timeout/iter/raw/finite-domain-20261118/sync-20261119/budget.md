# 还原 IR 冒烟预算

复用前一轮有实测的 `trial/rv64d.ir` 和完整平台配置，在本机用 T32 跑开启有限域的无 SMT LOAD 和 STORE。每项程序限时 30 秒，逐路径限时 120 秒，TERM 宽限 5 秒，scheduler 外限 50 秒。复用本机现有控制器，它已启用 `--continue-on-timeout --continue-on-error`。候选二进制在完成最终构建后冻结。
