# 探针限时与固定口径

本机 `public-Super-Server`，无 SMT，原 IR，T32，PMP=64，逐路径 1200 秒，步数和合并深度不限。继承第二轮掩码切片探针的六个候选开关。

- 第一档每项程序 30 秒、scheduler 外限 45 秒。
- 第二档每项程序 120 秒、scheduler 外限 135 秒。短档有效后再提交。
- 本机优先。使用已持有本机的本地 scheduler 控制器，其启动参数已开启 `--continue-on-timeout --continue-on-error`。不改共享配置。
