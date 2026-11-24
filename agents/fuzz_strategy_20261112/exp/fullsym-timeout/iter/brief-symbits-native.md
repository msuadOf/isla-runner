# 简报（Astra）：SymBits 是否改变符号执行外部契约；若只是内部实现，改成原生能力、去掉开关

## 用户意见
1. 要检查：用了 SymBits 后，Sail／Sail-RISC-V 相关的部分（模型源码、Sail 到 Jib IR 的生成、Isla 与 Sail 的接口约定、测试夹具）需不需要为它做适配——也就是符号执行对外的**契约**有没有变。
2. 若只是内部表示方式、对外契约不变，就**不加开关，直接合入作为原生能力**。
3. 现在的开关放错了地方：`[execution_limits.path_merge] sym_bits` 把一个数据结构能力放进“限制”里，分类不对。

## 背景
SymBits 原型已在 isarch（`41fc84c5`，开关 `sym_bits` 缺省关）。表示、原语与边界见 [result-symbits.md](result-symbits.md)「实现与源码核对」；动机：长度未知的位向量（如 `ones(level*9)`）不再按长度候选分叉，用 `data`(cap 位)+`len`+`cap` 表示，长度化简为常数时收束回定长。LOAD 600 秒开：首次到达目标早约 164 秒、CPU +3.6%、RSS +7.8%。

## 做什么
工作树：`.worktree/isla-symbits-native-20261124`（分支 `perf/symbits-native-20261124`，基于 isarch）。

### 第一步：契约审查（先出结论，写进 `result-symbits-native.md`）
逐项回答并给文件:行号证据（以源码为准）：
1. **Sail／Sail-RISC-V 侧**：生成的 Jib IR 是否需要任何改动（类型 `Ty::AnyBits`／`Ty::Bits` 的约定、`Instr::Init/Copy/Decl`）？Sail 模型源码、`sail-riscv.patch`、IR 生成脚本是否要改？
2. **对外产物是否会出现新的值形态或改变**：路径缓存（JSON／bincode，`executor/path_cache/value.rs`、`validate.rs`）、样本导出与 `--check-samples`、迹（trace）输出与 SMT-LIB dump、testcase 生成、`path_cache` manifest 与格式版本号。SymBits 值在这些出口前是否一定已被具体化／收束？有没有可能泄漏进缓存或样本？若可能泄漏，哪些出口需要处理（具体化或扩展格式）？
3. **语义契约**：位向量原语的结果（值、错误类型、溢出检查、负移位方向等）与旧路径是否逐项一致？有无已知的差异（如 `slice` 越界补零、零长度、符号扩展零长度）及其是否影响已有行为？
4. **其他模块**：`isla-property`、`isarch` fuzz（`isla/src/isarch/fuzz/`）、`dprint`、`ir_parser`、序列化（serde／bincode）等是否因新增 `Val` 变体需要补匹配分支，还是已经全部覆盖。
5. **性能退化风险**：因为改成原生后无法关闭——列出开启后确实变慢的情形（位爆破、cap 偏松），判断是否值得保留一个**诊断用**的关闭手段（若保留，说明放在哪、为什么，不放在 `execution_limits`）。

### 第二步：按结论处理
- **若契约不变（只是内部实现）**：去掉 `sym_bits` 开关与配置字段，默认原生启用（即原来的“开”路径变成唯一路径；旧的枚举路径只保留在“没有可表示结构容量”等必须具体化的边界上，原型里已有）。删除配置、CLI、README／specs 中对该开关的描述，改写成“数据结构能力”说明（`isla/specs/…` 合适位置，如数据模型或 IR 说明文档）。遇到旧配置里的 `sym_bits` 字段**报错**（项目规矩：不留兼容别名，遇旧字段报错）。
- **若契约有改变**：不要改成原生，停下在报告里列出每个需要适配的点和建议，由我决定。
- 无论哪种，不得引入静默兜底，不用环境变量。

## 验收（第二步做了才需要）
- 红测：配置里再写 `sym_bits` 报错；原生启用下 `levelMask` 夹具仍为 1 条完成路径（Sail 夹具 A23 等）。
- isla-lib release 全库（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6、区域臂测试组、`cargo fmt`、MRET 冒烟。
- 原有 29 组原语等价检查（116 项 UNSAT）继续通过，改为不依赖开关。
- LOAD 本机 `-T 64` 600 秒一场对照原型的“开”侧（`result-symbits.md` 的数据），成功根与 CPU 不应变差。

## 规矩
中文；TDD；`cargo fmt`；遵循 `isla/AGENTS.md`；不 git 提交；不改 STATUS.md；输出放 /data1；不留脱离进程；30 分钟无进展停下写报告。报告先结论后例子。
