# 简报：缓存发布内存降到可接受（逐条目转换、去掉全量重建）

## 背景
`result.md` 的“缓存发布内存归因”一节已查清（必读，含文件:行号链接）：long8 探索 1,821 秒结束后约 85 秒内 RSS 从 38.75 升到 98.04 GiB，缓存文件写出量为 0。主因是 `save` 同时收集完整的 `Vec<Segment>` 与 `Vec<CachedPath>`（`isla/src/isarch/path_cache.rs:1062` 起的发布入口，`isla-lib/src/executor/path_cache/{trace.rs,path.rs}` 做转换），其后 `validate_paths` 先 `TraceReader::new` 把所有段事件再转回执行类型（`validate.rs:571`），与原驻留路径、缓存结构三份并存；错误叶共享的 `head_prefix` 与 `MergeHistory` 记录在转换时按叶展开。

## 目标与技术路径（保持缓存格式与读回语义不变）
1. **去掉保存校验里的全量重建**：校验改用段 ID、父链深度、条目数检查检查点结构，保留现有的符号、值、守卫、记录和索引校验，不再一次性把所有段事件转回执行类型；共享前缀的校验状态按父链共享，路径级检查保留。
2. **逐段、逐路径转换并写出**：先按现有顺序登记段 ID、父段、深度和条目数，再用已知序列长度边转换边写入现有 JSON 与 bincode 文件，不再先构造完整 `Vec<Segment>` / `Vec<CachedPath>`；仅在校验和文件同步全部完成后才把 `manifest.pending` 原子改名为 `manifest.json`。
3. **错误叶共享前缀**：转换时按共享 `head_prefix` 地址只转换一次、引用复用（缓存格式如需新增引用表，则升级 schema 版本并保持旧 schema 可读，参照 `union-width` 任务把 schema 4 升到 5 的做法）。
4. 在 `cache_capture` 内分别记录转换、校验、写出三段的起止时刻与 RSS（现在合在一起无法分账）。

## 范围与约束
- 工作树：`.worktree/isla-publish-stream-20261121`，分支 `perf/publish-stream-20261121`，基于 Isla 当前 `isarch`（`71626c6a`）。只改缓存发布相关文件；不改探索逻辑。
- **本机正在跑 long9（占用大量内存，约 100+ GiB）：不要在本机跑任何全符号 LOAD 或其他大内存程序**；只做编译与小型单元／集成测试。需要大规模复现的，把方案和单测写好，由 Claude 在 long9 结束后安排复测。
- TDD：先写红灯测试：小而全的 golden 单测（见 `path_cache.rs` 现有 `arm_error_cache_roundtrip`），覆盖共享前缀的错误叶、多段父链、保存→读回→结构检查；新增“发布过程不同时持有两份全量事件”的结构性断言（例如校验函数不再构造全量 `TraceReader`）。读回结果必须与改前逐项相同（用抽样 judge 语义判据，不比哈希）。
- 禁止 workaround：不降低校验强度，不丢弃字段，不关缓存功能；探索限制缺省不限；配置走 TOML／CLI；通用于 Sail 模型。
- 验证：`cargo fmt --all`；`cargo test -p isla --lib path_cache`；库测试全量 0 失败（先前 1,236 通过、22 忽略）；`python3 test/path-merge/run_scenarios.py --bitvector both --property-bin-dir target/debug` 退出 0 且无新增 FAIL／XPASS。
- 资源：单步 30 分钟无进展停下；不留脱离进程；git 写操作只在你的分支上做（`git add` 指定文件，不 `commit -a`，不 push），合并由 Claude 做。

## 汇报
`result.md` 追加“缓存发布流式化”一节，先结论后例子；写清改了哪几处、各自预期的峰值收益、哪些没验证（尤其没做大规模实测）。中文。
