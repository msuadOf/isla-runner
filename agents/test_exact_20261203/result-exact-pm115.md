# 路径合并回归判据验收

在 `test/exact-pm115-20261203` 上接入了简报所列的其余 10 个字段。原生 Z3 查询次数、拒绝合并次数和站点、合并记录、读取 ITE、循环观测与反证窗口都按固定期望核对。`round_guard`、`root_rejection`、`expect_prefix_rejection` 的不符也进入失败明细。

首轮矩阵发现 **3 处场景字段不符，涉及 24 个失败格**。3 处都已查明原因并更新期望。按 12-04 的追加决定，独立路径数字段已删除。最终 102 项 Python 单测通过，213 个场景共 **2,556 PASS、0 FAIL、0 XFAIL、0 XPASS**。

## 12-04 追加决定

`expect_paths_unmerged`、`expect_paths_merged` 和 `long_merged` 已移除，场景再登记这些键会报未知元数据字段。`.shape.kdl` 的叶子树负责判定路径数量、终态类型、守卫和寄存器值。运行器汇总和 `results.json` 也移除了单独的完成路径计数，交付路径仍供形状与逐输入核对使用。

从 213 个 Sail 文件头删除了 427 处登记，含首阶段在 8 个场景补齐的 16 处。删除行后同步迁移 210 份 KDL 的源码位置及两个 `report_native_checks.line`。比较迁移前后确认 Sail 正文逐字相同，KDL 只改了源码行号。 [迁移核对日志](path-count-removal-diff-check.log)

## 既有期望更新

### 汇合点探针改变拒绝站点的 PC

| 场景 | 字段 | 原期望 → 实测 | 原因 |
| --- | --- | --- | --- |
| `strings/three-distinct-live-label-groups` | `expect_local_rejections` | `prop@46` → `prop@49`，`prop@27` → `prop@28`。原因均为 `IncompatibleState`。 | `80def40b` 在 `z`、`w` 两个内层分支后插入探针。两处拒绝仍发生在各自的两臂交付处。场景继续按标签 `p`、`q`、`s` 交付三组。 |
| `strings/group-live-labels-before-last-use` | `expect_local_rejections` | `prop@46` → `prop@49`，`prop@27` → `prop@28`。原因均为 `IncompatibleState`。 | `80def40b` 加入相同探针。`42b1e10a` 新增的末次使用对照场景具有相同的两处内层分支，并保留末次使用后的共同续接。 |

用 `3ca9ae07` 的同一 property 和 Sail 插件重编 `9c0cc434` 与 `80def40b` 的原始场景。拒绝次数均为两次，站点分别为 `(46, 27)` 和 `(49, 28)`。两份现行场景在 B64／B129、缺省／长跑、recursive／flat 的八格均观测到后一组。 [历史源码重编日志](local-rejections-history.log)

### 循环继续守卫引入共享定义

| 场景 | 字段 | 原期望 → 实测 | 原因 |
| --- | --- | --- | --- |
| `loops/round-guard-no-growth` | `round_guard` 第 3 轮，轮次从 0 开始 | 位 0、1、2 的三个直接断言 → `g`、位 2 的断言、`g = (位 0 的检查 ∧ 位 1 的检查)`。 | `1a605a70` 通过 `ec03586d` 合入，使用布尔等式共享提前返回后的继续条件。关闭既有的前缀压缩设置作对照时，第三轮恢复原来的三个直接断言。 |

新期望显式写 `shared_bits = [0, 1]`。运行器精确核对哪些位进入共享定义、其余直接断言及所有断言的重数。Z3 消去布尔量 `g` 后，证明入口条件与位 0、1、2 同时通过等价。符号编号由运行器从实测提取。单测覆盖错误位、缺位、重复断言和直接断言替代共享定义。 [关闭压缩的对照日志](round-guard-no-prefix-compaction.log)

`widths/translate-result` 删去旧长跑失败原因，`branches/five-leaves-ready-order` 将 Rust 排列覆盖说明转为普通注释。

## 验证

- 首阶段红测覆盖 13 个字段。旧实现中 12 项不符仍为 PASS，`refutation_windows` 的数组不符报 FAIL 且缺少字段名。接入判定后 104 项单测通过。 [红测](red-tests.log) · [共享守卫红测](red-shared-round-guard.log) · [首阶段单测](unittest.log)
- 首轮矩阵复用一次构建，按 `PATH_MERGE_FILTER` 分八片在本机运行，得到 2,532 PASS、24 FAIL。每格覆盖一个位宽、配置和模式。 [首轮矩阵](../output/path-merge-scenarios-initial-shards/results.json) · [分片日志](matrix-initial-shards.log)
- 首阶段更新期望后，八片复验为 2,556 PASS。将 `diamond` 的合并路径数临时改成 2 时，八个合并格均失败，随后恢复原文件。 [首阶段矩阵](../output/path-merge-scenarios-final-shards/results.json) · [首阶段负向日志](matrix-negative.log)
- 删除字段后，新增的一条单测逐一验证三个键均报未知元数据字段。最终 `.tmp/venv/bin/python -m unittest discover -s test/path-merge` 共 102 项通过。 [未知字段红测](red-retired-path-counts.log) · [最终单测](unittest-after-removal.log)
- 最终矩阵由本机 `make test-path-merge` 按 `PATH_MERGE_FILTER` 分八片执行。B64 和 B129 的缺省、长跑配置各通过 639 格，逐格状态与删除前一致。`results.json` 覆盖全部 2,556 个唯一格，每格无错误和形状差异。 [最终矩阵](../output/path-merge-scenarios/results.json) · [八片退出状态](matrix-final.log)
- 形状负向验收在 `diamond` 的隔离副本中对调 off 和合并模式的叶子树期望。四个 off 格报告多出叶子，八个合并格报告缺少叶子，运行器退出 1。 [形状负向日志](matrix-negative-leaf-shapes.log) · [形状负向结果](../output/path-merge-scenarios-negative-leaf-shapes/results.json)
- `cargo fmt` 已运行，`git diff --check` 通过。共享调度器 `shared-20261203` 已退出，状态为 `running=false`。公共简报中的 `isla-lib` 和 `isla` Rust 全量回归待共享调度器恢复后执行。 [调度器状态](scheduler-status.json)

首个串行采集在准备 `ckdl` 依赖期间发生段错误。追加决定下达时，首阶段后续的串行复跑停止。矩阵均在本机用同一套 Sail 插件和 property 程序分八片执行，环境为 Python 3.13.9、ckdl 1.0、Sail 0.20.1（`446fb477`）与官方 Z3 5.4.0（`d6c9b4fbb`）。 [初次串行日志](matrix-initial.log)

## 提交

基点为 `3ca9ae07`。提交仅涉及 `test/path-merge/`。

- `7f9a9ddb` `test(path-merge): 参考字段全部接入判定`
- `ea31e5f9` `test(path-merge): 按实测更新过时的期望计数`
- `b9de3dd7` `docs(path-merge): 判据字段说明改为精确相等`
- `c2b5f881` `test(path-merge): 删除合并与未合并路径数字段，路径数由形状判定`
