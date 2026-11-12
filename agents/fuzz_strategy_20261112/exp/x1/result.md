# X1 第二轮：真实 Sv39 mutant 多槽批跑

## ① 一句话结论

**64 个真实三方 agree mutant 全部复验一致；k=16 相对对应单例耗时之和快 3.03×，157 次批跑槽执行未观察到假阳性，但没有达到参考 15×，也未完成 100 个不同样本的验收。**

## ② 做了什么

实验日期：2026-11-12。本轮只写 X1 目录，只读使用 [common.md](../common.md) 明确许可的历史备份快照。没有修改当前 `.worktree/`、生产代码或其他实验，没有 Git 写操作，没有重编 Isla/emu。上一轮报告见 [result-attempt1.md](raw/result-attempt1.md)，三个脚本及计划、状态的旧版保留为 `raw/attempt1-*`。

步骤1：读共同规则、spec、既有回放链和历史 `step8_evaluate.py`、`paging_worker.py`。历史 `result.json` 的 `agree` 要求 ELF 比较通过，并且 `isla_consistent_side=both`；没有把规则过滤的不一致算成 agree。

步骤2：从快照中的以下组各选 8 个 mutant（正常4、页异常4）：step8 的 `evaluation/on/sv39-{load,store}-{1,42}-difftest`、`evaluation/off/sv39-{load,store}-42-difftest`，以及 step7 的 `initial-1/sv39-{load,store}-1-difftest`。前六组各500条记录，后两组各1000条。使用每组的 `fuzz/mutations.jsonl` 与 `fuzz/difftest/input-*/{case,result}.json` 对应样本编号，核对历史三方结果。按前态语义去重，得到64个不同输入。

来源、原编号、变异操作和本轮编号见 [manifest.json](raw/attempt2/raw/manifest.json)；[input-inventory.json](raw/attempt2/raw/input-inventory.json) 记录候选规模。选中样本各自的原址 case、隔离后 case、历史结果、变异记录保存在 `raw/attempt2/raw/inputs/sample-NN/`。脚本中的 `SNAPSHOT` 指向共同规则许可的快照根目录；清单内的来源路径以该根目录为基准。

步骤3：原址单例全部重新生成 ELF 并运行 emu+NEMU，64/64 到达精确成功出口，与历史期望一致。没有改写原指令、结果期望或失败结果。随后比较隔离后批跑与这些原址单例。

槽间隔离采用每个样本固定的 1 GiB 整数倍物理地址平移，范围仍在可回放 RAM。更新 SATP 根地址、实际通向下一张页表的指针、成功叶映射的 PPN，以及初始化/检查地址；保留 VA、指令、数据、权限位、对齐位及结果期望。终止页异常的 PTE 位值不变。64槽实际使用的152个4KiB页互不共享；这里指本次单指令实际触达及初始化的物理页，并非所有叶映射覆盖区间。

共检查120个PTE读取字（960字节）、16个成功STORE的128个写字节。64槽两两2016对均无共享物理页、无任一方向的跨槽 STORE/PTE 字节交叉，见 [isolation.json](raw/attempt2/raw/isolation.json)。从实际初始化字值重新计算 PTE 访问链和成功数据物理地址，64/64通过，见 [layout-audit.json](raw/attempt2/raw/layout-audit.json)。

步骤4：交错运行 k=1/2/4/8/16，各三次。三轮样本起点为0/21/42；k≥4时每批同时包含正常LOAD、正常STORE、异常LOAD、异常STORE。另运行4个k16批次，覆盖全部64例并采集退休记录。

步骤5：补采64个原址单例退休记录，与批跑直接比较 cause、mtval、原始mepc和LOAD rd。异常mepc必须指向各自ELF的payload；正常路径mepc为0。每槽同时检查完整内存后态。四项错误期望对照分别改第1槽的cause、mtval、rd或一个真实内存字，核对对应失败出口；另测三次立即退出控制。

复用并修改的脚本：`batch_replay.py` 接入真实case、构造子译码、物理地址隔离与累计启动上限；`audit.py` 支持正常完成、LOAD rd、真实内存检查及64例对照；`analyze.py` 汇总本轮计时与一致性。`paging_replay.py`、`pipeline.py` 继续使用上一轮本目录副本，没有修改原仓库脚本。

