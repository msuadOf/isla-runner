# judge 成本诊断与通用保守预筛

**初始 corpus 认证约快8.8倍，固定32个mutant认证约快18.2倍；64＋32份输入的全部认证输出逐字段一致。** 主要成本是每个输入遍历3535条路径的前态绑定和SMT，恢复约占6.4%，读取架构后态不足0.001%。新增通用预筛先证明明显冲突，剩余候选继续完整judge，未改变认证语义。

**真实消融：旧版30分钟完成32个硬件mutant；优化版25.6分钟提前收尾时完成76个，故30分钟内至少76个，观察数量为旧版的2.38倍。** 没有把纯认证18.2倍当整条流程收益，也没有外推提前停止后的剩余时间。76个中70 agree、6个模型／硬件观察分歧；取消造成的20个基础设施失败全部排除，未写全硬件PASS。前32个输入、认证和硬件观察均与旧版相同。本任务全部计算已确认退出，无在途队列。


## 受测版本与边界

- 新树 `.worktree/isla-ablation-judge` 从主线 `96c41a826c02937cd11973d734af0fcba053b86b` 起，含已合入查询去重。独立 `CARGO_TARGET_DIR=target-judge-cost`；未提交、未合并，不改其他工作树、T1、fullsym配置／任务或scheduler实现。
- 为执行同一消融，移入原ablation树运行所需的已有Rust前置（fuzz、取点／输入域、随机代表导出及“先匹配候选再要求完整字段”）。保留当前主线PMA目标接口。继承与本次增量分别在 [inherited.patch](inherited.patch)、`inherited-source/`、[baseline-instrumentation.patch](baseline-instrumentation.patch)、[optimization.patch](optimization.patch)、`candidate-source/`。
- 对照基线和候选使用相同继承前置、同Z3、同LOAD 3c缓存3535路径、7108段、同IR和配置、64个相同entry和32个已有mutant、batch32、4090、T32。仅预筛和恢复前选择候选有差异。原64 entry的类号有空洞，JudgeOnly实验副本仅重排兼容编号，原指令、前态、后态及原文件不变，见 [corpus-local-id-map.json](corpus-local-id-map.json)。
- 编译工具和基点见 [versions.json](versions.json)。IR／配置及缓存的既有来源记录见 [cache-manifest-source.json](cache-manifest-source.json)；实际路径映射在各task.json。文件身份只记录来源，未自行重算哈希或增加有效性门槛。
- 此消融在途实现按路径分区，每批恢复一条路径并处理整批后释放；主线原框架是每线程保存全部solver。必须区分两者，不能把本轮基线说成32倍路径的常驻恢复。

## 时间花在哪

以下是对照基线首批32 entry，fetch原始stdout.log中全部32个worker的完整计时。线程累计墙钟可相加但不能当进程墙钟／CPU占比；isa_state嵌套在concretize里，不重复相加。

| 阶段 | 累计秒 | 占累计worker耗时 |
|---|---:|---:|
| 前态绑定、访存绑定和SMT（bind） | 3562.309 | 86.24904% |
| 路径solver恢复 | 262.585 | 6.35759% |
| 后态唯一性查询 | 94.073 | 2.27765% |
| 读取isa_state | 0.011 | 0.00028% |

113120次路径／输入检查中仅32次接纳；绑定阶段平均约31.5毫秒／路径／输入。多数路径最终拒绝，但原代码仍先建立solver、绑定并求解；并未利用“在恢复前就能算出某个必要断言为false”。bind计时包含建约束与SMT，两者未进一步分离，不能把该比例叫作纯SMT时间。这已足以确定应同时减少无关绑定和求解，是选择A的依据。加载缓存约6–7秒，预筛一次性编译2.21秒。

## 实施

只在Rust fuzz加入 `prefilter.rs` 并接入classifier：提取由输入标量和纯定义决定的原路径必要断言，使用现有表达式求值。只在明确为false时排除；缺字段、内存相关自由值、未支持形状／表达式、超出展开限制都保留给原完整judge。符号重声明／重定义的路径不预筛。

