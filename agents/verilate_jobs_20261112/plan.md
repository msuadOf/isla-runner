# Verilator 翻译并行测速

## 目标、范围和边界

对 XiangShan `3f20ac89e`、MinimalConfig、Verilator 5.038 的 RTL 转 C++ 阶段，比较默认值、`--verilate-jobs 16`、`--verilate-jobs 32`。只修改 `difftest-xiangshan/xiangshan/difftest/verilator.mk` 的翻译并行配置，选择实测更快的 16 或 32，保存本地补丁，不提交、不推送。

主构建必须保留；不向 `xiangshan/build/` 写入，不运行 make。用户明确指定使用现有 checkout 修改这个本地配置，实验输出隔离于 `difftest-xiangshan/work/vtest/`，不另建源码工作树。

## 步骤与验证

1. 核对上层 Makefile、`difftest/emu.mk`、`difftest/verilator.mk` 与 `difftest-xiangshan/work/xs-build-20261112-6-fixed.log` 的实际命令。
2. 从日志用 `shlex.split` 提取参数，保持 RTL、优化和仿真线程参数；仅替换 Verilator 的可执行路径、`--Mdir`、`-o`，各组另加对应翻译线程参数。以参数数组直接执行，避免 shell 展开 PGO 占位符。执行 `/usr/bin/time -v -o <case>/time.txt <verilator argv>`；基线在 Verilator 前加 `timeout --signal=TERM --kill-after=30s 2400s`，超时只终止本次测速，并改用主构建的已有翻译计时。
3. 三组依次执行，不同时启动两组测速；每组记录墙钟时间、退出码、资源数据和 C++ 文件相对路径、数量、大小，不编译 C++。读取输入的大小和修改时间，核对测量期间输入是否变化，不使用哈希作为门槛。
4. 选择 16 和 32 中墙钟更短的值，加入 `VERILATE_JOBS ?= <值>` 与 `VERILATOR_FLAGS += --verilate-jobs $(VERILATE_JOBS)`，放在 `--threads` 配置附近且不受 `EMU_THREADS` 条件控制。用 git diff 保存 `difftest-xiangshan/work/verilate-jobs.patch`，之后不运行 make。

退出码 0 且生成 C++ 才记录翻译完成；文件列表和总大小只作粗略一致性比较，不代表逐字节或仿真语义等价。共享机负载随时间变化，每组一次测量，不作稳定加速比承诺。最终同步状态、结果和已确认的可复用发现。

## 热点文件与未决问题

命令组装：`xiangshan/Makefile` 的 emu-mk/emu 规则，`difftest/emu.mk` 的 include 和目标映射，`difftest/verilator.mk` 的 `VERILATOR_FLAGS_ALL` 与 `$(VERILATOR_MK)` 规则。完整路径均以 `difftest-xiangshan/` 为前缀。

未决：16/32 的实际收益及生成文件的粗略一致性；等待实测。
