# 简报：清除代码、文件名、测试名中的计划编号（sol high，2026-11-29）

## 规则

依据 [GIT.md](../../GIT.md) 末节，用户 2026-11-29 要求：计划、分析和简报里为叙述方便用的编号，只能留在 `agents/` 下的文档里，不得出现在代码、测试函数名、注释、文件名、目录名和提交说明中。命名和描述按对应的功能写。

这些编号包括：

- 场景编号：A1–A25、B1–B15、C1–C17、D1–D9、E1–E6、F1–F2、G1–G3、H1–H7、I1–I8、L1–L18；
- 能力要求编号 R1–R15、判据代号 M1–M6、方案步骤编号（如 1.1、4.3）、内部代号（如 S1、S2、F4、W24 campaign）；
- 任务名（如 seg-scope20、pin-a16）。

真实对象名不算编号，保留不动，例如 `B64`、`B129`、`I64`、`I128`、`Sv39`、寄存器名、Sail 函数名、指令名，以及位宽、版本号。

## 要做的

1. **路径合并回归场景改名**（`isla/test/path-merge/scenarios/`）：
   - 去掉文件名的编号前缀，按功能命名为短英文 kebab-case。例如 `L16-shared-first-read.sail` → `loop-split-shared-first-read.sail`，`A1-concrete-diff-bits.sail` → `value-concrete-diff-bits.sail`。同名的 `.shape`／`.off.shape` 一起改。
   - 原来按首字母分组（A 值种类、B 控制结构、C 状态与事件、D 汇合点分组、E／F／G 位宽与切片、H 符号宽度访存、I 不兼容与最少路径、L 循环）。分组改用功能名表达，二选一：
     - 子目录：`values/`、`control/`、`state-events/`、`join-grouping/`、`width/`、`symbolic-width/`、`incompatible/`、`loops/`；
     - 文件名前缀用功能词。

     选子目录方案时，`run_scenarios.py` 要按目录识别分组；运行器里所有依赖首字母（如 `scene["group"] == "L"`）的逻辑都改为依赖功能分组名，并补单测。
   - `README.md` 的场景索引、`metrics-per-scenario.md` 以外的 isla 内文档同步更新。`agents/` 下的文档不改。另写一份**旧编号 → 新文件名的对照表**，作为报告附录。
2. **Rust 与 Python 代码**（isla 仓库，含测试）：
   - 测试函数名、注释、字符串、诊断文本中出现的上述编号，改成功能描述。例如 `region_join_plan_d8_five_leaves_in_stack_and_fifo_order` 改为描述五个叶片段在栈与队列两种就绪次序下分组一致的名字；`config.rs` 里的 `execution_limits_a1_…`；注释 `// F4：…`。
   - 先用 `git grep -nE` 列全清单，再逐条人工判断：真实对象名保留。清单附在报告里。
3. **不改**：
   - `agents/`、`STATUS.md`、`specs/`、`docs/` 等父仓库文档；
   - Sail 模型；
   - 已有的提交历史。

## 步骤与验证

1. 基于 isarch 最新头（`918de317` 或之后），在工作树 `.worktree/isla-label-cleanup26-20261129`、分支 `perf/label-cleanup26-20261129` 上进行。用 git worktree 方式，不复制源码。
2. 改名后跑以下检查：
   - 从上层运行 `make -C isla test-path-merge`，逐格结果与改名前一致，只有场景名不同；附对照。
   - `cargo test -p isla-lib`（跳过 `i128_to_i64`）。
   - `python3 -m unittest discover -s test/path-merge`。
   - `cargo fmt`。
3. 提交：
   - 场景改名和运行器分组一个提交，写 `refactor(path-merge): 回归场景按功能命名与分组`；
   - Rust／Python 代码中的编号清理一个提交，写 `refactor(test): 测试名与注释改用功能描述`。

   提交说明里不出现任何上述编号。

## 规则

- 不改 isarch、STATUS.md、子模块指针，不 push、不 merge。
- 不加开关、白名单、环境变量。
- 长任务交 scheduler，不留 `nohup`／`setsid`／`&` 进程，本回合内等到结果。

## 汇报

写到 `agents/path_merge_calibration_20261128/result-label-cleanup26.md`，中文：

- 先写结论：改了多少文件和名字、矩阵是否逐格一致；
- 附录一：旧编号 → 新名称对照表；
- 附录二：代码中清理的编号清单。
