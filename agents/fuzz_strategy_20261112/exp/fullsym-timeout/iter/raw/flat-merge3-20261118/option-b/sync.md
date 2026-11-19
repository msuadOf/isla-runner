# 同步 isarch@ef5e571b

阶段1已先单独提交 `f9a9da57`，仅有既存 artifacts 未跟踪。按追加在指定工作树执行 `git merge isarch --no-commit --no-ff`，提交 `52543a17`；没有改其它分支、推进父仓 gitlink 或 push。

| 位置 | 冲突与取舍 |
| --- | --- |
| `region_merge.rs` | 普通臂、循环臂两处冲突：保留 `advance_arm` 调用，把上游 `Option<SmtResult>` 区分迁入共享 `close_arm`。根继续沿用上游 `validates_candidates`、`defer_region_checks`、可选义务检查与出口认证。 |
| `region_merge_tests.rs` | 文件尾冲突：保留共享核心的测试模块，同时追加上游有／无SMT出口回归。 |
| `executor.rs`、`src/isarch/exec.rs` | Git 自动合并。保留 `region_engine` 模块及合并来源诊断，并采用上游可选判定。 |
| `region_engine.rs`、`flat_region_merge.rs`、`region_engine_tests.rs` | 手动迁移并检查调用；`None` 候选与 `Some(Unknown)` 实际求解不确定分开，不新增 `no_smt` 主流程分叉。测试义务断言改用 `Some(Sat)`。平铺原型的 `FlatDeadArm` 仍留到共享逻辑事务阶段。 |

`cargo fmt --check`、`git diff --check` 通过。按最新简报指定 `RUST_MIN_STACK=67108864 cargo test -p isla-lib --lib region_merge -- --test-threads=1`，区域143通过／5忽略；库内去重义务22、历史5、配置56、区域选项1通过。明确64MiB是本命令的测试线程条件，默认栈历史溢出保留；不是绕过失败后签默认通过。同步前的阶段1串行142项在仅对深夹具显式分配栈的情况下通过。

两边 release 冻结。上一版本有一本机 ITYPE 已完成，仅作历史证据；待派出的旧版队列项仅取消本任务 ID。同步后的实测使用 `ef5e571b` 与 `52543a17` 两个程序；输入与节点一致，参数和调度理由见 [budgets.md](budgets.md)。阶段2协议已写，实测门完成前不改事务代码。
