# 简报：无 SMT 下访存请求长度 `request.size`（read_mem 第四个参数）的有限域枚举

## 问题（已定位，来自 `slice-endpoints` 合入后的探针）
最新 isarch（含切片端点枚举 `a0f5d447`，已合入，isla `e6d54464` 之前）的全符号 LOAD 120/300 秒探针（`result.md` "切片端点的有限域组合枚举" 一节，产物 `.worktree/isla-slice-endpoints-20261119/artifacts/width/probe-120/` 与 `probe-300/`）：`vmem.sail:88` 与 `:404` 的枚举终止已为 0。`translateAddr@13` 报 `smt_error` 的根还有 21/30 个（由 699 步推进到 44,156 步），这两档**唯一**的无 SMT 终止位置是冻结 IR 的 `lib/concurrency_interface/read_write_v1.sail:182`：把 `request.size` 传给 `read_mem` 的第四个参数，长度重试仍走 `symbolic_value_enumeration` 的未认证出口。此前 nosmt-long2/3 的日志里也有同类终止（LOAD 的 `read_write_v1.sail:182:20`；STORE 53 条 `sys/vmem_utils.sail:224:30`）。STORE 在新头上 105 秒就探索完毕，但留下 332 条这类枚举错误，所以不是完整 DAG：**把这类终止清零就可能让 STORE 先生成完整 DAG。**

## 目标
弄清 `request.size` 的来源（Sail 访存请求的 `size`：由指令宽度/`width` 参数、PTE 读宽 `4`/`8`、CLINT 4/8 字节、`checked_mem_read` 的参数等派生的整数/位向量，经 `%i`↔`%i64`↔`bv` 转换与 `zero_extend`/`ones`/乘加传到 `read_mem` 的第四个参数），为什么现有有限域识别（含 `slice-endpoints` 新增的共享输入派生/ITE/算术组合）没有给出有限候选，并让它在无 SMT 下能枚举（候选 `{1,2,4,8,16…}` 或各调用点的实际值域），然后在该调用处按候选分别执行并在指令内汇合（复用 `executor/concrete_values.rs` 的指令级候选汇合，`consumer-no-split`），读事件、访问区间、内存读足迹正确。通用实现：不特判 RISC-V/函数名/PC/`read_mem`；不加探索限额；不使用环境变量；SMT 与无 SMT 共用逻辑；候选须受原前缀约束与活动守卫，`Unknown` 仍保留原出口。

## 任务
1. 工作树 `.worktree/isla-read-size-20261119`，分支 `perf/read-size-20261119`，基于 isla 当前 `isarch` 头；release 构建，官方 Z3 5.4。
2. 复现与定位：本机 T32，原 IR 全符号 LOAD，无 SMT，120 秒；STORE 也跑一次 120 秒（新头上 STORE 探索应在约 2 分钟内收尾，记录 `execution_error`/`no_smt_terminated_path` 的全部位置与计数，按 source 位置分组，至少列前 10 名，覆盖 `read_write_v1.sail:182`、`sys/vmem_utils.sail:224` 及其它）。找出每个位置对应的 Sail 源码与 IR 定义链，分类：(a) 同一机制（长度/宽度参数）；(b) 其它机制。
3. 对（a）：红灯测试（新增测试文件，勿堆进已有大文件）：构造最小 IR/Sail 夹具，让一个由有限域整数（如 {1,2,4,8}）经转换传到外部原语的长度参数；无 SMT 下应实际 SMT 查询为 0 地枚举并汇合；候选与前缀约束对应；`Unknown` 不被误当有限域；读事件按候选守卫投影，每候选守卫互斥覆盖；路径数合理（同结果合回）。再实现。对（b）：写报告并给出建议（若同属"有限域识别缺口"且改动小，则一并处理）。
4. 场景：在 `isla/test/path-merge/scenarios/` 新增 H 组最简场景（带符号长度的访存读/写，期望按"能合并就合并"写），更新 README 索引。
5. Z3 用官方 5.4（链接到系统 4.13 时只对测试二进制设 `LD_PRELOAD` 指向 `/home/baiyifan/.local/opt/z3-official-d6c9b4fbb/lib/libz3.so.5.4`，不要对 cargo 设；先记基线失败清单，只报新增失败）。区域串行测试、有限域测试、`nested_merge_` property（B64/B129）、场景全量（`--bitvector both`）通过。
6. 语义签收：PMP=2 judge（逐路径 600 秒，T32，本机），与既有签收一致（样例 0 接纳 0 次，样例 1 唯一接纳，守卫与后态唯一）。
7. 观察数据：新头 STORE 120 秒、LOAD 120/300 秒：枚举终止数、`smt_error`、`translateAddr@13` 根结束/成功、区域根成功、RSS，以及是否 STORE 已无执行错误（完整 DAG 的前提）；写下一处阻塞。

## 规矩
中文；遵循 `isla/CLAUDE.md`（防御性编程，不要 fallback；新代码放合适文件；复用已有抽象；`cargo fmt`）；本机运行，不用 scheduler，不用 flock（本机另有其他任务，不要碰其进程与文件）；git 写操作只在工作树分支；不留后台进程；单步 30 分钟无进展就停下写报告。汇报先结论后例子，结果写入 result.md 新章节并给链接。
