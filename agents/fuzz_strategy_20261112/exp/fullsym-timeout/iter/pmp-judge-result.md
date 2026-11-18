# PMP 开启输入的 judge 结果（2026-11-17）

> 后续归档说明：用户已撤销本轮误入 Isla 分支的文档提交 c2c9e691，分支恢复 fef41037，并将本文及工具迁回 runner 主检出。文末工作树交付说明仅记录当时状态；当前接续见 [小规模符号 PMP 差分状态](pmp-small-diff-status.md)。

**四份具体前态已经构造并做完 30 秒短测，但本轮没有得到任何经 judge 接纳的 PMP 开启样本。** 每项探索都因程序时限退出；各自保存的 4 条完成路径均未接纳输入，`judged.jsonl` 全为空。64 轮符号循环的语义验证仍然阻塞，不能写 PASS。没有观察到被接纳输入的后态不一致；由于接纳数为零，这也不能证明结果一致。

例如，U 模式 TOR 读输入把第 31 项设为 `[0x80000000, 0x80001000)`、R=1，访问 `0x80000040`。这在所构造的 PMP 输入中应被允许；实际运行在全符号路径探索上耗尽 30 秒，随后 judge 用 19 毫秒检查已有路径，接纳数仍为零。具体样本前态是在路径完成后才绑定的，不能帮助前面的探索收敛。

本轮按简报在取得阻塞证据后停止，未升级 1–2／5／10 分钟或长跑。所有自己的队列项都已结束或取消，退出证据确认没有待清理进程组；没有取消、重启 daemon 或其他会话的任务。

## 输入与覆盖边界

所有输入使用 Bare、RV64I/S/U、MPRV=0、little endian；PMP count/usable_count/grain 仍为基础配置的 64/32/10。数组都是 64 项，0–30、32–63 项的 A=OFF，只有第 31 项启用。TOR 使用 `pmpaddr[30]=0x20000000`、`pmpaddr[31]=0x20000400`；NAPOT 使用 `pmpaddr[31]=0x200001ff`。grain=10 时它们表示的目标区间都是 `[0x80000000, 0x80001000)`。

| 文件（均为 `*-input.jsonl`） | 特权级／指令 | 输入地址与宽度 | 第 31 项 cfg | 设计目的与实际验证状态 |
| --- | --- | --- | --- | --- |
| `tor-u-load` | U／`lb x2,0(x1)`，`0x00008103` | `0x80000040`，1 字节 | `0x09`，TOR、R=1 | 允许读；尚未接纳 |
| `napot-s-store` | S／`sb x2,0(x1)`，`0x00208023` | `0x80000080`，1 字节 | `0x1b`，NAPOT、RW=1 | 允许写；尚未接纳 |
| `boundary-u-store` | U／`sd x2,0(x1)`，`0x0020b023` | `0x80000ffe`，8 字节 | `0x0b`，TOR、RW=1 | 原始访问跨边界，后半在区域外；尚未接纳，也不能算 PartialMatch 分支覆盖 |
| `locked-m-load` | M／`lb x2,0(x1)`，`0x00008103` | `0x800000c0`，1 字节 | `0x98`，NAPOT、L=1、R=0 | 应拒绝 M 模式读；尚未接纳，未做 L=0 对照 |

输入中的 x1/x2 是具体前态字段，这是 judge 表示具体输入所必需的；**命令和配置没有固定 x1/x2，也没有用 `--prestate` 固定其他寄存器**。因此实际探索仍保留全符号输入域。输入包含原样本的其余前态，以及可能在陷阱路径中延迟读取的 PC、nextPC、mtvec/stvec、medeleg/mideleg、mepc/sepc、mcause/scause、mtval/stval。四项均完成 JSON 输入读取、路径恢复及绑定检查，没有出现缺寄存器、JSON 解析或后态非唯一错误。

这四份是**待认证候选前态**，不是已认证样本或 corpus entry。输入中涉及的 TOR/NAPOT、U/S/M、L=1 和跨界条件只经过构造检查；这些条件尚未得到匹配路径的动态覆盖证明。未验证地址转换、优先级冲突、L=0 对照、64 项全部不匹配后返回或全域等价。第 31 项匹配本来也会提前返回，不能据此签收 64 轮完整收尾。

