# 简报（Astra 续）：按契约审查结论修补，然后改成原生能力

[result-symbits-native.md](result-symbits-native.md) 的结论：Sail 模型、`sail-riscv.patch`、IR 生成脚本、冻结 IR 无需适配（Sail 侧契约不变）；但内部实现有三处会影响对外行为。用户的要求是：只是内部实现则原生合入、不要开关。现在把这三处补齐，使其成为纯内部实现，然后去掉开关。

## 要做（同一工作树 `.worktree/isla-symbits-native-20261124`）
1. **出口收束（审查建议第 1 条）**：在创建抽象事件（`executor.rs:1750`、1762 抽象原语／抽象函数实参，`StopAction::Abstract` 的 3333、3356 抽象调用实参与返回值）之前，递归收束其中的 SymBits 位宽：宽度只有一个可行值就直接收束为定长值；有多个可行值时沿现有互补守卫（`executor/symbolic_length.rs` 的 RetryCondition 机制）拆分，保留每个可行输入与符号数据。同时核对并收束区域寄存器汇合后的读事件、路径记录、manifest 前态（`executor/region_engine.rs:1033`、1073，`primop_util.rs:974`，`path_cache/path.rs:32`、121，`src/isarch/path_cache/publish.rs:177`）以及 `property` 输出里要求单个 SMT 标量的字段（`src/property/paths.rs:253`、273）。目标：发布前（缓存、迹、样本、manifest）不再携带 `Val::SymBits`，路径缓存格式版本 7 与旧读端不变。红测：A23 加入 `audit_observe` 抽象原语（见审查报告 `artifacts/contract/` 的构造方式）后，开启时迹和缓存段里的实参为定长值（与关闭侧一致，路径数可以不同），不再出现 `(sym-bits …)`／`{"SymBits":…}`。
2. **原语错误契约**：固定为同宽位运算（`and/or/xor_bits`、`add/sub_bits`、`eq/neq_bits` 等）对不同宽度一致拒绝（报错，不是旧 B64 静默接受）；旧路径也改成同样拒绝，使两侧一致。对负长、过短扩展、非法端点、128/129 位转换分别锁定值或错误种类，补测试。红测：A23 的 `and_bits(levelMask, 0b0)` 异宽夹具在两侧都得到同一个 Type 错误。注意收紧旧行为前先确认冻结 RV64D IR、sail-riscv 生成的 IR 不会触发（用 Sail I1–I6、MRET、LOAD 600 秒验证没有新增错误）。
3. **校验**：`executor/path_cache/validate.rs` 对 SymBits 增加数据位宽等于 cap、长度为 128 位的检查；因第 1 点后缓存不再含它，这条仅作防御，遇到就 panic。
4. **改成原生**：去掉 `sym_bits` 开关与配置字段（`isla-lib/src/config.rs`、`config/path_merge.rs`、`config/region_options.rs`、CLI、README、specs），原来的“开”路径成为唯一路径；旧配置里出现 `sym_bits` 字段报错（不留兼容别名）。把说明改写为“数据结构能力”，放到合适的 specs 文档（数据模型或 IR 说明），不放进 execution_limits。不保留长期用户开关；测试或基准里若需要定宽参照，只在测试代码里保留。
5. 没有可表示结构容量等必须具体化的边界保持原型的行为；不加静默兜底；不用环境变量。

## 验收
- 以上红测到绿；原 29 组原语等价检查（116 项 UNSAT）不依赖开关继续通过。
- isla-lib release 全库（已知 `i128_to_i64` 除外）、isla 套件、Sail I1–I6、区域臂测试组、`cargo fmt`、MRET 冒烟。
- LOAD 本机 `-T 64` 600 秒一场：成功根与 CPU 不劣于原型“开”侧（成功根 46、CPU 约 4406 秒、RSS 约 9.57 GiB 的量级；负载不同请记录 uptime）；日志里没有因收紧错误契约产生的新错误。
- 报告续写在 `result-symbits-native.md` 新增「修补与原生化」一节，先结论后例子；不 git 提交，不改 STATUS.md，输出放 /data1，不留脱离进程，30 分钟无进展停下写报告。

## 补充（换会话继续）
- 上一会话被内容过滤打断，请从该工作树现状接着做（先 `git status` 看已有改动，不要丢）。
- 起点：先在你自己的分支上做 WIP 提交，再 `git merge isarch`（isarch 已含增量重写 `32028a56`，在 `isla-lib/src/smt.rs`、`src/isarch_main.rs`、`src/property.rs` 的 `SolverOptions` 字段处有重叠，两边都保留）。注意增量重写那边的六个配置开关另有任务在改成原生，不要动它们。
- 这是普通的符号执行器内部重构（位向量表示），与安全攻防无关。
