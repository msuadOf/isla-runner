# 测试重构方案（第二稿，2026-12-03）

第一稿的重心放错了：放在 Rust 单测和 bash 端到端测试上。按用户 12-03 的意见改为：
- **Rust 单测不重构**：`src/isarch/` 内嵌单测和 `isla/tests/` 集成测试保持现有写法，以后照现有思路继续加。
- **bash 端到端测试删掉**：`test/isarch/cli/` 下的脚本已经失效，没有保留的必要。
- **非对齐访问回归改成 Sail 场景**：用现成的 Sail→IR 工具编译，自动运行，不再靠手工准备 IR。
- **重点重构 `test/path-merge/`**：重新划分分类，重新设计“形状”怎么描述、怎么判定。

## 一、path-merge 现状（已核实）

### 1. 一个场景现在靠什么判定

每个场景是一个 `.sail` 文件，开头的注释里写 TOML 元数据，同名的 `.off.shape`、`.shape`、`.long.shape` 是形状文件。运行器 `run_scenarios.py` 对每个场景跑 off、recursive、flat 三种模式，各在 default 和 long 两套配置、B64 和 B129 两种位宽下运行。

| 检查 | 写在哪 | 检查什么 | 决定 PASS/FAIL 吗 |
| --- | --- | --- | --- |
| `expected_outcomes` | TOML | 每个输入的终态、返回值、寄存器后态、读写事件 | **决定** |
| `join_probes` | TOML | 在每个探针函数处，哪些输入一起到达（汇合分组） | **决定** |
| `.shape` / `.off.shape` | 单独文件 | 每行是一条交付路径的 SMT-LIB 守卫，即最终有几条路径、每条覆盖哪些输入 | **不决定**：`run_scenarios.py:1269` 用 `record_diagnostic` 调用，结果只写进诊断 |
| `expect_paths_*`、`expect_merge_records` 等 | TOML | 路径数、合并记录数 | 不决定，只是参考 |

例子 `scenarios/control/nested-diamond`：
- `.off.shape` 有 4 行，每个输入组合 `(x,y)` 一条路径。
- `.shape` 只有 1 行 `true`，即合并后只剩一条路径。

所以用户的感觉是对的：
- `.shape` 只描述了**最后的叶子怎么划分输入**，没描述**中间在哪里分叉、在哪里汇合、谁和谁先合**，而后者才是 path merge 最关心的形状。
- 中间结构目前只能从 `join_probes` 间接看出来，但探针得靠手工在 Sail 里插函数调用，只覆盖插了探针的位置。
- `.shape` 本身也不参与判定，写错了不会 FAIL。

### 2. 目录按“提出要求的时期”堆，定位不清

`scenarios/` 有 11 个子目录、208 个场景：

| 目录 | 场景数 | 实际内容 |
| --- | ---: | --- |
| `control` | 16 | 分支、嵌套菱形 |
| `loops` | 25 | 循环 |
| `values` | 27 | 值合并、字符串、掩码 |
| `width`、`symbolic-width` | 13、7 | 位宽 |
| `state-events`、`global-state` | 18、3 | 寄存器／内存读写事件、全局状态 |
| `join-grouping` | 9 | 多臂汇合分组 |
| `incompatible` | 9 | 不兼容状态（3 个 `must_not_merge`） |
| `merge-failures` | 47 | 11-28 “合并失败原因”一批：多为 `X` 与 `X-merges` 成对（同一段代码，后者去掉阻碍合并的那一句作对照），12-01 起期望已改为都能合并 |
| `merge-everything` | 34 | 12-01 “全部能合并”一批：提前返回、退出、异常、断言、字符串、寄存器引用等 |

问题：
- `merge-failures` 和 `merge-everything` 现在都期望合并成功，目录名表达的是“当时为什么加”，不是“测什么能力”。
- 同一能力散在多个目录。例如提前返回和退出，在 `merge-failures`（`direct-exit-branch`）、`merge-everything`（`early-return-*`、`exit-with-normal-join`）、`control` 里都有。
- 该不该合并已经有逐场景的字段 `must_merge`、`must_not_merge`，不需要再用目录表达。

## 二、方案

### 1. `.shape` 描述符号执行结果：DAG 形状 + 每片叶子的约束 + 代码位置，并参与判定

用户 12-03 的要求：
1. **篇幅短**：一个场景一两百行以内写完。
2. **形状**：写清结果 DAG 在哪里分叉、在哪里汇合。
3. **叶子能对回代码**：每片叶子是哪个入口、走哪个出口、落在哪个函数哪一行，一眼能认出来。
4. **每片叶子积累的约束**：路径守卫、返回值等写成 SMT-LIB，用来核对“这里对不对”；也可以辅以函数名等。具体怎么核对待讨论（见下）。

**草案**，以 `nested-diamond`（输入 x、y）为例：

```text
# nested-diamond  mode=merged
entry  E   main                          nested-diamond.sail:8
fork   F1  main#x-branch   x            nested-diamond.sail:11
fork   F2  main#y-branch   y   (F1 两臂内各一次)   nested-diamond.sail:13
join   J1  main#inner-join  <- F2 两臂  nested-diamond.sail:17
join   J2  main#outer-join  <- F1 两臂  nested-diamond.sail:19
leaf   L1  normal  return main          nested-diamond.sail:22
  path:   E F1 F2 J1 J2
  guard:  true
  return: (ite (= x #b1) (ite (= y #b1) #x3 #x2) (ite (= y #b1) #x1 #x0))
```

同一场景 off 模式没有汇合，四片叶子：

