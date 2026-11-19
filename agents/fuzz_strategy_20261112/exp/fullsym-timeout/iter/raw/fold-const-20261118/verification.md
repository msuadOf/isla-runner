# 有限验证

基线 fc7cc763，指定候选工作树；`cargo --config 'build.rustflags=["-Lnative=…/z3-official-d6c9b4fbb/lib","-Clink-arg=-Wl,-rpath,…/z3-official-d6c9b4fbb/lib"]'` 链接既有官方 Z3 5.4.0，独立构建目录 `fold-const-20261118-target`，`--release -j8`，不设置环境变量。完整原命令及日志见指定树 `output/fold-const-20261118/`。

| 检查 | 结果 | 说明 |
| --- | --- | --- |
| TDD夹具准备 | 编译/初始化修正 | 缺新字段、不可Debug对象、未configure_tastic；不计为行为红测 |
| 行为红测 | 预期失败 | `tdd-red-3.log`：defer恒值仍启动额外区域，计数0而期望2；尝试数3 |
| `cargo test -p isla-lib --lib fold_constant` | 2通过 | 五个独立进程模式×恒假/恒真/未知；另含新配置位置/默认/类型测试；五个子测试在父进程标ignored、由父测试显式启动 |
| `executor::tests::region_merge_tests` | 122通过，10 ignored | 包括新父测试；其中5个ignored为已由父测试实际运行的独立进程，另5个继承的可选/真实IR测试未运行 |
| `ir::regions::tests` | 24通过，1 ignored | 当前基线的区域分析测试集合；保留真实IR可选项未运行 |
| `smt::dedup::tests` | 18通过 | 既有去重与义务域 |
| `executor::tests::merge_history_tests` | 5通过 | 共享历史克隆/回滚/迭代 |
| `config::tests` | 55通过 | 包含配置迁移规则与本次新增项 |
| `config::region_options::tests` | 1通过 | 冻结选项默认值 |
| `cargo test -p isla --lib region_options` | 5通过 | TOML/CLI覆盖、布尔校验、no_smt入口门；增加的fold项进入既有表驱动遍历 |
| release isarch | 通过 | `build.log`；冻结同一二进制用于A/B |
| `cargo fmt --all --check` / `git diff --check` | 通过 | 绿测之后只有格式化及文档同步，无语义代码变更 |

一次 `--bin isarch region_options` 匹配0测试，未记作CLI通过；后改用正确的 `-p isla --lib region_options` 得到5通过。一次以 `region_merge --skip ...` 核对当前集合匹配0测试，亦不作为覆盖。简报的历史“区域137”不直接转记：这里列当前基线实际测试路径与实际数量，不伪造同名覆盖。

未执行完整 make solve、全模型等价、完整DAG、真实IR可选测试或CPU fuzzing全流程。五分钟性能与条件性PMP=2 judge另见最终报告；局部折叠成功不将整体无SMT候选改成认证结果。
