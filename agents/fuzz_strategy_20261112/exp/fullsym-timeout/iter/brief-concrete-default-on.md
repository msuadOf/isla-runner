# 简报：merge_concrete_values 缺省打开

## 用户原则
所有能 path merge 的都要 merge，寄存器读写顺序也忽略，能合并就合并，有问题想办法合并。不合并会让后续路径集体翻倍。不得再按"短测正常终态数没增加"把合并能力开关缺省关闭。

## 任务
1. 工作树 `.worktree/isla-concrete-default-20261119`，分支 `perf/concrete-default-on-20261119`，基于 isla 当前 `isarch` 头。
2. 把 `[execution_limits.path_merge].merge_concrete_values` 缺省改为 `true`（`isla-lib/src/config.rs`、`isla/src/isarch` CLI 的 `--merge-concrete-values=true|false`、`isla/specs/isarch-cli.md` 约 536 行、README、测试里所有写"默认关闭"的断言与文档）。`join_groups.rs` 里"开启时字符串分桶键为空"等分支按新缺省核对，不应留死代码。显式 `false` 仍可关闭。不用环境变量。
3. 全部受影响测试按新缺省更新；区域串行测试、`nested_merge_` property（B64/B129）、`isla/test/path-merge` 场景架子通过（A3 不同具体字符串场景应由 XFAIL 变 XPASS，请据实更新其状态并说明）。Z3 用官方 5.4（链接到系统 4.13 时对测试二进制设 `LD_PRELOAD` 指向官方 `libz3.so.5.4`，不要对 cargo 设；先在修改前的二进制记基线，只报新增失败）。
4. 语义签收：PMP=2 judge（逐路径 450 秒以上，T32，本机），与既有签收一致（样例 0 接纳 0 次，样例 1 唯一接纳，守卫与后态唯一）。
5. 观察性数据（不作为是否打开的依据，只记录）：本机 T32 原 IR 全符号 LOAD 120 秒，打开前后各一次，记录 `satp_mode_width_forwards` 的 `incompatible_state`、union 等拒绝计数、区域根成功、RSS。
6. 若打开后发现某类消费者拆分导致错误或爆炸，不要回退缺省；修消费者（让它正确处理带守卫值），写进报告。

## 规矩
中文；本机运行，不用 scheduler，不用 flock（本机另有无 SMT 长跑在跑，不要碰其进程与文件）；git 只在工作树分支提交；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子。
