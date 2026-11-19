# 变异字段权重与均匀子集：结果

**实现和六组短测已完成，旧默认保持；本轮不支持用新模式替换默认。** r5旧A平均每次改约97个叶字段；新增TOML配置可以把一次改动限制到1～3个叶字段，并提高特权级的实际变化频率，但没有提高本批留出签名命中率。

相关单测6＋14项、fmt与release构建通过；默认兼容真实输入及跨节点重复核对通过。正式六组共894个有效mutant，其中配置模式697个均通过“实际变化字段等于选中字段”检查。所有本轮任务与控制器已退出，无在途／未确认执行或剩余进程组。代码和文档留在指定工作树，按简报未提交、未合并。

## 最关键的比较

每个子句三配置各取共同前97个有效mutant；新签名比例的分母是完整硬件观察，初始corpus不算mutant。

| 配置 | LOAD：新签名／97 | STORE：新签名／97 | 实际改特权级（LOAD／STORE） |
| --- | ---: | ---: | ---: |
| default | 13（13.40%） | 11（11.34%） | 2／5 |
| uniform | 7（7.22%） | 3（3.09%） | 0／0 |
| privilege-heavy | 5（5.15%） | 7（7.22%） | 8／17 |

加权相对uniform提高了实际特权级变化次数，STORE的新签名比例也更高；LOAD则更低。两种新模式均未超过旧默认。权重同时改变可满足子集和成功父样本分布，不能据此作单字段因果结论。建议保留legacy默认，将新模式用于限制改动面和受控方向实验。

只有一个随机初值314159、每子句64个已认证抽样corpus entry、B0及既定硬件输入域；不是全类覆盖或正式长跑。部分臂限时截断，不外推统计显著性或跨节点吞吐。

![有效mutant与累计留出签名](raw/mut-weights/heldout-curves.png)

曲线包含各自初始基线；[共同前缀数据](raw/mut-weights/common-prefix.json)、[完整指标](raw/mut-weights/metrics.csv)、[逐点曲线](raw/mut-weights/curves/)。同一子句三次运行的64份初始PERF向量均逐项一致，见 [基线核对](raw/mut-weights/initial-baseline-comparison.json)。

## 完整有效观察

六项均为程序1200秒／scheduler外限1260秒、T32、预算200有效例、硬件并发4；同父corpus、随机初值、输入域、emu／NEMU／观察器和信号。

| 子句／配置 | 节点 | 有效／请求 | 新签名mutant | 签名起止 | agree／三方分歧 | 截止基础设施失败 | 平均变化叶字段 |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| LOAD／default | public-4090server | 97／128 | 13（13.40%） | 19→32 | 89／8 | 31 | 71.814 |
| LOAD／uniform | preston | 200／265 | 9（4.50%） | 19→28 | 180／20 | 0 | 1.895 |
| LOAD／privilege-heavy | preston | 200／1280 | 7（3.50%） | 19→26 | 174／26 | 0 | 1.580 |
| STORE／default | public-4090server | 100／128 | 11（11.00%） | 14→25 | 54／46 | 28 | 74.080 |
| STORE／uniform | preston | 200／260 | 6（3.00%） | 14→20 | 117／83 | 0 | 1.970 |
| STORE／privilege-heavy | public-4090server | 97／544 | 7（7.22%） | 14→21 | 67／30 | 4 | 1.567 |

default LOAD／STORE及STORE加权臂到限时返回124，保留97／100／97个完整观察；其余三项正常满200例返回0。正式共63个截止基础设施失败全部排除。三方分歧不等于XS错误：例如STORE default的46个分歧中25个是NEMU与Sail／XS不同、21个是XS未按期望陷入。六臂均未记录新的独立复放分歧签名候选；不把既有分歧或计数变化认定为新硬件缺陷。

### 权重选择与成功变化不同

- LOAD加权臂：1280次请求中1073次选中特权级，200个有效mutant中15个实际改变特权级；1080个子集无新解请求单独记录。
- STORE加权臂：544次请求中447次选中特权级，97个有效mutant中17个实际改变特权级；443个子集无新解请求单独记录。

选择高权重字段不意味着模型允许它在其余字段固定时变化。未选字段保持父值，所选字段必须变化；守卫、别名和排重限制可能使请求无解。不扩大变异面，不把这种失败称整个守卫类耗尽。

## 修改前的分布

旧A从目标守卫类、共同输入域和完整输入排重约束的交集中重求整份输入，不先选少数字段；无约束布尔／位向量有显式随机填值，枚举没有相同填值步骤。因此旧代码没有普适的逐字段独立抽取概率。下表统计r5随机初值314159，“族被改”表示至少一个叶字段变化。

| 字段族 | LOAD（832个） | STORE（836个） |
| --- | ---: | ---: |
| pre.x*／pre.f*／pre.vr* | 各100% | 各100% |
| pre.satp | 100% | 99.76% |
| pre.mstatus.* | 100% | 99.76% |
| pre.$instruction.*.* | 95.67% | 79.19% |
| read.* | 98.32% | 94.74% |
| pre.cur_privilege | 1.56%（13/832） | 4.67%（39/836） |

LOAD平均改97.00个叶字段（50～117），STORE为96.29（51～119）；按连续数字串归并，平均19.50／19.17个族。不是每次均匀抽二十多个族。各叶字段和随机初值42的小前缀统计见 [原始统计](raw/mut-weights/r5-distribution.json) 与 [族计数CSV](raw/mut-weights/r5-family-distribution.csv)。

## 实施与四份配置

