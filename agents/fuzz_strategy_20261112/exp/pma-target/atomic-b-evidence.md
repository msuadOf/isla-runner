# B 块验证与限制

模型 `f84f95a6`，Isla `d0ff6033`，同名独立分支 `feat/atomic-20261115`。

## 实施与失败测试

- `ISLA_RESERVATION=false` 为默认，仍选原 `sys/sys_reservation.sail`；该文件相对起点零差异。true 独立选择 `sys/isla_reservation.sail`，四个接口为普通 Sail 函数。
- `reservation_valid : bool`、`reservation_addr : physaddrbits` 主动符号化并复用前态／样本／judge。当前 RV64 模型物理地址为 64 位，RV32 为 34 位；没有把香山物理位宽写死到通用层。
- `sys_reservation_set_size` 默认 1（精确地址），香山 TOML 设 64；target 在常量替代入口校验 1..4096 的二次幂。只删除香山新配置里的三条 reservation extern 替代；其他配置仍可配合其旧 extern IR 使用，新普通函数不会被这些旧 extern 规则替换。
- TDD：状态测试先因缺少前态失败，集合大小测试先复现 size=0 被接纳；Sail 状态用例先因 reservation_valid 未实现失败。最终 `cargo test -j 8 -p isla --lib reservation_ -- --test-threads=1` 2/2，通过 bool 前态、未约束地址导出、两个有效位取值、非法配置拒绝。
- fmt／diff check 通过；独立 release isarch 与 execute-function 构建通过，最终增量构建 53.09 秒。未全库测试。

## IR 与模型回归

沿既有 `scripts/regenerate_ir.py` 严格入口，只新增通用的可重复 `--variable` 参数，本轮传 `ISLA_RESERVATION=true`；严格参数、11 个 preserve 接口、来源记录机制不变。模型提交后干净生成，422.058 秒，退出 0。

最终 IR：最外层工作区 `.tmp/atomic-20261115/ir-b/rv64d.ir`；来源／完整命令在同目录 generation.json。SHA-256 `e7e0aaf80ae1f924f16e092347335815dee0326d3ba5dabb76fdedf8940f106a` 只作来源记录。四个接口的 IR 均有 fn，声明无 extern 绑定；有效位为 bool，地址为 bv64。没有覆盖主 IR。

`test_isla_reservation_transitions` 分别以集合 1／64 运行，各一个成功 unit 结果、退出 0；覆盖 load／match／cancel／valid、同地址、同 block 不同地址、不同 block。

六次最小探索统一：T1、qfaufbv、60 秒探索／2 秒单次 SMT，固定 M/Bare、x1=0x80000000、x2=42、mstatus.bits=0x0000000a00000000；固定真实指令位。默认不启用 path-merging，导出 class_cap=1、path_cap=16、stride=1，未重跑全符号 clause。

| 区域 | 指令 | 样本／结果 | judge |
| --- | --- | --- | --- |
| 普通 DRAM | sc.d x3,x2,(x1)；0x1820b1af | 3：有效且同集合，返回0、写8字节；无效或有效但异集合，返回1、不写 | 3/3 |
| 普通 DRAM | lr.d x3,(x1)；0x1000b1af | 1：正常读取并建立 reservation | 1/1 |
| 普通 DRAM | amoadd.d x3,x2,(x1)；0x0020b1af | 1：正常读改写 | 1/1 |
| RW、atomic=false | 同一 sc.d | 三类前态均 cause7、无写 | 3/3 |
| RW、atomic=false | 同一 lr.d | cause5，无访存提交 | 1/1 |
| RW、atomic=false | 同一 amoadd.d | cause7，无访存提交 | 1/1 |

六次探索和六次重放均退出 0；10 份样本各恰好一条 accepted／consistent 路径、无 inconsistent、completed=true。每次探索约 1.7–2.4 秒。注意此入口未保留 resident paths，因此路径缓存打点的 paths=0、summary 的 sampled-paths=0 不是模型路径总数；这里按实际导出 JSONL 和 judge 结果计数。

最小配置由 configs/riscv64_difftest_mem.toml 去掉 symbolic_registers／其后的额外约束，删除三个 extern 替代、打开普通非对齐、设集合64；其余沿原文件。denied 另加 4KiB RAM 别名 PMA、atomic=false。未修改受测指令和预期结果。命令、退出码、逐条结果见 [结构化记录](atomic-verification.json)。

## 未完成的旧 corpus 抽查

首选旧 E-cfg STORE sample_id=8（store-corpus-check.jsonl 第1条，分页下 DRAM 正常写入）。新字段的输入副本只为 PMA 补 AMOCASQ、为普通 STORE 补不参与该指令语义的两个 reservation 字段；程序断言移除这些新增字段后与旧样本完全相等，没有改旧寄存器、内存或期望结果。随后用新 IR、旧 E-cfg、原指令和固定地址／satp／mstatus／特权级调用 --check-samples。

**90 秒外限未完成，无完整检查报告，不记 PASS；第二条未运行。** 进程已由 subprocess.run 超时处理回收。日志 `.tmp/atomic-20261115/logs/old-store-0.log`，输入副本和输出在 `.tmp/atomic-20261115/old-store-0/`。没有因此判旧 corpus 整体失效，也没有重算旧数据／二进制哈希。

## workaround 与其他后端边界

既有位置检查脚本硬编码 79 份，当前固定模型实际 78 份，直接运行先在计数断言失败。只在内存中把预期计数改为已核实的 78，沿原检查逻辑通过 129 个 region、22 处锚点；不修改脚本、不批量改哈希。修改的三个 sys 文件没有关联 workaround region。79／132 的旧说明仅适用于历史版本，不把这项计数偏差误报成本轮模型错误。

其他后端 extern 文件未改；C++ 的旧 JSON 缺字段兼容代码仅审阅，未构建 C++／运行 emu。RV32 本轮仅更新配置和 target，不生成 RV32 IR，也不声明 RV32 solve-state 通过。
