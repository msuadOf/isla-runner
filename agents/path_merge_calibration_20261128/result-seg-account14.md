# f41ed31b 后续段译址分账

**冻结 SD、LOAD 的共享首段均约 29.75 秒，`n=4` 第四段分别到了 94.60、93.67 秒，都是首段的约 3.2 倍。** 每窗候选赋值仅从 1,208 变到 1,212，进入断言循环的组合仅从 324 变到 325。主要增长来自每组赋值处理的历史断言和原生表达式。到第四段，原生子图未命中重算从每窗约 18 万节点升至 1,100 万以上。LOAD 始终读取初始 RAM `s0`，与 SD 出现同量级增长。 [SD 逐窗数据][sd-long] · [LOAD 逐窗数据][load-long]

**第四段共有的五个热点依次是 `pt_walk@411`、`neq_int@1`、`pt_walk@253`、`pt_walk@24`、`pt_walk@316`。** 联合投影解释了两组第四段相对首段约 66% 的墙钟增量。联合投影内增量前五为**原生子图投影**（SD／LOAD 约 +16.1／15.9 秒）、**选择图构建**（+9.5／9.7 秒）、**候选逐断言处理的其余部分**（+7.4／6.8 秒）、**残余合取化简判假**（+5.6／5.6 秒）、**前提依赖准备**（+2.2／2.2 秒）。SD 第三段另有一处探针计入的 9.83 秒长尾，事件将其定位到义务前缀扫描后、下一条诊断前。 [SD 热点][sd-hot] · [LOAD 热点][load-hot] · [前缀事件][gap]