不按父路径或样本记录的路径号筛选；不读取期望结果；原路径顺序、多路径接纳assert、守卫和后态唯一性检查全部保留。只为一批中仍有候选的路径恢复原有solver，没有另加常驻池。`ISARCH_JUDGE_FULL_SCAN`可诊断性关闭预筛。详见 [review.md](review.md)。

B（磁盘认证复用）未实施：它只省初始阶段，不能解决每个mutant的完整遍历，而且需要额外的语义重认协议。C未另作持久池改造；A已同时省掉多数无关路径的恢复，收益足够，保持现有单路径释放方式。

## 性能和语义验收

| 固定工作负载 | 完整遍历 | 预筛后 | 观测加速 |
|---|---:|---:|---:|
| 64个初始entry认证 | 261.26 s | 29.65 s | 8.81× |
| 每个初始entry（批处理墙钟均摊） | 4.082 s | 0.463 s | 8.81× |
| 同一批32 mutant | 180.24 s | 9.90 s | 18.21× |
| 每个mutant（同上口径） | 5.632 s | 0.309 s | 18.21× |
| 运行墙钟（scheduler确认，不含排队／分发） | 451.31 s | 52.10 s | 8.66× |

mutant批的完整judge调用113120→3648，排除96.78%；该批路径恢复3535→174。两个初始批保留3994／3797次完整judge，各恢复718条路径。批次构成影响保留数，不能把32份mutant的均值外推全域。完整分账见 [performance-summary.json](performance-summary.json)、[batch-summary.json](batch-summary.json)。

- **PASS，限定输入范围**：[semantic-comparison.json](semantic-comparison.json) 的64个父输入和32个mutant全字段JSON相等，包含接纳路径、完整守卫、前后寄存器／内存、结果、返回值与isa_state；两次运行返回0。
- **PASS，定向回归**：先空实现红测1过2失败；最终4/4通过，覆盖256种输入与完整judge穷举、不依赖来源路径字段、未知／缺字段保留、符号重绑定。见 `prefilter-red.log`、`prefilter-final.log`。误选bin目标的0测试不算通过；编译与中间失败日志保留。
- **PASS，构建／格式**：同前缀官方Z3 release isarch完成；`cargo fmt`完成。未扩大为全仓或所有模型回归。
- 同节点T32受共享服务器负载影响；以上是本轮观察值，不宣称所有输入、STORE或全域非退化。

验收命令在独立树内运行，构建目录固定为根目录的 `target-judge-cost`，链接前缀与v3任务相同的官方Z3；实际版本／路径映射见上述来源文件：

```sh
cargo test --release --lib prefilter -j 12
cargo build --release --bin isarch -j 12
cargo fmt
```

远端计算复现使用 `python3 scheduler/scripts/append_queue.py --batch <本目录queue-r3.json的复制件>`，需新目录／新唯一ID；原队列和task.json保留原始定义，不直接重复提交已使用ID。逐输入对拍是JSON解析后比较全部字段，不用文件哈希。

## 认证职责与重复认证

完整judge先绑定具体前态并确认接纳，读取实际守卫和后态，再反证守卫是否还能不同，最后重绑并反证后态能否不同。FastFacts是当前路径的静态充分条件：只有guard_unique／post_unique／simple_pre齐全、内存输入无矛盾才省唯一性查询，仍做绑定SMT；条件不足就走完整judge。

初始corpus始终完整认证；普通campaign在certify_all、上硬件或准备新增corpus entry时再完整认证；实际ablation对所有准备执行的mutant完整认证，不以certify_all=false跳过。judge-only／replay由该选项控制mutant认证，初始认证不变。

一次ablation进程的四臂共享入口完成的初始认证及初始硬件观察；不是四臂各认证一次。两个随机初值分别开任务、LOAD／STORE分别开任务，或重启时会重新做；`corpus-judged.jsonl`目前只输出，不自动读回复用。

## 真实消融：30分钟内推进多少mutant

使用历史r4-c64任务冻结的64个原始entry（连原兼容类号一起保留）、runtime预算2000、seed42、原输入域、原emu／NEMU／观察器／信号、四臂顺序、生成batch32、硬件并发4，节点4090、T32。运行外层仅添加程序1800秒限时，scheduler外限31分钟；替换为本轮预筛程序。历史输入从scheduler不可变来源对象复制并按JSON内容核对，不以哈希判语义有效。

