# 配置审计

`fullsym.toml` 无 instruction-bits／prestate／execution-limits，无 `[constraints]`、pin_mask 或 allowed；LOAD 的机器字受原 encdec 限定在该 clause 的可编码域，字段不固定。`mstatus` 和全部五个 Privilege 枚举由 target 原 reg_list 符号化。

- `satp` 显式无位约束符号化，包括 MODE/ASID/根PPN。
- `pmpcfg_n/pmpaddr_n` 无默认值；IR 声明分别为64项vector，首次读取经原惰性寄存器符号化。实际遍历项数服从当前 IR 的 `sys_pmp_count` let，不改它。
- `misa/menvcfg/senvcfg/mseccfg/mcountinhibit/mcyclecfg/minstretcfg/mtime/mtimecmp/stimecmp` 显式符号化，避免 IR 初始值静默固定运行态。
- CLINT 初始内存：`MemoryBuilder::build` 默认 `add_zero_region`。本配置 `clint_enabled=false` 只取消这次全零注入，再以 `[[memory_regions]]` 在同址0x2000000、大小0xc0000创建 symbolic 区域。`clint_enabled` 仅在 config 与 MemoryBuilder 装配中使用，不影响 Sail 地址译码／设备分支。没有 excluded 或 concrete 区域；数组其余地址仍按原默认符号化。
- 保留四个 `__isla_*` 数据表示选择；它们选择vector寄存器表示／已有原语，并非架构输入的钉值。目标 XLEN=64、VLEN=128、模型扩展能力、平台常量、PMA地图仍以既有IR与静态平台配置为准；不声称平台参数也全符号。

`ecfg.toml` 保持原 pathid-free-x1 文件原文，对照命令固定原LOAD字0x0000b103。该场景保留fixed satp/mstatus/PMP、S态和excluded区域；只作历史成本对照，不作全符号验收。

真实初态与缓存语义仍需完成路径和模型证据；不能只由文本审计写PASS。特别是全mstatus位和五种Privilege枚举允许当前模型显式拒绝的保留状态，应先记录原始异常，不能偷偷加回合法域约束。
