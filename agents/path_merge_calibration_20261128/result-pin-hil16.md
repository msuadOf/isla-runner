# pin-hil16 路径合并回归

**29 个场景共 348 格，340 PASS、8 FAIL。** H5 的四个 off 格通过，八个合并格都未在内联循环入口按 1、2、4 段分组。其余 28 个场景在新版首次矩阵全部通过。Python 单测 28 项通过。提交 `507a4017` 的父提交是运行器里程碑 `6180717e`。 [逐格结果](../../output/pin-hil16-20261129/matrix-results.json) · [单测日志](../../output/pin-hil16-20261129/python-final.log)

28 个有限执行场景都有精确的 off 输入划分。原有的合并划分、局部拒绝与切片判据继续核对。新增检查覆盖逐输入结果、所选寄存器与访存事件的先后、汇合后的实际调用次数、循环入口及轮内实参。I7 的四位投影覆盖全部向量元素，仍独立检查原符号下标的读回值。L9 在全部 12 格中核对无界循环的静态诊断。

## 实现偏差与期望核查

**H5 结果正确，循环入口少了按段数拆分这一步。** Sail 的 `split(low)` 对 0、2、奇数分别产生 1、2、4 段。按该能力应有三个具体入口，分别走 1、2、4 轮。实际八个合并格都只进入一次，段数是符号值。四个 off 格仍有三个具体出口。所有输入的写地址、宽度、数据和计数都正确，尾段调用为 off 3 次、合并 1 次。 [H5 最终矩阵](../../output/pin-hil16-20261129/h5-check/H5/results.json)

| H5 观测 | 期望 | 两个位宽、两种合并模式的实测 |
| --- | --- | --- |
| 进入 repeat 前的段数 | 1、2、4 各一次 | 仅一次，值为符号值 |
| 循环体入口的（下标，段数） | (0,1)，(0,2)、(1,2)，(0,4)、(1,4)、(2,4)、(3,4) | default 为 (0,符号)、(1,符号)、(2,4)、(3,4)。long 为 (0,符号) 和三次 (符号,符号) |
| 以符号值判断循环是否继续 | 分组后 0 次 | default、long 均为 3 次 |

H5 最终两个循环观测函数只读实参并返回 unit，原来的下标初始化、递增和退出判断完整保留。为排除探针对控制流识别的影响，又用同一 B64 程序回放既有的无探针 H5 IR。两套配置的 recursive 都重现 3 次符号判断，与最终场景相同。H5 在 `prop` 内从 `split` 返回元组取字段作为局部循环上界。L2 则把段数传给 `write_segments`，实际正确产生三种入口。初步定位在 `isla-lib/src/ir/regions/loop_control.rs` 的 `Term::source`、`source_for` 和 `executor/region_merge/loop_control.rs` 的 `call`，普通加一计数的上界来源追踪识别形参及其常量加减，H5 的上界来自调用结果字段。 [无探针 default](../../output/pin-hil16-20261129/h5-original-ir/default.stats.json) · [无探针 long](../../output/pin-hil16-20261129/h5-original-ir/long.stats.json) · [L2 对照](../../output/pin-hil16-20261129/matrix/L2/results.json)

**期望核查。** 没有因实测结果调整路径数、入口值或续接次数。首次 H5 探针让下标经过恒等函数。复核时换成独立的 unit 调用，避免改变待识别的循环依赖，8 个合并格仍按原期望记 FAIL。逐场景分析表中，I3、I4 原来只有合并划分，本次从 Sail 分支和生成 IR 推出了两个内层拒绝位置。I6 只存在 255 个可达输入，`0xff` 被 `assume` 排除。off、合并的守卫规格都排除该值。

**观测边界。** H1 的场景文件为每个输入写死一笔读的地址、宽度、数据和结果，并核对扩展后的续接次数。独立检查其 12 格导出的全部路径，每格合计恰有 1 字节和 2 字节读事件各一笔。`loop_entries` 记录 Sail 函数实参，H1 的读站点是平台原语，当前接口无法直接给出原语内部执行组数。因此事件分组有本次证据，内部推演次数仍缺长期判据。I6 的逐输入表要求覆盖所有编码，无法给不可达的 FF 登记结果。长期回归使用可达守卫与原有 Sail 性质，本次另按独立分段公式重放全部 255 个可达结果。 [逐格复核](../../output/pin-hil16-20261129/extra-checks.log) · [复核程序](../../output/pin-hil16-20261129/verify-extra.py)

## 逐场景结果

表中路径数依次为 off、合并。除 L1 和静态诊断 L9 外，每项的尾段实际调用数均按表内路径数核对。L1 数的是四轮中的共同后继。表内地址和写入字节用十六进制。