### 跨界为什么不能直接算 PartialMatch

本轮冻结 IR 的 `zsys_misaligned_allowed_within_exp=0`、`zsys_misaligned_byte_by_byte=false`。`zvmem_write_addr` 先调用 `zsplit_misaligned`；8 字节访问起于 `0x80000ffe`，按该函数的低位对齐计算拆成 4 次、每次 2 字节，起址为 `0x80000ffe/0x80001000/0x80001002/0x80001004`。第一份在 TOR 内，其余在外，并不是一次 8 字节的 `pmpCheck` 部分相交。这是冻结 IR 的静态调用链结论，本轮没有得到该输入的动态执行轨迹。

若要直接验证 `PMP_PartialMatch`，还需要能把原始跨界宽度直接送到 `pmpCheck` 的函数级验证入口，或一个已证实不先拆分的合法调用场景。不能通过悄悄改变 grain、基础配置或模型来制造该分支；本轮未添加这种入口。

## 实际命令、版本与结果

源码工作树为 `.worktree/isla-pmp-judge`，分支 `fix/pmp-judge-samples-20261117`，计算版本为 `fef41037`。沿用该提交原报告对应的现有二进制 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/merge-iterate-20261116/inputs/isarch-census`，不重建、不计算哈希。IR 是原任务使用的 `agents/fuzz_strategy_20261112/exp/cache/inputs/rv64d.ir`；配置是 `iter/raw/merge-iterate-20261116/inputs/current-event-policy-r2.toml`，库沿用旧 judge task 的 loader/Z3。没有把当前 Sail 源码语义转署给这份冻结 IR。

下例以每项稳定运行目录为 cwd；其他三项仅替换输入、固定指令和 clause。每次提交前预算均为 **T32，程序 30 秒，命令包装外限 45 秒（TERM 后 5 秒清理），scheduler 外限 1 分钟**。r3 是实际进入探索的批次，队列 ID 为 `pmp-judge-20261117-<文件名>-30s-r3`。本机优先，满了允许 4090，不使用 preston；没有跨节点性能对比。

```sh
timeout --signal=TERM --kill-after=5s 45s \
  ./lib/ld-linux-x86-64.so.2 --library-path ./lib ./isarch \
  --path-merging -A rv64d.ir -C scenario.toml -T 32 --tastic default \
  --instruction-bits 0x00008103 \
  --judge-resident input.jsonl --judge-resident-out judged.jsonl \
  --timeout 30s --merge-diagnostics summary solve-state --clause=LOAD
```

| 输入 | 节点 | 探索秒数 | 完成路径 | execution-timeouts | judge 毫秒 | 接纳／不一致 | 程序退出码 |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| TOR U LOAD | 本机 | 31.981 | 4 | 10 | 19.06 | 0／0 | 1 |
| NAPOT S STORE | 4090 | 30.706 | 4 | 10 | 16.18 | 0／0 | 1 |
| 跨界 U STORE | 本机 | 31.227 | 4 | 22 | 20.71 | 0／0 | 1 |
| L=1 M LOAD | 本机 | 30.871 | 4 | 10 | 12.16 | 0／0 | 1 |

总命令耗时分别为 34.707／33.563／33.922／34.141 秒，均在外限内结束。每项 `status=partial`、`smt-timeouts=0`、`sampled-paths=0`，末尾明确报告 `符号执行失败 ... Timeout`。`unfinished-paths=0` 不代表完整，因为 `execution-timeouts` 非零。各项另有 1 条模型异常路径，不能混作 PMP 架构异常或有效覆盖。没有出现 judge 的唯一性反例；也没有可供定位双方语义差异的已接纳最小复现。

### 确切阻塞与所需前提

`--check-samples` **不要求事先存在完整 DAG 文件**：它可以在新执行产生的每条完成路径上检查输入，也可以读回已有缓存。但它不把样本前态提前注入执行，无法用具体样本缩小探索。原六份缓存命令同时指定了具体指令及 x1/x2，样本都是 M 模式、PMP OFF；它们无法提供本轮输入的有效匹配路径。

本轮使用现有 `--judge-resident`，因为它允许省略期望后态，避免把旧样本后态复制到新前态上。它在探索结束后检查保留路径；短测确实进入 judge，问题不是没有运行判定器，而是只有不接纳候选输入的 4 条完成路径。探索尚未完成，因此零接纳既不能判输入非法，也不能判合并结果错误；是否还存在其他输入约束冲突，未由完整探索动态排除。

继续完成语义验证需要：得到能接纳这些前态的完成路径（例如后续求解器工作使原域短测收敛，或已有有效缓存覆盖这些输入），再认证守卫及后态唯一。全局接纳唯一性还需完整探索，或另外证明未完成路径不能接纳输入。之后才有可用于严格 J1 重放的真实后态。本轮没有通过扩大时限、缩小配置域或修改执行器来绕开前提。

## 协议核对与证据

旧六份样本位于 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/raw/inputs/`，文件分别为 `fst_b50e6278_semfixed_load_0`、`fst_254426db_semfixed_load_1`、`fst_ce280e01_semfixed_load_2`、`fst_b8c84207_semfixed_store_0`、`fst_c0c7a1c7_semfixed_store_1`、`fst_e650df13_semfixed_store_2` 加 `-sample.jsonl` 后缀。对应指令为 `0x00008103/0x00108103/0x00208103`、`0x00208023/0x002080a3/0x00208123`；旧命令见 `raw/dedup/inputs/judge-six-inner.sh` 和 census judge r2 task。它们均在命令中指定 `--prestate x1=0x0000000080000000 --prestate x2=0x000000000000005a`。

