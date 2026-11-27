# 简报：path merge 校准第 0 阶段——接入回归、长跑配置、新场景、H5 异常退出排查

先读：[方案](plan.md)（含末尾“修订”）、[测试草稿](test-drafts.md)、[Astra 评审](plan-review-astra.md) 第二、三节（逐例的订正与语义规格）。

工作树新建 `.worktree/isla-pm-phase0-20261128`，私有分支 `perf/pm-phase0-20261128`，基点 `isarch@c21020be`。**不要改** `isla-lib/src/executor/region_merge.rs`、`frame.rs`、`memory.rs`（另有任务在改）。

## 要做

1. **`make -C isla test-path-merge`**：复用已有插件与 `isla-property`／`isla-property129` 构建目标，跑 `run_scenarios.py --bitvector both`，保留非零退出码、单场景筛选（透传 `--path-merge-filter`）和独立输出目录。在 `isla/AGENTS.md` 的验收清单里写明：动到 path merge 的合入批次前必须跑；局部修改可以先跑受影响的场景。
2. **长跑配置档**：在 `test/path-merge/` 下加一份显式的长跑配置（与 `.worktree/isla-load-long-20261126/artifacts/merge2h-store/scenario.toml` 的 `[execution_limits.path_merge]` 一致，只取模型无关的部分）。`run_scenarios.py` 对每个场景同时跑“通用缺省”和“长跑配置”两套；场景 TOML 可逐项覆盖。写一张表，列出 property（B64、B129）与 isarch 入口在区域合并上的有效配置差异（循环分析、`region_global_state`、顺序 RAM 等），依据见评审 0.1 行。
3. **新场景**（按评审订正语法与语义，逐输入写明规格）：
   - 正回归：H3（设备寄存器加哨兵并登记）、H4（补事件规格）、C16（补故障地址与 `dev_time` 哨兵，`.shape` 先声明输入）、B13（写数、次序、地址、数据作为规格）。
   - 红测：C15 按评审的同函数结构改写，新增 TOML 键 `const_primops`（原语名到值字符串的表，写进顶层 `[const_primops]`）；修前应得 2 叶并在目标入口报 `StateEffect`，标 `xfail`，`reason` 写实际叶数与拒绝出处；另加可达的不可回滚回调负例。
   - 收进仓库：I8（保留 `merge_concrete_values=false`，把“两组”绑定到第二个字符串仍活跃的续点，写进 `reason`）。
   - 补例：“0–3 次迭代加公共尾段”“透明包装、捕获 E、放行 F”（先确认 F 在 IR 里的顶层表示，收集器缺什么就补什么，不能在夹具里吃掉 F）、“Force／Adaptive 常量信息一致”（用 Rust 准入夹具核对冷缓存、预检先填、普通入口先填三种顺序）。
   - 规则：`xfail` 只用于叶数或形状差距；编译失败、异常退出、超时、性质失败、观测差异一律 FAIL。
4. **H5 异常退出排查**：按评审先缩成固定宽、有界循环，二分出最小异常退出条件，拿到调用栈，定位是哪个函数无界递归。写清根因与可选修法，**不要自行修复**（修法由 Claude 定）。H5 本身先登记为 FAIL 场景并写明原因。
5. **诊断输出**：`run_scenarios.py` 为每个场景额外输出区域尝试数、原生 Z3 检查数（只计被测执行器，不含 Python／Ruby 的判定调用），写入结果 JSON，只作诊断，不设门槛。

## 验收

`make -C isla test-path-merge` 在两套配置、两种位宽下跑完。除已登记的 `xfail` 和 H5 外，其余全部 PASS，现有 79 个场景不得退步。`python3 -m unittest discover -s test/path-merge` 通过。`cargo fmt`。

## 规则

中文；遵循 `isla/AGENTS.md`；私有分支按功能提交，中文提交说明；不改 STATUS.md、不 push、不改子模块指针、不合并 isarch；输出放 /data1；不要留脱离会话的进程；单步 30 分钟无进展就停下写进报告；总时长上限 5 小时。报告写 `agents/path_merge_calibration_20261128/result-phase0.md`：先给场景结果总表（每场景 × 两套配置 × 两种位宽 × 三种模式），再写 H5 根因，以数据为主。

## 续做说明

上一个会话已完成部分工作，并在私有分支上 WIP 提交（`perf/pm-phase0-20261128` 最新提交）。先 `git show --stat HEAD` 看已做的部分，对照上面的清单只补剩下的，不要重做。完成后，把 WIP 提交按功能拆成清晰的中文提交（可以 `git reset --soft` 后重新分组提交）。
