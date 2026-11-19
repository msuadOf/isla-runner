# 构造子现场与控制流核对

首份真实LOAD值：`SymbolicCtor(v9607, {E_Load_Addr_Align: Unit, E_Load_Access_Fault: Unit})`，标签表达式为`#x000008d0`。最终冻结程序重新捕获并记录名字编号：2256=`E_Load_Access_Fault`，2257=`E_Load_Addr_Align`，2250=`E_Extension`。所以这份现场实际标签是`E_Load_Access_Fault`，不是Extension，且没有Extension载荷。两份标签记录来自同一IR，新的编号只补来源说明，不作为有效性门槛。

真实IR的`exceptionType_to_str` pc13是 `jump ze is zE_Load_Access_Fault goto 16`，pc14返回`load-access-fault`，pc15跳到出口81；pc79才是`ze as zE_Extension`，对应Sail `core/types.sail:299:16`。`Kind`表达式的IR语义是“不等于此构造子”。实际标签已是Load_Access_Fault，所以跳到16的条件为false；无SMT仍推演该分支并一路到79，取不存在的Extension载荷出错。最终Extension臂没有单独的标签检查，靠前面各项match的排除隐含选中；不能把它描述成已显式assert(tag=Extension)。

`exceptionType_bits_forwards`同样在pc13/14判断Load_Access_Fault，返回0b000101；pc79尝试Extension载荷，对应`core/types.sail:265:14`。Sail源码236–240、262–265、270–274、296–299与IR对应。

普通模式对相同保存点的全部原断言、缓冲断言及完整活动守卫离线查询，首批16/16 UNSAT；导出文件直接含恒假守卫。最小单元测试以符号if产生A/B，再进入C匹配臂，普通分支查询UNSAT、defer解包复现原Type错误。区域差分测试进一步验证开启候选后完整输入覆盖与返回关系不变。

两个统计口径不能混用：`MERGE_STATS.failure_reasons.incompatible_state`含父区域传播；`merge_value_summary.total`为最深叶原因，`propagated`另列。`ctor_unpack_failure`是每次解包失败现场，还包括普通执行，不能直接除以前述传播计数。短测关闭侧LOAD最深704个均在这两个pc79（144/560）；开启侧481个最深原因已转为`exceptionType_to_str` pc64的具体字符串不支持合并。

最终回放扩为80/80 UNSAT，覆盖Sail 261/262/265/295/296/299六个位置；5分钟关闭侧LOAD最深1488/1504（98.94%）、STORE1308/1308（100%）为pc79缺失构造子载荷。以上是错误分类比例，只有导出的80份做了逐例普通SMT确认。最终代码另补记录时冻结守卫；性能保持原冻结v1，不移署v2。
