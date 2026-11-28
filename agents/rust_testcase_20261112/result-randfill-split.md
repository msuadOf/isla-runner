# 随机填值拆分与移植

## 结论

可以合入。候选 `perf/randfill-port-20261128@d094a531` 基于 `isarch@be425348`，通过定向单测、fuzz 回归和 release 构建。旧报告的 Sv39 STORE 场景导出 1 份样本，judge 接纳且前后态一致。同种子重跑的语义字段一致，诊断字段 `ret_val` 的符号编号有变化。分支已提交，等待主线审查。 任务期间主线推进到 `e162aaf9`，新增提交与候选的修改文件无交集。保留基于已验证版本的候选提交。

## 原工作树盘点

原工作树 `.worktree/isla-randfill-20261112` 在 `a38c5e02`。相对建树时的 `isarch@be425348`，`git log isarch..HEAD` 无输出，原提交都已进入主线。30 个已跟踪文件有未暂存差异，暂存区为空，另有 21 个未跟踪文件。保全目录为 [.worktree/isla-randfill-port-20261128/artifacts](../../.worktree/isla-randfill-port-20261128/artifacts)，内有状态清单、提交差异、暂存与未暂存补丁以及逐个复制的未跟踪文件。原工作树只读，历史运行产物原地留存。

下表中的源码路径相对于 Isla。简写的 `executor/` 和 `smt/` 位于 `isla-lib/src/`。

| 分类 | 文件或片段 | 原候选的改动 |
| --- | --- | --- |
| 随机填值 | `isla-lib/src/smt.rs` 的导出求解器与参数，`smt/sample_random_tests.rs`、`smt/sample_random_memory.smt2` | 固定随机相位子策略和种子，回归跨进程内存分界的复现。 |
| 随机填值 | `executor/{sample_random.rs,sample_random_tests.rs,samples.rs,merge_enumeration.rs,merge_parallel.rs,tests/region_merge_tests.rs}` | 给未赋值的 Bool 和位向量声明填值，保留初次模型已有的标量值。在独立求解器内具体化守卫类代表，选中随机化时跳过规范最小值选择。带别名、访存、宽位向量和并行回归。 |
| 随机填值 | `src/isarch/{exec.rs,samples.rs}`、`src/isarch_main.rs` 的种子选项两处、原 randfill 报告及两个运行日志 | 现场合并和未枚举导出接线，按场景、指令、路径、类与类内序号派生种子。原开关 `--samples-random-seed`，旧 campaign 有输出后端时默认使用其 fuzz 随机种子。 |
| 变异 | `executor/{sample_mutation.rs,sample_mutation_ppn.rs,sample_mutation_tests.rs}`、`smt.rs` 的 `from_checkpoint_for_samples` | A/B 共用目标守卫类内求解，对活动读取和全部输入排重。去掉字段切片、父值固定和 PPN 偏好，删除 PPN 辅助文件。独立重放保留符号编号边界以便绑定新输入。共用随机求解和填值是变异的调用方接线。 |
| 变异 | `src/isarch/fuzz/{campaign.rs,generation.rs,mutator.rs,options.rs,tests.rs}`、`src/isarch_main.rs` 的 PPN 选项片段 | 将耗尽结果传回 campaign，按独立 `request_id` 派生随机流，保持实际输出的 `sample_id` 连续，记录 `exhausted.jsonl`，旧 PPN 选项变为报错。 |
| 反馈 | `src/isarch/fuzz/{feedback.rs,feedback_tests.rs,value_features.rs,campaign.rs,tests.rs}` | 在 Rust 从样本前态和身份取分页字段，按 Sv39／Sv48／Sv57 走实际页表，提取 PTE 字段桶和潜在桶数。campaign 的初始与新增样本提取点切换到该实现，测试覆盖分页字段和反馈批次。 |
| 其他（路径身份） | `executor.rs`、`executor/{execution_limits.rs,symbolic_length.rs}` | `Monomorphize` 和符号长度／索引重试在最终消费处按位置与具体值更新路径签名，含最后一个候选。给完全符号 x1 的身份漂移加回归。属于独立问题，原报告的固定 x1 场景无需该改动。 |
| 配套记录 | `README.md`、`agents/{findings.md,overview.md,path_merge_call_support/fuzz-{architecture,step3,step4,step8}.md}`、`docs/RESULTS.md`、`specs/{TODOs.md,isarch-cli.md}`、`agents/fuzz_strategy_20261112/exp/{mutator-simplify,feat-rust,pathid-free-x1}/` | 记录并索引上表的变异、反馈和路径身份结果，解释旧接口及历史对照。按相关行归入对应类别，原件一并保全。 |

## 与主线入口的关系

两套实现都在一条可满足路径内选带随机性的代表。主线的 `--witness-randomization` 同时支持固定随机种子、`auto`、`off` 和 TOML，`gen` 还支持浮点偏好与取值统计。原候选的导出覆盖更完整，可在全部守卫类代表、现场未枚举终态上使用随机相位，并为 Z3 未赋值的底层 Bool 和全宽位向量填值。

