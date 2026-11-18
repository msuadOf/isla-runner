# 状态

2026-11-13：用户授权后第1步已实现并完成限定验证；第2步完整约束前缀复用已实现、E-cfg已量化，正等待T1优先释放4090后做全符号LOAD。任务仍未验收，不停止在旧架构待决。

- schema3新增Normal／SailException终态，异常值和位置／完整公式可双编码恢复，旧schema1/2拒绝；judge／corpus核对终态标签，未知Poison和执行错误仍失败。红灯及7项契约、17项codec回归记录在inputs/step1-*。
- E-cfg v8：qfaufbv69.071s／default19.022s，148正常＋0模型异常，68原错误，双格式partial；旧62.073s为qfaufbv参考，不混算策略。
- 前缀复用v9对所有事务另建上下文，E-cfg25.028s回退，未采用；v10仅复用原本会新建快照的昂贵查询，E-cfg22.024s／探索15.927s／峰值0.519GiB，同148路径与摘要，尚无E-cfg提速结论。完整前提、缓冲、嵌套臂、回滚、模型回归通过；程序冻结bin/isarch-model-v11。
- 全符号LOAD任务inputs/step2-model-v11-load-task.json已准备；runs/step2-model-v11-dispatch.json记录只读等待，T1 seg正在占用／整数向量还在等待。没有启动本任务新远端solver、不抢节点、不改他人队列。授权脚本launch_step2_when_free.py会在两条T1队列结束且全局owner释放后，通过原scheduler启动本任务。

原结果表及v5的32GiB回退保留。新数据只追加 [result.md](result.md)。代码只改授权工作树，未Git写操作；需要时再进入第3步静态可达性／共享守卫。最终目标仍为同版本全符号LOAD／STORE各≤2h写出DAG。


组合版v11已再利用布尔条件的单侧模型见证，先红后绿证明SMT操作4→3。E-cfg default20.019秒／探索14.158秒，qfaufbv57.067秒／探索53.261秒，同148路径与原错误；真实全符号结果未知。v10旧等待任务已在派发前取消（原script退出、无controller或solver），新版等待脚本已启动。当前源码及补丁为inputs/authorized-v11.patch（相对v7，含schema3和查询两项），所有旧记录及v5回退保留。

真实IR本机T4功能探针已人工停止：77.113秒，664正常＋90模型异常，未见未分类Poison；不计收敛／性能／完整缓存通过。正式长跑继续等待T1释放节点，源码未再扩大修改，后续静态分析仅有准备计划step3-preparation.md。

排队接续：T1 seg新增后续排队项，v11冻结程序／任务不变；源码正准备v12静态常量可达性候选，尚未替换远端验收版本。两条常量开关正反回归先红后绿；合流／回边／地址逃逸／Reset负例通过，26项CFG回归通过、1项真实IR测试按原规则忽略。release构建中，之后只测E-cfg。不改动态preflight、不执行不透明闭包、不按函数名优化。

v12候选已完成release／fmt和E-cfg：default23.023s／17.828s探索／0.525GiB，qfaufbv91.106s／85.674s探索／0.503GiB；均146正常＋0异常、摘要错误0、双格式complete。相对v11的148路径／68条excluded错误发生变化，不能按同路径集合比较；12个历史正常输入经缓存双编码交叉解码及完整检查全部接纳、后态一致（55.040s／0.212GiB），只作局部语义证据。E-cfg没有提速，不提前采用；v11全符号LOAD仍在礼让T1排队。当前生产源码为v12候选，v11验收继续用冻结bin及其独立补丁。

候选边界修正v13：审查发现函数假设会跳过原函数体、返回不同值，v12不能沿用这些函数的字面量摘要。新增负例先红（step3-assumptions-red.log），按实际假设目标排除摘要后4项相关回归通过，fmt通过、release构建中。没有模型函数名特判、不改运行时函数假设行为。v12程序与数据保留为旧候选；v11远端队列不变。

v13已构建冻结：E-cfg default18.019s、146正常／0异常、采样0.539GiB，同v12路径集合／摘要、双格式complete；当前配置没有函数假设，不能将几秒差异归因该修正。4项摘要回归／fmt／release通过，只复测这一策略，不改署v12的qfaufbv和历史输入证据。当前源码和target/release为v13候选，inputs/step3-v13-source及step3-assumptions-v13.patch与之对应；v11远端验收仍用冻结bin/isarch-model-v11。T1新seg LOAD仍在4090运行、4项待派，整数向量38项仍等待，本任务没有新远端预约。

主会话后续决定已落实：本机只运行cargo test／fmt，新增5项STORE单测全部通过，构建26.09秒／执行57.36秒；只改cfg(test)模块，生产程序仍为冻结v13／v11。覆盖正常／异常／未知Poison、缓存双编码、写后内存正反例及corpus认证。补丁和实际5项日志分别为inputs/store-tests-v13.patch、store-unit-tests-lib.log；初次bin筛选0项不计通过。

旧单节点等待器及监控已在派发前退出，改由remote_followup_queue.py礼让T1并等待4090或preston。两节点local=false／max_jobs=1，原scheduler全局queue-depth=1；顺序为全符号LOAD v11、同版STORE、v13指令字段第1级、再SUM／MXR＋三种特权级第2级。两级均只做远端诊断，不缩窄fullsym验收配置。四项声明和状态分别见inputs/remote-followup-plan.json、runs/remote-followup-dispatch.json；实际结果自动追加result.md。当前两节点标准owner均由T1持有，本批未启动主控／solver、未预约核，最终验收仍未完成。
