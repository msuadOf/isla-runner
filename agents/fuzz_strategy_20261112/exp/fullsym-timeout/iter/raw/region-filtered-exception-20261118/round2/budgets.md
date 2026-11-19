# 提交前限时

- PMP=64 定位探针沿用上轮本机原 IR、无 SMT、T32、逐路径 1200 秒、步数及深度不限。程序／scheduler 先 30／45 秒，再 120／135 秒。
- PMP=2 为两输入完整语义签收，采用已签收的 owed-verify 口径，T32、有 SMT、逐路径 30 秒，程序／scheduler 900／1000 秒。历史完整批次已用 431–600 秒，采用签收原限时完成探索与 resident 判定。仅 match 开关不同，两个任务均配置相同的模型异常过滤。开启侧优先本机，关闭侧用空闲的 4090 并行作语义对照，沿用节点 32 GiB 保护。
- 使用本机与 4090 的现有 scheduler，均已开启 continue-on-timeout 和 continue-on-error。任务 ID 独立，未指定 preston。
