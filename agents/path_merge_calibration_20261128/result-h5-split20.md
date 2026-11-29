# H5 与向量循环控制量拆片（2026-11-29）

## 结论

H5 的 8 个合并格全部由 FAIL 转为 PASS。每格按 1、2、4 段各进入一次，符号循环判定从 3 次降为 0 次。三片分别走 1、2、4 轮，逐轮下标、写入地址、段宽、数据和计数均符合原判据，出口汇成一条路径，`finish_value` 执行一次。全矩阵 1,296 格通过，H5 以外 1,284 格逐格一致，其中 1,272 格的原生 Z3 查询计数完全一致。其余 12 格是 L9 的静态诊断，记录中的工作树路径不同。 [逐格对照](../../output/h5-split20-20261129/matrix-comparison.json)

`RIVVTYPE`、`MVVMATYPE`、`VAESDM` 的目标循环都观察到了具体控制值，四处目标比较的符号判定均为 0。VAESDM 原先在 `set_V_bits` 的循环区域拒绝降到 0，新的主要查询开销来自确认起点与上界的组合。三个向量短档均到限，记录覆盖到限前的循环入口和热点。 [RIVVTYPE](../../output/h5-split20-20261129/vector-r2/RIVVTYPE/result.json) · [MVVMATYPE](../../output/h5-split20-20261129/vector-r2/MVVMATYPE/result.json) · [VAESDM](../../output/h5-split20-20261129/vector-r2/VAESDM/result.json)

冻结 SD 和 LOAD 的拆片站点及计划片数一致，仍为 1、2、4、8 四片。最终候选均进入第 4 片，基线均在第 3 片到限。SD 到达 `n=4` 比基线晚 19.88 秒，LOAD 晚 2.48 秒。四场均到限，整条指令完成墙钟仍缺实测。 [最终冻结对照](../../output/h5-split20-20261129/expanded-frozen-comparison.json)

## 实现

- `isla-lib/src/ir/regions/loop_control.rs:608` 沿调用返回值、字段投影、解构复制和常量加减追踪 H5 的控制量。对于原样返回实参的辅助调用，按 IR 函数体识别。调用后的直通前缀在进入循环前具体化对应字段。
- `isla-lib/src/ir/regions/loop_control.rs:626` 和 `:847` 从比较和回边更新提取实际使用的起点、上界和步长。含控制流的前缀先执行一次，循环头使用已经求值的局部槽。寄存器读及其算术结果也经这个入口处理。
- `isla-lib/src/executor/region_merge/loop_control.rs:607` 复用有限域判定，合取各控制量的候选守卫，再交给已有拆片及汇合逻辑。只有值域已证明穷尽的量才装入具体值。数据仍随守卫合并。存在独立控制量时，组合在当前前缀下核对可行性，活动延后查询区域则使用原有出口认证。
- `isla-lib/src/smt/finite_domain.rs:164` 和 `:684` 补充从已证明的小无符号区间投影控制量，供除法、减法等派生值使用。新增投影入口只展开上界能用一字节表示的输入区间，以控制投影开销，原有有限域判定仍先执行。`isla-lib/src/executor.rs:585` 复用结构范围证明检查寄存器向量写入的索引，零扩展后的窄索引落在向量内时可直接继续带守卫写入。

## 向量短测与热点

沿用 vec-loop18 的冻结 RV64D IR、场景 TOML 和只读比较探针。最终候选在本机用 `-T 32`，程序限时 60 秒，调度外限 85 秒。下表的比较次数包含退出比较。元素数由 IR 的比较上界加一还原。热点数字为各 worker 累加，基线为 30 秒档，候选为 60 秒档。 [基线及复现](result-vec-loop18.md) · [最终调度终态](../../output/h5-split20-20261129/final-scheduler-status.json)

| 目标 | 最终入口控制值 | 比较次数 | 符号判定 |
| --- | --- | ---: | ---: |
| RIVVTYPE `init_masked_source@48` | 元素数 4、8、16、32、64、128 | 864 | 0 |
| RIVVTYPE `execute@36718` | 元素数 4、8、16、32、64、128 | 407 | 0 |
| MVVMATYPE `execute@20560` | 元素数 2、4、8、16、32、64、128 | 1,325 | 0 |
| VAESDM `execute@45240` | 组起点与组上界均具体，观察到的含端点上界为 −1 至 4 | 1,506 | 0 |

