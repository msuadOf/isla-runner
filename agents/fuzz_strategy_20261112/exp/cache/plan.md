# LOAD / STORE 路径缓存实验

日期：2026-11-12。任务与停止条件见 [brief.md](brief.md)，结论写入 [result.md](result.md)。

- 目标：确认跨进程恢复探索结果的入口；若可用，生成 Sv39 LOAD、STORE 双格式缓存，并核对现场探索、二进制加载及一台远端加载的语义。
- 范围：只写本目录及全仓相关状态；不修改 Rust、模型、scheduler、T1 运行目录或 Git 元数据。
- 已确认：campaign 的 randfill / testcase 版本没有缓存选项；只读核对的集成版冻结程序支持 `--path-cache-write/read`，读取分支先恢复路径并返回，不调用探索执行器。复用该现有程序，另记版本边界。
- 热点文件：集成树 `src/isarch/path_cache.rs`、`exec.rs`、`fuzz/classifier.rs`、`fuzz/corpus.rs`；主线 `fuzz/dag.rs` 与样本二进制后端。
- 步骤：准备独立输入与命令记录；顺序探索 LOAD / STORE；双格式读回与 corpus 认证；对比守卫类身份；只在一台远端启动；记录大小与分阶段耗时。
- 配置：沿用 campaign 的 Sv39 / ISA 配置 / 指令编码；删除原命令的 `--prestate x1=...`，GPR 与页表内容保留符号值；场景 satp 和环境 CSR 设置单独记录，不把配置中已有固定项称为全符号。
- 资源：最终快照生成 T2 顺序运行、关闭代表样本枚举；验证阶段最多三个 T2 进程并发。曾尝试探索 1 / 枚举 7，首次探索 4 / 枚举 4 超预算已纠正并记录。新增文件总量不超过 10 GB，单项 30 分钟无进展时停止并报告。
- 验证：按 `(scenario_config_id, path_signature, guard_vector)` 比较类身份，按 judge 复核具体输入及后态，不以哈希作为接纳门槛。缓存完整性、当前模型复验、性能数据分别记录。
- 未决：集成版与旧 campaign IR 是否能完整探索；自由 x1 下全类 corpus 认证是否存在非唯一后态；远端运行库是否齐全。遇到必须改 Rust 的问题，停止实现并写最小方案。

## 收尾

最终快照生成关闭代表样本枚举、T2 顺序运行；本机验证最多三个 T2 进程同时存在。已生成两份 partial 快照；LOAD 子集及一台远端加载通过，STORE 现场／缓存均在路径身份认证失败。全类一致性未验收，按 brief 不改 Rust、不再重跑。配置调整、中止证据与最小后续方案见 [result.md](result.md)。
