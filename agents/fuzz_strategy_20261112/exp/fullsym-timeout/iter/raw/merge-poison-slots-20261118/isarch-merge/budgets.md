# 合入前验收预算

本机 T32，复用开启 `--continue-on-timeout --continue-on-error` 的共享 scheduler。ITYPE 固定 `0x00000013`，两侧逐路径 30 秒，程序／调度外限 40／60 秒。保持 TOML 的 v1 JSONL 后端，合并开启，Poison 开关取缺省。基线由最新 `isarch@bebb68fd` 重新构建，候选由合并提交 `fe60a503` 重新构建。

PMP=2 复用上轮原 IR、同一 TOML 和两条 LOAD 输入。默认递归短窗，明确开启 `--merge-poison-slots=true`。逐路径 30 秒，程序／调度外限 120／135 秒。候选两项均使用本次合并后的最终提交构建。
