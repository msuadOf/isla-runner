# 块 2 交付

Rust isarch 的 mutant 生成和初始 corpus 导出共用 `InputDomain`。整槽检查按实际活动的内存事件检查允许区间、保留区和回绕。启用同类替代后，导出器沿用原守卫类，在类内重解失败的代表，并记录四种结果。代码留在 `.worktree/fuzz-feat-domain-20261119` 的 `fuzz/feat/common-input-domain-20261119`，基线为 `1509b7a5`，待 Claude 审查后提交。

## 配置与输出

在现有 `--fuzz-inputs` JSON 中填写 `input_domain`。消融读 runtime JSON，`mutation-probe` 读平台 JSON，`export-corpus` 读抽样 JSON。三处使用同一字段含义。

| 字段 | 含义 |
| --- | --- |
| `allowed_ranges` | 字节地址的半开区间列表 `[[begin, end], ...]`。非空时，整个检查区间须落在其中一段。空列表不限制归属。 |
| `reserved_ranges` | 同样为半开区间列表。检查区间须避开每一段。 |
| `check_whole_slot` | 缺省 `false`，按访存的首字节和末字节检查。开启后，检查访存触及的完整对齐槽。 |
| `slot_width` | 槽宽，单位为字节。开启整槽检查时必填，取正整数。 |

旧 `memory_ranges` 已由 `allowed_ranges` 取代。迁移时将闭区间上界加一，填写半开区间终点。区间端点以 64 位无符号整数读取。输入域拒绝未知字段、空区间和倒置区间。既有 `register_constraints` 继续用于配置寄存器位片和模式。实际走到哪一级由路径中的活动事件决定。仅发生异常且没有活动访存时，无需满足任何地址放置条件。未提交的排他写也不占槽。

在 `export-corpus` 的抽样 JSON 中设 `"domain_witness": true` 启用，缺省关闭。每类最多尝试 `domain_witness_attempts` 个替代见证，默认 4。隔离的替代求解器使用 `domain_witness_timeout_ms` 指定单次 Z3 查询限时，默认 1000 毫秒。提供 `platform` 时同时运行现有的 L1 构造检查，路径相对于抽样 JSON。省略 `platform` 时可单独验证通用输入域。

- `sampling-summary.json` 和 `export-complete.json` 都有 `domain_witness`。关闭时计数为零。开启时，`classes_total` 是实际取得原代表并检查的类数，受既有路径和抽样预算限制。
- `original_ok` 表示原代表通过，`replaced` 表示同类替代通过。只有完整的「原路径 ∧ 原守卫类 ∧ 输入域」被证明 UNSAT 才计 `empty_in_domain`。求解未知、超时或有域内解但未取得通过构造检查的替代见证，计 `budget_exhausted`。
- `domain-witness.jsonl` 为原代表失败的类保留原始样本及拒绝原因。替代成功时另写一条替代样本记录。两条记录通过 `path_signature` 和 `class_id` 对应，最终 corpus 的样本编号仍由现有输出端分配。未导出见证的类保留原编号和守卫赋值，输出计数为零。

同类重解沿用枚举器交给回调的完整活动守卫条件，并在独立检查点调用现有 `PathMutator` 的整输入取点接口。这样取点、排重和硬件检查都不会改变原类目录。L1 检查使用已具体化的完整见证，导出时保留枚举器的截断标记。

## 验证

受测源码为 Isla `1509b7a54bc873fe703cf2f6a814885ce72bf20d` 加本工作树未提交修改。构建使用 Rust 1.93.1、官方 Z3 5.4.0（`d6c9b4fbb`）及 `../target-fuzz-domain-20261119`。保留既有编译警告。

| 检查 | 结果 |
| --- | --- |
| `cargo test --release --lib fuzz::ablation::input_domain -j 12` | 4 项通过。覆盖活动与非活动事件、空访存路径、同址同值别名、整槽跨界、保留区交叠、地址回绕和未知字段。原首末字节 fixture 转写为半开区间后，五个取值与原预期逐点一致。 |
| `cargo test --release --lib isarch::fuzz -j 12` | 55 项通过。双类 fixture 验证 `replaced=1`、`empty_in_domain=1`、原类号及守卫赋值、两条见证来源，以及替代样本 judge 的守卫向量。另验证域为 SAT 且构造检查拒绝时计为 `budget_exhausted`。 |
| `cargo build --release --bin isarch -j 12` | 通过，运行时依赖为 `libz3.so.5.4`。 |
| `cargo fmt --check`、`git diff --check` | 通过。 |
| `mutation-probe`，STORE，`-T 8` | 13.18 秒，退出 0。两个父输入各取一个 mutant，四条输入均通过指定路径 judge 与 L1。样本 3479 和它的 mutant 都保留空前态内存。 |
| `export-corpus`，STORE，`-T 8` | 10.80 秒，退出 0。对一条路径抽取一个类，原代表通过域与 L1，导出 1 条。两份汇总均为 `original_ok=1`、`classes_total=1`，其余三个状态为零。 |

两次 CLI 短测均用程序限时 45 秒，单次 SMT 限时 15 秒，进程外限 55 秒，另留 5 秒强制退出余量。用了第 3d 块的冻结 IR、场景及 STORE 二进制路径缓存。IR 和场景的 SHA-256 沿用缓存清单记录，分别为 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91` 与 `f780a35592100a3e624d3ed681d7d1feb6be84913a37138ea0b9ccdd4939762b`。输入域从旧探针配置迁移半开区间，开启 8 字节整槽，保留区来自冻结平台。探针设置 `--fuzz-budget 1 --fuzz-seed 42`，父输入为 3479 和 8。导出设 `path_cap=1`、`path_stride=2211`、`path_offset=5`，使用同一平台。 [冻结输入任务](../ablation/raw/v3/v3-probe-store-42-20261116-052959-task.json) · [本地探针汇总](../../../../.worktree/target-fuzz-domain-20261119/block2-smoke/probe-final/mutation-probe-summary.json) · [本地导出汇总](../../../../.worktree/target-fuzz-domain-20261119/block2-smoke/export-final/export-complete.json)

首次真实导出暴露了一个接线错误。枚举器的截断标记被提前传入 L1，使已完整具体化的代表因枚举上限被拒绝。修正后，L1 检查完整见证，样本和类目录继续记录枚举截断。最终真实导出确认该类通过并保留截断标记。

## 未验证项

真实缓存只抽测一个导出类，`replaced`、`empty_in_domain` 和构造拒绝后的 `budget_exhausted` 由合成 fixture 覆盖。尚未验证全缓存的替代比例和耗时、完整 DAG judge 及硬件重放。未运行远端任务，未提交或合并 Git。
