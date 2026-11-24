# pagetable-loop 状态

合并首轮已结束并写入 [result-merged-run.md](result-merged-run.md)。共同输入域 64 类导出完成：LOAD 6、STORE 12 个 corpus entry，`domain_witness` 救回分别 2、9 类。LOAD/B0/B1/B2/T 与 STORE/B0 自然完成；STORE/B1 在三小时总预算边界取消，STORE/B2/T 未启动。LOAD 的 B1/B2/T 已有完整 lineage 闭环证据。未重启 daemon、未修改 scheduler；preston 的旧 r3 状态未收尾，STORE 正式重试改在 4090。

T1 LOAD 两小时 bincode 缓存的读回探针已收尾但不兼容：`fuzz/main` 在同目录 `scenario-B-retry.toml` 第 77 行 `senvcfg = "symbolic"` 解析失败，未进入缓存读回，故没有守卫类、`domain_witness` 或 corpus 数据，不能接入四臂实验。首次还发现该二进制不接受路径生成专用的 `--symbolic-scalar-resolver`；移除后同一配置仍失败。详情见 [result-probe-load2h.md](result-probe-load2h.md)。
