# Path merge 场景测试结果

测试架子可用。Isla 分支 `test/merge-scenarios-20261119` 的 `3a021f9a` 基于任务开始时的 `isarch@4bb6a77b`。八个 Sail 文件覆盖 A–D 四组。提交范围为场景、运行器、README 和 property 测试程序的可选观测导出。提交只在独立测试分支，父仓专题文档留在本地工作区。

B64 和 B129 的结果一致，合计 38 PASS、4 XFAIL、6 TODO，入口退出 0。表内数字为实际完成路径数。

| 场景 | off | recursive | flat |
| --- | --- | --- | --- |
| A1 不同的等宽位向量 | 2 PASS | 1 PASS | 1 PASS |
| A3 不同具体字符串 | 2 PASS | 2 XFAIL | 2 XFAIL |
| B1 两层菱形 | 4 PASS | 1 PASS | 1 PASS |
| C1 同寄存器不同值 | 2 PASS | 1 PASS | 1 PASS |
| C2 一次写与两次写 | 2 PASS | 2 PASS | 2 PASS |
| C3 符号访存读值 | 2 PASS | 1 PASS | 1 PASS |
| D1 四个片段分两组 | 4 PASS | 2 PASS | 2 PASS |
| D2 五个片段 | TODO | TODO | TODO |

A3 的能力目标是把不同的具体字符串保留在一条路径中并继续正确消费。默认配置未启用具体值守卫合并，目标是 1 条，实测 2 条，返回值逐输入一致。旧 S1 已支持跨臂分组，因此沿用原 property 入口验收，B64、B129 及三种模式合计 6 项均通过。

D1 的两条结果路径分别覆盖 `y = 0` 和 `y = 1`，每条都覆盖 `x` 的两个取值。C2 在 `x = 0` 时写一次 `0x1000`，在 `x = 1` 时依次写 `0x1000` 和 `0x1001`。每种模式的真实访存事件逐输入一致。负向检查改动了同样输入覆盖下的返回值、后态寄存器或写入数据，均被识别。删除一条路径也会检出缺失输入，而把路径列表逆序仍等价。把 A3 的目标临时改成实测路径数时，两个合并模式均为 XPASS，退出 1。把 A3 性质改为假时，三个模式均为 FAIL，退出 1。

## 复现与证据

在 `.worktree/isla-merge-scaffold-20261119` 使用 Sail `0.20.1@446fb477`、官方 Z3 `5.4.0.0@d6c9b4fbb`、debug 和 `-T 2`。动态库由 `ldd` 核对，`--version` 确认库版本。以下命令使用 README 所述的 `PATH`、`LIBRARY_PATH` 和 `LD_LIBRARY_PATH`。

```sh
scenario_out="$PWD/../../output/path-merge-scenarios-20261119"
timeout 120s make -C isla-sail
CARGO_TARGET_DIR="$scenario_out/target" timeout 120s cargo build --locked -j 8 --bin isla-property --bin isla-property129
timeout 120s python3 test/path-merge/run_scenarios.py --bitvector both \
  --property-bin-dir "$scenario_out/target/debug" --output-dir "$scenario_out/runs" \
  --markdown "$scenario_out/scenarios.md"
timeout 60s ruby test/run_tests.rb --property-filter '^nested_merge_s1\.unsat\.sail$' \
  --property-bin-dir "$scenario_out/target/debug"
cargo fmt --all --check
git diff --check
```

运行器单条外部命令外限 30 秒。测试配置继承 `configs/plain.toml`，明确启用或关闭路径合并，并为平铺和递归指定策略。所有执行均在本机完成。[带源码的 Markdown 汇总](../../output/path-merge-scenarios-20261119/scenarios.md) · [运行记录及产物](../../output/path-merge-scenarios-20261119/) · [生成 IR 来源校验记录](../../output/path-merge-scenarios-20261119/ir.sha256)

## 取舍

- Sail 文件开头内嵌 TOML，新增普通场景只需一个文件。守卫目标用可选的同名 `.shape`，直接复用 property 的现有检查器。
- `off` 是语义基线。用较小的显式输入域穷举，将复合返回值在 Sail 中投影。自由选择或内存读值需要覆盖观测的输入。两种合并策略还比较无序的守卫分组。没有可控到达顺序的 CLI，打乱片段到达顺序留待以后。
- 默认配置用于审核现有能力。XFAIL 只覆盖路径计数和守卫形状。寄存器比较检查明确选择的后态值。访存比较检查执行器导出的事件序列。未捕获异常的终态和抽象内存以外的内存模型需要另外的观测入口。

下一轮填充约 40–60 个场景，按 [填充指南](FILL_GUIDE.md) 逐项登记。

2026-11-19 填充复验已完成。新增 49 项，见[57 项逐项审核与双位宽结果](review.md)。