本轮共用主线开关、配置优先级和随机数生成器。现场输出、缓存读回输出、从缓存生成初始 corpus 使用原候选的随机相位和填值；`gen` 保留已有的偏好求解语义。每个代表按种子、路径签名、类号及类内序号派生随机流，不依赖回调顺序。路径、类和投影选择沿用原枚举，具体化在独立求解器里执行，所有前后态与返回值使用同一最终模型。默认关闭，与主线一致，避免覆盖 `off` 的含义。原 `--samples-random-seed`、campaign 隐式种子、变异和反馈改动继续留在原树。实现前的取舍记录见 [移植方案](../../.worktree/isla-randfill-port-20261128/artifacts/port-plan.md)。

## 提交与验证

| 提交 | 内容 |
| --- | --- |
| `54cde83a` | SMT 导出求解器、随机相位、未赋值标量填值和定向回归 |
| `d094a531` | 现场、缓存及初始 corpus 导出接线，更新既有 CLI 说明 |

| 验证 | 结果 |
| --- | --- |
| `cargo test -j 16 -p isla-lib --lib smt::witness::tests::randomized_sample` | 红。基线编译报缺少随机导出接口，退出 101，见 `artifacts/tdd-red.log`。 |
| `cargo test -j 16 -p isla-lib --lib smt::witness::tests` | 绿，2 项通过。随机样本保留约束值 `0xa5`，按最终模型计算 129 位输入的别名切片。同种子值相同，换种子后宽输入值改变。 |
| `cargo test -j 16 --lib fuzz:: -- --skip i128_to_i64` | 47 项通过，1 项忽略。 |
| `cargo build -j 16 --release` | 通过，2 分 35 秒。Rust 1.93.1，链接官方 Z3 `d6c9b4fbb` 的 `libz3.so.5.4`。 |
| `cargo fmt`、`cargo fmt --check`、`git diff isarch..HEAD --check` | 通过。构建使用磁盘回写受阻期间的临时源码副本，提交前逐文件比较，确认与工作树改动相同。 |
| `make -o build-isarch solve-MRET` | Make 退出 2，isarch 退出 1。固定同一 IR、配置和 `qfaufbv` 后，基点已有 release 也退出 1，两边都在 `zicfilp_regs.sail:31` 报 Hypervisor 扩展不受支持并进入 Poison，均只保留 3 条部分产出。单路径限时 60 秒，Make 外限 75 秒，候选另有 scheduler 90 秒外限。 |

STORE 使用原报告的编码 `0x0020b023`、Supervisor、固定 `x1=0x20000000` 和相同的 Sv39 SATP 等前态。原 IR 从旧工作树的副本取得，来源记录 SHA-256 为 `97199a835168371fec2e4d0cae4145e186c4b1f74232e3d5d3dc4017c4b41b91`。原 `config-xs.toml` 的备份路径缺失，采用同平台 [E2-campaign.toml](campaign-20261112/E2-campaign.toml) 的副本，去掉 `cur_privilege` 与 `mstatus` 的符号域配置以接受原命令的固定前态。首次加载冲突的日志已保留。

导出和重复导出使用 `--witness-randomization 42`、`class_cap=1`、`path_cap=1`、`enumeration_threads=4` 和 `-T 32`。本机 scheduler 便于保留产物并原地运行 cargo。单次程序与单路径限时各 120 秒，单次外限 150 秒，三次命令的调度外限 8 分钟。导出、judge、重复导出分别用时 11.23、10.23、11.18 秒，isarch 均退出 0。

样本 `sample_id=0` 的 `x2=0xc16129ecd0dc5b93`，结果为 `E_SAMO_Page_Fault`。用 `--check-samples` 与 `--check-samples-judge` 对该样本重新求解，接纳 1/1，唯一命中的路径后态一致，`completed=true`。两份导出的寄存器、内存、结构化结果及其余字段完全相同，唯 `ret_val` 内的符号编号不同。初始比较程序要求全文一致，因此调度条目标为 error，后续逐字段核对证实随机值复现。此次资格限定在这份模型输入，原历史 380 份样本的结果仍适用于历史版本。 [语义对照](../../.worktree/isla-randfill-port-20261128/artifacts/store-probe/semantic-comparison.json) · [judge 报告](../../.worktree/isla-randfill-port-20261128/artifacts/store-probe/judge/check.json) · [命令记录](../../.worktree/isla-randfill-port-20261128/artifacts/store-probe/commands.json)

数组缺省取值和部分受约束变量中已有模型赋值的位沿用 Z3 模型，填值针对 Z3 未赋值的标量。真实验证覆盖现场合并导出，缓存与初始 corpus 入口复用同一枚举器。独立 Z3 进程高内存测试夹具随原候选保全，本轮验证了实际同种子样本与定向单测。
