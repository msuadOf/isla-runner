# 准备与执行调整

## 首轮失败保留

[首轮四项结果](initial-failed-results.json)没有被当作语义检查通过：

- 本机三个任务因运行目录尚无输入链接，在程序启动前以127结束。通用 command_task 的 inputs 声明用于远端传输，本机原地执行还需要预先建立文件；本轮随后只在自身证据目录补建链接。
- preston上的STORE程序实际启动，但66份输入中有4份缺mip，在全路径judge的前态完整性检查处退出。没有观察到具体结果不一致。

后续 [tasks-r1.json](tasks-r1.json) 只用原样保留且含mip的62份STORE、57份LOAD。全部126份来源代表均仍在inputs内，[selection.json](selection.json)明确列出未认证的7份，没有补造前态。

## LOAD 使用既有并行 judge

普通缓存solve-state的完整judge按路径串行扫描；T32不会使该段自动并行。STORE仍按原批次执行，不重复启动。尚未启动的LOAD串行请求被单项取消，改用既有Rust `fuzz --fuzz-mode judge-only --fuzz-certify-all`，T8、batch8。没有使用快档代替认证。

三份已在3d完成自认证的LOAD代表只用于当前DAG自身corpus重新认证；本轮57份待检输入通过 `--fuzz-inputs` 送入同一进程，完整DAG不裁剪。这样沿用已核实的并行入口，不修改程序。

并行LOAD的第一份任务声明在排队时发现仍携带与fuzz互斥的check-samples参数，已取消；重新声明的r1去掉这些参数。两次取消都只针对本轮明确队列ID，没有停止daemon或其他任务。最终有效声明见 [load-parallel-r1-tasks.json](load-parallel-r1-tasks.json)。

3a仍按简报在同一次完整STORE judge中装入全部62份，外限90分钟；没有因其较慢再启动同类judge。反向代表由单独3a导出请求取得。

并行LOAD的r1在176.449秒触发32GiB RSS轮询保护，scheduler已确认退出143；没有完成corpus认证或57份输入的判定。该入口每线程恢复全路径求解器，在此全符号缓存上T8也超过了默认资源门槛。[资源退出证据](load-parallel-cancelled-result.json)保留，不误记为墙钟超时或语义错误。随后回到普通串行judge，资源声明T8、外限45分钟，见 [load-serial-r2-tasks.json](load-serial-r2-tasks.json)。不修改内存保护或共享配置。

LOAD串行批次在2700.380秒以124外限退出，57份都有完整返回且具体字段一致；没有最终report，因此全DAG扫描完整性未签收。结果已通过manage_data取回，只提取归档内普通文件，不恢复节点上的绝对链接。

反向64份先以32核、再以8核排队，均未实际启动。13:29 UTC节点快照显示4090预约32核、其他负载约9核，8核请求仍不能准入；本机和preston亦在占用。鉴于普通J1本来按路径串行执行，取消尚未启动的本轮反向请求，改为1核声明和 `-T 1`，仍交scheduler选节点，不增加任何控制器。为总预算收紧为38分钟外限，见 [reverse-serial1-tasks.json](reverse-serial1-tasks.json)；输入及认证算法不变。

1核反向请求也未获派发。14:03 UTC进入总预算收尾，使用既有reload CLI只取消该请求；queue-status已确认cancelled、node=null，并返回带queue_cancelled=true的130队列取消凭据，未生成执行attempt。反向64份记未测，不保留pending请求，不推断为语义拒绝。

收尾时发现，其他并行会话已把候选树原dirty内容提交，初末git status不相同。本轮未做任何Git写操作；最终HEAD和状态差异在final-check.json及初末状态文件保留。本轮运行始终使用3d的冻结程序和缓存，结果不转署并行会话的新提交。

## 数据读取

3a原始paths.json约31GiB。为定位mip争议路径，首次线性读取过慢，已结束该只读提取进程；随后依据manifest中已排序的路径签名，用一次性定位命令取得两个完整条目，耗时约3秒。原数据未改，[定位记录](mip-3a-locations.json)和[条目](mip-3a-paths.json)均保留。没有做哈希核对，没有留下该提取进程。
