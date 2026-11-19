# 实现：isarch 的"模型内部异常终态过滤"开关（TOML 配置 / CLI flag，不用环境变量）

## 目标与原因（用户 2026-11-17 决定）
全符号前态绕过 CSR 写入端合法化，会带出模型"不该到"的状态（例如 satp.MODE=1/2 → `sail-riscv/model/sys/vmem.sail:214` 的 `internal_error`）。这类路径现在被存成 `SailException` 终态进 DAG/样本（`isla/src/isarch/exec.rs` 约 1926–1941 把带异常状态的完成路径存成终态，约 2025–2044 计入 `model_exception_paths`；只有 `ExecError::AssertionFailure` 被丢弃，约 2778）。用户要求：**提供一个开关，开启后把 Sail 的模型内部异常终态（`Error_internal_error`、`Error_reserved_behavior`，即使是保留值/保留行为也一律）直接过滤/剪枝，不进 DAG、不进样本**；方案简单、可先使用。Sail 模型本身不动（另有独立 Sail 分级修改工作树）。

调查依据：[reserved-values-audit.md](reserved-values-audit.md)、[reserved-behavior-solvable.md](reserved-behavior-solvable.md)（含 Sail 异常 union：`sail-riscv/model/prelude/errors.sail:8-24`，三种 `Error_not_implemented` / `Error_internal_error` / `Error_reserved_behavior`）。

## 要求
1. 开关形式：TOML 配置字段（放在 isarch 现有配置结构里合适的位置，参考已有字段的读取方式）+ 对应 CLI flag；**不得用环境变量**（用户明确要求）。默认关闭，默认行为不变。名称自拟但语义清楚，例如过滤集合可配置为一组 Sail 异常构造子名（默认空；用户要的"开启即过滤 internal_error 与 reserved_behavior"由配置值表示），Isla 代码里**不得出现 RISC-V/模型名/函数名/位置特判**：只按异常构造子名字符串（来自配置）匹配，复用 `frame.get_exception()` 通用异常槽。`Error_not_implemented` 默认不在过滤集合内（会暴露未实现功能），除非配置显式列入。
2. 过滤位置：在终态收集处（exec.rs 约 1926 附近，求见证/保存 `ResidentPath`/计入正常完成之前）判断；被过滤的路径不保存、不计入正常终态，另设专门计数（如 `filtered_model_exception_paths`）。缓存读回、resident、fuzz、样本检查路径共用同一策略；旧缓存里已有的 `SailException` 终态在读回/导出时同样按该配置过滤（语义靠重新判定，不靠哈希）。
3. **不沉默**：按出处统计。异常消息本身带 `file:line`（例如 `sys/vmem.sail:214: invalid translation mode in satp`），按消息文本（或按构造子+消息）聚合计数，输出到现有统计/日志（`--merge-diagnostics`、`ISLA_STATS` 等同类输出或 summary 里），并在 summary 里列出每个被过滤的站点及次数，供事后审计"这是前态域外还是真缺陷"。
4. TDD：先写失败测试（合成最小 IR/模型：一个抛 `Error_internal_error` 的路径、一个抛其他异常的路径、一个正常路径；验证开关关闭时行为与现状一致、开启时只过滤配置集合内的、站点计数正确、`AssertionFailure` 行为不变）。`cargo fmt`；相关现有测试不退化（isarch 的 exec/samples/path_cache 测试）。
5. 不改 isla-lib 的区域合并/求解逻辑（过滤发生在终态收集边界）。不过滤 `ExecError::*`、超时、未知 Poison、panic（这些是真失败）。

## 工作树与规则
- 工作树 `.worktree/isla-model-exc-filter-20261117`，分支 `fix/model-exception-filter-20261117`，基于 `isarch@96c41a82`（已建好；它与延迟作用域等实验分支无关，保持独立，将来单独合入 isarch）。
- 只改自己的工作树；git 写操作（commit/merge/push）由 Claude 做，你不提交不 push；不动基础配置、Sail 模型、其它工作树。
- 若有现成冻结二进制+PMP=2 缓存可做小验证（保留值前态的 4 份 satp 终态来自 `raw/pmp-small-count-20261117/pmpcount-20261117-n2-store-baseline-30s-r1/cache/STORE/`），可用 `--path-cache-only` 读回或小实验确认开启后这 4 份被过滤、计数与站点为 `sys/vmem.sail:214`；走 scheduler，30 秒起步；不做大规模验证。
- 防御性编程，不写 fallback；不加无用下划线变量；中文；结果追加到 result.md 新章节「模型异常终态过滤」（写前重读、局部编辑，有其它任务也在追加），先结论后证据，写清未验证项。
- 不过度测试，到停止点就停；单步 30 分钟无进展停下。
- 术语：fuzzing 语境写 corpus / corpus entry。
