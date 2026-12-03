# 简报：守卫树带类递推求路径数上界（loopcount107，sol high，2026-12-03）

## 目标

在 isarch 的合并守卫枚举里新增一种计数方式：沿守卫记录树递推，只带少量“类”，得到守卫可行取值组合数的上界（很多情况下就是精确值），不逐条枚举。

算法说明（权威，先读）：工作树内 `test/isarch/path_count/BOUNDS.md`。背景数据：主仓 `/data2/baiyifan/workplace/isla-runner/agents/dag_path_count_20261203/{report.md,bounds.md,ganak.md}`，手工递推参照 `repro/pmp_dp.py`。

## 工作树

- `/data2/baiyifan/workplace/isla-runner/.worktree/isla-loopcount107-20261203`，分支 `test/loopcount107-20261203`（由 `test/isarchpaths106-20261203` 开出并已合入当前 isarch）。
- 构建与临时目录放本工作树：`export CARGO_TARGET_DIR=$PWD/target TMPDIR=$PWD/.tmp LIBRARY_PATH=$HOME/.local/opt/z3-official-d6c9b4fbb/lib LD_LIBRARY_PATH=$HOME/.local/opt/z3-official-d6c9b4fbb/lib`。不用 `/tmp`、here-document，不 rebase、不合并、不 push。
- 公共规则：主仓 `agents/path_merge_calibration_20261128/brief-common-20261202.md`。其中“全矩阵／整套测试门槛”本任务不适用（见“验收”）。

## 实现落点（先核对行号）

- 配置：`path_merge.enumeration.mode` 增加取值 `bound`（`isla-lib/src/config.rs` 约 1712 行的 `MergeEnumerationMode`、约 2052 行的解析）。类数上限用同一张表里新增的正整数项 `bound_class_cap`，缺省不限。不加环境变量，不加其他开关。
- 实现放新文件（如 `isla-lib/src/executor/merge_bound.rs`），入口接在 `merge_enumeration.rs:305` 的 `enumerate_merges_output_with` 分派处。
- 复用：`merge_enumeration.rs` 的 `guard_order`（23 行）、`context`（42 行）、`satisfiable`（209 行）及事务用法；字面量依赖哪些自由输入，复用 `merge_components.rs` 的 `Support`／`event_support`（167–225 行附近）。路径原有断言留在 solver 里，不要重复添加。
- 输出 JSON：`{"mode":"bound","upper_paths":"十进制字符串","peak_classes":N,"queries":Q,"guards":G,"capped":bool}`。计数用大整数（isla-lib 已依赖 `num-bigint`）。
- isarch：`src/isarch/exec.rs` 里终态处累计路径数的位置（本分支 `path_count`，约 2090 行）在 `mode=bound` 时同时累计各终态的 `upper_paths`，写入结果摘要 `path-count` 的新字段 `upper-paths`（字符串）；`峰值类数`与`查询数`一并输出到摘要或日志。现有 `terminal-paths`／`expanded-paths` 不变。
- 读 DAG 缓存（`exec.rs` 约 1780 行附近）：`mode=bound` 时对每条缓存路径用 `Solver::from_checkpoint` 重放后做同样计算。不要求测试缓存，注释里说明大缓存重放很慢。

## 算法细节与不变量

- 记录树：`parent_record`／`arm`（"root"/"then"/"else"）决定嵌套；同一父臂下多条记录按 `guard_order` 的次序串行。`outcome == Dead` 的记录不产生分叉。先查清多个根、单臂记录（另一臂已单独交付终态）时语义，与 `mode=count` 保持一致。
- 守卫字面量是记录的 `condition`（在其父链上下文之内），进入子臂时上下文字面量自然已在 φ 里。
- “尚未处理的守卫”决定哪些自由输入还存活：包括当前臂内剩余记录、以及所有祖先层级上排在后面的兄弟记录。**宁可多保留，不可错删后又声称精确。**
- 遗忘只能放宽类条件。补进来的蕴含字面量必须用求解器证明由 φ（加原有约束）蕴含。
- 类合并键用字面量集合（排序后比较）。超过 `bound_class_cap` 时按公共字面量合并并置 `capped=true`。
- 查询次数只随守卫数和类数增长。禁止任何随路径条数增长的遍历。
- 禁止：写死任何 Sail 函数名／寄存器名；改 `prefix_compact`／`compact_loop_suffix` 的实现（那是主线别的会话的事）；改 Sail 模型。

## 测试（先红后绿）

1. Rust 单测（合成记录与公式，B64）：两个独立分叉 = 4；同一条件判两次 = 2；`x<10`/`x<5` = 3；嵌套与多根各一例；以及 BOUNDS.md 背景里的两项区间例子（见主仓 `bounds.md` 对话：OFF／TOR 两项，总数 14）——可改写成等价的 Sail 场景放进 `test/path-merge` 以外的单测夹具。
2. `test/isarch/path_count` 全部场景（配置里设 `prefix_compact = false`，只改运行时配置）：对每个场景核对 `upper-paths ≥ counted_classes 之和`（同一份记录，`mode=count` 单独跑一次），列出不相等的场景及类数峰值。运行脚本 `run.py` 可扩展，但不改场景登记值。
3. 限定 M 态对齐 LOAD（`ld`，`0x0000b103`）：配置参照 `agents/dag_path_count_20261203/repro/make_cfg.py` 生成方式与 `scale.py`（`sys_pmp_count=16`，放开 k 项其余 pmpcfg A=OFF，`prefix_compact=false`，IR 用 `output/frozen-v3-atomic-20261202/rv64d.ir`）。k=1..4 的精确值是 254、1361、7040、36830；k=16 对照 `pmp_dp.py` 的 18056423787230；k 对应全部 64 项（`sys_pmp_count=64` 全放开）对照 10^48.03。逐项报告 upper_paths、是否相等、类数峰值、查询数、耗时。不相等时查清是哪边错。
4. 完整 SD／LOAD 各试一次（冻结输入，`prefix_compact=false`，`mode=bound`，走共享 scheduler，程序限时 3600 秒）。跑不出就如实报告停在哪、类数和内存；可以另试一档 `bound_class_cap`。不为此改压缩或其他主线代码。

## 验收与停止

- 上述单测通过；`cargo fmt`；`make test-isarch-path-count`（默认配置）仍全部通过。不跑整套 isla-lib／path-merge 矩阵。
- 总时长上限 5 小时；单步 30 分钟没有进展就停下写报告。回合结束前确认自己的 scheduler 项已终结。
- 提交按功能拆分，格式 `类型(范围): 中文描述`。
- 报告 `codex-out/result-loopcount107.md`：中文，先结论（哪些对得上、哪些对不上、完整 LOAD 给出什么），再例子和数据，最后提交号。
