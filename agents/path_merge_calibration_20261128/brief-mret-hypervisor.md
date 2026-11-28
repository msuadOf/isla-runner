# 简报：`make solve-MRET` 在基点报 Hypervisor 扩展不支持的定位（sol high，2026-11-29）

## 背景

- [随机填值报告](../rust_testcase_20261112/result-randfill-split.md) 验证节：`make -o build-isarch solve-MRET` Make 退出 2、isarch 退出 1；固定同一 IR、配置和 `qfaufbv` 后，基点 release 也退出 1，两边都在 `zicfilp_regs.sail:31` 报 Hypervisor 扩展不受支持并进入 Poison，只保留 3 条部分产出。
- `isla/AGENTS.md` 把 `rm -rf output/ && make solve-MRET` 列为冒烟验收；现在冒烟本身不通过。
- 代码基点：isarch `5a800d56`。

## 工作树

新建 `.worktree/isla-mret-hyp-20261129`，分支 `perf/mret-hyp-20261129`，基于 isarch。

## 步骤

1. 复现（单路径限时 60 秒，外限 90 秒，本机 `-T 64`）。找出：该报错是 Sail 模型的断言／`internal_error`／`not_implemented`，还是 Isla 的配置（ISA 扩展开关、`misa`/`hstatus` 等寄存器前态、平台 TOML）把 H 扩展打开或让某条路径以为开着。用 `git log -S`／`git bisect` 在 isarch 历史与 `sail-riscv` 子模块指针历史上找引入点（以 `make solve-MRET` 能否正常完成为判据；每次构建较慢时先二分 IR／配置文件版本）。
2. 判断根因归属：
   - 配置或前态问题：改配置（TOML 或平台声明），不在 Isla 里硬编码。
   - Isla 执行问题（例如把应为具体的扩展开关当符号、Poison 传播错误）：在 Isla 修，先红后绿。
   - Sail 模型本身对未实现扩展的处理：不改模型，写清原因，并给出在配置层排除该路径的做法。
3. 验收：`rm -rf output/ && make solve-MRET`（按 `isla/AGENTS.md`）正常完成；`cargo test -p isla-lib`（跳过 `i128_to_i64`）；改动 Isla 源码时加跑 `make -C isla test-path-merge`；`cargo fmt`。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge；中文提交。
- 不加环境变量配置；开关用 TOML 或 CLI flag；不改 Sail 模型。
- 长任务交 scheduler（不钉 preston），不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果；单步 30 分钟无进展停下汇报。

## 汇报

`agents/path_merge_calibration_20261128/result-mret-hypervisor.md`，中文：先结论（根因、是否修好），再写引入点、修复（文件:行号）、验证、提交号。
