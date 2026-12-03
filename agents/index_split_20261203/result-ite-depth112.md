# 路径合并回归 ite-depth112

## 结论

分支 `test/ite-depth112-20261203` 基于 `4e0b90b0`。Python 单元测试 91 项全过。路径合并全矩阵覆盖 213 个场景、2,556 格，全部 PASS。Rust release 测试也通过，`isla-lib` 库 1,727 项通过、28 项忽略，`isla` crate 含集成测试共 408 项通过、1 项忽略。 [矩阵统计](../output/path-merge-scenarios/scenarios.md) · [逐格结果](../output/path-merge-scenarios/results.json) · [isla-lib 日志](cargo-test-isla-lib.log) · [isla 日志](cargo-test-isla.log)

| 场景 | `off`／合并交付路径数 | 合并后实际 ITE 层数 | 与计划核对 |
| --- | --- | --- | --- |
| S1 `slot-select-start-split` | 4／1 | `V0…V2` 各 1，`V3` 为 0 | 一致。四个具体起点拆开执行，槽值仅在出口选择。 |
| S2 `slice-by-segment-count` | 2／1 | `out_value` 为 1 | 一致。段数不同的两片分别得到常量位向量，出口按地址位选择。 |
| S4 `affine-base-index` | 1／1 | `C0…C7` 各 1 | 按计划记录观察结果。关闭合并时保留单条包含符号选槽的路径，开启时按基址选择拆片并在出口汇合。 |

层数在 B64、B129、通用缺省与长跑配置下的递归、平铺合并格中一致。三个场景均登记为 `ready`。

## 合并模式的原始符号项

以下摘录来自 B64 通用缺省配置的 `recursive.paths.jsonl`，保留 property 导出的观测别名和等式。

### S1 按起点拆片的寄存器选槽

```smt2
(assert (= k!55 (ite (and (or k!7 k!11 k!14) (or k!7 k!11) k!7) #x11 #x10)))
(assert (= k!54 (ite (and (or k!7 k!11 k!14) (or k!7 k!11)) #x21 #x20)))
(assert (= k!53 (ite (or k!7 k!11 k!14) #x31 #x30)))
```

