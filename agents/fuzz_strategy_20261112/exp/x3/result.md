# X3 实验结果

## ① 一句话结论

**HPM 能读、两次读数可复现，但本次未证实它们能给守卫类目录增加类内信息；原要求的每类 8 个不同输入不足，仅完成 20 类 × 3 个输入的部分实验。**

## ② 做了什么

1. 完整读取 `../common.md` 和 `spec.md`，检查既有修改；实验脚本、报告和保留产物写在本目录；未操作当前仓库 `.worktree/`、未做 Git 写操作、未重编 emu／Isla。边界偏差见第五节。
2. 完成 HPM recon：源码和现有生成 RTL 均实现 mhpmcounter；选择 **mhpmcounter19..24** 的 load DTLB miss、store DTLB miss、LLPTW 接收请求、LLPTW 内存请求、PTW FSM 接收请求、三个 load unit 的 D-cache miss 之和。事件号依次为 **123、125、126、128、138、6+14+22**，后者以 ADD 组合。完整依据及其他 replay／重定向事件见 [recon](raw/recon.md) 和 [源码摘录](raw/recon-source.txt)。
3. 复制 `difftest-xiangshan/paging_replay.py`、`pipeline.py` 到本目录，新增 [probe.py](probe.py)。原回放使用 MPRV；MINH 看当前执行权限，设为 1 会连目标访问一起排除。因此改用真实 U/S 执行，保留输入的权限、数据页表和预期，只在独立根槽 index 2 增加取指映射。MINH(bit62)=1，SINH/UINH=0；mcyclecfg/minstretcfg 同样过滤 M 态。前后读 cycle、instret 和 hpmcounter19..24，预期异常后在 M 态读对应 machine CSR。原检查链继续核对目标结果、异常 cause/tval/PC 和全部初始化内存。
4. 用 [inventory.py](inventory.py) 扫描 step8 中 6 个 Sv39 硬件设置，仅选 `operator=A`，按完整 identity（scenario_config_id、path_signature、guard_vector）分组，并按前态寄存器和内存的实际内容去重。共 723 类：308 类有 1 个不同输入，251 类有 2 个，164 类有 3 个，**没有类达到 8 个**。按 identity 排序后选 LOAD、STORE 各前 10 类，每类 3 个；未另生成 mutant，未借其他形态凑数。来源与选择记录见 [inventory.log](raw/inventory.log)、[inventory.json](raw/inventory.json)、[selection.json](raw/selection.json)。
5. 完成 U/S 空载荷及 STORE 形式空载荷检查，再以最多 4 路 emu 跑 60 个输入、每输入两次；[campaign.py](campaign.py) 每完成一个输入更新 result.md。新增 [analyze.py](analyze.py)、[recon.py](recon.py)、[report.py](report.py) 生成统计、版本证据和本报告。未做可选私有 CSR 双档实验。

实际使用的版本：

- emu：`difftest-xiangshan/xiangshan/build/emu`，解析到同目录 `build/verilator-compile/emu`；XiangShan **a13efc8775abb093e23727772a562f0605380685**，源码状态干净；构建命令明确为 **MinimalConfig**。
- NEMU：`difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so`；ready-to-run 提交 **4cf9983569432035d41956c65e6a58724b5954be** 的版本说明记录 NEMU **513786c4c597dd628c6126144937372d6f7fc92e**、`riscv64-xs-ref_defconfig`。这是包内来源记录，未另编 NEMU。
- 输入：用户指定的历史备份 `isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/` 下 `output/fuzz-step8/evaluation/{off,on}/sv39-{load,store}-*-difftest/fuzz/` 的 `mutations.jsonl` 与对应 `difftest/input-*/case.json`。每个输入的完整来源路径在 selection.json；保留旧 Sail 期望和认证记录，用本次完整回放重新确认，未用哈希作为有效性门槛。
- 版本命令和输出见 [versions.json](raw/versions.json)，实际编译命令在每个 `raw/class-*/case.json`，实际 emu 命令在各 `run-*/result.json`。

关键命令（在本目录执行）：

```sh
python3 recon.py
python3 inventory.py > raw/inventory.log
PYTHONDONTWRITEBYTECODE=1 python3 campaign.py > raw/campaign.log 2>&1
python3 analyze.py > raw/analysis.log
python3 report.py
```

emu 每次实际使用 `-i <本目录 ELF> --diff <NEMU SO> --dump-commit-trace -b 0 -e 1000000 -C 50000`，墙钟上限 90 秒。计数取自 commit trace 中对应 CSR 读指令的真实写回值；不是根据运行耗时猜测。

