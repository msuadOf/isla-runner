步骤3先取证再决定通用优化；步骤4实现纯exclusive prefix count。步骤5的MVVCOMPRESS不实施。

## 基线与范围

继续使用 `.worktree/primop-20261112/`，模型起点d91d5ca3，Isla继承已验收步骤0–2及round9源码。旧二进制isarch-primop和primop-ir-20261112-r2保持；新产物使用新名称。根子模块、集成冻结树、主STOP／progress／remote_driver保持不动。

## 步骤

1. 用步骤0–2候选逐项独立测VAESDF/DM/EF/EM、VSM4K_VI、ZVKSM4RTYPE、VAESKF1_VI。default/T32、默认SMT、外限7200秒，保留32GiB／20GiB可用内存／OOM保护。后续任何新isarch实验仅在远端启动，4090 priority=100优先，忙时preston；两者忙则等待。节点owner先只读核对，本机仅编译、Rust标准单测和IR生成。
2. 记录完整退出状态、路径／用例、RSS、SMT超时及源码位置；在有界调试栈中区分查表、循环、GF或求解／公式构造。成功SMT慢调用需补足通用诊断，不能以整项耗时代替单查询。
3. 依据实际证据选择通用查表编码；表数据保留模型，不在Isla注册密码指令名。若采用lookup_bits，先做通用小表穷举、边界和符号等价，再核对模型三张256表和32项CK。
4. prefix_popcount使用共享窄前缀，p_0=0、p_(i+1)=p_i+bit(q_i)。模型令q=mask & vs2，只在活动位置写p_i的SEW位结果；其余旧值、非法检查和写回仍在模型。普通构建保留旧算法。
5. 先写测试及红灯，再实现；证明小N穷举、实际N／SEW逐元素UNSAT、窄化与旧整数计数的前缀不变量，覆盖零长度、全0/全1、输出截断和inactive保留。
6. 模型形成本地新提交，普通严格检查、全新目录严格IR、真实extern调用、Rust检查及新文件名release二进制。新版本逐条整clause及限定旧回归，单独报告未完成与资源取消。

证据写 `.worktree/primop-run-20261112/step34/`；常驻terra每300秒只读复核，结论追加父目录monitor.log。结果只向primitive-impl-results.md追加步骤3–4小节，并同步T1摘要。初始待决问题为查表与循环各自的实际成本，不预设查表原语一定解除超时。
