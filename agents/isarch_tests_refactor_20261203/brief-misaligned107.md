# 非对齐访问回归改成 Sail 场景 misaligned107（sol high，2026-12-03）

工作树 `.worktree/isla-misaligned107-20261203`，分支 `test/misaligned107-20261203`，基于 isarch `5a8dc9db`（path-merge 测试重构已合入）。

背景：测试重构计划 `agents/isarch_tests_refactor_20261203/plan.md` 第 114–118 行。现在的非对齐访问回归是 `test/isarch/misaligned_access/runner.rs`（Cargo example `misaligned-access`）。它要手工准备带 `test_misaligned_access_policy` 的 RISC-V IR 和定向配置，不会自动运行。场景见同目录 `README.md`：`dram`、`device`、`nc`、`io`、`pma-page`、`nc-hit`、`io-hit`、`reverse-boundary`，以及 `policy`。sail-riscv 里的策略单测是 `sail-riscv/model/unit_tests/test_misaligned_access.sail`。

目标：把这组回归改写成 `test/path-merge/scenarios/memory/` 下的 Sail 场景，由现有运行器 `test/path-merge/run_scenarios.py` 自动编译、运行和判定，然后删除旧 runner。

## 做法

1. 先读懂现有场景的写法：`test/path-merge/README.md`、`run_scenarios.py` 里场景的登记方式（`observe`、`registers`、`inputs`、`must_merge` 等），以及 `memory/` 组里已有的 `device-access-width`、`load-address` 等场景和对应的 `.shape.kdl`。新场景沿用同一套写法，不新建运行器、不新建格式。
2. 用 Sail 写最小模型，不引入整个 RISC-V 模型：
   - 带区域策略（DRAM、设备、NC、IO）的读写函数，以及非对齐拆分规则：按字节或按对齐块拆分；跨区边界时，后半段在设备区或 IO 区就报错；保留 `sys_misaligned_order_decreasing` 对应的逆序访问。逻辑对照 sail-riscv 现有实现（`model/sys/mem.sail` 和 `model/unit_tests/test_misaligned_access.sail` 的策略），不要另编规则。
   - 原 runner 依赖分页 PBMT 的场景（`nc`、`io`、`pma-page`、`nc-hit`、`io-hit`），在小模型里用简化的“页属性”输入表达 PBMT=00／NC／IO。TLB 命中和页表遍历两种情况在小模型里如果没有区别，就合并成一个场景，并在场景注释里写明理由。
   - `reverse-boundary`：2 字节访问从区边界前 1 字节开始，先访问高地址 DRAM，再在低地址设备区报错。`.shape.kdl` 必须能看出报错前高地址那次读取或部分写入的事件，不能只核对最终异常。
   - 访问类型 LOAD／STORE，宽度 2／4／8 字节，地址取区域起点加 1，和原 runner 一致。用符号输入覆盖这些组合，不要为每种组合各写一个场景。
3. 场景名遵守重构规则：成对场景同干名加区分后缀，任何一个名字都不能是另一个名字的前缀（同组已有名字也算）。每个场景写 `.shape.kdl`，用 `--bless` 生成后**逐个人工核对**叶子的到达条件和值确实符合非对齐规则，不能只是生成了就算。
4. 删除 `test/isarch/misaligned_access/` 和 `Cargo.toml` 里的 `misaligned-access` example 登记，并清理引用它的文档（`git grep misaligned-access` 和 `git grep misaligned_access` 都查一遍）。

## 不许做

- 不改 isla-lib／isarch 的生产代码；如果发现运行器表达不了某个场景，停下来报告缺什么，不要自己扩展格式。
- 不放宽 `.shape.kdl` 判定（完全等价判定是用户明确要求的）。
- 不合并、不 rebase、不改 isarch、不改 STATUS.md、不 push。

## 验收

- `PATH_MERGE_FILTER` 只跑新场景：B64、B129，缺省和长跑配置全部 PASS。
- 再跑一遍 `make -C isla test-path-merge` 全矩阵，0 FAIL。
- `cargo build -p isla --release` 通过（确认删除 example 后没有残留引用）。

## 停止条件与报告

- 总时长上限 3 小时；单步 30 分钟没有进展就停下汇报。构建、TMPDIR、日志都放本工作树内的 `target/`、`.tmp/`、`codex-out/`；长作业通过共享 daemon（home `scheduler/runtime/shared-20261203`），条目 id 以 `mis107-` 开头，每个作业 32 GiB。
- 按功能提交，提交说明格式为 `test(path-merge): 中文描述`。
- 报告写到 `codex-out/result-misaligned107.md`。先写结论；然后写原场景到新场景的对照表，包括每个原场景对应哪个新场景、哪些合并了、为什么；最后写验收数字。
