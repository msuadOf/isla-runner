# Verilator 翻译并行测速记录

## 版本和方法

- XiangShan：`3f20ac89e9310aa36a4cbc29160bdf6f1a878671`（游离 HEAD）。
- difftest：`ecdf41e225a93699b9a1141ec4d0fc1ff485b890`，测速前工作树无已有修改。
- Verilator：`/home/linuxbrew/.linuxbrew/bin/verilator`，5.038（2025-07-08）。
- 配置：MinimalConfig、`-O3`、`--threads 4 --threads-dpi all`，现成 RTL 来自 `difftest-xiangshan/xiangshan/build/rtl/`。
- 原命令：`difftest-xiangshan/work/xs-build-20261112-6-fixed.log` 第 3975 行。核对正在运行的主 Verilator 的 `/proc/<pid>/cmdline`，除可执行文件名外，恢复后的参数逐项一致。日志中双引号内 PGO 占位符的反斜线按 shell 规则去除，执行使用参数数组，不触发 shell 展开。
- 仅重定向 `--Mdir` 和 `-o`，各组另加对应 `--verilate-jobs`；不启用 `--build`，不编译 C++。三组依次执行，各用 `/usr/bin/time -v`；独立基线由 GNU timeout 限制为 2400 秒，超时仅终止该测速。
- 正式批次：`difftest-xiangshan/work/vtest/run-20261112-135033/`；含各组 `command.txt`、`argv.json`、`time.txt`、`verilator.log`、`monitor.jsonl`、`result.json`、`cpp-manifest.json`，以及输入文件大小／修改时间和环境记录。

预检批次 `run-20261112-134922` 因 PGO 占位符转义修正而整体作废，没有完整翻译结果；终止对象仅为本任务的预检进程，主构建未被发送信号。预检自动接续时曾短暂启动旧参数的 16 组，随后立即停止旧批次；不把其输出或时间用于结果。

## 实施和验证结果

进行中，尚无完成结果，不标记 PASS。基线于 2026-11-12 13:50:33 +0800 开始，后续为 16、32。共享机负载已从约 105 升至超过 160；各组为单次测量。

## 配置修改与边界

待三组测量后选择 16 和 32 中墙钟更短的值，修改原 checkout 的 `difftest/verilator.mk`，并保存 `difftest-xiangshan/work/verilate-jobs.patch`。本任务不提交、不推送、不运行 make；不写入主构建目录。粗略产物比较只检查 C++ 文件名、数量和大小，不作为仿真正确性验收。
