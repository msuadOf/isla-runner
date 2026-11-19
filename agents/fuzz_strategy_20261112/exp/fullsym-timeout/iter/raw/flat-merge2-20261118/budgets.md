
提交前：PMP64、LOAD/STORE、三策略同一二进制、T32；逐路径30秒，程序30秒，TERM后5秒强制收尾，scheduler外限50秒；4090，使用现有32GiB scope，低于62.46GiB物理内存。continue-on-timeout/error由现有共享controller启用。不改其它任务。

提交前：PMP64、LOAD/STORE、三策略同一二进制、T32；逐路径30秒，程序30秒，TERM后5秒强制收尾，scheduler外限50秒；4090，使用现有32GiB scope，低于62.46GiB物理内存。continue-on-timeout/error由现有共享controller启用。不改其它任务。

提交前：PMP64、LOAD/STORE、三策略同一二进制、T32；逐路径30秒，程序120秒，TERM后5秒强制收尾，scheduler外限140秒；4090，使用现有32GiB scope，低于62.46GiB物理内存。continue-on-timeout/error由现有共享controller启用。不改其它任务。

语义签收提交前：PMP2、原 LOAD 两输入、T32，逐路径30秒、程序900秒、TERM后5秒收尾、scheduler外限920秒；4090现有32GiB scope（低于62.46GiB）。原已签收 recursive 作逐字段参照，不从不同探索路径数推算性能。两个事件模式均测。
