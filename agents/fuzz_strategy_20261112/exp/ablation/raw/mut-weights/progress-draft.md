# 变异字段权重与均匀子集

旧A每个mutant平均改约97个叶字段；新增加 TOML 字段名权重和可选均匀子集，原默认保持。配置单测、14项求解器回归和release构建通过；旧／新无配置／新legacy的真实6份输入全字段一致。硬件短测进行中，尚无三配置效果比较。

实施／验证计划见 [plan-mutweights.md](plan-mutweights.md)，原始证据在 [raw/mut-weights/](raw/mut-weights/)。最终结果将在本回合补齐。

## 旧分布：整类求解，字段没有独立抽取概率

旧A在目标守卫类、共同输入域及完整输入排重约束下重求整份输入，再随机填充无约束布尔／位向量；枚举没有同样的显式随机填值。因此不能给所有模型一个固定字段变化概率。以下统计r5随机初值314159，“族被改”表示至少一个叶字段变化。

| 字段族 | LOAD（832个） | STORE（836个） |
| --- | ---: | ---: |
| pre.x* | 100% | 100% |
| pre.f* | 100% | 100% |
| pre.vr* | 100% | 100% |
| pre.satp | 100% | 99.76% |
| pre.mstatus.* | 100% | 99.76% |
| pre.$instruction.*.* | 95.67% | 79.19% |
| read.* | 98.32% | 94.74% |
| pre.cur_privilege | 1.56%（13/832） | 4.67%（39/836） |

LOAD平均改变97.00个叶字段（50～117），STORE为96.29（51～119）；按连续数字串归并，平均分别为19.50／19.17个族。不是每次均匀选择二十多个族。随机初值42的较小前缀及各叶字段计数保存在 [r5-distribution.json](raw/mut-weights/r5-distribution.json)。

## 实施与配置约定

策略位于指定工作树的 src/isarch/fuzz/mutator_config.rs，经options／generation接到campaign、ablation和探针；通用lib的PathMutator只新增字段名枚举和固定／放开叶字段的求解接口，不含架构字段名。源码基点为Isla 96c41a82，继承的消融／预筛／输入域改动保留；本轮增量与修改前文件分别在 [mutation.patch](raw/mut-weights/mutation.patch)、[before/](raw/mut-weights/before/)，交付源码副本在 [candidate-source/](raw/mut-weights/candidate-source/)。不提交、不合并、不动其他工作树或T1。

使用 --fuzz-mutation-config <toml>。未指定及mode="legacy"直接走旧生成接口，不增加随机数调用。uniform-subset每次从field_counts等概率抽一个k，按族权重无放回取k个族、每族再选一个叶字段；族不足时取全部候选族。未选活动字段保持父值及活动状态，选中字段必须实际变化。族名仅把连续数字串替换为星号，例如pre.bank12[3]归为pre.bank*[*]，不识别模型专有名称。

权重规则只按字段名匹配，支持星号为任意串、问号为单字符；方括号等字符按字面处理。最后匹配规则生效，零权重排除；族权重取其最大叶权重，避免32个数组元素自然获得32倍族预算。配置含未知键、负数／非有限权重或非法数量时立即拒绝。选中的是符号叶字段，不预先对每个字段做额外SMT可变性查询；守卫、别名或输入域可能使某个子集不可满足，这类请求记mutation_subset_unsatisfiable_or_seen，不扩大变异面、不称整类耗尽。

仅A使用配置；B保留邻类整类求解。ablation的有效硬件预算仍只统计完整观察；普通campaign的--fuzz-budget为请求额度，配置模式中的失败请求写mutation-skipped.jsonl，因此成功mutant数可小于预算；成功sample_id连续编号，原请求号另存request_id。这两个入口的预算分母不能混用。

| 配置 | 行为与选择理由 |
| --- | --- |
| [default.toml](mut-configs/default.toml) | 完全保持旧默认，作为对照 |
| [uniform.toml](mut-configs/uniform.toml) | k=1／2／3等概率，全部族权重1；减少一次同时改变许多无关寄存器 |
| [privilege-heavy.toml](mut-configs/privilege-heavy.toml) | 保持同样k分布，仅把实际特权级字段权重设40；这是配置内容，代码无特例，不保证守卫允许其变化 |
| [guard-fields.toml](mut-configs/guard-fields.toml) | 默认权重0，仅列出当前样本中的读取、地址候选、权限状态和指令字段；read.N是整项读取值，尚不能只改变其中某几个PTE位；指令成员的IR数字编号用通配模式覆盖 |

权重40是可回退的示例偏好，不是调参得出的最优值；本轮不改成内置默认，不改IR、缓存、模型语义或已有硬件输入域。

## 限定验证与审查

- TDD：先加配置／分布测试，缺接口红测保留；新增求解器子集测试，以及修改前旧实现三个连续请求的固定结果回归。最终配置／mutator过滤6项通过；求解器mutation过滤14项通过，包含位向量保持、子集耗尽后其他字段仍可变、枚举必须变化及旧默认固定结果。
- 真实默认兼容：旧二进制、新二进制无配置、新二进制legacy，均在preston／T32对相同三个父输入各重复两次；三份运行各6个输入全部前态寄存器和内存逐字段相等，[legacy-regression.json](raw/mut-weights/legacy-regression.json)。没有用文件身份或哈希判样本有效。
- cargo fmt、release库测试与cargo build --release --bin isarch -j 12完成；构建使用独立CARGO_TARGET_DIR=target-judge-cost、与r5相同官方Z3动态库。命令、版本和原始日志在 [versions.json](raw/mut-weights/versions.json) 与同目录的config-reviewed.log、solver-final.log、build-reviewed.log。
- 审查仅限本轮增量，修复字段名自身含星号时的通配边界，并补回归／重建；该边界不影响本批实际字段名或legacy路径。未扩大为全仓测试。见 [review.md](raw/mut-weights/review.md)。

