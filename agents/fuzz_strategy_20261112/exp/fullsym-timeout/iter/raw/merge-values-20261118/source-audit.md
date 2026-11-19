# 消费者核对

结论：不能把全部字符串丢成占位。冻结 IR 中有日志路径，也有 internal_error 路径；I64 是有控制意义的计数值。采用保存两臂值与守卫的通用表示。

历史数据仅指 ctor-unpack v1 五分钟现场，不代表当前未修改基线，也不转署其最终v2。

| 样本集合 | String | I64 | 其它 concrete_required |
| --- | ---: | ---: | ---: |
| LOAD 开启侧 | 771（99.36%） | 5（0.64%） | 0 |
| STORE 开启侧 | 689（99.57%） | 3（0.43%） | 0 |
| 两开启侧合计 | 1460（99.46%） | 8（0.54%） | 0 |
| LOAD 关闭侧 | 0 | 6 | 0 |
| STORE 关闭侧 | 0 | 0 | 0 |

开启侧叶总数分别781/694，其中其余5项为宽度不一致、2项为其它execute_arm错误；不能算成具体值失败。全部四次快照共1474次concrete_required，三个位置，见 historical-causes.json。

- exceptionType_to_str@64，$0，String/String。pc65给出virtual-instruction，后续匹配路径包括software-breakpoint/hardware-breakpoint，pc81把$0复制到return。Sail core/types.sail:269–300，尤其291、295、296。历史聚合没有保留两臂字符串的实际字面量；这些是静态IR可验证候选，不能当作逐次现场实值。
- 返回值调用方至少三处：trapCause_to_str（core/types.sail:331）经concat_str继续作为返回值，再由sys/sys_control.sail:184–186拼接传print_log；日志格式串（sys/sys_control.sail:248）经concat_str传print_log；sys/mem.sail:162构造Invalid exception后传internal_error，影响异常信息。调用图上的这些消费者并非历史771/689项各自的调用关联，不能给日志/错误各自占比。print本身在primop.rs为无输出Unit实现，但不能据此删除经过其它函数的值。
- vmem_read_addr@222，$35，I64/I64；pc83初始化，pc91读取，pc229更新计数，pc234之后回到循环；Sail sys/vmem.sail:146–170（特别165–170）。vmem_write_addr@251，$19，pc44初始化，pc54读取，pc258更新计数，pc263之后回到循环；Sail sys/vmem.sail:215–239（特别234–239）。消费者有机器整数/普通整数转换、加法、等值比较、循环分支及之后的宽度/下标运算；不是纯诊断。实际两个整数没有被历史summary保存。可由IR构造的例子是升序时当前计数为0、步长为1：结束臂保留0，递进臂变成1；这不是采样到的现场二元组。升序初值0和步长1、降序初值n−1和步长−1来自misaligned_order（sys/vmem.sail:102–106）。后续用乘法计算字节偏移并加到虚地址，再进translateAddr，因而可间接改变内存和返回；不能归为死槽。静态赋值表达式在ir-consumers.json保留。

拒绝来源：primop_util::merge_val_inner对String/I64不同具体值报IncompatibleMerge；merge_states把它变为IncompatibleState；merge_diagnostics::classify_difference标concrete_required。I128仅帧局部已有例外走128位ITE，不能扩展为任意I64长度也可符号化。

读取的是冻结rv64d.ir内嵌Sail定位；当前sail-riscv checkout行号可能已移动，以上按受测IR版本解释。