- **RIVVTYPE** 的循环上界判定已具体化。掩码更新仍是热点，`init_masked_source@58` 成功区域从 550 次、104.48 秒变为 816 次、168.72 秒，原生查询总数均为 184。`masked_add` 范围证明从 52 次、74.67 秒变为 273 次、390.16 秒。 [短测明细](../../output/h5-split20-20261129/vector-r2/RIVVTYPE/result.json)
- **MVVMATYPE** 仍以低半乘积截取和掩码选择的范围证明为主。`mult_to_bits_half` 从 819 次、100.03 秒变为 1,151 次、277.42 秒，`masked_select` 的两处证明在候选合计 1,070 次、221.05 秒。 [短测明细](../../output/h5-split20-20261129/vector-r2/MVVMATYPE/result.json)
- **VAESDM** 的 `set_V_bits` 区域拒绝由 32 次降为 0。循环入口新增 2,205 次一般查询，合计 16.17 秒。记录到 12 次建立拆片，每种计划片数 64、96、160、288 各出现三次，共观察到 1,350 次具体值装入。这里同时拆实际控制迭代的组起点和组上界，原始 `vl`、`vstart` 和寄存器数据仍随守卫保留。RIVVTYPE 和 MVVMATYPE 按元素数拆片，`vl`、`vstart` 继续参与掩码计算。 [短测明细](../../output/h5-split20-20261129/vector-r2/VAESDM/result.json)

## 冻结 SD 与 LOAD

沿用 seg-account14 的冻结 IR、TOML、指令编码和 default 策略，基线 `b5f437cf` 对最终候选 `60500b2d`。本机 `-T 32`，程序限时 600 秒，调度外限 630 秒。表中时间为从进程启动到记录站点的墙钟，单位为秒。共享机负载会影响读数。 [冻结输入](result-seg-account14.md) · [站点与时间](../../output/h5-split20-20261129/expanded-frozen-comparison.json)

| 指令 | 拆片与计划汇合 | 到达 `n=2` 基线／候选 | 到达 `n=4` 基线／候选 | 候选到达 `n=8` | 到限退出基线／候选 |
| --- | --- | ---: | ---: | ---: | ---: |
| SD `0x0020b023` | `vmem_write_addr@49 → @298` | 43.01／56.17 | 106.34／126.22 | 385.63 | 618.92／609.13 |
| LOAD `0x0000b103` | `vmem_read_addr@94 → @277` | 46.62／44.93 | 108.17／110.65 | 389.93 | 610.51／611.14 |

较早的 H5 单改候选 `386edd4e` 在 SD 到达 `n=4` 时用 199.46 秒。最终候选该点为 126.22 秒，仍高于基线。两轮记录都保留，墙钟验收按实际到达的站点判断。 [H5 单改对照](../../output/h5-split20-20261129/frozen-comparison.json)

## 验证与提交

- **先红后绿**。基准运行器复现 8 个 H5 FAIL，新增 Rust 单测先因找不到循环站点而失败。最终 H5 八个合并格逐轮配对为 `(0,1)`、`(0,2)`、`(1,2)`、`(0,4)`、`(1,4)`、`(2,4)`、`(3,4)`。默认档每个合并格原生查询从 83 降为 14，长档从 4 增为 5。新增的另一项 Rust 单测覆盖由寄存器和算术结果形成的起点、上界和步长。 [Rust 红测](../../output/h5-split20-20261129/rust-red.log) · [矩阵对照](../../output/h5-split20-20261129/matrix-comparison.json)
- **全矩阵**。从上层运行 `make -C isla test-path-merge`，覆盖 B64、B129、default、long 和三种合并模式。首次候选整批被磁盘配额错误中断。核实旧进程已退出并归档调度隔离记录后，用最终候选二进制将 108 个场景分九批跑完，各批沿用同一 Make 入口。L9 的诊断只归一化了工作树前缀。 [配额错误](../../output/h5-split20-20261129/matrix-first-unknown.json) · [九批终态](../../output/h5-split20-20261129/matrix-shards-status.json)
- **库测试与格式**。`cargo test -p isla-lib -- --skip i128_to_i64` 通过，库单测 1,570 项通过，27 项忽略，集成测试和文档测试也通过。`python3 -m unittest discover -s test/path-merge` 通过 28 项。`cargo fmt`、`cargo fmt --check`、`git diff --check` 通过。构建使用 Rust 1.93.1、Sail 0.20.1（`446fb477`）和 Z3 5.4.0（`d6c9b4fbb`）。 [Rust](../../output/h5-split20-20261129/rust-expanded.log) · [Python](../../output/h5-split20-20261129/python-expanded.log)
- **私有分支** `perf/h5-split20-20261129`，基点 `b5f437cf`。`386edd4e` 为 `fix(merge): 按调用返回的循环控制量拆片`，`60500b2d` 为 `feat(merge): 在循环头按已求值的控制量组合拆片`。各项实现和回归测试在同一个对应提交中。
