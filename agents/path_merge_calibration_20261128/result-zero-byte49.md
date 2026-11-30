# 零字节读写修复

`zero-byte-store` 的 12 格从 FAIL 转为 PASS，场景期望原样通过。全矩阵共 1,812 格 PASS，其余 1,800 格和基线逐格一致。零字节写返回 `true`，零字节读返回 `bits(0)`。两种空数据访问的事件列表均为空。 [逐格对照](../../output/zero-byte49-20261201/latest/comparison.json)

## 实现

- `c37fa0d7` 的 panic 位于 `isla-lib/src/memory/sequential.rs:277`。场景中 `x=1` 传入空位向量，`Memory::write_symbolic` 将其换算为 0 字节并调用 `SeqMemory::symbolic_write`，触发显式 panic。关闭路径合并也走到这一分支。开启合并时，推演在 `prop@22` 报 `StateEffect/ZeroByteWrite`，随后普通执行回放该写入。 [原始日志](../../output/failure-scenarios44-20261201/zero-byte-store-B64-default-off.log)
- `Memory::write` 在按内存区域分派和创建 `WriteMem` 事件前返回 `true`，保留当前 RAM 版本及其每个字节。Sail 0.20.1 的 `lib/rts.c:260` 也在写入循环执行零次时返回 `true`。Isla 将这次调用视为空数据访问，省去事件和供事件使用的符号布尔值。专用 `write_symbolic_tag` 的零长度事件表示标签更新，走独立入口。 [写入口](../../.worktree/isla-zero-byte49-20261201/isla-lib/src/memory.rs#L1034) · [标签写入口](../../.worktree/isla-zero-byte49-20261201/isla-lib/src/memory.rs#L1211) · [推演判据](../../.worktree/isla-zero-byte49-20261201/isla-lib/src/memory.rs#L360)
- 顺序 RAM 的符号读原先会向 Z3 声明零宽位向量。`Memory::read` 现在直接返回空位向量，与 Sail `lib/rts.c:286` 零字节读取所得的长度和数值一致。普通读和独占读的符号宽度下限为 0，取指和标签读的符号宽度下限为 1。 [读入口](../../.worktree/isla-zero-byte49-20261201/isla-lib/src/memory.rs#L648) · [原零宽声明入口](../../.worktree/isla-zero-byte49-20261201/isla-lib/src/memory/sequential.rs#L247) · [宽度解析](../../.worktree/isla-zero-byte49-20261201/isla-lib/src/primop.rs#L4947)

## 验证

- 三项单测先红后绿。基于 `c37fa0d7`，写侧复现 panic，读侧复现 Z3 的 `bit-vector size must be greater than zero`，符号宽度测试复现候选下限为 1。修复后，具体与符号地址的空写直接成功，已写字节、RAM 版本和执行迹保持相同。空读交付具体空值，宽度解析覆盖直接给 0、符号值已被证明是 0，以及向重试入口交付含 0 的宽度范围。 [写红测](../../output/zero-byte49-20261201/red-zero_byte_write_preserves_sequential_ram.log) · [读红测](../../output/zero-byte49-20261201/red-zero_byte_read_returns_empty_without_memory_events.log) · [宽度红测](../../output/zero-byte49-20261201/red-zero_byte_read_is_allowed_when_resolving_memory_width.log)
- 首轮在 `c37fa0d7` 核对后，`isarch` 前进至 `e2362199`，最终在该版本上重新构建基线和候选。通过 scheduler 在同一本机使用各自的 Git 工作树和构建产物运行。每侧以 12 个分片调用上层 `make -C <工作树> test-path-merge`，覆盖 B64／B129、通用／长跑、off／recursive／flat。Sail 0.20.1（`446fb477`）按同一份场景源码生成 IR，使用 Z3 `d6c9b4fbb`。property 路径执行使用运行器固定的 `-T 2`，单命令墙钟外限 30 秒。每侧矩阵限时 480 秒，scheduler 外限 510 秒。 [矩阵命令](../../output/zero-byte49-20261201/latest/matrix.py) · [调度终态](../../output/zero-byte49-20261201/scheduler.json)
- 基线 1,800 PASS、12 FAIL。候选 1,812 PASS。`zero-byte-store` 每格完成两条路径并各执行一次 `finish`。`x=0` 写 `0x1000 = 0xA1`，`x=1` 的访存事件列表为空。八个合并格均按原期望记录一次 `prop@22` 拒绝。对全矩阵结果逐字段比较时，仅将 `unbounded-symbolic-count` 的 12 个诊断来源路径转换为工作树内相对路径，其余字段直接比较。 [基线矩阵](../../output/zero-byte49-20261201/latest/baseline/baseline.json) · [候选矩阵](../../output/zero-byte49-20261201/latest/candidate/candidate.json) · [逐格对照](../../output/zero-byte49-20261201/latest/comparison.json)
- `cargo test -p isla-lib -- --skip i128_to_i64` 通过。1,609 项单测、54 项集成测试和 3 项文档测试通过，27 项按仓库标注忽略，3 项由指定筛选跳过。库测试限时 480 秒，scheduler 外限 510 秒。`cargo fmt --all`、`cargo fmt --all --check` 和 `git diff --check` 通过。 [最终库测试](../../output/zero-byte49-20261201/latest/candidate/library.log)

## 提交

`perf/zero-byte49-20261201` 的单一提交是 `a35ca6b1c46cc5a2789765512b255da131a7cd78`，父提交为 `e2362199123f225ae52a0420a6f7720f5cf64438`。提交说明为 `fix(memory): 正常处理零字节数据读写`。