依次对应 `V0`、`V1`、`V2`，`V3` 的实际项是 `#x41`。守卫 `k!7`、`k!11`、`k!14` 分别对应起点 0、1、2。单场景探针记录了 `bump` 的 `loop_control_partition` 和四条 `loop_control_fragment`，取值依次为 0、1、2、3。Sail 使用有类型的寄存器引用向量和仓库现有的读写向量寄存器原语，生成的 IR 包含两个识别入口。 [Sail](../test/path-merge/scenarios/loops/slot-select-start-split.sail#L29) · [形状](../test/path-merge/scenarios/loops/slot-select-start-split.shape.kdl#L57) · [拆片日志](s1-indexed.log) · [原始路径](../output/ite-depth112-probe-s1/slot-select-start-split/B64-default/recursive.paths.jsonl)

### S2 按段数拆片的循环切片

```smt2
(assert (= k!18 (ite (= k!0 #b0) #x0001 #x0201)))
```

`k!18` 是 `out_value`，`k!0` 是地址位。拆片日志记录了上界 `n - 1` 的两个具体值 0、1。交付项在单层 ITE 中选择两个常量结果。 [Sail](../test/path-merge/scenarios/loops/slice-by-segment-count.sail#L22) · [形状](../test/path-merge/scenarios/loops/slice-by-segment-count.shape.kdl#L23) · [拆片日志](s2-indexed.log) · [原始路径](../output/ite-depth112-probe-other/slice-by-segment-count/B64-default/recursive.paths.jsonl)

### S4 仿射下标写回

```smt2
(assert (= k!35 (ite (= k!0 #b0) #x00 #x10)))
(assert (= k!34 (ite (= k!0 #b0) #x01 #x11)))
(assert (= k!33 (ite (= k!0 #b0) #x02 #x12)))
(assert (= k!32 (ite (= k!0 #b0) #x03 #x13)))
(assert (= k!31 (ite (= k!0 #b0) #x14 #x00)))
(assert (= k!30 (ite (= k!0 #b0) #x15 #x01)))
(assert (= k!29 (ite (= k!0 #b0) #x16 #x02)))
(assert (= k!28 (ite (= k!0 #b0) #x17 #x03)))
```

按 `C0…C7` 排列，`k!0` 是基址选择位。关闭合并的探针记录显示，两个输入共用一次 `finish`，并在各寄存器的符号项内保留四轮带守卫的更新。合并模式在循环处按基址选择分叉，汇合后八个槽各为一层 ITE。 [Sail](../test/path-merge/scenarios/loops/affine-base-index.sail#L34) · [形状](../test/path-merge/scenarios/loops/affine-base-index.shape.kdl#L19) · [原始路径](../output/ite-depth112-probe-s4/affine-base-index/B64-default/recursive.paths.jsonl) · [关闭合并的原始路径](../output/ite-depth112-probe-s4/affine-base-index/B64-default/off.paths.jsonl)

## 实现与验证依据

- Python 运行器对值等价沿用原有 Z3 证明。层数检查读取相同的路径项，展开明确的 SMT-LIB 绑定和 property 通过等式导出的观测别名。路径中的其余断言仍作为守卫约束。展开共享绑定时记忆化深度，长诊断保留全文至场景输出目录。KDL 渲染复用既有属性输出逻辑，往返测试覆盖原始属性字符串。 [形状比较](../test/path-merge/shape_expectations.py#L348) · [层数计算](../test/path-merge/smt_depth.py#L42)
- 先写红测，观察 KDL 属性被拒绝。场景探针发现真实交付项以 `k!N` 等式别名输出，又补了对应红测。最终单元测试覆盖双向深度不符、独立的值不符、条件位置、绑定共享与作用域、属性校验、渲染往返和超长项落盘。单独修改 S2 的副本，把期望层数从 1 改为 3，B64 的四个合并格均报告实际层数 1，两个关闭合并的格仍通过。 [初次红测](unit-red-ite-depth112.log) · [观测别名红测](unit-red-alias-ite-depth112.log) · [单元测试](unit-ite-depth112.log) · [S2 反向验收](negative-slice.log)
- 1,500 个逐级重复引用的共享绑定实测深度为 1，1,500 层直接嵌套的 ITE 实测深度为 1,500。 [结构计算探针](depth-dag-probe.log)
- 本机以 Python 3.13.9、ckdl 1.0、Sail 0.20.1 和 Z3 `d6c9b4fbb` 验收。将 `make -C <工作树> test-path-merge` 按场景名分为六片，共用一次构建的 Sail 插件和 B64、B129 property 程序。Rust release 编译并发和测试线程均设为 2，按简报将构建和临时文件留在工作树。 [构建日志](build-ite-depth112.log)
- 两个提交均已写入目标分支。Git 在提交时报告共享 `packed-refs.lock` 的只读限制，已用提交记录和分支 reflog 核对。简报允许本次 Python、Sail 和 KDL 修改跳过 `cargo fmt`。

| 提交 | 内容 |
| --- | --- |
| `3126fbc6` | 形状事实支持 `ite-depth` 层数判定 |
| `e4646ba7` | 新增下标拆片的三个循环场景，并把条件位置测试隔离为仅条件含 ITE |

## 对计划期望值的修正

- S1 把计划中的 `Vk_init` 实例化为 `#x10`、`#x20`、`#x30`、`#x40`，以便用两位输入穷举四行期望。递减序的 Sail 向量按 `V3…V0` 存放引用，令下标 0 对应 `V0`。各槽加一和保留初值的公式照计划。
- S2 照计划保留 `#x0001`、`#x0201`。递减位序下第一轮写低字节，第二轮写高字节。
- S4 把 `Ck_init` 实例化为 `#x10…#x17`，让每个未触及槽保留可区分的初值。逐输入结果照计划公式。初跑后修正了 `off` 的探针分组和交付路径数，两个输入应共同覆盖一条路径。该选择保留了观察场景在关闭路径合并时的实际行为。
