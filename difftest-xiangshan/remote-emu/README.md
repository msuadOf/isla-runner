# emu 远程分发

`emu.py` 接收当前 paging worker 使用的 `-i ELF --diff observer.so` 命令行，将 ELF 和观察器送到远端，保留其他 emu 参数及 PAYLOAD_PC、EXIT_LOW、EXIT_HIGH 环境变量。真实 NEMU 路径按节点重写。每次运行使用独立目录，stdout/stderr 原样交给调用方，生成文件通过 tar 取回本机当前目录。成功取回后清理远端目录；传输失败直接返回 125，不改算 agree。

任务允许的上限为 public-4090server 16、preston 6、本机 4。本轮首批实测 4090 节点负载约 90、用例耗时约 70–76 秒后，先收紧为 6/2/4；分节点实测 preston 中位约10秒、本机约13秒、4090首轮慢例约65秒后，进一步设为 public-4090server 4、preston 4、本机 4，总并发仍为12，按此顺序使用空闲槽。槽位是本目录 `slots/` 下的 flock，多个调用进程共享，无常驻服务。`REMOTE_EMU_NODE=public-4090server`、`baiyifan@192.168.103.89` 或 `local` 可强制节点。此槽位约束只覆盖经过本包装脚本的任务；其他程序直启 emu 不受其管理。

远端预置包是 `~/isla-runner/emu-bundle-3f20ac89e/`，通过 run-emu.sh 使用自带 glibc。观察器需要以名称 `riscv64-nemu-interpreter-so` 链接，并设置 `$ORIGIN` RUNPATH；远端任务目录为该依赖建立指向预置 NEMU 的链接。不得使用含本机绝对 DT_NEEDED 路径的旧观察器直接上远端。

远端监督进程最多允许运行 emu 100 秒，超时结束其进程组并返回 124；调用方 worker 外限为 120 秒，包含传输与取回。普通退出码和终止信号与 emu 保持一致。SSH 失败保留为基础设施错误；异常中断后远端 emu 仍有上述寿命上限，未取回的独立目录可能保留供调查。

每次调用写 `remote-emu.json`，记录节点、槽位、开始时间、耗时及返回码；远端签名返回码写 `remote-returncode.json`。正式任务中由 Rust isarch 调度，包装脚本只分发 emu，不进行 corpus、变异或语义判定。

当前实测、兼容观察器说明和等价性证据见 [campaign 报告](../../agents/rust_testcase_20261112/campaign-20261112/report.md)。`local.py` 强制走本机四槽，保证额外回放也进入同一槽位队列。
