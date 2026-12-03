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

## 人工对照 Sail 语义（2026-12-04）

把 DAG 定义展开成带寄存器名的表达式（`codex-out/view.py`，阅读用），对照受测 IR 对应的 Sail 源码逐条读。以下读过的部分**没有发现与源码不符**。

| 部分 | DAG 里读到的内容 |
| --- | --- |
| 访问拆分 | `(x1+0)` 对 8 取余为 0 时 1 份；否则每份 `1 << ctz(vaddr)` 字节，份数 `8 / 字节数` |
| 有效特权级 | `MPRV=1` 时按 `MPP` 解码为 User／Supervisor／Machine，否则 `cur_privilege` |
| 翻译模式 | Machine 或 `satp.MODE=0` 为 Bare，8 为 Sv39，其余为 Sv48（初态约束已限为 0、8、9） |
| 首级页表项地址 | `satp.PPN` 左移 12 位拼本级 VPN×8 |
| 页表项无效 | V=0；W=1 且 R=0；N、PBMT、RSW 非零且对应扩展或 `menvcfg.PBMTE` 未开；保留位非零 |
| 非叶与保留编码 | R=W=X=0 为非叶；非叶要求 N、PBMT、D、A、U 全零；N=1 与级别、PPN 低 4 位的限制 |
| 叶权限 | User 要求 U；Supervisor 允许非 U 页，或 `SUM` 下访问 U 页；读权限为 R，或 `MXR` 下的 X |
| 访问位 | Load 是否需要更新只看 A 位 |
| PMP | `pmpaddr` 读出时按 G=10 置 1 或清 0；OFF／TOR／NAPOT 解码；TOR 空区间条件；NAPOT 起止地址公式；匹配后 R 位与 M 态 |
| PMA | 9 个区域的起点和大小与配置逐个相同，范围判定形式与 `range_subset` 一致 |
| 非对齐区域策略 | PBMT=01 为对齐异常，10 为访问错误，否则取区域属性；Bare 下 PBMT 取 0 |
| CLINT | 基址 `0x38000000`，偏移 0、`0x4000`、`0x4004`、`0xbff8`、`0xbffc` |
| 异常地址 | 出错那一份的 `vaddr + 序号×字节数`：2 份为 +0／+4，4 份为 +0／2／4／6，8 份为 +0…+7，靠前的份优先 |
| 目的寄存器 | 返回非成功时 `x2` 保持前值；成功时取按份拼接后的 64 位数据 |

### 没有人工读的部分

- 超页未对齐的低位比较、超页物理地址拼接：展开后嵌套过深，只有抽样覆盖。
- TLB 命中路径和后续各份的重复译址。
- PMP 只读了守卫记录里保留下来的表项（第 0 项和末项），中间表项没有逐项读。
- PMP 与 PMA 同时报错时的优先级合并。
- 写 TLB 的后态。

## 复现

```bash
python3 tools/dag-audit/load_exit_cases.py <输出目录> --isarch <isarch> --ir <rv64d.ir> --config <load.toml>
python3 tools/dag-audit/audit.py evaluate <dag.json> <输出目录>/picked.jsonl checked.jsonl --manifest <缓存>/manifest.json --memory-array v0 --default-byte 0 --workers 8
PYTHONPATH=tools/dag-audit python3 tools/dag-audit/pte_classes.py pte_picked.jsonl <输出目录>/sv39_walk/ref/samples.jsonl
```

原始输出在工作树 `.worktree/runner-dagexits108-20261203/codex-out/`。
