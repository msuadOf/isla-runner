# 简报：path merge 配置字段只维护一份定义（方案 4.2，sol high，2026-11-28）

## 背景

[方案](plan.md) 4.2：同一个 path merge 配置字段现在要在三处各写一遍映射——TOML 结构（`isla-lib/src/config/path_merge.rs`）、`RegionOptions::from_config`（`isla-lib/src/config/region_options.rs:96`）、isarch 命令行（`src/isarch/path_merge_options.rs` 的 `add_cli`／`apply_cli`，调用见 `src/isarch_main.rs:458`、`:749`，另有 `:768–771` 手工拷贝 `finite_domain_enumeration`、`incremental_choice_dag`、`coi_query_slicing`、`finite_domain_ground_eval`）。加一个字段要改三处，容易漏。

用户既定规则：内部优化不加开关；配置重构不留旧字段兼容，遇到旧字段直接报错；配置放 `execution` 下分全局／局部。

## 目标

1. 每个字段只有一份类型化定义（名称、类型、缺省值、说明、是否可在命令行覆盖），TOML 解析、`RegionOptions` 与 isarch 命令行都由这份定义驱动。优先用一个声明宏或一张静态表生成三处代码；先检索仓库里有没有现成的同类写法并沿用。
2. 盘点“已缺省开、且已证明与关闭时语义等价”的开关（方案原文说 11 个；以代码与 `docs/RESULTS.md`、`agents/path_merge_calibration_20261128/result-phase0.md` 的证据为准逐个核对）。对每个字段给出：缺省值、证据出处、是否有测试或配置把它设成非缺省值。
   - 无人设成非缺省、且有等价证据的：原生化（删掉字段和分支，保留开启时的行为），旧字段写在 TOML 里时报错并提示已删除。
   - 有测试或场景依赖非缺省值的（例如 I1–I4、I8 的 `merge_concrete_values=false`）：保留字段，写明原因。
   - `incremental_choice_dag`、`coi_query_slicing`：本任务只盘点现状与已有证据，写进报告，不删实现（由 Claude 另定）。

## 工作树

从 isarch 最新开 `.worktree/isla-config-single-def-20261128`，分支 `perf/config-single-def-20261128`。

## 测试（TDD）

- 先写测试：同一字段经 TOML、命令行两种来源得到相同的 `RegionOptions`；已删字段出现在 TOML 时报错；保留字段的缺省值不变。
- `cargo test -p isla-lib` 与 isarch 相关测试（已知 `i128_to_i64` 一项基点即失败，可跳过并注明）；`make -C isla test-path-merge` 全矩阵与基点一致；`make solve-MRET` 冒烟；`cargo fmt`。
- 仓库里现存的 TOML（`isla/test/path-merge/long.toml`、场景元数据、`agents/` 下实验配置不必改）：仓库内被测试或 Makefile 引用的配置若含已删字段，一并删掉该行。

## 规则

- 不改合并行为；不加开关、环境变量或探索限制。
- 不改 STATUS.md、子模块指针，不 push、不 merge；私有分支可按功能提交（中文）。
- 不跑 STORE／LOAD 长测。不留后台进程。单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-config-single-def.md`：先结论，再字段盘点表（字段、缺省、处理方式、证据）、实现位置、测试结果、提交号。
