# A 块验证

模型 `6cd7e818`，Isla `7ffe669d`，独立分支 `feat/atomic-20261115`。

- TDD：两个 Rust 失败测试复现 atomic=false 未清 reservation、无法解析 CAS 等级；Sail 级别用例先因缺实现失败。日志位于最外层工作区 `.tmp/atomic-20261115/logs/{a-red,a-sail-red}.log`。
- `cargo test -j 8 -p isla --lib pma_regions -- --test-threads=1`：19/19；覆盖七种等级编码、兼容缺省、false 映射、配置冲突、九段编码。冻结九段快照的六段设备非对齐值已由起点 56bae3f2 改为 AccessFault，测试显式计入该继承变化，未改历史快照。
- `cargo fmt --all`／diff check 通过；debug `isarch`、`isla-execute-function` 构建通过。构建目录 `.tmp/atomic-20261115/target`，官方 Z3 d6c9b4fbb，RUST_MIN_STACK=67108864。
- 同一 rv64d 配置、Sail 0.20.1，普通严格类型检查退出 0。
- 严格 IR 使用 `isla/scripts/regenerate_ir.py`，模型仓干净；既有隔离 Sail／配套 Isla 插件，配置 `isla/ir/provenance/rv64d.json`。完整命令和来源在 `.tmp/atomic-20261115/ir-a/generation.json`；IR 在同目录 `rv64d.ir`，382.239 秒、退出 0，SHA-256 `8bd3820e701c3ab1ae6a99c4cf7b87023bf3799fa6055fb5f53d2314b2efcc4e`，仅作来源记录。未改主 IR。
- 新 IR 实际运行 `test_atomic_support_levels` 通过；另五次 `isla-execute-function --timeout 30 --traces` 均一个成功 unit 结果、退出 0、无读写内存事件：权限矩阵、RsrvNone 下 reservation 成功／失败两种 SC、全局非对齐开启时 SC 报 6、CAS 不允许时读前报 7。配置 includes difftest_mem 并仅覆盖 misaligned=true 与 match=true／false；测试函数设 M/Bare、PMP count=0 和 4KiB RW PMA。

CAS 用例不访问内存，因此覆盖比较失败也无法绕过的检查位置；没有真实设备副作用或 emu 实测。C++ 缺字段补 AMOCASQ 的兼容路径已审阅，本轮未编译 C++ 后端。没有全库测试或全符号 clause 重跑。
