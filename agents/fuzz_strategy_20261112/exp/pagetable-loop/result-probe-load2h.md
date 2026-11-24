# T1 LOAD 两小时缓存的 fuzz/main 读回探针

## 结论

**不能读回，未导出 corpus。** 指定的 `fuzz/main` 二进制在加载 T1 的 `scenario-B-retry.toml` 前即报 `scenario-B-retry.toml: Invalid token at 77`；第 77 行是 `senvcfg = "symbolic"`。两项对照均确认执行并以退出码 1 结束，尚未进入 bincode 缓存读取或守卫类枚举。

因此 `classes_total`、`original_ok`、`replaced`、`empty_in_domain`、`budget_exhausted`、路径数和 corpus entry 数均无数据；没有证据可与 merged-run LOAD 的“64 类抽样、6 个 corpus entry”比较，也不应把这份缓存接入四臂实验。

## 实测

远端节点为 `public-4090server`。程序限时／scheduler 外限为 120／150 秒，`-T 32`；两个任务一起提交，分别设置 `domain_witness=true` 和 `false`。任务从外部 controller 释放节点后完成，scheduler 没有未收尾 attempt。

第一次批次的两个任务均在 0.3 秒退出，原因为指定二进制不支持 `--symbolic-scalar-resolver`。该开关只用于路径生成，不参与已缓存路径的读回；移除后以新 ID 重跑，仍未改缓存或代码。

| 设置 | r2 实际耗时 | 结果 |
| --- | ---: | --- |
| `domain_witness=true` | 1.303 秒 | `scenario-B-retry.toml: Invalid token at 77` |
| `domain_witness=false` | 1.144 秒 | `scenario-B-retry.toml: Invalid token at 77` |

缓存仅作为 scheduler 输入传送；`cache/LOAD/{manifest.json,paths.bin,segments.bin}` 未被列为输出，未移动或修改。没有 `export-complete.json`、`sampling-summary.json` 或 corpus 目录可取回。

## 边界

该结果证明这个 `fuzz/main` 二进制不能解析 T1 缓存所依赖的场景配置，不能据此判断 bincode 本身能否解码，也不能产生 `domain_witness` 计数。按简报的兼容性边界，到此停止；未重建二进制、未改场景、未改缓存、未改 scheduler、未提交 Git。

原始任务定义、scheduler 状态和 stderr 位于 [raw/probe-load2h/](raw/probe-load2h/)。