## ③ 数据表

| 项目 | 样本／次数 | 耗时与结果 |
| --- | ---: | --- |
| U 态 LOAD 形式空载荷 | 2 次 | 6.666 秒；两次 GOODTRAP；差值 `[104, 10, 0, 0, 0, 0, 0, 0]` 一致 |
| S 态 LOAD 形式空载荷 | 2 次 | 46.470 秒；两次 GOODTRAP；差值 `[104, 10, 0, 0, 0, 0, 0, 0]` 一致 |
| U 态 STORE 形式空载荷 | 2 次 | 7.382 秒；两次 GOODTRAP；差值 `[104, 9, 0, 0, 0, 0, 0, 0]` 一致 |
| 主批次 | 20 类、60 输入、120 次 | 墙钟 308.403 秒，emu 进程耗时合计 1187.789 秒 |
| Sail 期望／DUT／NEMU 回放一致 | 114/120 次（95.00%） | 57/60 输入两次均通过；3 输入两次均失败 |
| 相同输入两次绝对前后读数逐位相同 | 57/57（100%） | 仅统计回放通过且读数完整的输入 |
| 相同输入两次差值逐位相同 | 57/57（100%） | 57 个输入，8 维向量全相同 |
| 类内出现不同精确计数向量 | 1/20 类 | 只有 mcycle 出现 133 与 134；HPM 为 0/20 类 |
| 类内出现不同对数桶向量 | 0/20 类 | 桶定义为 floor(log2(差值+1)) |
| emu 总启动数 | 126 | 主批次 120 + 空载荷 6；并发 ≤4，未启动求解器 |
| 可选私有 CSR 双档 | 0 | 未测 |

向量顺序固定为 `[mcycle,minstret,ld_dtlb_miss,st_dtlb_miss,llptw_in,llptw_mem,ptw_fsm_in,ld_dcache_miss]`。空载荷中的 104 cycle 是读 CSR 序列的固定开销；LOAD 形式额外保存目标寄存器，instret 基线为 10，STORE 形式为 9。下表报告原始差值，未为了扩大差异调整阈值或减去不同基线。

“类内方差”是每类 3 个输入的总体方差的平均值；“类间方差”是各类均值的总体方差，仅使用 **17 个具有 3 个有效输入的类**。非零比例使用所有 **57 个有效输入** 的第 1 次结果；第 2 次仅用于可复现性检查。精确计数与对数桶同时报告，定义见 [analysis.json](raw/analysis.json)。

| 计数 | 非零输入／57 | 比例 | 最小–最大 | 类内方差 | 类间方差 |
| --- | ---: | ---: | ---: | ---: | ---: |
| mcycle | 57 | 100.00% | 133–168 | 0.013072 | 267.318724 |
| minstret | 57 | 100.00% | 7–10 | 0.000000 | 1.619377 |
| ld_dtlb_miss | 29 | 50.88% | 0–1 | 0.000000 | 0.249135 |
| st_dtlb_miss | 28 | 49.12% | 0–10 | 0.000000 | 21.280277 |
| llptw_in | 0 | 0.00% | 0–0 | 0.000000 | 0.000000 |
| llptw_mem | 0 | 0.00% | 0–0 | 0.000000 | 0.000000 |
| ptw_fsm_in | 57 | 100.00% | 1–1 | 0.000000 | 0.000000 |
| ld_dcache_miss | 29 | 50.88% | 0–1 | 0.000000 | 0.249135 |

计数器能区分部分已有类（如 LOAD/STORE、正常返回／异常），类间差异明显大于类内差异；这不能代替证明“同类内出现了新的 DUT 行为”。

## ④ 例子

