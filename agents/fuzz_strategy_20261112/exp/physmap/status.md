# 物理地址调查状态

2026-11-15：已完成当前 emu／bundled NEMU 的43地址主矩阵、4个刷新／别名补测及Sail配置静态对照，见 [结果](result.md)、[计划](plan.md)。未修改生产代码／配置，不提交，所有自有进程已退出。

- 普通RAM共同范围 `[0x80000000,0x80000000000)`，8190GiB；高地址刷新后仍保留数据，非256MiB循环别名。
- 主矩阵全部DUT GOOD，但19个MMIO地址的目标访存实际skip；独立NEMU41个完整结果，24相同／17不同，另两次flash STORE宿主断言。
- CLINT mtime在DUT只读，NEMU／Sail可写；MSIP／保留偏移也有差异，不能作为普通三方精确值比较。
- T1的DRAM值正确；低端PMA全禁是旧分析错误，建议改为RW、不可执行mmio。完整设备差异不能仅靠PMA修正。
- SimMMIO源码产生DECERR，但受测空洞在DUT正常退休，完整响应链根因未继续定位；没有把它记为已确认RTL bug。Sail按源码推断，未新增Isla动态验证。
