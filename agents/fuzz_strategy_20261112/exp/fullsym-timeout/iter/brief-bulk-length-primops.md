# 简报：符号长度/位宽类原语一次性批量修复（通用 helper + 全部同类原语）

用户要求（2026-11-23）：修原语可以，但要一次性、批量、大规模地把相同道理、相同情况的全部修完，不再一个一个等它冒出来。

## 背景
已逐个修过：zeros@0（01849c22 按当前臂层号重算守卫收紧长度候选）、zeros(shift)/sail_ones（perf/ones-shift，用返回标签与层号共用的分支条件排除 -18/-9，并复用已证上界）、zero_extend@0（perf/zero-extend，按掩码长度的层号分支收紧目标宽度）、CLINT 宽度转换（perf/within-clint）、read_mem_byte_count（perf/read-mem-bytes，进行中）。报告：result-zero-extend.md、result-ones-shift.md、result-within-clint.md、result-read-mem-bytes.md（若已完成）。共同道理：原语需要具体的长度/位宽，参数是符号表达式，Isla 要先推出有限候选集再逐个走；候选里混有分支守卫下不可达的值，或推导太慢，就记 unknown_finite_domain 或卡在联合有限域。

## 目标
1. **盘点（只读，先做）**：枚举 isla-lib 里所有“长度/位宽/下标/移位量/字节数是符号时需具体化”的原语与调用点：primop.rs、executor/symbolic_length.rs、memory 的读写字节数、smt/finite_domain*.rs 的消费者。至少覆盖：zeros、ones、zero_extend、sign_extend、extz/exts、replicate_bits、truncate、shiftl/shiftr/shift_bits_left/right、vector_subrange/update_subrange、get_slice_int/set_slice、sail_mask 家族、append/length 相关、read_mem/write_mem 的 byte count、count_leading/trailing_zeros 等，以及 prelude.sail 中由它们派生的函数。列表：原语→哪个参数需具体→目前如何求候选→是否带“按当前臂守卫剪不可达候选”→是否复用已证上界→缺什么。写进 result-bulk-length.md。
2. **一个共享 helper**：把已验证的三种做法（按当前臂层号/分支条件重算守卫；返回标签与层号共用的分支条件排除不可达候选；复用已证长度上界）抽成一个通用函数，所有同类原语走同一入口；不得按函数名、PTE/MMU/CSR 特判（Isla 对 Sail 模型通用）。已有个案修复改用它，行为不变。
3. **批量套用**：盘点里凡缺少“守卫剪枝/复用上界”的原语一次性全部接入；每个原语一个红测试（符号长度由 level 经 ITE/乘法得出的小夹具，断言候选集被收紧、不可达候选不被走、新旧返回值与可达性等价），共用同一夹具生成器。
4. 验证：定向测试 + cargo fmt + release 构建；LOAD 600 秒 `-T 64` 探针（scheduler，public-Super-Server，RSS 64 GiB，外限只多收尾）看是否不再出现 unknown_finite_domain 拒绝，以及联合有限域热点占比；STORE 同样 600 秒。不要求出完整 DAG。

## 约束
不加步数/嵌套/片段/域大小限制；Unknown 与超时默认 panic/拒绝，不得当不可行；不改 Sail 模型；配置走 TOML/CLI，开关默认关（若需要）；中文；输出放数据盘；不自己 commit；不留脱离进程，等 scheduler 结果再结束回合；结果写 result-bulk-length.md（先结论后例子）。分支 perf/bulk-length-20261123，工作树 .worktree/isla-bulk-length-20261123，基于 isarch 当前 HEAD（read-mem-bytes 合入之后）。
