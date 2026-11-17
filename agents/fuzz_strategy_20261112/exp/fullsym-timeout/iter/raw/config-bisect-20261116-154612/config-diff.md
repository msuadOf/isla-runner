# 旧配置与现配置逐项差异

旧：fullsym-diag/inputs/fullsym.toml；现：isla/configs/riscv64_xiangshan_fullsym.toml。缺省与显式值分开记录；数组逐条完整展示。

共 70 个变化键（数组为一个键，其全部元素见下）。

## const_primops.csr_full_write_callback（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.get_config_print_instr（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.get_config_print_mem（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.get_config_print_platform（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.get_config_print_reg（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.get_config_rvfi（removed）

旧：
```json
"false"
```
现：
```json
"<absent>"
```

## const_primops.get_config_use_abi_names（removed）

旧：
```json
"false"
```
现：
```json
"<absent>"
```

## const_primops.match_reservation（changed）

旧：
```json
"true"
```
现：
```json
"undefined : %bool"
```

## const_primops.mem_exception_callback（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.mem_read_callback（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.mem_write_callback（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.pc_write_callback（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.plat_clint_base（changed）

旧：
```json
"0x0000000002000000"
```
现：
```json
"0x0000000038000000"
```

## const_primops.plat_clint_size（changed）

旧：
```json
"0x00000000000c0000"
```
现：
```json
"0x0000000000010000"
```

## const_primops.plat_enable_htif（removed）

旧：
```json
"false"
```
现：
```json
"<absent>"
```

## const_primops.plat_enable_misaligned_access（changed）

旧：
```json
false
```
现：
```json
true
```

## const_primops.plat_enable_pmp（changed）

旧：
```json
false
```
现：
```json
true
```

## const_primops.plat_get_16_random_bits（removed）

旧：
```json
"undefined : %bv16"
```
现：
```json
"<absent>"
```

## const_primops.plat_htif_tohost（removed）

旧：
```json
"0x0000000040001000"
```
现：
```json
"<absent>"
```

## const_primops.plat_insns_per_tick（removed）

旧：
```json
10
```
现：
```json
"<absent>"
```

## const_primops.plat_mtval_has_illegal_inst_bits（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.plat_ram_base（removed）

旧：
```json
"0x0000000080000000"
```
现：
```json
"<absent>"
```

## const_primops.plat_ram_size（removed）

旧：
```json
"0x0000000004000000"
```
现：
```json
"<absent>"
```

## const_primops.plat_rom_base（removed）

旧：
```json
"0x0000000000001000"
```
现：
```json
"<absent>"
```

## const_primops.plat_rom_size（removed）

旧：
```json
"0x0000000000000100"
```
现：
```json
"<absent>"
```

## const_primops.plat_term_write（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.print_instr（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.print_mem_access（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.print_platform（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.print_reg（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## const_primops.speculate_conditional（removed）

旧：
```json
"undefined : %bool"
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_bext（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_experimental_extensions（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_fdext（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_next（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_rvc（removed）

旧：
```json
true
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_vext（removed）

旧：
```json
true
```
现：
```json
"<absent>"
```

## const_primops.sys_enable_writable_fiom（changed）

旧：
```json
true
```
现：
```json
false
```

## const_primops.sys_enable_writable_misa（changed）

旧：
```json
true
```
现：
```json
false
```

## const_primops.sys_enable_zfinx（removed）

旧：
```json
false
```
现：
```json
"<absent>"
```

## const_primops.sys_pmp_count（changed）

旧：
```json
"0 : %i64"
```
现：
```json
"64 : %i64"
```

## const_primops.sys_pmp_grain（added）

旧：
```json
"<absent>"
```
现：
```json
"10 : %i64"
```

## const_primops.sys_pmp_usable_count（added）

旧：
```json
"<absent>"
```
现：
```json
"32 : %i64"
```

## const_primops.xreg_full_write_callback（removed）

旧：
```json
"()"
```
现：
```json
"<absent>"
```

## constraints（added）

旧：
```json
"<absent>"
```
现：
```json
{
  "initial": [
    "= (bvand misa.bits #x0000000003cbeed0) #x0000000000000000",
    "= ((_ extract 8 8) misa.bits) #b1",
    "or (= ((_ extract 12 11) mstatus.bits) #b00) (= ((_ extract 12 11) mstatus.bits) #b01) (= ((_ extract 12 11) mstatus.bits) #b11)",
    "or\n      (and (bvule vtype.bits #x00000000000000ff) (or\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000000) (bvule vl #x0000000000000010))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000001) (bvule vl #x0000000000000020))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000002) (bvule vl #x0000000000000040))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000003) (bvule vl #x0000000000000080))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000005) (bvule vl #x0000000000000002))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000006) (bvule vl #x0000000000000004))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000007) (bvule vl #x0000000000000008))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000008) (bvule vl #x0000000000000008))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000009) (bvule vl #x0000000000000010))\n        (and (= (bvand vtype.bits #x000000000000003f) #x000000000000000a) (bvule vl #x0000000000000020))\n        (and (= (bvand vtype.bits #x000000000000003f) #x000000000000000b) (bvule vl #x0000000000000040))\n        (and (= (bvand vtype.bits #x000000000000003f) #x000000000000000e) (bvule vl #x0000000000000002))\n        (and (= (bvand vtype.bits #x000000000000003f) #x000000000000000f) (bvule vl #x0000000000000004))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000010) (bvule vl #x0000000000000004))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000011) (bvule vl #x0000000000000008))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000012) (bvule vl #x0000000000000010))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000013) (bvule vl #x0000000000000020))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000017) (bvule vl #x0000000000000002))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000018) (bvule vl #x0000000000000002))\n        (and (= (bvand vtype.bits #x000000000000003f) #x0000000000000019) (bvule vl #x0000000000000004))\n        (and (= (bvand vtype.bits #x000000000000003f) #x000000000000001a) (bvule vl #x0000000000000008))\n        (and (= (bvand vtype.bits #x000000000000003f) #x000000000000001b) (bvule vl #x0000000000000010))))\n      (and (= vtype.bits #x8000000000000000) (= vl #x0000000000000000))",
    "bvule vstart #x000000000000007f"
  ]
}
```