| 真实任务 | 有完整硬件观察的mutant | agree | 模型／硬件分歧 | 结束墙钟 |
|---|---:|---:|---:|---:|
| 历史v3 LOAD64 | 32 | 30 | 2 | 1810.25 s（30分钟外限＋收尾） |
| 预筛候选LOAD64 | 76 | 70 | 6 | 1535.84 s（25.60分钟，主动取消） |

历史归档最终是32个硬件case、下一批认证推进24/32，比brief里的早期快照更新。优化版约1488.8秒已看到两个完整硬件批次64例，数据已足够，遂按实验规矩取消；收尾期间另完成12例，共76。96次请求中剩余20个标为hardware_infrastructure，未计预算、corpus或吞吐。B0最终corpus仍64，heldout signatures=27；没有跑完2000预算，也未进入其余三臂，不作反馈效果排名。

前32例的record、sample、完整certification和硬件语义字段全部相等；首请求也逐字段一致。6个分歧在case24、32、34、45、49、51，均为Isla cause5、XiangShan／NEMU cause0、missing_trap；前两个同样存在于旧版前32例。没有将这些当作预筛新增bug，也没有在本轮修改模型或testcase来消除它们；其余4例的进一步归因留待独立议题。本轮ablation没有记录新的已独立重放分歧签名；已知R-XS-001两版都在初始硬件观察中检出（case0）。证据见 [hardware-audit.json](hardware-audit.json)、`ablation30-data/B0-seed-42/{certified,attempts}.jsonl`、[early-stop.json](early-stop.json)。

硬件初始观察占用主要端到端时间：历史归档估计在1087秒结束初始观察、1548秒完成首批32；该估计来自同一远端文件mtime和阶段since_start，不是高精度阶段计时。新候选前64个硬件观察也仍需十多分钟；因此认证提速没有变成18倍的端到端吞吐。共享节点负载和历史／当前程序基点存在差异，真实数量只作这轮实际进度对照；纯judge的受控性能以相同基点64＋32对拍为准。

## 任务预算、失败与收尾

程序／外限依次为120秒／3分钟、600秒／11分钟、120秒／3分钟；修正抽样兼容编号后仍为600秒／11分钟和120秒／3分钟。实际消融1800秒／31分钟，达到观察目标后提前取消。全部走append_queue、唯一ID和显式nodes=[public-4090server]，没有本机计算探针，也未改变现有其他任务。

首次三项因超时包装漏保留原command启动器，@/输入未转换，返回1；没有认证数据。旧8 mutant版本排队取消、未执行。原v3程序120秒探针缓存已加载，首批32输入未收齐，返回124。第一次64 entry均完成完整认证且状态核对后，两版在抽样类号空洞处停止，返回125；不记整任务PASS。修正实验副本编号后两版均返回0，64＋32对拍通过。所有失败保留原始证据。

最终实际消融主动取消返回143；scheduler execution_confirmed=true、remaining_group_cleanup=false、sent_sigkill=false。全部10项本任务队列均为finished／cancelled，实际执行的9项均有退出及无残留进程组证据，1项排队取消未执行；见 [task-summary.json](task-summary.json)、[scheduler-results-final.json](scheduler-results-final.json)。没有脱离会话进程或未完成队列项；共享daemon是既有服务，未启停。

## 遗留与交付

- 本轮有限验收通过，代码在独立工作树，按brief不提交、不合并；本轮3个新增／接线文件及继承前置分开保存，供后续整合。
- STORE、其他IR和全域非退化未测；真实2000×四臂实验未完成，不给反馈效果排名。
- 保留6个模型／硬件观察分歧及取消时的20个基础设施失败；没有将硬件全agree、无分歧或完整正式消融写成PASS。
- B（磁盘认证复用）、C（跨批持久solver池）未另行实施。A已经达到本轮诊断／提速目的，剩余端到端主要成本需要分别测量生成和硬件观察，不能靠继续优化缓存读取解决。