| 场景 | 能力 | 判据与 Sail 推导 | 期望路径 off／合并 | 新运行器实测 |
| --- | --- | --- | --- | --- |
| H1 | 有限读宽 | mode 定 1／2 字节。假设把 0x1000 的读值定为 byte（两字节时高字节为 0）。512 个输入逐项验读、16 位结果和扩展后续接。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/H1/results.json) |
| H2 | 有限写宽 | mode 定 1／2 字节，同址分别写 CD／ABCD，随后返回 mode。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/H2/results.json) |
| H3 | RAM 与设备互斥 | mode=0、1、2 或 3 对应宽 1、2、4。先写 dev_reg=A5，再由 dev 选择写 RAM 的低位数据或写 dev_reg=78，最后写 out_value=dev。 | 6／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/H3/results.json) |
| H4 | 译址错误提前返回 | x=3 返回 1，零笔写入。其余 x 返回 0，在 1000+x 写 EF、CDEF 或 89ABCDEF。三种成功宽度与错误共用续接。 | 4／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/H4/results.json) |
| H5 | 按地址拆段的内联 repeat | low=0、2、奇数分别走 1、2、4 段。DEADBEEF 按小端落在 2000–2003。按段数各进一次、轮内段数 1×1、2×2、4×4，下标 0×3、1×2、2、3。 | 3／1 | [4 PASS、8 FAIL（入口与轮内分组）](../../output/pin-hil16-20261129/h5-check/H5/results.json) |
| H6 | 读后扩展 | 先在 7000 写 1234，再按 mode 同址读 34 或 1234，最后在 7002 写高字节 00 或 12。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/H6/results.json) |
| I1 | 内层拒绝、外层按标签汇合 | a=0 读 z，两个标签给出 00、11。a=1 给出 10。两组标签 p／q，prop@30 拒绝一次。 | 3／2 | [12 PASS](../../output/pin-hil16-20261129/matrix/I1/results.json) |
| I2 | 多层拒绝 | d 或 a 为 1 得 110，否则 b=1 得 101，再否则 c 选择 000／010。c 两臂均为 p，b 和 a 的内层拒绝位于 prop@49、@36。 | 5／2 | [12 PASS](../../output/pin-hil16-20261129/matrix/I2/results.json) |
| I3 | 四片合成两组 | a=0 读 z 得 00／11，a=1 读 w 得 10／01。两内层分支位于 prop@46、@27，同为 p 或 q 的片段最终共用一次续接。 | 4／2 | [12 PASS](../../output/pin-hil16-20261129/matrix/I3/results.json) |
| I4 | 三标签保持三组 | a=0 读 z 得 000／101，a=1 读 w 得 001／110。两个 q 汇合，p、s 单列。两内层分支位于 prop@46、@27。 | 4／3 | [12 PASS](../../output/pin-hil16-20261129/matrix/I4/results.json) |
| I5 | 保留已经合并的前缀 | a=0 先将 b 写入 prefix_value。bits_str 在 prop@41 触发 UnknownDeferredMode，固化 prop@15 内的一条记录。a=1 直接写 1。两处后态都等于 a OR b。 | 3／2 | [12 PASS](../../output/pin-hil16-20261129/matrix/I5/results.json) |
| I6 | 出口切片、受限输入域 | 独立前提 scratch≠0。x=FF 不可达，x=12 返回 1，其他可达输入返回 2。三个出口各保留 x≠FF、删去独立前提，Sail 性质核对返回值。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/I6/results.json) |
| I7 | 符号下标向量写回 | 按 arm 划分。arm=0 时 saved 四位全零，arm=1 时只有第 i 位为 1。把寄存器逐位拼成四位观测值，同时验原符号下标读回 arm。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/I7/results.json) |
| I8 | 顺序区域的活跃标签 | a 选 s1，b 决定翻转。按 a=b 与 a≠b 两组进入标签比较。输出 a 拼接 a XOR b，逆序选择就绪片段也应相同。 | 4／2 | [12 PASS](../../output/pin-hil16-20261129/matrix/I8/results.json) |
| L1 | 常量四轮逐轮汇合 | 第 i 轮按位 i 加一。16 个输入的结果为置位数。off 每轮尾段调用 2+4+8+16 次，合并后每轮一次。 | 16／1，轮内 30／4 | [12 PASS](../../output/pin-hil16-20261129/matrix/L1/results.json) |
| L2 | 只按段数拆循环 | 三种 n 分别执行 1／2／4 笔写，入口实参 [1,2,4]，循环判断均具体，退出后共用计数写回。 | 3／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L2/results.json) |
| L3 | 等控制、异数据 | 四个输入选 11、22、44、88，均写 6000、6001 后返回所选字节。write_twice 是数据选择后的续接。 | 4／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L3/results.json) |
| L4 | 段数与数据独立 | 三种段数与两种数据构成 off 的 6 组。各 n 只进入一次循环，按小端截取所选字，输出计数 n。 | 6／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L4/results.json) |
| L5 | 嵌套循环 | 外层固定两轮，每轮由对应位选内层次数 1／2。write_inner 实参 [1,1,2,2]，总计数为 2 加两位之和。 | 4／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L5/results.json) |
| L6 | 读回已确定的 RAM 分支 | 低位 0 直接失败，两个输出均为 0。低位 1 时写后读 3000，高位选 11／22。保留已有读值依赖判据。 | 3／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L6/results.json) |
| L7 | 逐轮守卫和写后读 | 第 i 轮前需要低 i 位为 1。每次成功写 8000+i、值 i+1，再读 8000 得到 1。首个零的位置或 4 决定返回值。 | 5／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L7/results.json) |
| L8 | 固定三级、按数据提前退出 | 从低位起首个 1 的位置决定 0／1／2，三位全零返回 3。四种出口共用写回。 | 4／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L8/results.json) |
| L9 | 无界循环静态诊断 | spin 的 keep_going 在循环体内不变，为真时无有限上界。核对函数、源码第 11 行与符号。 | 静态诊断 | [12 PASS](../../output/pin-hil16-20261129/matrix/L9/results.json) |
| L10 | 首轮改写剩余次数 | 共享首轮 count=0。之后剩 2／1 轮。写地址下标应为 [0,1,1,2]，轮首 remaining 为 [3,2,1,1]。两输入分别写三次、两次 51。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L10/results.json) |
| L11 | 上轮写入决定提前退出 | 第 0、1 轮写 x 的对应位，从第 1 轮起先读上笔字节，读到 1 立即返回。输入 0、1、2、3 的结果为 3、1、2、1，逐笔写读顺序由此确定。 | 3／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L11/results.json) |
| L12 | 重复使用同一段数 | write_first、write_second 各按 [1,2] 进入。两循环之间共用一次 write_middle，第二次结束后写 9600，值为 n。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L12/results.json) |
| L13 | while 与 repeat 的零轮差异 | n=0 时分别 0／1 轮，n=2 时各 2 轮。两个循环入口各 [0,2]，拼接结果 0001／1010。 | 2／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L13/results.json) |
| L14 | 有限深度递归 | n∈[0,3]。从 n 逐层递减到 1，每层向 9900+当前层 写 65。深度 0 无写。最外层返回 n 后共用写回。 | 4／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L14/results.json) |
| L15 | 段数与提前退出 | 低位给出 1／2 段，高位决定在读后提前返回 FF。正常时每段读上次写值再加一，同址末值 11／12。 | 4／1 | [12 PASS](../../output/pin-hil16-20261129/matrix/L15/results.json) |

