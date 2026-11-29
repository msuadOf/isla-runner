# 路径合并回归集成（2026-11-30）

## 结论

交付分支为 `perf/pin-merge24-20261129`，分支头 `4eccca66`，基底 `89b0135e`。从当前 isarch 可快进到该分支。定稿全矩阵 110 个场景共 **1,320 PASS**，TODO、FAIL、XFAIL 均为 0。H5 的 8 个合并格全部通过，每格一条路径、零次符号循环判定、一次续接。L16 和 L17 的合并结果均为一条路径。H7 和 I7 顶层字符串场景各 12 格通过。 [矩阵摘要](../../output/pin-merge24-20261129/base-89b0135e/matrix-final/summary.json) · [快进检查](../../output/pin-merge24-20261129/base-89b0135e/fast-forward-check.txt) · [提交](../../output/pin-merge24-20261129/base-89b0135e/commits.txt)

### 冲突与范围

- 六项移植唯一的内容冲突在 `isla-lib/src/executor.rs` 的 `write_register_from_vector`。保留 isarch 的无符号上界证明 `structural_unsigned_upper`，去掉 H5 提交中的同用途分支。向量写回的既有回归覆盖零扩展索引无需求解查询、符号扩展及向量过短时拒绝，以及各寄存器的写回结果。H5 的循环控制量与有限域回归均保留。测试文件没有产生手工冲突，两边用例均在交付树中。
- 复用 `54c01b70` 的 I7 顶层字符串场景期望。关闭合并时 `a=0` 和 `a=1` 各占一条，合并时两输入共用一条。分支写入的旧字符串立即被 `"done"` 覆盖，所以 `out_value` 按输入等于 `a`，无访存写入。场景正文沿用 isarch，未额外加入续接观测函数。向量三项优化没有新增路径合并场景。
- H7 随判据提交，固定四个输入的返回值和设备寄存器后态。接受的宽度经过局部写入与扩展，设备拒绝时返回全一并保留初始化后的状态。
- 运行器、出口失活槽修复及其回归、场景判据、H5 拆片及其回归各占一个提交。A24 的期望说明放在场景判据提交。提交说明、改动涉及的场景描述和 Python 单测按功能命名，预期失败说明直接描述能力缺口。已有场景名称沿用原样，配套形状文件沿用运行器按同名查找的规则。六项原提交带入的 Sail 测试正文及观测函数原样保留，本轮整理对场景只改 TOML 头部。
- 寄存器读写次序要求在落实前撤回，工作树没有这项额外修改。isarch、主工作区的状态文档与子模块指针未由本任务改动。本任务只交付私有分支和报告。

## 验证证据

受测工具为 Rust 1.93.1、Sail 0.20.1（`446fb477`）和 Z3 5.4.0（`d6c9b4fbb`）。全矩阵从独立上层目录运行 `make -C isla test-path-merge`，覆盖 B64、B129、default、long，以及 off、recursive、flat。各场景由当次 Sail 插件生成 IR。定稿分六片复用同次构建的 property 二进制，每条外部命令保持 30 秒墙钟外限。 [工具版本](../../output/pin-merge24-20261129/base-89b0135e/versions.txt) · [验收命令](../../output/pin-merge24-20261129/base-89b0135e/verify-final.py)

- `75fdeb2e` 的单批矩阵到整批外限。预告基底 `7eca2019` 的预跑因新的命名要求取消。随后在实际 isarch 头 `79d97c83` 上完成六片矩阵，首轮 1,304 PASS，16 格因 30 秒外限或缺少 off 对照失败，同配置定向复跑后为 1,320 PASS。该轮证明了 H5 八个合并格均为一条路径、零次符号循环判定、一次续接，L16 和 L17 的八个合并格各为一条。 [上一基底矩阵](../../output/pin-merge24-20261129/matrix-final/summary.json) · [上一基底 Rust 库测试](../../output/pin-merge24-20261129/rust-final.log)
- `89b0135e` 的整组出口义务认证改动触及 `smt.rs` 与延后断言实现。四个交付补丁干净重放，六片矩阵首跑全部退出 0，无需复跑。 [重放对照](../../output/pin-merge24-20261129/base-89b0135e/range-diff.txt) · [逐格结果](../../output/pin-merge24-20261129/base-89b0135e/matrix-final/results.json) · [调度终态](../../output/pin-merge24-20261129/base-89b0135e/scheduler/ended.json)
- `cargo test -p isla-lib -- --skip i128_to_i64` 通过。库单测 1,583 项通过、27 项忽略、3 项按要求跳过，集成测试和文档测试通过。Python 单测 28 项通过。 `cargo fmt`、`cargo fmt --check`、`git diff --check` 均退出 0。 [Rust 日志](../../output/pin-merge24-20261129/base-89b0135e/rust-final.log) · [Python 日志](../../output/pin-merge24-20261129/base-89b0135e/python.log) · [格式检查](../../output/pin-merge24-20261129/base-89b0135e/fmt.log)