## memory_regions（removed）

旧：
```json
[
  {
    "name": "clint_symbolic",
    "base": "0x2000000",
    "size": "0xc0000",
    "region_type": "symbolic"
  }
]
```
现：
```json
"<absent>"
```

## pma_regions（added）

旧：
```json
"<absent>"
```
现：
```json
[
  {
    "name": "xiangshan_0",
    "base": "0x0000000000000000",
    "size": "0x0000000010000000",
    "attr": "mmio",
    "executable": false,
    "misaligned": "access_fault"
  },
  {
    "name": "xiangshan_1",
    "base": "0x0000000010000000",
    "size": "0x0000000010000000",
    "attr": "mmio",
    "executable": true,
    "misaligned": "access_fault"
  },
  {
    "name": "xiangshan_2",
    "base": "0x0000000020000000",
    "size": "0x0000000018020000",
    "attr": "mmio",
    "executable": false,
    "misaligned": "access_fault"
  },
  {
    "name": "xiangshan_3",
    "base": "0x0000000038020000",
    "size": "0x0000000000001000",
    "attr": "mmio",
    "executable": true,
    "misaligned": "access_fault"
  },
  {
    "name": "xiangshan_4",
    "base": "0x0000000038021000",
    "size": "0x0000000000fe1000",
    "attr": "mmio",
    "executable": false,
    "misaligned": "access_fault"
  },
  {
    "name": "xiangshan_5",
    "base": "0x0000000039002000",
    "size": "0x0000000000ffe000",
    "attr": "hole"
  },
  {
    "name": "xiangshan_6",
    "base": "0x000000003a000000",
    "size": "0x0000000046000000",
    "attr": "mmio",
    "executable": false,
    "misaligned": "access_fault"
  },
  {
    "name": "xiangshan_7",
    "base": "0x0000000080000000",
    "size": "0x000007ff80000000",
    "attr": "ram",
    "misaligned": "no_fault"
  },
  {
    "name": "xiangshan_8",
    "base": "0x0000080000000000",
    "size": "0x0000f80000000000",
    "attr": "hole"
  }
]
```

## registers.defaults.marchid（added）

旧：
```json
"<absent>"
```
现：
```json
"0x0000000000000019"
```

## registers.defaults.mconfigptr（added）

旧：
```json
"<absent>"
```
现：
```json
"0x0000000000000000"
```

## registers.defaults.mhartid（added）

旧：
```json
"<absent>"
```
现：
```json
"0x0000000000000000"
```

## registers.defaults.mimpid（added）

旧：
```json
"<absent>"
```
现：
```json
"0x0000000000000000"
```

## registers.defaults.mvendorid（added）

旧：
```json
"<absent>"
```
现：
```json
"0x0000086f"
```

## registers.defaults.pc_reset_address（added）

旧：
```json
"<absent>"
```
现：
```json
"0x0000000010000000"
```

## symbolic_registers.cur_privilege（added）

旧：
```json
"<absent>"
```
现：
```json
{
  "allowed": [
    "Machine",
    "Supervisor",
    "User"
  ]
}
```

## symbolic_registers.hstateen0（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.hstateen1（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.hstateen2（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.hstateen3（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.misa（changed）

旧：
```json
"symbolic"
```
现：
```json
{
  "pin_mask": "0xfffffffffc000000",
  "pin_value": "0x8000000000000000"
}
```

## symbolic_registers.mstateen0（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.mstateen1（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.mstateen2（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.mstateen3（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.mstatus（added）

旧：
```json
"<absent>"
```
现：
```json
{
  "pin_mask": "0x0000000f00000000",
  "pin_value": "0x0000000a00000000"
}
```

## symbolic_registers.mtime（removed）

旧：
```json
"symbolic"
```
现：
```json
"<absent>"
```

## symbolic_registers.sstateen0（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.sstateen1（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.sstateen2（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## symbolic_registers.sstateen3（added）

旧：
```json
"<absent>"
```
现：
```json
"symbolic"
```

## toolchain（changed）

旧：
```json
[
  {
    "name": "macos-riscv64",
    "os": "macos",
    "arch": "aarch64",
    "assembler": "riscv64-elf-as",
    "objdump": "riscv64-elf-objdump",
    "nm": "riscv64-elf-nm",
    "linker": "riscv64-elf-ld"
  },
  {
    "name": "default",
    "assembler": "riscv64-linux-gnu-as -march=rv64imac",
    "objdump": "riscv64-linux-gnu-objdump",
    "linker": "riscv64-linux-gnu-ld",
    "nm": "riscv64-linux-gnu-nm"
  }
]
```
现：
```json
[
  {
    "name": "default",
    "assembler": "riscv64-linux-gnu-as -march=rv64imafdcv",
    "objdump": "riscv64-linux-gnu-objdump",
    "linker": "riscv64-linux-gnu-ld",
    "nm": "riscv64-linux-gnu-nm"
  }
]
```