## 版本、运行和工作树

- 分支 `perf/pin-hil16-20261129`，最终提交 `507a4017b54c027bf19d3adb4946a1bd7d580774`。任务使用 `.worktree/isla-pin-hil16-20261129`，Cargo 使用其 `target/`。初始基点 `007da853` 与里程碑 `6180717e` 均以 `f41ed31b` 为父提交。rebase 时跳过被新里程碑取代的旧运行器提交，保留本组修改。最终增量为 25 个 Sail 场景、28 份 off 形状、1 份 I6 合并形状。
- 使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）、Z3 5.4.0（`d6c9b4fbb`）。逐场从该工作树运行 `make test-path-merge PATH_MERGE_FILTER='^场景编号-'`。每场均含 B64、B129，default、long，以及 off、recursive、flat。I8 还检查了逆序选择就绪片段。H5 最终采用 `h5-check/H5` 的 12 格，其余使用 `matrix/<编号>`。 [Make 入口与限时](../../output/pin-hil16-20261129/run-short.py) · [构建日志](../../output/pin-hil16-20261129/build-final.log)
- 早期整批 scheduler 提交限时 900 秒、外限 930 秒，controller 在派发前退出。随后将验收拆为逐场短测，每场程序限时 120 秒、外限 130 秒，使用既有 Make 配置，每次 property 调用使用默认的两个线程。全部 348 格均取得执行结果。 [调度日志](../../output/pin-hil16-20261129/scheduler-base.log)
- `python3 -m unittest discover -s test/path-merge` 通过 28 项，`git diff --cached --check` 通过。无探针回放使用已留存的 IR，未另建基线源码树。报告与运行证据保存在父仓库的本任务目录。验收完成后已用 git worktree remove 清理该工作树及其构建产物，私有分支保留供合入审查。
