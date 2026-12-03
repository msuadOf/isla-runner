# 简报：循环记录压缩不得丢守卫记录（reccompact104，sol high，2026-12-03）

## 背景（根因已确认，不要重新调查）

`path_merge.prefix_compact`（缺省开启）在循环迭代边界调用 `compact_loop_suffix`（`isla-lib/src/executor/merge_history.rs:265`），把已完成轮次的 `RegionMergeRecord` 压成一条根记录。其余记录的 `condition`／`parent_record`／`arm` 随之丢失。守卫枚举（`merge_enumeration.rs`）、DAG 导出的 `guards`、judge 的守卫向量都只看记录，结果少算守卫类。

实测（isla `c44c6ab0`，M 态对齐 LOAD，`sys_pmp_count=16`）：

| PMP 放开表项 | 不合并实跑路径 | 守卫类（缺省） | 守卫类（`prefix_compact=false`） |
| --- | ---: | ---: | ---: |
| 1 | 254 | 254 | 254 |
| 2 | 1,361 | **661** | **1,361** |

1,361 条不合并样本在缺省合并 DAG 上全部唯一接纳、后态一致，只是落在 661 个守卫向量上。完整数据见主仓 `agents/dag_path_count_20261203/report.md`。

调用链：`region_merge.rs` 约 3253–3272 行 → `region_merge/loop_fold.rs` 的 `compact_frontiers`／`compact_history` → `MergeHistory::compact_loop_suffix`。

## 工作树

- `/data2/baiyifan/workplace/isla-runner/.worktree/isla-reccompact104-20261203`，分支 `fix/reccompact104-20261203`，基于 isarch `5b389902`。
- 公共规则：`/data2/baiyifan/workplace/isla-runner/agents/path_merge_calibration_20261128/brief-common-20261202.md`（构建目录、TMPDIR、scheduler、内存上限、提交格式，全部照做）。
- 复现输入在工作树 `codex-out/repro/`：`rv64d.ir`、`m-aligned-pmp16e1.toml`、`m-aligned-pmp16e2.toml`（`mode="count"`）、`m-aligned-pmp16e2-ref.toml`（`mode="samples"`，导出不合并样本）。
- 复现命令（经 scheduler 或内存可控方式执行，`-T 64` 本机即可，限时 300 秒）：
  `isarch -A rv64d.ir -C m-aligned-pmp16e2.toml -T 64 --tastic default --path-merging --solver-on-unknown panic --symbolic-scalar-resolver=true --program-timeout 300 solve-state --clause=LOAD --instruction-bits=0x0000b103 --timeout 300s`
  计数在 `output/rv64_zLOAD.json` 的 `gen[0].merge_enumeration.counted_classes`。注意 `counted_paths`（15,444 一类）是另一个量，不用它判定。

## 并行任务，禁改范围

Codex `pm-tests102-r4` 正在 `.worktree/isla-pm-tests102-20261203` 做测试重构，改动了 `test/path-merge/**`、`src/property/**`、`merge_record.rs`、`region_engine.rs`、`frame.rs`、`control_observation.rs`、`samples.rs`、`path_cache/path.rs`、`executor/tests/merge_history_tests.rs`、`executor/tests/region_merge_tests.rs`、`src/isarch/exec.rs` 等。

- 本任务**不改** `test/path-merge/**`、`src/property/**`，也不读写那个工作树。
- 上面其余文件尽量不碰；确有必要时改动保持最小，并在报告里逐处列出。
- 新单测放进**新文件**（例如 `isla-lib/src/executor/tests/loop_record_retention_tests.rs`）。
- `.shape.kdl` 的总路径数回归不在本任务内，等重构交付后另行追加。

## 修法

目标：压缩后每条守卫记录的骨架仍在，枚举结果与 `prefix_compact=false` 一致。