1. **唯一的类内精确计数差异，尚不能归因于数据取值本身。** `class-01`，`off/sv39-load-42-difftest` 的 input-000263 与 `on/sv39-load-1-difftest` 的 input-000263 属于相同完整 identity。输入指令都是 `ld x2,0(x1)`，x1=`0x20000000`，根 PTE 都为 `0x2000005b`。数据分别是 `0xe900000000000000` 和 `0xfe`，Sail 期望读回相应值；两者实际两次均 GOODTRAP。计数分别为 `[133,10,1,0,0,0,1,1]` 和 `[134,10,1,0,0,0,1,1]`。但载荷 PC 分别为 `0x8000021c`、`0x80000218`：初始化常量展开长度不同，代码位置也变了。所有 HPM 值及对数桶仍相同，不能把 1 cycle 解释为新覆盖。见 [例子与来源](raw/analysis.json) 和 `raw/class-01-value-{0,1}/`。
2. **同类换 PTE 数值，计数不变。** `class-00` 的前两个输入来自 off/42 与 on/1 的 LOAD input-000450，根 PTE 分别是 `0x130000009b`、`0x39b`，指令和 VA 相同。Sail 均期望 load page fault（cause=13、tval=`0x20000000`、x2 保持 0）；实际均按此退出且内存检查通过，差值两次都是 `[133,7,1,0,0,0,1,1]`。完整输入见 `raw/class-00-value-{0,1}/case.json`。
3. **失败样本未混入信号统计。** `class-07-value-0`，off/42 的 LOAD input-000458，根 PTE=`0x000e00000000008b`，Sail/NEMU 预期 cause=13，DUT 实际 cause=5，两次均 DiffTest ABORT，未取得完整计数。备份中的原回放已记录同一原因 `xs_leaf_ppn_af_over_permission_pf`。两个 STORE 失败也对应旧记录，Sail/NEMU cause=15、DUT cause=7；见 [逐例核对](raw/failures-audit.json)。

只找到 1 类精确计数不同的例子，找不到 3 类；没有编造额外例子来满足数量。

## ⑤ 失败／未测／风险

- **原规模未完成**：现有已扫描硬件样本每类最多 3 个；20×8×2 未测。选中的 60 输入有 3 个未通过，不能称为全部样本有效或全 PASS；其余 17 类各有 3 个有效输入，3 类各有 2 个。
- 6 次失败来自 3 个已知 PPN 异常优先级分歧；无完整读数，不算“信号为零”。当前回放链重新核对了 57 个输入，未另运行 `--check-samples`／judge，也不从旧证书直接推断本次通过。
- 选择按 identity 字典序取前 10 类／访问类型，未做随机或均衡抽样。60 个输入的 decoded leaf_level 为 2 的有 42 个、为 1 的有 15 个、无叶项的有 3 个；没有 level 0 的 4KiB 叶页，LLPTW 两事件全零不能推广为事件无效。
- 读 CSR 本身有固定开销，空载荷只能证明该基线下没有事件噪声。HPM 导出有多级延迟，MINH 在 trap 时会关闭计数，临近 trap 才到达的事件可能被截掉；窗口也可能包含取指、推测执行等影响。未做延迟校准。
- 初始化用 `li` 展开，代码位置会随取值变化；唯一的 1 cycle 类内差异存在这个混杂因素。未做固定载荷地址的因果对照，不能声称已发现类目录遗漏的硬件行为。
- 私有 CSR 双档的“写入不 trap”、读数变化、新不一致均未测。只记录源码候选，没有写相关 CSR；没有改动可能改变架构异常语义的位。
- 边界偏差：recon 时误执行了一次对备份内 `replay-p0/difftest-xiangshan/` 的只读目录列举；该目录超出 common.md 指定的备份只读例外，未读取其中代码或样本、未写入。前期 GCC 调用继承的 TMPDIR 指向用户主目录下 `.claude/tmp`，未显式覆盖，可能曾在那里产生瞬时文件，无法保证这一部分也符合“唯一可写目录”；现已将 probe.py 的 TMPDIR 固定到 `raw/tmp/`。以上均未作为实验来源或结论依据。
- 初次空载荷运行已 GOODTRAP，但日志分类函数默认要求传 ELF 哈希参数，曾被误标 other-failure；随后仅在本目录副本移除这个身份门槛，按完整退出地址、DiffTest 和内存检查重新分类，保留原日志。旧 case 缺少 instruction 字段，最小兼容是从构造子提取并只接受 `ld/sd x2,0(x1)`；60 个实际 payload 编码均已与输入核对，见 [instruction-audit.json](raw/instruction-audit.json)。

## ⑥ 对相关点子的判断

**可复现的廉价探针：有用。** 不重编现有 emu 就能取得这些计数，57 个有效输入的绝对读数与差值均两次一致；可以作为下一轮实验的现成探针。

**这些信号对类目录有没有额外信息量：本次未证实。** 所选 6 个 HPM 事件在同一守卫类内没有产生新计数向量；唯一的 cycle 差异只有 1，且同时改变了代码位置，对数桶也相同。当前证据不支持据此给 corpus 增加覆盖维度；对更丰富页型、固定载荷地址及每类 ≥8 个输入的情形仍属证据不足。