```text
# nested-diamond  mode=off
entry  E   main                          nested-diamond.sail:8
fork   F1  main#x-branch   x            nested-diamond.sail:11
fork   F2  main#y-branch   y            nested-diamond.sail:13
leaf   L1  normal  return main          nested-diamond.sail:22
  path:   E F1[1] F2[1]
  guard:  (and (= x #b1) (= y #b1))
  return: #x3
leaf   L2  ...（其余三片同理）
```

- 节点：`entry`／`fork`／`join`／`leaf`；位置写 `函数名#标签`，标签用 Sail 注释标在分支或汇合语句上，后面附文件行号方便阅读。
- 叶子：终态（normal／exit／exception／assert）、出口所在函数、经过的节点序列、`guard` 和 `return`（以及场景关心的寄存器后态）。
- **判定**：运行器从 `--dump-paths` 重建 DAG，逐节点比较种类、位置、父子关系；`guard`、`return` 用 Z3 判等价，不比文本。property 需补导出分叉和汇合的位置（参照 isarch 路径缓存的段结构），这是唯一需要改 Rust 的地方。
- 已定（12-03）：行号也参与比较，标签与行号不一致即 FAIL。
- 完整最简例子（Sail 源码、`.shape`、语义、比对器行为）见 [shape-example.md](shape-example.md)；例子里叶子同时写 `guard`、`return` 和 `observe` 的寄存器值。

**`join_probes` 与 `.shape` 的分工**：`.shape` 有了 `join` 节点后，大多数探针可由 `.shape` 取代；只在需要看“续接实际执行了几次”的场景保留探针（off 下探针调用 4 次、合并后 1 次）。

### 2. 目录按能力重新分类

分组与逐个场景的去向见 [remap-v2.md](remap-v2.md)（生成脚本 `remap-v2.py`）：共 9 组，即 branches、terminals、loops、values、strings、widths、references、effects、memory，206 个场景，删 2 个重复。v1 及 Astra 审核意见见 [remap-v1.md](remap-v1.md)、[review-remap-v1.md](review-remap-v1.md)。

运行器现在按目录名判定能力（`finite_merge_capability` 认 `merge-everything`，`validate_loop_metadata` 只允许 `loops` 带循环字段，3 个场景写死 `group`/`id`）。重构时一并改成场景里的显式字段，和搬目录、改名在同一批完成，最后统一跑全矩阵（用户 12-03：一次性全改再测）。

命名规则补充：成对场景两个名字都不能是另一个的前缀（不要 `arm-exit`／`arm-exit-removed`），v2 已全部满足。

规则：
- 目录只表示能力，不表示期望。合并与否看场景里的 `must_merge`、`must_not_merge`；真正不应合并的，必须写出语义理由。
- 成对的 `X`／`X-merges` 合成一个场景文件的两个变体（或者同目录相邻，命名改成 `X` 和 `X-control`），名字说清差别。
- 场景名按功能命名，不带批次和计划编号。
- `incompatible` 撤销，里面的场景按能力并入上面各组。
- README 自动生成一张索引表：场景、能力、合并与否、一句话说明。

### 3. 非对齐访问回归改成 Sail 场景

- 用 Sail 写一个最小模型：带区域策略（DRAM、设备、NC、IO）和非对齐拆分规则的读写函数。照原 runner 的场景写（`dram`、`device`、`nc`、`io`、`reverse-boundary` 等），用 `isla-sail` 编译成 IR，走同一个运行器，按输入核对访存事件和异常。
- 原 runner 里依赖分页 PBMT 的场景（`pma-page`、`nc-hit`、`io-hit`），在小模型里用简化的页表项表达；简化不了的，单独说明。
- 删除 `test/isarch/misaligned_access/` 和 `Cargo.toml` 里的 example 登记。

### 4. 删除 bash 端到端测试

删除 `test/isarch/test_isarch.sh` 和 `test/isarch/cli/` 整个目录，包括 `list-instructions` 的期望文件与生成脚本。`test/isarch/fixtures/` 仍被 `exec.rs` 的单测引用，保留。

## 三、步骤

1. **定 `.shape` 格式**：已定 KDL，见 [shape-example.md](shape-example.md)。
2. **property 导出分叉、汇合位置**：Rust 改动，先写红测，不改执行行为。
3. **一次性重构**：运行器支持新 `.shape` 并参与判定；按能力解耦目录名判定；按 [remap-v2.md](remap-v2.md) 搬目录、改名、删重复；生成全部新 `.shape`（自动生成后人工抽查）；删 bash 端到端测试，更新 README。全部改完统一跑全矩阵。
4. **非对齐访问改 Sail 场景**，删旧 runner：另开任务，不在第 3 步的批次里。

实施交给 Codex（sol high），单独工作树。

## 四、已定与待定

- 已定（12-03）：`.shape` 写 DAG 形状（分叉、汇合）、每片叶子的约束和代码位置；节点位置用 Sail 函数名加标签。
- 已定：成对场景同一主干加区分后缀，两个名字互不为前缀；一次性全改再测，不分阶段。
- 已定：读回调（含有副作用的）不阻止合并，见排期 14。
- 已定：`.shape` 位置比较时行号也参与。
- 已定（12-03）：`.shape` 用 KDL 2.0（`场景名.shape.kdl`，`ckdl` 解析），语义与比对规则见 [shape-example.md](shape-example.md)。
- 执行中（12-03）：按 [remap-v2.md](remap-v2.md)（机读版 `remap-v2.json`）一次性重构，Codex `pm-tests102`，[简报](brief-pm-tests102.md)。非对齐访问改 Sail 场景另开任务：它跑的是 RISC-V 模型加页表，不属于 path-merge 场景。