实际命令均在本 X1 目录执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B batch_replay.py prepare --output raw/attempt2
PYTHONDONTWRITEBYTECODE=1 python3 -B batch_replay.py baseline --output raw/attempt2
PYTHONDONTWRITEBYTECODE=1 python3 -B batch_replay.py batch --output raw/attempt2
PYTHONDONTWRITEBYTECODE=1 python3 -B batch_replay.py summary --output raw/attempt2
PYTHONDONTWRITEBYTECODE=1 python3 -B batch_replay.py coverage --output raw/attempt2
PYTHONDONTWRITEBYTECODE=1 python3 -B audit.py --output raw/attempt2
PYTHONDONTWRITEBYTECODE=1 python3 -B analyze.py --output raw/attempt2
```

完整驱动输出见 `raw/attempt2/*-driver*.log`。准备阶段实际执行两次，第二次修复筛选器对同页候选的处理；首次审计遇到日志尾部缺记录，修正取证口径后再执行，复用已成功的首个trace，没有重跑该emu。两次失败记录均保留。复跑应换一个新的 X1 内输出目录；累计启动保护会计入已有各轮，不能直接重复覆盖本轮证据。

每次emu完整命令和工作目录见 [launches.jsonl](raw/attempt2/raw/launches.jsonl)。统一 `emu -i ELF --diff NEMU -C 200000`，外层超时60秒；trace另加 `--dump-commit-trace -b 0 -e 200000`。串行执行，所有子进程已等待退出，没有超时或自动重试。**墙钟从启动emu子进程到退出，不含GCC构建和Python准备；加速分子为对应单例耗时相加的服务时间，未另测整个驱动的端到端耗时。**

| 对象 | 实际版本/来源 |
| --- | --- |
| emu | `difftest-xiangshan/xiangshan/build/emu` → `build/verilator-compile/emu` |
| XiangShan源码 | `a13efc8775abb093e23727772a562f0605380685`，源码工作树干净；运行日志也记录该版本 |
| NEMU库 | `difftest-xiangshan/xiangshan/ready-to-run/riscv64-nemu-interpreter-so` |
| ready-to-run | `4cf9983569432035d41956c65e6a58724b5954be` |
| NEMU源码版本 | 库更新提交记载 `513786c4c597dd628c6126144937372d6f7fc92e`，`riscv64-xs-ref_defconfig`；见上一轮保留的 [nemu-version.txt](raw/nemu-version.txt) |
| GCC | `riscv64-unknown-elf-gcc (14.2.0+19) 14.2.0` |
| 输入 | 上述step8/7真实mutant，历史认证/三方结果留存，本轮用现有emu+NEMU回放链重新确认；不以哈希判断有效性 |

本轮版本与完成记录见 [provenance.json](raw/attempt2/raw/provenance.json)、[completion.json](raw/attempt2/raw/completion.json)。

## ③ 数据表

| 样本类别 | 不同mutant数 | 原址单例一致 | k16逐槽一致 |
| --- | ---: | ---: | ---: |
| LOAD正常完成 | 16 | 16/16 | 16/16 |
| LOAD页异常 | 16 | 16/16 | 16/16 |
| STORE正常完成 | 16 | 16/16 | 16/16 |
| STORE页异常 | 16 | 16/16 | 16/16 |
| 合计 | **64** | **64/64** | **64/64** |

全部样本访问真实页表：PTE深度1/2/3分别为24/24/16例。32个成功映射中，4KiB/64KiB NAPOT/2MiB/1GiB分别为6/2/16/8例；User/Supervisor前态分别44/20例，均通过MPRV入口模拟数据访问权限。

计时数据来自 [analysis.json](raw/attempt2/raw/analysis.json)、[baseline-enriched.json](raw/attempt2/raw/baseline-enriched.json)、[batch-enriched.json](raw/attempt2/raw/batch-enriched.json)。

| k | 三次墙钟秒 | 中位秒/ELF | 秒/槽 | 对应单例服务时间中位秒 | 相对对应单例 | 相对批跑k1 | 周期中位数 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3.273 / 3.022 / 3.472 | 3.273 | 3.273 | 3.121 | 0.95× | 1.00× | 2898 |
| 2 | 4.525 / 4.072 / 4.376 | 4.376 | 2.188 | 6.895 | 1.58× | 1.50× | 3700 |
| 4 | 5.978 / 5.629 / 5.976 | 5.976 | 1.494 | 13.038 | 2.18× | 2.19× | 5568 |
| 8 | 10.190 / 9.136 / 8.782 | 9.136 | 1.142 | 25.368 | 2.78× | 2.87× | 8696 |
| 16 | 16.954 / 16.253 / 15.044 | 16.253 | 1.016 | 49.181 | 3.03× | 3.22× | 15396 |

64个原址单例的墙钟中位数为2.996秒。对五个批跑中位数拟合 `T(k)=a+b*k`，固定项 **2.504秒**，每槽边际 **0.855秒**；周期拟合约 **2098.5+831.1*k**。这是本批样本与完整检查程序的经验估计；小k的样本组成不同，不是同一条访存指令的纯执行开销。

立即退出三次为 2.872 / 2.520 / 2.320 秒，中位数 **2.520秒**，均为2097周期，见 [startup-floor.json](raw/attempt2/raw/startup-floor.json)。因此固定项与初始化/复位成本量级相符；不能将它解释为纯进程创建时间，也不直接用跨时段墙钟相减。

| 验证项目 | 结果与证据 |
| --- | --- |
| 正式计时 | 15/15批次、93/93槽通过 |
| 额外完整覆盖 | 4/4批次、64/64槽通过 |
| 批跑假阳性 | **0/64个不同已知agree mutant**；合计0/157次槽执行 |
| 关键寄存器直接对照 | 64/64，32个LOAD均比较rd；[slot-comparison.json](raw/attempt2/raw/slot-comparison.json) |
| 完整内存后态 | 64例合计272个64位字，含真实页表、数据及历史诱饵；单例和批跑ELF各检查272字并通过 |
| 退休记录可见内存值 | 原址单例225/272字，批跑272/272字；可见值全符合各自布局的期望，未填补缺失日志 |
| 错误期望对照 | 4/4命中对应失败出口；[negative.json](raw/attempt2/raw/negative.json) |
| 本轮emu启动 | 154＝基线64＋计时15＋全覆盖4＋单例trace64＋负对照4＋立即退出3 |
| 两轮累计/并发 | 198次（上轮44＋本轮154），峰值1；低于300次、并发4的限制 |

## ④ 具体例子

**LOAD正常：本轮4，历史step8 on/load/42的mutant 105。** `ld x2, 0(x1)`，`x1=0x20000000`，两级PTE，2MiB映射。原址根表`0x80200000`平移到`0x1c0200000`。Sail期望和原址单例、批跑第1批第0槽实际均为 `x2=0x959f254535f2c108`、cause=0、mtval=0、mepc=0。实际读取和核对的值不是固定零。

**STORE正常：本轮34，历史step8 on/store/1的mutant 399。** `sd x2, 0(x1)`，`x1=0x20000000`、`x2=0`，三级PTE，4KiB映射。原址及批跑均正常完成，批跑第0批第9槽实际读回数据字为0；另六个页表/诱饵检查字也符合隔离后的期望。其8个实际写字节与其他63槽的PTE字节均无交叉。原址单例末尾的数据检查读没有出现在trace中，但正确成功出口证明该比较执行通过。

**LOAD页异常：本轮16，历史step8 on/load/1的mutant 0。** `ld x2, 0(x1)`，同一VA，真实读取三级PTE后在level0遇到`V=0`。原址单例和批跑第0批第2槽都得到cause=13、mtval=`0x20000000`、rd=0；原始mepc分别为`0x800001fc`和`0x800008f4`，都正好指向各自payload。末级非法PTE内容保留，handler令mepc+=4后继续检查和后续槽。

三例的输入可见 `raw/attempt2/raw/inputs/sample-04/`、`sample-34/`、`sample-16/`，实际结果及对应日志链接见 [slot-comparison.json](raw/attempt2/raw/slot-comparison.json)。四项负对照分别到达 `s1_fail_cause_trap`、`s1_fail_tval_trap`、`s1_fail_rd_trap`、`s1_fail_memory_trap`；即使模拟器打印GOOD TRAP，也按精确PC判为失败。

## ⑤ 失败/未测/风险

- 准备阶段首轮遇到页表/数据同页候选并停止；加入明确筛选后继续，未启动emu。最终排除记录30条，涉及25个不同候选：21个因同页、4个因PTE字后态变化；当前重定位器要求PTE字不写回，后者未测。记录见 [selection-rejected.json](raw/attempt2/raw/selection-rejected.json)，不将筛选通过的64例泛化到这些候选。
- 首次审计在“单例trace必须记录全部内存检查读”的断言处失败。单例0的最后一个读未出现在日志中，但emu正常退出并命中精确成功出口。修订为可见内存值逐项核对，并另记ELF完整检查字数；未改受测ELF或任何计时数据。原始失败见 `raw/attempt2/audit-driver.log`，继续执行见 `audit-driver-2.log`。最终单例trace缺47个内存检查值，全部如实保留为未直接记录；关键寄存器对照无缺项。
- 没有重新运行Isla judge/`--check-samples`，没有调用历史独立NEMU observer。历史认证和三方agree用于选样；本轮实际证据来自保留Sail期望的ELF检查、XiangShan/NEMU DiffTest和DUT退休记录，不宣称重新完成独立observer的三方报告。
- 只有64个不同mutant，100个不同已知一致样本的参考验收未测。157次执行包含重复，不能当作157个不同样本。
- 本轮指令仅`ld/sd`，前态经过MPRV入口回放；没有测试真U/S取指、其他访存宽度、k>16或未纳入的PTE写回情形。异常均为实际读过页表后的页异常，没有用非规范VA的提前异常替代。
- 每槽实际物理页隔离，页表根/指针按需改变；这是经原址回放对照验证的物理布局调整，不宣称与原始样本的物理地址逐位相同。
- 主机与T1共享，三次墙钟有负载波动；本轮与上轮输入、时段不同，不能将秒数差异单独归因为某个代码改动。发生首槽失败时后续槽会未执行；本轮正式批次全部到最终成功出口，没有把未执行槽算作通过。

## ⑥ 对相关点子的判断与上一轮对比

**有用：多槽批跑在真实页表、成功访问与异常恢复并存时仍可工作，当前完整检查原型的k16收益约3倍。≥15倍证据不足。** 本轮每槽仍有初始化、CSR复位、sfence、页表遍历、异常恢复及内存比较成本；把16例放入同一个ELF不会自动得到16倍收益。

| 项目 | 上一轮 | 本轮 |
| --- | --- | --- |
| 不同输入 | 6个smoke STORE异常corpus entry | 64个真实历史三方agree mutant，LOAD/STORE各32 |
| 正常路径/真实PTE访问 | 无/无 | 32个正常、32个页异常，全部真实访问PTE |
| LOAD rd | 未测 | 32个全部直接对照通过，含非零结果 |
| STORE/PTE交叉 | 实际集合为空 | 128个STORE写字节、960个PTE读字节，2016对槽检查无交叉 |
| 批跑检查/不同样本假阳性 | 0/93次，只有6个不同输入 | 0/157次，64个不同mutant均无假阳性 |
| k16墙钟中位数 | 13.407秒 | 16.253秒 |
| k16相对对应单例 | 3.13× | **3.03×** |
| k16相对本脚本k1 | 3.55× | 3.22× |
| 固定项/每槽边际 | 2.242/0.694秒 | 2.504/0.855秒 |
| 错误期望对照 | 3项（内存为哨兵） | 4项，新增LOAD rd、改查真实内存 |
| emu启动 | 44 | 本轮154，两轮累计198 |

本轮补齐了上一轮缺失的真实输入、LOAD、成功访存和非空跨槽检查；没有把上一轮smoke数据混入本轮性能分母。两轮都支持当前原型约3倍的有限结论，均不支持15倍或100个不同样本的参考验收。