新增 --fuzz-mutation-config <toml>。未指定及mode="legacy"直接走旧生成接口，不消耗字段选择随机数。策略位于指定工作树的src/isarch/fuzz/mutator_config.rs，经options／generation接入campaign、ablation及探针；通用lib只增加字段名枚举及固定／放开叶字段的接口，未加入模型专有名字。

uniform-subset从field_counts数组等概率选k（可重复值改变数量分布），按族权重无放回选k族，每族再选一个叶字段；族不足时取全部候选族。族名仅把连续数字串归并为星号，例如pre.bank12[3]→pre.bank*[*]。族权重取最大叶权重，防止大数组自然获得更高族概率；族内按叶权重取一个字段。

模式支持星号为任意串、问号为单字符，其余字符（含方括号）按字面匹配；最后一条匹配规则覆盖之前规则，零权重排除。未知键、非法模式、负数／非有限权重、空或含零的数量数组立即拒绝；legacy拒绝策略覆盖项。

| 配置 | 内容／理由 |
| --- | --- |
| [default.toml](mut-configs/default.toml) | legacy，完全保持旧默认 |
| [uniform.toml](mut-configs/uniform.toml) | k=1／2／3等概率，各族权重1，限制一次改动面 |
| [privilege-heavy.toml](mut-configs/privilege-heavy.toml) | 同样k分布，仅在配置中把实际特权级字段权重设40；不是调参得到的最优值 |
| [guard-fields.toml](mut-configs/guard-fields.toml) | 默认权重0，只列实际读取、地址候选、权限及指令字段；仅示例，未做本轮硬件对照 |

配置只影响A，B保留原邻类求解；本轮实际六臂全部为A。均匀性指请求阶段的族选择，不保证经模型约束后的成功分布均匀。每族只选一叶，同族多叶联合变化不在此模式范围内；字段内多个位仍可一起变。guard配置的read.N是整项读取，尚不能只改变PTE的某几个位；指令成员的IR数字编号用通配模式覆盖。

普通campaign的配置模式按请求额度消费--fuzz-budget，无解请求写mutation-skipped.jsonl，成功sample_id连续编号、原请求号另记request_id，避免无限重试；ablation预算始终只计完整硬件观察。两个入口的分母不能混用。provenance记录解析后的配置，record另存mutation_fields及实际changes。

## 验证、审查与源码边界

- TDD配置／分布／固定随机流测试先行，红测保留；最终mutator过滤6项通过。通用mutation过滤14项通过，覆盖未选字段保持、子集耗尽后其他字段仍可变、枚举必须变化及修改前三个连续请求的固定结果回归。
- 旧二进制、新二进制无配置、新二进制legacy在preston／T32上，对同三个父输入各重复两次，三份运行各6份输入全字段相等，见 [默认兼容](raw/mut-weights/legacy-regression.json)。
- 正式default20分钟与此前10分钟按相同rng_stream匹配97份sample／record，全部字段相等，见 [重复核对](raw/mut-weights/default-repeat.json)。最后有效case97来自请求99，不能按有效case编号当请求号。
- cargo fmt、release构建和限定审查通过。审查修复字段名自身含星号的通配边界并补回归／重建；未扩大为全仓测试。[审查](raw/mut-weights/review.md)。

在指定工作树中，使用根目录target-judge-cost与r5同官方Z3链接环境，实际环境记录在 [versions.json](raw/mut-weights/versions.json)：

    cargo fmt
    cargo test --release --lib mutator -j 12
    cargo test --release -p isla-lib mutation_ -j 12
    cargo build --release --bin isarch -j 12

日志为同目录config-reviewed.log、solver-final.log、build-reviewed.log。Isla基点96c41a82，继承消融／预筛／输入域修改保持；本轮增量、修改前文件和交付源码分别见 [mutation.patch](raw/mut-weights/mutation.patch)、[before/](raw/mut-weights/before/)、[candidate-source/](raw/mut-weights/candidate-source/)。没有改IR、缓存、模型、T1或其他工作树，没有计算额外样本身份哈希。

## 预算、失败记录与收尾

程序／外限从300／360秒起步，随后600／660秒，最终1200／1260秒。LOAD 5分钟只有初始观察，0有效mutant；10分钟default取得152有效例、uniform在4090仅完成部分初始观察。均保留为试跑，不拼入正式六项。

共享daemon已于前日退出125，本轮追加的四项未执行并已按锁标cancel，未重启服务。有限scheduler起初受4090的既有owner锁影响，按简报只允许4090／preston。首次20分钟批次把两T32任务放在48核4090、preston空闲，启动变慢，故在无mutant时取消并确认退出。最终使用本批独立nodes-one-job.conf（每节点max_jobs=1、queue-depth=2），不改共享配置；既有skip_blocked_head仅在本批副本启用。正式ID清单为 [queue-main1200-r2.json](raw/mut-weights/queue-main1200-r2.json)。

其他会话向同队列追加四项atomicz3验证，保持其参数／优先级不变，不计入本轮数据，不因本轮结束而取消它们。最终控制器已正常退出。调度选择与理由、各次限时、取消均在 [budget-log.jsonl](raw/mut-weights/budget-log.jsonl)，中间记录保存在 [progress-draft.md](raw/mut-weights/progress-draft.md)。

**收尾确认**：[task-summary.json](raw/mut-weights/task-summary.json)、[cleanup.json](raw/mut-weights/cleanup.json) 显示六项正式任务均finished，所有实际执行有execution_confirmed=true，无本轮queued／running、未确认执行或剩余进程组，controller已退出。没有脱离本回合的进程。

按简报不提交、不合并。guard示例、B形态权重、其他随机初值／模型及全量长期覆盖未作额外验证；不把本轮结果写成这些范围的PASS。
