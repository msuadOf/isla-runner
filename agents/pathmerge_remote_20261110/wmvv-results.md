# WMVVTYPE 修复结果（2026-11-12）

**PASS：独立候选在 public-4090server 完整执行 117.351 秒，60 条结果；error、panic、SMT 超时、未完成路径及遗漏均为 0，达到单项 ≤2h。** 60 条中正常退役 54 条、模型返回非法指令 6 条；三个乘加变体各 20 条，正常退役见证包含 SEW=8／16／32。修复是 Isla 通用乘法编码优化，模型、IR 和 ISA 配置均未修改。

代码在 `.worktree/wmvv-20261112`，分支 `fix/wmvv-20261112`。未合入集成树、未提交继承的他人修改、未更新 gitlink、未推送。主批次的 `progress.json` 与 286/347 确认数保持原状；本报告记录独立候选的新增验收。

## 慢查询是什么

第80轮六条内部超时均在 `extensions/V/vext_arith_insts.sail:1912:51–1912:90`，属于 `WMVV_VWMACC` 的 **有符号乘法**：

```sail
to_bits_unsafe(SEW_widen, signed(vs1_val[i]) * signed(vs2_val[i])) + vd_val[i]
```

IR 将每个输入转换为整数，再进行 128 位 `mult_int`，随后插入 `%i → %i64` 转换。Isla 的转换检查需要证明下面的反例不可达：

```smt2
(not (= product ((_ sign_extend 64) ((_ extract 63 0) product))))
```

取回的第一个原始 dump 中，`?x1548` 就是这个 128 位 `bvmul`；两个操作数均由选中向量寄存器的低 32 位符号扩展而来。输入选择是嵌套 ITE，Z3 将高位展开成重复符号位。数学上，有符号 32×32 位乘积一定能放进有符号 64 位，但原编码把这一事实留给宽乘法的求解过程证明。第80轮实际操作耗时 60.070–61.155 秒并触发默认 60 秒超时，随后整批取消；76.165 秒是取消前的运行时长，不能用它计算完整执行加速比。

历史证据见[第80轮结果](round80-int-vector-results.md)。原始 dump 的本次临时副本为 `.worktree/wmvv-20261112/wmvv-evidence/zWMVVTYPE-pid245293-CheckSatAssuming-event1.smt2`。

## 修复及正确性

本次生产增量只有 `isla-lib/src/smt.rs` 与 `isla-lib/src/smt/arithmetic.rs`；新增 `isla-lib/src/smt/multiplication_tests.rs`。

复用 R9 已有的扩展来源识别：重建符号扩展或零扩展，并用 Z3 AST 严格相等核对；不按显示名称猜测函数，也不读取模型函数名、寄存器或 PTE。若两个操作数来自 n 位和 m 位，且 n+m 小于原宽度，就在 n+m 位计算完整乘积，再扩回原宽度：两者无符号时零扩展，其余情况符号扩展。无法识别或不能降宽时保留原生乘法编码。

有符号×有符号、有符号×无符号、无符号×有符号的完整乘积都能放进 n+m 位有符号数；无符号×无符号能放进 n+m 位无符号数。因此保留了乘积的全部位，不需要路径前提，也没有截掉溢出输入。原有整数转换检查仍在；例如两个 `0xffffffff` 的无符号乘积仍不能被误判为可放进有符号 64 位。

对1912行的32位输入，乘积现在表示为64位乘法再符号扩展到128位，后续转换范围条件直接化简为真。该优化也处理1914行的混合符号乘法。除法继续使用同一来源识别函数的有符号模式，其原有行为不变。

没有使用 workaround、`ordered_symbolic_retries`、PPN 绕过、固定 x1 或执行次数限制；没有增加模型分支、改变 Sail 标准行为或提高单次 SMT 预算。调度器输入快照会镜像配置目录中的历史 workaround 文件，但实际 argv 未加载任何 workaround 或 execution-limits 配置。

## 验证结果