1. 保留已完成轮次里每条记录的 `record_id`、`parent_record`、`arm`、`function`、`branch_pc`、`join`、`condition`、`source_loc`、`depth`、`outcome`。
2. 只压缩占内存的载荷：`value_symbols`、`input_symbols`、`single_arm_reads`、`memory_reads`。可以沿用现在的做法并到本轮根记录上（寄存器读按同值合并守卫），其余记录置为共享空载荷。先核对这些载荷的消费者是否要求“载荷挂在原记录上”（`merge_record.rs` 的 `publish`／`emit_records`、`sample_dag.rs` 的 guarded memory、`merge_glue.rs`、FastFacts）；`memory_reads` 注释写明“仅最外层记录保存”，保持这个约束。
3. 保持 `MergeHistory` 的结构共享：入口前缀仍直接引用 `entry`；已经剥过载荷的记录下一轮不要重复复制（避免每轮对全部历史做一遍重建，导致总代价随轮数平方增长）。
4. `compact_arms`、`compact_region_query_prefix`、事务与逻辑臂压缩保持原样。
5. `append_loop_exit`／`fold_loop_exit` 的记录改名与 `history_ids` 逻辑依赖后缀里的记录集合，保留记录后要核对它们仍正确（ID 不重复、父子关系在同一出现内闭合）。

禁止：把 `prefix_compact` 缺省改成 false；加开关或环境变量；改 Sail 模型；在 Isla 里写模型函数名。

如果发现按上述做法仍数不回 1,361（还有第二处丢记录），继续定位并一并修，报告里写清。

## 测试（先红后绿）

1. 新单测：构造至少 2 轮的循环，每轮内部有嵌套分支且某臂提前返回（形状同 `pmpCheck`：`foreach` 里调用匹配函数，函数内部再分叉）。断言合并下的守卫类数等于不合并路径数，并写死具体数字。必须先在未改代码上看到失败。
2. 单测覆盖：压缩后记录的 `parent_record` 都能在同一历史里找到；`record_id` 不重复；载荷并集与未压缩时一致。
3. 现有关于压缩后记录数／存储量上界的单测（`loop_fold` 的 `sample_frontiers` 等）若因本改动而期望变化，逐条说明新数字的由来，不要直接放宽成无界断言。
4. 实跑复现：pmp16e1 = 254，pmp16e2 = 1,361。
5. 门槛：公共规则里的 `make test-path-merge` 全矩阵、isla-lib 单测、`cargo test -p isla --release`，不新增失败。

## 性能验证（必须跑完整 SD／LOAD，600 秒窗口不够）

保留记录后循环历史随轮数增长，代价主要在出口段，600 秒窗口覆盖不到。

- 先各跑一次 600 秒窗口与基线 `5b389902` 同机对照，看有无明显异常。
- 然后冻结输入 `output/frozen-v3-atomic-20261202/` 的 SD、LOAD 各跑完整一次（程序限时 7,200 秒，`-T 32`，走共享 scheduler，写 `--path-cache-write`）。参考 `.worktree/isla-merge-20261203/codex-out/rc95/`（`run-formal.py`、`build-batch.json`、`formal-batch.json`；`d49710d6`：SD 1,562 秒、LOAD 2,027 秒，峰值 RSS 约 8.9 GiB）。
- 报告墙钟、CPU、峰值 RSS、守卫记录数（导出 DAG 后读 `guards` 长度）、缓存大小。
- 对修复后的 LOAD DAG 运行 `agents/dag_path_count_20261203/repro/structural.py <dag-0.json>`，报告结构计数的 log10（旧值 147 是少算状态下的）。
- 若耗时或峰值 RSS 相对基线恶化超过约 30%，先分账定位（记录复制、`publish` 的依赖扫描、DAG 导出各占多少）并做能做的优化；仍超出就把数据写进报告，保留候选提交，由 Claude 和用户决定是否合入。

## 停止条件与汇报

- 总时长上限 6 小时；单步 30 分钟没有进展就停下汇报。
- 回合结束前确认自己提交的 scheduler 队列项都已终结。
- 报告 `codex-out/result-reccompact104.md`：中文，先结论，再例子和数据，最后提交号。
