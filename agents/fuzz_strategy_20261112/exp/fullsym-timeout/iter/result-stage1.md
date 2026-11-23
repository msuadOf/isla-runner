# 阶段 1 符号标量具体化

基线为 Isla `e7c88a40`，分支为 `perf/stage1-resolver-20261123`。读请求的范围由非空位向量及 u32 位宽决定，合法字节数为 `1..=u32::MAX/8`。基线在三个普通 RAM 请求上留下 36 个不能证明满足此条件的候选。地址的区域边界另由 memory 检查。[上轮运行](result-read-mem-bytes.md)

## 实施前盘点

参数序号从 0 起。下表的“唯一值”指 `proven_symbolic_i128`，先取当前重试臂同符号同位置的 OperandBound 或有限域，随后视执行模式查模型。普通有限域推导会读取活动守卫；`refine_guarded_values` 的目标投影看全部守卫，补算比较操作数只看栈顶。

| 原语或入口 | 具体化参数 | 基线取值与守卫 | 上界复用 |
| --- | --- | --- | --- |
| zeros、ones、undefined_bitvector、undefined_vector、vector_init、internal_vector_init | 0，长度 | 唯一值，否则 SymbolicLength 拆分；zeros / ones 还检查非负和表示范围 | 唯一值入口按重试位置复用 |
| zero_extend、sign_extend、replicate_bits、sail_truncate、sail_truncateLSB | 1，目标位宽或重复数 | 唯一值或拆分；extension 的最小值来自源位宽 | extension 可投影上界 |
| slice_internal、get_slice_int、subrange_internal、vector_subrange、vector_update_subrange | slice 的 2、get_slice 的 0、两个端点 1 和 2；更新由底层操作处理 | 允许符号位偏移；相关端点先证明联合边界，再按差加一求宽。端点和差直接调用 finite_domain | 端点范围已证明时可截取上界 |
| vector_access、vector_update、read_register_from_vector、write_register_from_vector | 向量操作的 1、寄存器组的 0 | 先按索引边界区分路径，部分位向量索引可保留符号；需要具体值时枚举 | 共用重试入口，具体向量长度提供范围 |
| pow_int、string_take、string_drop | 1，指数或字符数 | 求唯一值，否则按该参数分叉 | 唯一值和重试共用 |
| shiftr、arith_shiftr、shiftl、shift_bits_right、shift_bits_left、isla_fixed_rounding_incr | 移位量 | 支持符号 BV 移位，定点舍入另尝试唯一值以启用具体计算 | 只有尝试唯一值时查上界 |
| isla_pack_vreg、isla_read_vreg、isla_mask_from_low_bits、isla_vector_access_or_default | pack 的 0/1、read 的 0/1/2、后两项的 0 | expect_concrete_len 或唯一值，缺少具体值时经操作数重试 | 共用重试入口 |
| read_mem、read_mem_ifetch、read_mem_exclusive、platform_read_memt | 普通读的 3、带标签读的 2 | read_mem_byte_count 求唯一值，否则 SymbolicNatural 带闭区间重试；尚有越界候选时延后区域拒绝 | 同位置同符号重试上界 |
| read_mem_address、write_mem_address 及带标签入口 | 地址索引 2 或 1；需要划分区域时先确定访问长度 | 按完整访问区间拆地址；写操作还会从数据位宽推导字节数。普通 write_mem / exclusive / memt 从数据发出写入 | 只有符号字节数走唯一值/枚举 |
| integer_conversion_in_range | 0，可表示性 | i128 窄化先识别符号扩展，再遍历精确域，随后结构范围判定；不能证明时交给范围检查 | 直接查询有限域 |
| primop_util::length_bits | 位向量本身 | Bits 读取静态位宽、Symbolic 读取 SMT sort、MixedBits 累加各段宽度，返回 u32 | 无标量候选 |
| string_of_bits、decimal_string_of_bits、string_of_int、dec_str、hex_str、eq_anything | 字符串输入 0，或相等比较两侧的构造子标签 | 与长度消费者共用 fork_symbolic_value | 在同一推演臂可用 |
| smt/finite_domain | 目标符号 | 断言上界、单锚点投影、联合赋值依次求值，Known 有可达性依据、Bounded 覆盖所有可行值；无结构域返回 Unknown | prefix 缓存按符号、见证状态和延后模式区分，切换守卫清投影 |