## 调度与试跑

共享daemon于2026-11-17 23:38退出125，本轮追加的四项未执行，已在原队列按锁标为cancel，避免以后重启误派。没有重启共享服务。随后使用本回合持有的有限run_remote.py scheduler批次；4090已有其他controller的owner锁，不删除／抢锁，候选节点按简报限定为4090及preston，scheduler实际选preston。没有在public-Super-Server启动实验。

LOAD首次试跑为程序300秒／外限360秒，完成64 个初始 corpus entry的完整认证和硬件观察，但有效mutant为0；首批32个请求在收尾时为基础设施失败，全部排除。不能用0个mutant计算命中率。程序返回124，scheduler确认退出且无需遗留进程组清理。三配置／两子句对照随后统一程序600秒／外限660秒，B0、T32、同64 corpus entry、同随机初值314159、同输入域／emu／NEMU／信号、硬件并发4；每次提交前记录在 [budget-log.jsonl](raw/mut-weights/budget-log.jsonl)。

### 首个10分钟结果（完整有效观察）

LOAD default在preston：152个有效mutant／160次请求，16个带来新留出签名（10.53%），签名19→35；138 agree、14个分歧，8个截止收尾基础设施失败排除；3个mutant实际改变特权级。此152个前缀平均改变77.05个叶字段，不能拿它与r5的832个前缀直接作策略对照。

uniform随后由scheduler派到4090，初始硬件观察较慢；其原10分钟继续，尚未派发的其余四项取消，待本次结果后选择后续时限与queue-depth。不将取消前缀拼成完整运行，也不从主控退出0推断每项硬件PASS。

### 最终对照批次的资源决定

4090上的10分钟uniform只完成部分初始观察，没有进入B0。随后首次20分钟批次被scheduler同时放置两个T32任务于48核4090，preston空闲，启动观察明显变慢；两项尚无mutant时主动取消并确认退出。没有删除owner锁或改共享nodes.conf。

最终采用本目录独立nodes-one-job.conf，仅为每节点max_jobs=1，其他配置继承共享文件；queue-depth=2，由scheduler从4090／preston分派。六项均为程序1200秒／外限1260秒，预算200个有效mutant。正式比较仅使用queue-main1200-r2.json的六个唯一ID，不拼接此前任何前缀。取消批次留作资源安排的诊断证据。

### 默认重复核对的计数边界

最终default20分钟保留97个完整观察（13个新增签名，19→32，89 agree／8分歧，31个截止失败排除）。与此前10分钟default按相同rng_stream逐请求匹配，这97份sample和record全部字段一致，[default-repeat.json](raw/mut-weights/default-repeat.json)。最后有效case97来自请求99；请求96～98截止未完成，所以不能把“第97个有效结果”误当“第97次请求”。没有以此作默认随机性失败，也没有把失败请求补成有效例。

## LOAD已完成结果：加权改变了方向，但没有提高本批留出签名命中

三臂共同前97个有效mutant：

| 配置 | 新签名mutant／97 | 累计签名 | agree／分歧 | 实际改特权级 |
| --- | ---: | ---: | ---: | ---: |
| default | 13（13.40%） | 19→32 | 89／8 | 2 |
| uniform | 7（7.22%） | 19→26 | 86／11 | 0 |
| privilege-heavy | 5（5.15%） | 19→24 | 87／10 | 8 |

完整观察：uniform为200／265请求，9个新签名mutant（4.5%），签名19→28，180 agree／20分歧，平均改1.895个叶字段；privilege-heavy为200／1280请求，7个新签名mutant（3.5%），签名19→26，174 agree／26分歧，平均改1.580个叶字段，实际改特权级15次。两个配置模式的200份变化集合都逐条等于选中字段集合，没有额外字段变化。

privilege-heavy的1280次请求中1073次选中特权级字段，最终只有15次可生成有效变化；总计1080个子集无新解请求。这说明偏好文件能改变选择和实际变化频率，但守卫、固定的其他字段及排重约束仍然限制可满足性，不能把1073次选择当成1073个有效mutant。本批提高特权级变化没有改善留出签名增长，不能把r5的相关性当因果收益。

default受20分钟限时截断为97个有效结果；两种子集模式均正常满200。不同节点与启动成本使墙钟不可直接用于策略吞吐排名。共同前缀只统一有效观察数量，不保证三策略成功输入的父类分布相同。依据见 [common-prefix.json](raw/mut-weights/common-prefix.json)、[metrics.json](raw/mut-weights/metrics.json)、[曲线](raw/mut-weights/heldout-curves.png)。

同子句的初始基线另行核对：LOAD三个正式任务的64份初始PERF向量逐项完全一致，[initial-baseline-comparison.json](raw/mut-weights/initial-baseline-comparison.json)。这支持本批曲线起点一致；实际节点与共享负载不同，仍不比较跨节点墙钟吞吐。

## 适用范围

本轮仅一个随机初值314159、每子句64个已认证的抽样corpus entry、B0和既定硬件输入域；不是完整守卫类覆盖或正式长跑。配置只影响A，实际这批父corpus没有可用邻类；B仍保留原定义。均匀性指请求阶段按字段族选择，不保证经过模型约束后成功输入的字段分布均匀。每族每次只选一个叶字段，字段内多个位仍可同时变化；同族多叶的联合变化不在此模式范围内。

本轮数据不支持替换legacy默认。新增模式适合限制一次改动面、解释变异方向；后续若研究联合变化，需另行定义耦合字段或调整选择粒度，不能通过无解时放开其他字段来伪装成功。没有增加任何架构专用偏好或回退。
