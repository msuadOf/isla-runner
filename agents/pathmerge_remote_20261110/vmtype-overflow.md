# 第71轮 VMTYPE 整数溢出诊断与修复范围

## 已核实

第71轮66条结果：24 finished、26外限超时、15取消、1真错误（VMTYPE）。15取消中13尚未启动，VMSBF_M和VLXSEGTYPE已启动但日志无独立错误。全停后的143不是VMTYPE原始程序退出码；错误在取消前已经输出。

同IR、同配置、官方Z3/default/T32，isarch-single-query-fp、isarch-native-default-shared-initial、isarch-round11均在约5秒复现Overflow；排除新查询分流、无用格式化删除为引入点。受控对照位于实测vmtype-overflow/*-controlled；早期同名目录含一次重复写入，仅保留历史，不作为对照依据。

GDB在check_integer_conversion的确定溢出返回处停住，来源为extensions/V/vext_mem_insts.sail 658:18–658:31，原语%i→%i64，调用栈execute→process_vm。IR把get_start_element()结果转为机器有符号64位循环起点；vstart为64位无符号且配置未限制高位，允许2^63及以上初值。Overflow自身不携带位置，因此日志显示0:0，并不证明模型源码缺位置。

## 修改前影响范围

模型中vstart只有两处写入：sys/sys_control.sail:424复位为0；extensions/V/vext_regs.sail:410–413的set_vstart取低vlen_exp位再零扩展，CSR写入口也经过此函数。当前IR的vlen_exp固定为7。因此模型可写初态完整范围是0..127；不额外要求vstart<vl或固定为0。修复放在RV64 ISA配置的initial约束，沿用现有通用寄存器约束机制，不在Isla加入寄存器名、clause分流或溢出fallback。保留转换溢出检查，IR／模型／regions.rs／Z3均不修改。

配置变化影响读取vstart的向量指令及CSRReg初态域。须先测试全部128个合法值保持可满足、128/2^63/全1非法，证明setter像集与约束域相同；并对代表向量／CSR旧样本进行成员检查。已经确认且样本前态不含vstart或均在合法范围的结果保留；发现不可达旧初态须独立列证，不能静默删样本或按哈希作废。

## 验证

已签收：VMTYPE在preston完整finished/645、103.107126645秒，summary errors／unfinished-paths均0。八项旧样本回归ADDIW、C_LD、JALR、C_FLW、FLI_S、VSETVLI、F_BIN_RM_TYPE_S、CSRReg，共53个旧具体行为全部接纳且后态一致；F32为finished/24，CSRReg为finished/847。未把8个CSR代表样本扩称为859全样本复验，既有完整证书保持原范围。

TDD缺域时真实失败，修复后三份配置各128个合法值SAT、全部>=128不可满足，unsigned→%i64转换成功。cargo fmt；库874单元／7忽略及全部集成／3文档通过，顶层234通过、仅原7项缺IR失败。完整命令、输出与重建来源在实测vmtype-overflow/；regression evidence为remote-round72b-vstart-domain-regression/results.jsonl与vmtype-overflow/acceptance.json。

可提交修改仅集成树configs/riscv64_difftest{,_fd,_vabs_v}.toml（初态域）、isla-lib/src/config.rs（新增域测试）、src/isarch/initial_constraints_tests.rs（旧域等价测试明确投影、不混入新增域）；运行配置副本同步。没有修改生产Rust逻辑。独立重编源码来自31a36d2f＋single-query-fp-split-source.patch及原查询模块，避免带入尚未部署的scalar-counter候选；build-source.json记录完整来源。

第73轮恢复普通45项，单列49待修，未回传大产物；实际启动与脱离证据见round73-launch-verification.json。
