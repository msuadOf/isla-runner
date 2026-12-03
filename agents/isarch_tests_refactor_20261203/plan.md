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

### 1. `.shape` 改为描述符号执行结果的路径树，并参与判定

（第二稿把“形状”误写成执行过程中的分叉／汇合记录。按用户纠正：`.shape` 描述的是**符号执行的结果**。）

**符号执行结果长什么样**：交付出来的若干条路径，路径之间共享前缀，构成一棵树。
- 根到叶的每条边是一段执行；分叉点是树的内部节点，标明按什么条件把输入分开；每片叶子是一条交付路径，带终态。
- isarch 的路径缓存本来就按这个结构存：`segments-<签名>.json` 里每段记录父段。
- path merge 改变的正是这棵树：合并越多，分叉点越少、越晚，叶子越少。

**现在的 `.shape` 只写了叶子**：每行是一片叶子的 SMT 守卫，看不出分叉点在哪、谁嵌套在谁下面，也不参与判定。

**新写法**：把整棵结果树写出来，输入用元组，不用 SMT。仍以 `nested-diamond`（输入 x、y）为例：

```text
# off：先按 x 分，再按 y 分，四片叶子
fork prop:x-branch  x
  [0,_] fork prop:inner-branch  y
    [0,0] leaf normal
    [0,1] leaf normal
  [1,_] fork prop:inner-branch  y
    [1,0] leaf normal
    [1,1] leaf normal

# merged：没有分叉，一片叶子
leaf normal  *
```

再如 `direct-exit-branch`（x=1 时 exit），合并后：

```text
fork prop:exit-branch  x
  [0] leaf normal
  [1] leaf exit
```

- 分叉节点写位置：Sail 函数名加标签。标签用 Sail 注释标在分支语句上，改代码不会因行号漂移失配（用户 12-03 同意带位置）。还要写按哪个输入分开。
- 叶子写终态和覆盖的输入，`*` 表示全部可达输入。
- SMT 版本保留作辅助视图，由运行器从同一棵树生成，不再手写。

**怎么判定**：运行器从 `--dump-paths` 的交付路径重建结果树：用共享前缀找分叉点，用守卫枚举出输入分组。然后和 `.shape` 逐节点比较，不一致就 FAIL。property 目前只导出每条路径的守卫，还要补导出分叉点的位置，参照 isarch 路径缓存的段结构。这是唯一需要改 Rust 的地方。

**`join_probes` 与 `.shape` 的分工**：
- `.shape` 看**结果**：最后交付成几条路径、在哪分开。
- `join_probes` 看**过程**：在 Sail 里插一个空函数作为探针，运行器统计每次调用探针时有哪些输入同时经过。例如 `nested-diamond` 的 `write_result_value` 探针，off 模式被调用 4 次、每次一个输入，合并后只调用 1 次、覆盖全部输入，说明公共续接只执行了一次。这正是 path merge 要省掉的重复执行。
- 两者都保留。即使结果只有一条路径，过程中也可能先分开执行了一段才合并，这一点只有 `join_probes` 能看出来。

### 2. 目录按能力重新分类

方向（具体归属在盘点后定）：

| 新目录 | 测什么能力 | 主要来源 |
| --- | --- | --- |
| `branches` | if/match、嵌套菱形、多臂、汇合分组与顺序 | control、join-grouping |
| `terminals` | 提前返回、exit、异常、断言失败、无返回调用与正常汇合的混合 | merge-failures、merge-everything、control 中相关的 |
| `loops` | 有界循环、回边、循环内终止 | loops，加两批中循环相关的 |
| `values` | 值合并、位宽、符号位宽、union 载荷、字符串和格式化 | values、width、symbolic-width，加两批中相关的 |
| `references` | 寄存器引用的读写和下标 | 两批中 register-reference 相关的 |
| `effects` | 寄存器／内存读写事件、周期、打印、全局状态、零字节访存 | state-events、global-state，加两批中相关的 |
| `memory-access` | 新增：非对齐访问、区域策略 | 由非对齐访问回归改写 |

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

1. **盘点**（只读）：208 个场景逐个标出能力归属、当前是否 PASS、是否有探针、形状文件是否与实测一致，交一张表。
2. **property 导出结果树的分叉位置**：Rust 改动，先写红测，不改执行行为。
3. **运行器支持新 `.shape` 格式并参与判定**：先在 10 个左右代表场景上试，覆盖分支、循环、终态、值合并，用户确认格式后再全量迁移。
4. **全量迁移**：把旧 `.shape` 和可替换的 `join_probes` 转成新格式，按新目录搬移；每个能力组一个提交，前后 PASS 格数逐项对应。
5. **非对齐访问 Sail 场景**，删除旧 runner。
6. **删除 bash 端到端测试**，更新 README 和 AGENTS 里的命令。

实施交给 Codex（sol high），单独工作树。第 3 步的格式样例先给用户看。

## 四、已定与待定

- 已定（12-03）：形状节点带位置，用 Sail 函数名加标签；`join_probes` 与 `.shape` 分工如上，两者都保留。
- 已定：成对场景用同一主干加区分后缀命名，例如 `read-address-symbolic`／`read-address-constant`。
- 待定：目录重映射表见 [remap-v1.md](remap-v1.md)，Astra 审核后出修改版给用户。
