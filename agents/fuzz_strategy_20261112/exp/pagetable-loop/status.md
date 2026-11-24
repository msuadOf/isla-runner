# pagetable-loop 状态

合并首轮记录在 [result-merged-run.md](result-merged-run.md)。其后用新版二进制补跑的 STORE/B0/B1/B2/T 都已在 preston 自然完成：同一初值 314159、T32、预算 200，四臂各 `200/200` 个有效 mutant，返回码均为 0。旧域与按 XiangShan 九段 PMA 写出的宽域也各完成 LOAD／STORE 导出；在这批固定 64 类抽样上，LOAD 仍为 55 个 `empty_in_domain`、6 个 corpus entry，STORE 仍为 47、11。完整数字、旧冒烟 127／125 的根因及修复见 [result-store-and-domain.md](result-store-and-domain.md)。未替换冻结共同输入域，未因域宽度对照重跑四臂；未修改源码或 scheduler，未提交 Git。

T1 LOAD 两小时 bincode 缓存的读回探针已收尾但不兼容：`fuzz/main` 在同目录 `scenario-B-retry.toml` 第 77 行 `senvcfg = "symbolic"` 解析失败，未进入缓存读回，故没有守卫类、`domain_witness` 或 corpus 数据，不能接入四臂实验。首次还发现该二进制不接受路径生成专用的 `--symbolic-scalar-resolver`；移除后同一配置仍失败。详情见 [result-probe-load2h.md](result-probe-load2h.md)。