J1 的 JSONL 每行是一个 schema_version=1 的 Sample，包含完整类型化前态、前态内存、期望后态/内存及 result；`--check-samples-judge` 还要求路径涉及的每个前态寄存器都有值。寄存器位串使用 `{"bits":"..."}`，枚举使用 `{"enum":"User"}`，结构体和数组分别嵌套 `struct`／`vector`；`$instruction` 是带构造子及元组字段的值，宽度字段使用 `{"i64":"8"}` 等表示。内存按 1 字节单元传递。

依据在独立工作树的 `isla-lib/src/executor/samples.rs`：`Sample`、`SampleChecker::load/load_judge_inputs`、`SamplePath::bind/judge`、`check_path_with_judge`；以及 `src/isarch/samples.rs`、`src/isarch/resident.rs` 和 `src/isarch/exec.rs` 的终态收集／resident 调用。resident 输入依然要求完整前态，加载器只替省略的 `post_registers/post_memory/result/ret_val` 填空，不代表它们已经通过语义验证。复用工具见 [prepare-pmp-inputs.py](prepare-pmp-inputs.py)，它只是离线构造本轮固定输入，不实现 fuzz 流程。

样本和原始证据稳定保存在数据盘 `fuzz-baseline-samples/pmp-judge-20261117/`（相对于 runner 根目录为 `../../fuzz-baseline-samples/pmp-judge-20261117/`），包括四份输入、`inputs-manifest.json`、task/batch JSON、r2/r3 日志、`results-r3.json`、`napot-remote-output-summary.json`、`summary.json`、最终队列与退出快照。运行目录在 `scheduler/runtime/pmp-judge-20261117/<名称>-r3/`，不在工作树 output；远端原始运行目录也未删除。队列引用的所有输入均保留。

首次 r1 仅提交一项，因 cwd 在 workspace 外被 driver 拒绝，没有启动计算；移除自己这项后 driver 恢复接收队列，其余任务未修改。r2 四项因生成工具把 32 位指令写成不足 8 位十六进制而启动失败（报“编码长度与低两位不符”），不计入语义验证；修复前导零后用新 ID r3 和相同短预算运行。相关原始证据保留，未把启动失败记作求解超时。

## 交付边界

遵循简报“只在该工作树修改”，报告、计划、构造工具及摘要只提交到自己的分支；不修改 runner 共享 `result.md`、状态表、生产 isla、基础配置或模型，不合并、不 push，也不移动父仓 gitlink。报告的相对交付路径为 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/pmp-judge-result.md`，实际文件位于指定独立工作树中。准备工作与运行已完成，**获得 PMP 开启的已认证样本这一目标仍受上述前提阻塞**。
