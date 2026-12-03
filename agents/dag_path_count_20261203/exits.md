# Load DAG 出口核对（2026-12-04）

## 结论

**按 sail-riscv 的出口原因逐项构造前态，74 条抽样在合并 DAG 上全部与不合并实跑一致。** 终态种类与 Sail 一致。这是抽样核对，不是对全部前态的覆盖证明。

## 受测对象

- 完整 Load（`ld`，`0x0000b103`）DAG：isarch 优化候选 `01690e52`（已合入 `3ca9ae07`）的冻结 LOAD 缓存，`complete`，2,903 条守卫记录。
- 参照：同一二进制、IR、基础配置上关闭路径合并的实跑。
- 求值：`tools/dag-audit` 的 Python 求值器，不经 Isla 或 Z3。参照未读的 `mip`、`mtime` 补零并要求后态不变；内存数组缺省字节取 0。

## 终态种类

`Retire_Success`；`Memory_Exception`，异常为 `E_Load_Access_Fault`、`E_Load_Addr_Align`、`E_Load_Page_Fault`。DAG 只有 1 条合并路径。

DAG 里相同的异常值会合并，不能按 Sail 的构造位置逐一对应：[exits.py](../../tools/dag-audit/exits.py) 只能列出常量进入选择的少数几处。所以逐项对应用下面的限定前态完成。

## 按原因的限定前态（33 条）

[load_exit_cases.py](../../tools/dag-audit/load_exit_cases.py) 的 14 组，不合并实跑的终态种类与按源码手写的预期全部一致；抽取样本在 DAG 上全部 match。另加 Sv48 页表一组。

| 用例 | 终态 | Sail 位置 |
| --- | --- | --- |
| ram_aligned、ram_misaligned、clint_mtime、pmp_s_allow | 成功 | RAM、拆 8 次、CLINT、PMP 放行 |
| clint_unmapped | 访问错误 | `clint_load` 未映射 |
| pma_hole、pma_no_region | 访问错误 | `pmaCheck` 不可读／无区域 |
| mmio_misaligned | 访问错误 | 非对齐区域策略 AccessFault |
| pmp_locked_deny、pmp_s_no_match | 访问错误 | `pmpCheck` 锁定表项拒绝／无匹配 |
| page_table_in_hole | 访问错误 | 读页表项失败 |
| va_noncanonical | 页错误 | `PTW_Invalid_Addr` |
| sv39_walk | 成功、访问错误、页错误 | `pt_walk` |
| sv39_walk_misaligned_pbmt | 以上三种和地址非对齐 | PBMT=NC 的非对齐检查 |

## 页表分支分层（41 条）

[pte_classes.py](../../tools/dag-audit/pte_classes.py) 只按样本里的页表项字节判定走到哪个分支。Sv39 7,818 条、Sv48 9,023 条参照样本与该判定零矛盾。每个分支、每种终态抽 2 条上 DAG，41 条全部 match。覆盖到的分支：V=0、W=1 且 R=0、保留位非零、非叶保留编码、超页未对齐、S 态访问 U 页、A 位需更新、扩展位非零、翻译成功。

## 没覆盖

- 页表分支“0 级仍是非叶”“权限：不可读”未在参照样本中出现（参照运行有限时）。
- TLB 命中路径、U 态、SUM／MXR、MPRV 组合没有单独构造。
- PMP 部分匹配：4 KiB 粒度下对齐子访问推理上不可达，未验证。
- `pmaCheck` 区域 AlignmentFault（冻结配置没有这类区域）、`check_misaligned`、`Ext_DataAddr_Check_Failure` 在该配置下不可达。
- Store 未核对。

## 形状

访存事件：数据读 1×8B、2×4B、4×2B、8×1B，与 `split_misaligned` 的四种拆分一致；另有 48 次 8 字节页表项读。每条抽样的活动访存足迹与参照一致。后态只有 `tlb`、`x2` 会变化。守卫记录以 `pmpCheck`（1,477）最多；记录存在已知的循环压缩缺失，不能据记录数推断分支数。

## 复现

```bash
python3 tools/dag-audit/load_exit_cases.py <输出目录> --isarch <isarch> --ir <rv64d.ir> --config <load.toml>
python3 tools/dag-audit/audit.py evaluate <dag.json> <输出目录>/picked.jsonl checked.jsonl --manifest <缓存>/manifest.json --memory-array v0 --default-byte 0 --workers 8
PYTHONPATH=tools/dag-audit python3 tools/dag-audit/pte_classes.py pte_picked.jsonl <输出目录>/sv39_walk/ref/samples.jsonl
```

原始输出在工作树 `.worktree/runner-dagexits108-20261203/codex-out/`。
