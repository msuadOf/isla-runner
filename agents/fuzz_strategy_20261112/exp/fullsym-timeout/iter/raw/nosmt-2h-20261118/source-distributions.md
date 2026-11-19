# 无 SMT 长测的位置分布

计数来自受测 IR 的文件表和原始日志。assumed_safe_checks 取每位置已见累计值的最大值；强制取消后没有最终摘要，故是下界。位置中的列号从日志原样保留。

## LOAD

### assumed_safe_checks

| Sail 位置 | 已见调用数下界 |
| --- | ---: |
| `sail-riscv/model/sys/mem.sail:184:10` | 615 |
| `sail-riscv/model/sys/mem.sail:184:20` | 615 |
| `sail-riscv/model/sys/mem.sail:86:18` | 127 |
| `sail-riscv/model/sys/vmem_utils.sail:138:21` | 54 |
| `sail-riscv/model/sys/vmem_utils.sail:87:31` | 32 |
| `sail-riscv/model/sys/vmem_utils.sail:141:28` | 27 |
| `sail-riscv/model/sys/vmem.sail:212:11` | 21 |
| `sail-riscv/model/sys/vmem_utils.sail:160:16` | 15 |
| `sail-riscv/model/sys/vmem_utils.sail:160:15` | 15 |
| `sail-riscv/model/sys/platform.sail:80:19` | 12 |
| `sail-riscv/model/sys/mem.sail:183:18` | 10 |
| `sail-riscv/model/sys/vmem_utils.sail:160:49` | 10 |
| `sail-riscv/model/sys/vmem_utils.sail:160:10` | 10 |
| `sail-riscv/model/sys/vmem_utils.sail:148:25` | 8 |
| `sail-riscv/model/sys/mem.sail:182:10` | 5 |
| `sail-riscv/model/sys/sys_control.sail:443:6` | 1 |
| `sail-riscv/model/sys/sys_control.sail:442:5` | 1 |
| `sail-riscv/model/sys/mem.sail:230:8` | 1 |
| `sail-riscv/model/sys/mem.sail:229:7` | 1 |
| `sail-riscv/model/sys/sys_control.sail:449:6` | 1 |
| `sail-riscv/model/sys/sys_control.sail:448:5` | 1 |
| `sail-riscv/model/sys/sys_control.sail:448:8` | 1 |
| `sail-riscv/model/sys/vmem_utils.sail:155:11` | 1 |

### 明确终止的无法继续路径

| 原因 | Sail 位置 | 路径日志条数 |
| --- | --- | ---: |
| `extension` | `sail-riscv/model/prelude/prelude.sail:90:29` | 3 |
| `read_mem` | `.worktree/runner-memory-enum/output/memory-enum-20261107/toolchain/sail-src/lib/concurrency_interface/read_write_v1.sail:182:20` | 1 |

### 执行错误日志

这些是路径执行错误行，不能与异常候选终态混为一类，也不能仅凭这类错误判定输入可达。

| 原因 | Sail 位置 | 行数 |
| --- | --- | ---: |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:299:16` | 164 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:296:17` | 154 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:295:17` | 134 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:265:14` | 119 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:262:15` | 114 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:261:15` | 112 |
| 无 SMT 无法继续：extension，位置SourceLoc { file: 14, line1: 90, char1: 29, line2: 90, char2: 51 } | `sail-riscv/model/prelude/prelude.sail:90:29` | 3 |
| 无 SMT 无法继续：read_mem，位置SourceLoc { file: 22, line1: 182, char1: 20, line2: 182, char2: 60 } | `.worktree/runner-memory-enum/output/memory-enum-20261107/toolchain/sail-src/lib/concurrency_interface/read_write_v1.sail:182:20` | 1 |

## STORE

### assumed_safe_checks

| Sail 位置 | 已见调用数下界 |
| --- | ---: |
| `sail-riscv/model/sys/mem.sail:184:10` | 391 |
| `sail-riscv/model/sys/mem.sail:184:20` | 391 |
| `sail-riscv/model/sys/mem.sail:86:18` | 72 |
| `sail-riscv/model/sys/vmem.sail:212:11` | 39 |
| `sail-riscv/model/sys/vmem_utils.sail:189:21` | 24 |
| `sail-riscv/model/sys/vmem_utils.sail:224:36` | 21 |
| `sail-riscv/model/sys/vmem_utils.sail:224:35` | 21 |
| `sail-riscv/model/sys/vmem_utils.sail:224:30` | 21 |
| `sail-riscv/model/sys/mem.sail:183:18` | 21 |
| `sail-riscv/model/sys/vmem_utils.sail:87:31` | 16 |
| `sail-riscv/model/sys/vmem_utils.sail:191:28` | 12 |
| `sail-riscv/model/sys/mem.sail:182:10` | 10 |
| `sail-riscv/model/sys/vmem.sail:108:7` | 5 |
| `sail-riscv/model/sys/vmem.sail:152:30` | 5 |
| `sail-riscv/model/sys/vmem.sail:148:30` | 5 |
| `sail-riscv/model/sys/vmem.sail:148:39` | 5 |
| `sail-riscv/model/sys/sys_control.sail:443:6` | 4 |
| `sail-riscv/model/sys/sys_control.sail:442:5` | 4 |
| `sail-riscv/model/sys/mem.sail:230:8` | 4 |
| `sail-riscv/model/sys/mem.sail:229:7` | 4 |
| `sail-riscv/model/sys/sys_control.sail:449:6` | 4 |
| `sail-riscv/model/sys/sys_control.sail:448:5` | 4 |
| `sail-riscv/model/sys/sys_control.sail:448:8` | 4 |
| `sail-riscv/model/sys/vmem.sail:294:15` | 3 |
| `sail-riscv/model/sys/vmem.sail:294:20` | 3 |
| `sail-riscv/model/sys/vmem.sail:294:25` | 3 |
| `sail-riscv/model/sys/vmem.sail:294:34` | 3 |
| `sail-riscv/model/sys/vmem.sail:294:41` | 3 |
| `sail-riscv/model/sys/vmem.sail:294:50` | 3 |
| `sail-riscv/model/sys/vmem.sail:303:13` | 3 |
| `sail-riscv/model/sys/vmem.sail:293:8` | 3 |
| `sail-riscv/model/sys/vmem.sail:293:11` | 3 |
| `sail-riscv/model/sys/vmem_utils.sail:227:17` | 1 |

### 明确终止的无法继续路径

| 原因 | Sail 位置 | 路径日志条数 |
| --- | --- | ---: |
| `subrange_internal` | `sail-riscv/model/sys/vmem_utils.sail:224:30` | 21 |

### 执行错误日志

这些是路径执行错误行，不能与异常候选终态混为一类，也不能仅凭这类错误判定输入可达。

| 原因 | Sail 位置 | 行数 |
| --- | --- | ---: |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:265:14` | 193 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:262:15` | 190 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:261:15` | 187 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:299:16` | 111 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:296:17` | 108 |
| Type error: No possible value for constructor | `sail-riscv/model/core/types.sail:295:17` | 102 |
| Type error: vector_subrange out of bounds | `sail-riscv/model/sys/vmem_utils.sail:224:30` | 38 |
| 无 SMT 无法继续：subrange_internal，位置SourceLoc { file: 75, line1: 224, char1: 30, line2: 224, char2: 88 } | `sail-riscv/model/sys/vmem_utils.sail:224:30` | 21 |
| Type error: bits_compare <=_u  | `sail-riscv/model/sys/platform.sail:130:25` | 1 |
| Type error: No possible value for constructor | `sail-riscv/model/sys/vmem_ptw.sail:56:22` | 1 |

