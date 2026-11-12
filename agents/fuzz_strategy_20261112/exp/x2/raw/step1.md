# 步骤 1：现行判定

- `difftest-xiangshan/pipeline.py` 的通用 fault 入口（README 的 fault 路径及 `agents/memory_github_xref/report.md` 描述）只验 `mepc==payload_ins`，不验 mcause/mtval/post-memory。这是 spec 的背景来源。
- `difftest-xiangshan/paging_replay.py:paging_assembly` 分页专用入口不同：故障检查 mepc、mcause、mtval；load 检查 rd（故障时也检查）；所有到达 check_result 的路径检查全部 writes 的 expected_value，包含实际 PTE、数据及 PTE 相邻诱饵。成功路径检查有无意外异常。不遍历检查其他 GPR，不系统布置目标数据附近哨兵。
- `platform_case` 的 cause 来自 decoder 对 Sail 认证后样本的 exception_type 解码；tval 来自 VA，rd 取 post_registers；内存取 post_memory。并非把所有 CSR 后态直接逐字段对照。
- `paging_worker.py` 把该分页 harness 交给 XiangShan，历史 observer 另起不受 guide 干预的 NEMU；`paging_fuzz.observe_run` 用 native 出口判 NEMU 状态，保存 native mcause/mtval/mepc/x2，综合双方一致性。
- `isla/src/isarch/fuzz/oracle.rs` 没有自行逐字段执行 ISA 比较；信任 Python 的 agree/both，仅断言 cause 一致。分歧先按 cause，否则按 reason/state 分类。
- `fuzz-step8.md` 的 8000 个历史输入没有未知分歧；唯一已知 R-XS-001 是叶 PPN 超宽 AF 抢过权限/A/D PF，典型 Sail/XS/NEMU cause 为 13/5/13。
- 本轮补强：保留现有异常字段判定，加入全部 GPR 快照和与输入逐寄存器不同的随机哨兵；扩展物理目标与相邻字节检查。未声明现行分页回放缺少已实现的 cause/tval 检查。
- 版本：实际 emu 为仓库 `difftest-xiangshan/xiangshan/build/emu`，源码 HEAD `a13efc8775abb093e23727772a562f0605380685`；NEMU 为该 checkout 的 ready-to-run 动态库，ready-to-run HEAD `4cf9983569432035d41956c65e6a58724b5954be`（二进制内是否另有精确 NEMU 源 SHA 待核实）。
- 历史 observer 的路径位于许可范围外的旧 replay-p0 工作树，本轮不读取它。使用现成 NEMU 动态库的独立 API 执行作为最小替代，是否可用须实际验证。
