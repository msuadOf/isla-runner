# 路径合并回归运行器修复结果（2026-11-30）

五项修复已完成。Python 单测 **33 项通过**，完整矩阵覆盖 110 个场景、两种位宽、两套配置和三种模式，共 **1,320 PASS**，无 TODO、FAIL、XFAIL 或 XPASS。新判据在已有 Sail 场景中未发现语义差异，场景期望无需修订。 [逐格结果](../../output/runner-fix33-20261130/full-matrix/results.json) · [单测日志](../../output/runner-fix33-20261130/unit-green.log)

1. 场景期望、同一输入的多条路径、正逆就绪次序、off 对合并、recursive 对 flat 共用一套事件规则。缺省按读写种类、寄存器名、字段路径和值计数，忽略寄存器事件的相对顺序。严格模式比较完整的观测事件序列。原始执行迹保留在路径 JSON 中。
2. 两个顺序开关均关闭时，以抽象调用为界逐段比较访存多重集合。两笔访存在同一段内换序可以通过，少一笔重复访存或移到另一段均会失败。`writes` 简写的实际和期望两侧也应用同一规则。`ordered_events=true` 优先，要求完整交错顺序。
3. 模式对照保留全部生效访存及其属性。`accesses` 只列读或为空时，合并侧多出一笔 RAM 写仍会报错。`accesses` 继续限定场景期望要核对的事件，寄存器观测沿用场景登记的名称与读写种类。
4. 省略形状文件并采用每输入一条完成路径的约定时，核对正常路径的实际分组。两条路径覆盖 `{0,1}` 与 `{0}` 的情况会失败。已登记的断言失败和未捕获异常各自核对，正常路径不能通过重复覆盖弥补错误终态所占的输入。
5. 加载场景时解析一次 `ordered_events`，嵌套的 `path_merge.ordered_events` 优先。执行器配置和期望判据使用同一个有效值。README 同步说明了开关优先级、事件选择范围和各处对照规则。

## 验证与证据

- `python3 -m unittest discover -s test/path-merge` 在最终提交通过 33 项。改动前的夹具已复现合法换序误报、无序访存误报、额外 RAM 写漏报、重叠划分被接纳和嵌套配置不一致。`cargo fmt --check` 与 `git diff --check` 均通过。 [改动前日志](../../output/runner-fix33-20261130/unit-red.log) · [最终单测](../../output/runner-fix33-20261130/unit-green.log) · [格式检查](../../output/runner-fix33-20261130/fmt.log)
- 从验证工作树上层由本机 scheduler 运行 `make -C isla -j4 test-path-merge`，使用 Sail 0.20.1 和官方 Z3 `d6c9b4fbb`。property 每次使用 `-T 2`，每条外部命令外限 30 秒，最终调度外限 1,800 秒。Make 退出码为 0，耗时 702.77 秒。首次主控启动到限，之后因磁盘写入等待改用内存盘存放中间产物，完成后归档。正式矩阵无到限格需要定向重跑。 [Make 日志](../../output/runner-fix33-20261130/full-matrix/make.log) · [调度终态](../../output/runner-fix33-20261130/full-matrix/scheduler/results.jsonl) · [各场景的配置、IR 与执行迹](../../output/runner-fix33-20261130/full-matrix/artifacts.tar.gz) · [IR 来源哈希](../../output/runner-fix33-20261130/full-matrix/model-ir.sha256)
- 循环控制量组合的限额检查属于复核中单列的资源问题。H5 在两种位宽、两套配置的 recursive 与 flat 中均观察到 3 个段数入口，实参为 1、2、4。矩阵未采集展开时的候选组合总数。 [入口调用观测](../../output/runner-fix33-20261130/full-matrix/results.json)

## 交付

私有分支 `perf/runner-fix33-20261130` 基于 `edff4292` 开始，最终整条分支无冲突变基到核对时最新的 isarch `465e5a93`。最终验证的分支头为 `84a0ddf8`，在继承的五个提交之上新增一个提交 `test(path-merge): 各模式对照与场景期望共用同一事件比较规则`。isarch 头是交付分支的祖先，私有工作树干净。 [受测提交](../../output/runner-fix33-20261130/tested-revisions.txt)