建议优先评估两项结构改法。第一项共享同一次证明内、使用同一组有效替换的原生子图投影，第四段若能消去 50%–75% 的投影耗时，约省 **8–12 秒**。第二项按可产生有限上界的被比项索引断言，优先覆盖 PMP 区间比较，第四段估计约省 **3–5 秒**。这两项为设计估算。正式 1.5 倍门槛以 `n=8` 后段为准。本轮按简报在 `n=4` 第四段收齐即结束，`n=8` 的版本内细分尚待验证。 [修法依据](#候选修法) · [a491b13c 的 n=8 历史墙钟](result-join-check10.md#sdram-写入)

## 按窗口排前五

每格是相对同次运行共享首段的独占墙钟增量，单位秒。长档是后续各表的主数据。短档的各站点时间受共享机负载和个别长尾影响，保留并列。四份前五表逐项给出 Rust 函数与行号、Sail 位置、完整 IR、首段和后段的 IR 执行次数、操作次数、规模计数和耗时。 [SD 短档][sd-hot-short] · [LOAD 短档][load-hot-short] · [SD 长档][sd-hot] · [LOAD 长档][load-hot]

| 档次／输入 | 片内窗口 | 第 1 | 第 2 | 第 3 | 第 4 | 第 5 |
| --- | --- | --- | --- | --- | --- | --- |
| 短档／SD | `n=2` 第 2 段 | `pt_walk@411` +3.07 | `pt_walk@253` +1.64 | `neq_int@1` +1.25 | `pt_walk@316` +1.22 | `pt_walk@267` +1.16 |
| 短档／SD | `n=4` 第 2 段 | `pt_walk@411` +4.11 | `translateAddrWithPBMT@161` +2.79 | `pt_walk@253` +2.39 | `pmpCheck@80` +2.24 | `neq_int@1` +1.75 |
| 短档／LOAD | `n=2` 第 2 段 | `pt_walk@411` +2.69 | `neq_int@1` +1.40 | `pt_walk@253` +1.39 | `pmpCheck@80` +1.17 | `pt_walk@24` +1.08 |
| 短档／LOAD | `n=4` 第 2 段 | `pt_walk@411` +2.98 | `pmpReadAddrReg@42` +2.75 | `neq_int@1` +1.69 | `pmpCheck@80` +1.64 | `pt_walk@253` +1.58 |
| 长档／SD | `n=2` 第 2 段 | `pt_walk@411` +2.33 | `pmpCheck@80` +1.91 | `pt_walk@253` +1.43 | `neq_int@1` +1.26 | `pt_walk@534` +1.09 |
| 长档／SD | `n=4` 第 2 段 | `pt_walk@411` +2.61 | `neq_int@1` +1.46 | `pt_walk@253` +1.45 | `pmpMatchAddr@18` +1.36 | `pmpRangeMatch@7` +1.12 |
| 长档／SD | `n=4` 第 3 段 | `pt_walk@475` +9.83 | `pt_walk@411` +5.91 | `neq_int@1` +2.59 | `pt_walk@253` +2.50 | `pt_walk@24` +1.93 |
| 长档／SD | `n=4` 第 4 段 | `pt_walk@411` +7.77 | `neq_int@1` +4.95 | `pt_walk@253` +3.56 | `pt_walk@24` +3.22 | `pt_walk@316` +2.96 |
| 长档／LOAD | `n=2` 第 2 段 | `pt_walk@411` +2.01 | `neq_int@1` +1.38 | `pt_walk@253` +1.37 | `pmpCheck@80` +1.29 | `pt_walk@24` +1.03 |
| 长档／LOAD | `n=4` 第 2 段 | `pt_walk@411` +2.48 | `pt_walk@253` +1.60 | `neq_int@1` +1.42 | `pt_walk@535` +1.22 | `pmpCheck@80` +1.22 |
| 长档／LOAD | `n=4` 第 3 段 | `pt_walk@411` +5.25 | `neq_int@1` +3.18 | `pt_walk@253` +2.69 | `pt_walk@24` +2.26 | `pt_walk@90` +2.09 |
| 长档／LOAD | `n=4` 第 4 段 | `pt_walk@411` +7.89 | `neq_int@1` +4.07 | `pt_walk@253` +3.67 | `pt_walk@24` +3.20 | `pt_walk@316` +3.18 |

第四段五处的主体都走 `try_concretize_bool_exp` → `check_sat_with_strategy` → `visit_combined_values` → `Rewrites::substitute_subgraphs`。下面每对数都是共享首段 → `n=4` 第四段。原生节点为子图改写缓存未命中时重新计算的节点，跨调用可以重复。冻结 IR 的行号和 Sail 表达式由原 IR 与执行站点对齐。 [整数比较][primop] · [布尔证明][bool-check] · [联合投影][joint] · [原生代入][native-project]

| 站点 | Sail 触发点及冻结 IR | IR 次数（两组） | SD 站点秒／重算节点 | LOAD 站点秒／重算节点 |
| --- | --- | ---: | --- | --- |
| `pt_walk@411` | `sys/vmem.sail:153`，叶 PPN 拼接前的 `level > 0`。 `zz4183 = zgt_int(zz4185, zz4184)` | 17 → 17 | 0.53 → 8.30／31,566 → 2,446,999 | 0.53 → 8.42／31,688 → 2,388,236 |
| `neq_int@1` | `sys/vmem_pte.sail:102`，NAPOT 保留编码检查 `level != 0`。进入 `flow.sail:78` 的 `zz40 = zeq_int(zx, zy)` | 5 → 5 | 0.48 → 5.43／83,652 → 1,289,887 | 0.50 → 4.57／83,652 → 1,291,235 |
| `pt_walk@253` | `sys/vmem.sail:136`，选叶 PPN 索引宽度。 `zz4108 = zeq_int(zz4115, zz4114)` | 5 → 5 | 0.23 → 3.78／16,870 → 1,508,657 | 0.23 → 3.91／16,870 → 1,482,245 |
| `pt_walk@24` | `sys/vmem.sail:87`，选 VPN 索引宽度。 `zz45 = zeq_int(zz412, zz411)` | 5 → 5 | 0.15 → 3.37／12,493 → 1,169,781 | 0.18 → 3.38／12,493 → 1,145,322 |
| `pt_walk@316` | `sys/vmem.sail:140` 的超级页切片宽度选择，比较指令的 IR 源注定位到 `flow.sail:73`。 `zz4140 = zeq_int(zz4147, zz4146)` | 4 → 4 | 0.13 → 3.09／54 → 1,273,775 | 0.13 → 3.31／54 → 1,279,132 |

- **PMP 的两个开销。** `pmpCheck@80` 是 `pmp_control.sail:123` 的 `PMP_NoMatch` 分支，IR 为 `jump @neq(zPMP_NoMatch, zz434) goto 83`。SD 长档从首段到 `n=2` 第二段，指令均执行 384 次，站点从 6.09 到 8.00 秒。它包含较重的 `Ast::simplify_native`。另外，`pmpRangeMatch@4/@7/@14/@21` 的四条 `zlteq_int` 都进入 `Graph::build_definition`，合计每窗 6,144 次，SD 用时 **1.24／3.43／4.95／6.73／7.95 秒**，LOAD 为 **1.21／2.97／4.83／6.92／7.99 秒**，窗口顺序同下表。这些比较在本轮站点数据中均未走到联合前提枚举。 `@7` 在 `pmp_control.sail:50` 执行 `zz43 = zlteq_int(zend_, zaddr)`，构图始终 1,536 次，SD 由 0.40 到 2.38 秒，LOAD 由 0.40 到 2.37 秒。 [SD 逐站点操作][sd-ops] · [LOAD 逐站点操作][load-ops] · [构图][build-choice] · [原生化简][simplify]
- **SD 第三段长尾。** `pt_walk@475` 为 `vmem.sail:161` 的 NAPOT PPN 低位更新，IR 为 `zz4182 = zupdate_subrange_bits(zz496, zz4214, zz4215, zz4216)`。首段和后段各执行 3 次，`preceding_prefix` 各调 3 次，探针计到的定义处理各 12 次、原生化简各 3 次。后段的 9.83 秒集中在一条 `ls_walk_prefix` 事件计好约 29 微秒之后，到随后的 `ls_walk_obligation` 之间。该次实际扫描 12 条事件，只纳入 1 条断言。这段时间覆盖探针序列化和输出，现有记录无法再分出 I/O 与线程等待。SD 第四段同站点前缀耗时约 0.0002 秒。 [长尾两条事件][gap] · [前缀计算][obligations] · [日志输出][diagnostic-log]
- **另两处短档长尾。** SD 的 `translateAddrWithPBMT@161` 和 LOAD 的 `pmpReadAddrReg@42` 分别增加 2.79 和 2.75 秒，长档同窗未进入前五。这两笔的大部分墙钟只能定位到 `Instr::Jump` 分派，具体子阶段缺少计时。 [SD 短档明细][sd-hot-short] · [LOAD 短档明细][load-hot-short] · [跳转分派][jump]

## 联合投影与段号

窗口边界为 SD `vmem_write_addr@94 → @95`、LOAD `vmem_read_addr@137 → @138`。两档的所选窗口都在各自同一个 worker、同一个访存调用内，每窗记录五次页表读取。短档 SD 为 **43.38／66.33／91.38 秒**，LOAD 重跑为 **30.04／55.26／67.33 秒**。长档同窗口的候选与前提计数逐项复现。 [SD 短档][sd-short] · [LOAD 短档][load-short] · [SD 长档][sd-long] · [LOAD 长档][load-long]

下表单位为秒。原生投影和残余化简各自含内部调用，其它分项用独占时间。全窗原生化简横跨多个阶段，可单独比较，包含残余化简内部的原生时间。子图规模采样约占每窗 0.05–0.63 秒。十个长档窗口的原生 Z3 check 均为 0。 [SD 逐阶段][sd-stage] · [LOAD 逐阶段][load-stage]

| 输入 | 窗口 | 整窗 | 联合投影合计 | 构图 | 原生投影 | 逐断言其它 | 残余化简 | 前提依赖准备 | 全窗原生化简 | 构造残余合取 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SD | 共享首段 | 29.74 | 3.78 | 1.79 | 0.26 | 0.82 | 0.57 | 0.21 | 11.18 | 0.01 |
| SD | `n=2` 第 2 段 | 56.17 | 17.42 | 4.86 | 5.48 | 3.01 | 2.40 | 0.91 | 15.95 | 0.03 |
| SD | `n=4` 第 2 段 | 60.63 | 20.51 | 7.03 | 5.62 | 3.51 | 2.57 | 0.97 | 14.92 | 0.03 |
| SD | `n=4` 第 3 段 | 85.10 | 32.82 | 9.63 | 10.58 | 5.31 | 4.20 | 1.65 | 17.34 | 0.04 |
| SD | `n=4` 第 4 段 | 94.60 | 46.66 | 11.29 | 16.40 | 8.23 | 6.16 | 2.40 | 20.00 | 0.06 |
| LOAD | 共享首段 | 29.75 | 3.91 | 1.75 | 0.29 | 0.90 | 0.61 | 0.22 | 11.19 | 0.01 |
| LOAD | `n=2` 第 2 段 | 52.98 | 16.77 | 4.27 | 5.31 | 3.11 | 2.33 | 0.95 | 14.90 | 0.03 |
| LOAD | `n=4` 第 2 段 | 60.10 | 20.14 | 6.87 | 5.60 | 3.37 | 2.58 | 0.94 | 15.02 | 0.03 |
| LOAD | `n=4` 第 3 段 | 78.98 | 34.75 | 9.94 | 11.44 | 5.91 | 4.22 | 1.73 | 17.82 | 0.05 |
| LOAD | `n=4` 第 4 段 | 93.67 | 46.09 | 11.45 | 16.15 | 7.73 | 6.18 | 2.42 | 20.01 | 0.06 |

对应简报中的 13–20 秒，第二段四窗最重的增量来自原生投影、构图和逐断言循环。实测三个分项在第二段分别用 **5.31–5.62、4.27–7.03、3.01–3.51 秒**，另有残余化简 **2.33–2.58 秒**。原生投影到第四段升至 **16.15–16.40 秒**，首段为 0.26–0.29 秒。同期构图尝试仅由 13,291 增到 13,309 次，其中真正整理联合前提的证明由 93 增到 95 次。残余整体判假由 108 增到 109 次，`Z3_mk_and` 构造合取最多 0.06 秒，后段多出的 5.6 秒集中在判假时化简更长的合取。全窗原生化简次数在 3.95 万至 4.08 万，秒数由约 11.2 到约 20.0。 [SD 操作明细][sd-ops] · [LOAD 操作明细][load-ops] · [残余合取][residual] · [结构化简][structural]

| 输入 | 窗口 | 扫描／纳入普通断言 | 候选赋值／进入逐断言 | 候选访问断言及绑定 | 残余合取项总计／单候选最大 |
| --- | --- | ---: | ---: | ---: | ---: |
| SD | 共享首段 | 18,921 / 15,721 | 1,208 / 324 | 30,625 | 28,549 / 327 |
| SD | `n=2` 第 2 段 | 53,332 / 47,186 | 1,212 / 325 | 77,696 | 71,901 / 667 |
| SD | `n=4` 第 2 段 | 86,677 / 48,041 | 1,212 / 325 | 78,965 | 73,170 / 676 |
| SD | `n=4` 第 3 段 | 116,697 / 77,966 | 1,212 / 325 | 123,380 | 113,742 / 991 |
| SD | `n=4` 第 4 段 | 146,717 / 107,891 | 1,212 / 325 | 167,795 | 154,314 / 1,306 |
| LOAD | 共享首段 | 18,921 / 15,721 | 1,208 / 324 | 30,625 | 28,549 / 327 |
| LOAD | `n=2` 第 2 段 | 52,002 / 45,856 | 1,212 / 325 | 75,722 | 69,927 / 653 |
| LOAD | `n=4` 第 2 段 | 85,062 / 47,946 | 1,212 / 325 | 78,824 | 73,029 / 675 |
| LOAD | `n=4` 第 3 段 | 115,557 / 78,346 | 1,212 / 325 | 123,944 | 114,306 / 995 |
| LOAD | `n=4` 第 4 段 | 146,052 / 108,746 | 1,212 / 325 | 169,064 | 155,583 / 1,315 |

| 输入 | 窗口 | 原生掩码 DAG 节点累计 | 子图节点访问／未命中重算 | 最大项数残余的抽样 DAG 节点峰值 | 活动守卫源节点累计／单证明最大 | 页表所读 RAM／最长 Store 链／去重 Store／ITE |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| SD | 共享首段 | 822,595 | 259,462 / 178,639 | 17,098 | 2,700 / 43 | s0 / 0 / 0 / 0 |
| SD | `n=2` 第 2 段 | 2,710,943 | 4,582,809 / 3,927,040 | 36,793 | 10,328 / 123 | s62172 / 4 / 4 / 1 |
| SD | `n=4` 第 2 段 | 2,864,304 | 4,919,651 / 4,220,861 | 38,394 | 11,848 / 139 | s127522 / 2 / 2 / 0 |
| SD | `n=4` 第 3 段 | 4,609,493 | 9,091,886 / 7,675,209 | 57,069 | 8,333 / 102 | s186890 / 4 / 4 / 0 |
| SD | `n=4` 第 4 段 | 6,352,293 | 13,315,742 / 11,170,733 | 75,721 | 8,333 / 102 | s248477 / 6 / 6 / 0 |
| LOAD | 共享首段 | 823,005 | 259,580 / 178,791 | 17,129 | 2,700 / 43 | s0 / 0 / 0 / 0 |
| LOAD | `n=2` 第 2 段 | 2,680,982 | 4,421,534 / 3,790,868 | 36,465 | 10,328 / 123 | s0 / 0 / 0 / 0 |
| LOAD | `n=4` 第 2 段 | 2,847,137 | 4,910,882 / 4,221,324 | 38,236 | 11,848 / 139 | s0 / 0 / 0 / 0 |
| LOAD | `n=4` 第 3 段 | 4,595,461 | 8,992,905 / 7,593,756 | 56,949 | 8,333 / 102 | s0 / 0 / 0 / 0 |
| LOAD | `n=4` 第 4 段 | 6,341,396 | 13,104,403 / 11,015,497 | 75,639 | 8,333 / 102 | s0 / 0 / 0 / 0 |

- **断言随段号累积。** `n=4` 第 2 → 3 → 4 段，SD 进入译址时观察到的断言根为 **665 → 941 → 1,217**，LOAD 为 **684 → 964 → 1,244**。证明纳入的普通断言在后两段约每段再加 3 万条次。该计数跨证明重复，相同断言还会随候选多次被访问。依赖掩码的节点按每次证明去重后累计，子图重写节点按调用累计。残余 DAG 每次证明抽取合取项最多的可化简候选，按原生应用节点去重，再报告各窗峰值。 [SD 计数][sd-counts] · [LOAD 计数][load-counts]
- **守卫与 RAM 的对照。** 后段活动守卫在 `n=4` 第二段达到峰值，第三、四段降到单证明最多 102 个源节点。SD 的选定数组含 2 → 4 → 6 层逐字节 `Store`，LOAD 各窗的链深始终为零。两者第四段原生投影的节点数、时间接近。守卫节点只计当场源式，缩写等式的右侧仍可随普通断言进入原生掩码和残余。 [SD 原生数组形状][sd-long] · [LOAD 原生数组形状][load-long] · [RAM 选边][ram]

## 候选修法

1. **把同一证明内的原生子图投影共享到有效替换集合。** `arithmetic.rs:978` 对每个候选逐条调用原生投影，`rewrites.rs:315` 逐根建工作表，`rewrites.rs:427` 越过 65,536 条后整表清空。利用已算出的依赖掩码，把同一证明中节点实际使用的有序锚点赋值交给同一工作表。用原生节点身份、有序实际替换和布尔折叠模式作键，按需供给原断言循环，避免清表后重算当前证明的共享后代。证明结束后释放本证明引用，固定内存预算下可继续使用现有分块路径。保留父锚点优先、代入值不再递归、量词的原生入口、源式代入、原断言顺序和最终残余。给定相同原生节点和替换，这些条件保持每条投影与认证输入相同。目标将第四段约 1,100 万个未命中节点降到约 110 万。先统计节点与有效替换键的唯一组合数，再据可共享比例判断能否达到该目标。若能省掉 50%–75% 的原生投影时间，第二段约省 **3–4 秒**，第四段约省 **8–12 秒**。 [候选循环][candidate] · [投影实现][native-project] · [缓存水位][native-clear]
2. **给 PMP 等构图中的有限上界查找加按被比项的断言索引。** 在 `prefix_index.rs:729` 的 `assertion_bound` 入口按 `Position` 查找可能给当前目标产生有限上界的断言。构图的 `arithmetic.rs:214` 在原定义无法构图时会走到这个入口。即使符号上界已有增量缓存，新符号和缺少符号键的表达式仍会扫前缀。登记时按 `finite_domain.rs:193` 的极性、等式和切片形态建立保守索引，能产生空域的目标无关断言和无法分类的式子照常扫描。命中项仍按原逆序调用 `bound`，活动守卫以及回滚、重绑、守卫包装沿用原有可见性边界。只有确认 `bound` 会返回未知上界的项才省掉访问，候选的上界、顺序和空域逻辑因此保留。先测 PMP 构图实际访问的断言条数、索引命中数和回滚重扫量，目标把这三类中可省的扫描压到原来的十分之一。四个 `pmpRangeMatch` 站点在第四段共有约 6.7 秒构图增量，若上界扫描索引能消去其中 45%–75%，估计约省 **3–5 秒**。构图子阶段的占比仍待定点测量，这个收益以实测的四站点总增量为上界。 [构图溯源][build-choice] · [上界缓存][bounds-index] · [有限上界语义][bound]

## 运行及证据

- 基点为 Isla `f41ed31b35f6b8bb6ae9dc3ac90953580cffac03`，独立工作树为 `.worktree/isla-seg-account14-20261129`。coi-prune11 最终探针补丁含已合入的两项生产优化，三处冲突文件的探针版本以补丁原基点 `6f3df128` 重建，核对相应生产文件在补丁最终构建基点 `720a67d8` 与 `f41ed31b` 的内容一致后移植。新探针只计量阶段、规模和 RAM 形状。Rust 1.93.1，Z3 5.4.0 `d6c9b4fbb`，`CARGO_PROFILE_RELEASE_DEBUG=0 cargo build --offline --locked --release --bin isarch -j 8`。构建使用独立 `/tmp` 目录，采集结束后清理。 [可应用的探针补丁][patch] · [构建日志][build-log] · [链接信息][link-log]
- 沿用 coi-prune11 冻结 RV64D IR 与各自 TOML，SD 为 `STORE / 0x0020b023`，LOAD 为 `LOAD / 0x0000b103`。本机 `public-Super-Server`，`-T 32`，default tactic，detail 诊断，短档程序／调度外限 600／630 秒，长档 1200／1230 秒。选同一次长档的共享首段作对照，以减少共享节点负载变化带来的偏差。两项长档最后一窗的进程峰值 RSS 约 2.73／2.71 GiB。 [IR 来源][provenance] · [SD 长档命令][sd-argv] · [LOAD 长档命令][load-argv]
- 首轮共享队列在 LOAD 收到两窗后取消该任务，保留其完整窗口。SD 短档已写完三窗，包装器发 TERM 后超过 15 秒宽限并结束子进程，isarch 码 `-9`，队列记 error。此后使用本任务的本机 scheduler，LOAD 短档重跑收齐三窗，包装器按证据完整条件收尾，isarch 在 8 秒宽限后为 `-9`。两项长档分别在 **389.69／379.15 秒**完成窗口采集并发 TERM，自行退出 124，scheduler 确认两项已退出。所有排名均用已完成窗口。本轮交付译址分账与两项修法设计，探针留在独立工作树。 [队列终态][queue] · [SD 短档退出][sd-exit-short] · [LOAD 短档重跑退出][load-exit-short] · [SD 长档退出][sd-exit] · [LOAD 长档退出][load-exit]

[primop]: ../../isla/isla-lib/src/primop.rs#L145
[bool-check]: ../../isla/isla-lib/src/smt.rs#L4171
[joint]: ../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L783
[build-choice]: ../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L214
[candidate]: ../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L978
[residual]: ../../isla/isla-lib/src/smt/finite_domain/arithmetic.rs#L1079
[native-project]: ../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L315
[native-clear]: ../../isla/isla-lib/src/smt/finite_domain/rewrites.rs#L427
[bounds-index]: ../../isla/isla-lib/src/smt/finite_domain/prefix_index.rs#L729
[bound]: ../../isla/isla-lib/src/smt/finite_domain.rs#L193
[simplify]: ../../isla/isla-lib/src/smt.rs#L1489
[structural]: ../../isla/isla-lib/src/smt/no_smt.rs#L192
[obligations]: ../../isla/isla-lib/src/smt/deferred_assertions.rs#L401
[diagnostic-log]: ../../isla/isla-lib/src/log.rs#L114
[jump]: ../../isla/isla-lib/src/executor.rs#L2648
[ram]: ../../isla/isla-lib/src/smt/join_selection.rs#L251
[sd-short]: ../../output/seg-account14-20261129/sd-600/summary.json
[load-short]: ../../output/seg-account14-20261129/load-600-r1/summary.json
[sd-long]: ../../output/seg-account14-20261129/sd-1200/summary.json
[load-long]: ../../output/seg-account14-20261129/load-1200/summary.json
[sd-hot-short]: ../../output/seg-account14-20261129/sd-600/top-five.tsv
[load-hot-short]: ../../output/seg-account14-20261129/load-600-r1/top-five.tsv
[sd-hot]: ../../output/seg-account14-20261129/sd-1200/top-five.tsv
[load-hot]: ../../output/seg-account14-20261129/load-1200/top-five.tsv
[sd-ops]: ../../output/seg-account14-20261129/sd-1200/ops.tsv
[load-ops]: ../../output/seg-account14-20261129/load-1200/ops.tsv
[sd-counts]: ../../output/seg-account14-20261129/sd-1200/counts.tsv
[load-counts]: ../../output/seg-account14-20261129/load-1200/counts.tsv
[sd-stage]: ../../output/seg-account14-20261129/sd-1200/stage-deltas.tsv
[load-stage]: ../../output/seg-account14-20261129/load-1200/stage-deltas.tsv
[gap]: ../../output/seg-account14-20261129/sd-1200/prefix-gap.json
[patch]: ../../output/seg-account14-20261129/probe.patch
[build-log]: ../../output/seg-account14-20261129/build.log
[link-log]: ../../output/seg-account14-20261129/z3-link.txt
[provenance]: ../../output/seg-account14-20261129/ir-provenance.txt
[queue]: ../../output/seg-account14-20261129/scheduler-final.json
[sd-argv]: ../../output/seg-account14-20261129/sd-1200/argv.json
[load-argv]: ../../output/seg-account14-20261129/load-1200/argv.json
[sd-exit-short]: ../../output/seg-account14-20261129/sd-600/exit.json
[load-exit-short]: ../../output/seg-account14-20261129/load-600-r1/exit.json
[sd-exit]: ../../output/seg-account14-20261129/sd-1200/exit.json
[load-exit]: ../../output/seg-account14-20261129/load-1200/exit.json
