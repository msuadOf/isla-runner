# 配置影响的静态依据（当前只读调查）

## PMP

冻结IR `rv64d.ir:27872–27896` 的默认 count/usable/grain 为16/16/0；现配置改64/32/10。`zpmpCheck`（29346行起）在count=0时立即返回，否则按count逐项扫描，直接读取pmpcfg_n并优先返回第一个匹配。usable_count不限制这个循环。原程序 `region_merge.rs` 的默认预算8192，嵌套尝试共用remaining，分支、循环与提前返回组成长区域；预算拒绝会回退普通路径，因此已完成根预算失败成本是额外尝试的成本，而非架构要求必须支付的全部成本。

当前Sail `model/pmp/pmp_regs.sail:10–21` 允许count仅0/16/64，usable之上的条目注释为read-only-zero。读辅助与检查直接读数组；usable仅出现在写辅助的限制中。reset_pmp只清A/L，未初始化数组全体；solve-state不会先跑硬件复位。原程序 `src/isarch/exec.rs:1827` 的旧symbolic PMP注入钩子被注释，数组读取时自然建符号。这意味着本轮全符号域可能包含不可写条目非零、非法NA4等非可达前态；这应先核对平台/模型初态契约，不能仅凭注释断言正常复位执行存在语义错误，也不能擅自把循环上界换usable（需处理TOR前驱和只读条目）。

旧配置count0但未覆盖usable，实际默认16；这是沿用历史诊断输入，未执行启动validate_config。`pmp-old`精确恢复旧PMP组，不能称完整平台启动合法配置。后续若测条目规模，只用合法count16而不造count32。

## 非对齐/PMA

冻结IR `zcheck_misaligned:58823` 在平台禁止非对齐时提前返回对齐异常；开启后进入 `zsplit_misaligned`，按地址低位拆为自然对齐子访问，增加地址翻译、PMP、PMA和内存处理。`zvmem_read_addr:58894`、写路径59122在拆分后逐块调用下层检查；`pmpCheck`与`pmaCheck`由55031–55033的物理检查调用。与已合入新Sail的拆分前PMA策略不同，本轮旧IR可能使MMIO的misaligned字段很少被实际用到，冻结IR中sys_misaligned_allowed_within_exp=0、byte_by_byte=false，宽度>1的非对齐访问会拆到自然对齐块，更说明本轮字段策略的影响有限；仍不把它外推到新IR或所有访存类型。

原9b程序 `src/isarch/target/riscv/pma.rs:74–126`：RAM的misaligned缺省NoFault，MMIO缺省AlignmentFault。删除七个显式字段只改变六段MMIO的AccessFault→AlignmentFault，RAM行为不变；九段地图边界、R/W/X等保留。因此此变体测字段策略，不测地图复杂度。

## 其他差异与建议边界

现配置包含5条initial约束，不是6条：扩展掩码、I位、MPP、vtype/vl、vstart；misa/MXL、mstatus/SXL/UXL和特权级域另有限制，12个stateen显式符号化；身份/复位默认值6项。完整列表见config-diff.md，缺省与显式值不混同。

24个变化const_primops名称不在冻结IR，不能直接替换IR绑定；20个存在（含三个PMP let），见inputs/ir-binding-audit.json。这里只做词法绑定检查，不冒充完整可达性证明。部分removed callbacks在IR中原本就是return ()，get_config_print_instr原本return false；toolchain只影响汇编等外围，不应先于PMP/非对齐做逐项长试验。match_reservation相关LOAD/STORE是否调用仍需按路径判断，不从名字推断。

模型侧优先建议：明确PMP的合法运行态域（只读零、保留位、WARL和grain）；随后尝试保持最低条目优先级和完整/部分覆盖规则的纯数据计算与最终选择表达，减少循环内分支/提前返回造成的超长合并区域。非对齐保留拆分前检查所需异常优先级、PBMT及跨页访问顺序。以上均为建议，本轮不改源码，也不把关PMP或关非对齐当成生产优化。