| 验证 | 结果 |
| --- | --- |
| TDD 原编码 | 2 项失败、2 项负控通过；失败对应未降宽及范围条件不能直接化简 |
| 新增针对性测试 | 4/4 通过；32组小位宽全输入域等价证明，含符号组合、非对称宽度和化简前后形态 |
| 真实宽度形态 | default 下含 ITE 的32位输入，三种有符号组合的128→64范围条件直接化简为真 |
| 负控 | 完整乘积不能降宽时保持原编码；无符号32位乘积超过有符号64位上界仍被识别 |
| 整库单元测试 | `cargo test -p isla-lib --lib -j 8`：906 通过、0 失败、7 项既有忽略，44.93 秒 |
| 构建与格式 | `cargo build --release --bin isarch -j 8`、`cargo fmt --all -- --check`、`git diff --check` 通过 |
| 集成适用性 | 相对捕获的 R9 基线生成独立补丁；在集成树只读执行 `git apply --check` 通过 |
| 完整 WMVVTYPE | 4090 单次运行，117.351 秒、exit 0、60 条、`status=finished`；全部错误／超时／过滤／遗漏／未完成计数为0 |

第一次测试误用了旧官方安装的 Z3 5.3.4，被既有最低版本检查拒绝；该次是环境失败，记录在 `tdd-red.log`，不算 TDD 复现。随后显式链接与运行原批次相同的 atomic Z3 5.4，`tdd-red-atomic.log` 才是有效的红灯证据；全部后续测试和完整运行均使用该库。

只对本次增量做致命问题检查：完整乘积的符号恢复、位宽边界、AST 识别、引用计数、原有除法行为及未识别表达式均已核对，没有发现致命问题。没有扩展到历史提交审查或其他 clause 的全量回归。

## 完整执行的输入与证据

- Isla 基点：`31a36d2f`，加工作开始时捕获的集成 R9 未提交源码；继承清单见 `wmvv-evidence/baseline.json`，本次增量见 [wmvv.patch](../../.worktree/wmvv-20261112/wmvv-evidence/wmvv.patch)。补丁不包含继承的他人改动。
- 二进制：`.worktree/wmvv-20261112/target/release/isarch`。
- IR：原 `.worktree/pathmerge-ir-20261110-round2/rv64d.ir`，未重新生成；其既有 `generation.json` 记录模型 `cbb4766f95370c405bf9070e459045ce5aaa281e` 加当时模型改动。
- ISA 配置：原 `.worktree/integration-run-20261110/configs/riscv64_difftest.toml`。
- Z3：原 `.worktree/integration-run-20261110/z3-atomic-20261111/lib`，官方 `d6c9b4fbb` 加已审查的 atomic 内存计数补丁；本次不修改库。
- 入口：`scheduler/scripts/run_remote.py --watch-queue`，只允许 `public-4090server`；完整 argv、环境与可热更新队列见 `wmvv-evidence/launch.json`、`queue.json` 和 `remote-candidate/invocation.json`。任务使用 `--path-merging -T 32 --tastic default --timeout 120m`，单次SMT仍默认60秒；缓存格式为 both，并导出60条 typed sample。
- 资源：单任务 RSS 32GiB、节点可用内存保留20GiB、OOM保护启用，未触线。没有取得进程最大RSS，不把中途观测当峰值。
- 阶段耗时：探索99.865秒，缓存事实重放10.784秒，缓存写入2.952秒；117.351秒为调度器记录的实际执行时间，包含上述阶段，不含排队。
- 运行身份：job `985cc00a097a40068242b59a56007dc1`，attempt `84acea9781ef4eed83e9ad29cfdab770`。大产物留在节点的对应 `scheduler/runtime/native/jobs/<job>/attempt-<attempt>/`，未搬回二进制、IR或大型路径缓存。
- 核账：[acceptance.json](../../.worktree/wmvv-20261112/wmvv-evidence/acceptance.json)、`remote-output-audit.json`、`witness-summary.json`；结果 JSON 与 scheduler summary 一致。54条正常退役见证中SEW8／16／32各18条；三个变体均有 `vl > vstart` 的见证，不能把全条完成误解为只跑了非法入口。

任务结束后 owner 已释放、本次 isarch 进程为0、controller退出0，无残留预约。进程结束前未取得活动 `/proc/maps`；仅签收 ELF 依赖及退出后 loader 链接实际指向原 atomic 库，不能声称取得活动映射证据。

本次证明该候选在上述配置下完整完成 WMVVTYPE；`model-coverage=not-measured` 保留原义，不外推347项全部通过。可将独立补丁交给集成流程；未切换冻结 R9 二进制或主批次。
