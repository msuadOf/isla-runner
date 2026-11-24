# 简报：有限域直接求值在独占节点上重测（排除本机干扰）

背景：`result-fd-ground-eval.md` 里夹具显示四处检查快 4.4–6.2 倍，但本机 LOAD 600 秒对照里开启组翻译根内耗时中位数反而 +45%（348→506 秒），而且开启组 CPU 秒更少（2,949 对 3,976）。CPU 更少、墙钟更慢，说明开启组那次进程拿到的 CPU 更少，很可能是同一台机器上并行跑着别的编译、测试和 perf（该报告自己也写“两场运行在共享节点，每种配置只跑一次”）。当前结论不可信，需要在不被干扰的节点上重测。

任务：只重测，不改源码。
- 二进制与配置：用 `.worktree/isla-fd-eval-20261124/artifacts/load-600-on/` 与 `load-600-off/` 里已冻结的同一个 release `isarch`、`rv64d.ir`、`scenario-B-retry.toml`、`argv.json`、采集器；开关用 TOML 里 `[execution_limits.path_merge] finite_domain_ground_eval = true/false` 区分，其余字节相同。
- 节点：`public-4090server`，scheduler 提交，一次只放一个任务（顺序）；不用 preston，不用本机。
- 顺序：交替 off、on、off、on（共 4 次 LOAD，程序 600 秒、外限 660 秒，`-T 64`，逐路径 3600 秒），再 STORE 400 秒 off、on、off、on（程序 400／外限 430，参数照该报告的 STORE 运行）。
- 记录每次：包装器退出码、翻译根逐根耗时（根内秒）、600 秒内完成的根数、`vmem_read_addr@149` 启动／完成时间、CPU 秒与 CPU 利用率、峰值 RSS。同一配置两次的差异用来估噪声。
- 报告先给结论：在独占节点上，开启直接求值是否让翻译根耗时下降、下降多少、噪声多大。若仍然变慢，用两次中较好的一次也写出，并在日志里找原因线索（例如有限域候选检查的直接求值是否命中率低、回退 Z3 路径的比例）；不要改代码。

规则：中文；不编辑 `STATUS.md`；不 git 提交；输出放 /data1；不删 scheduler 队列引用的文件；本回合内等到结果；节点被占用就让 scheduler 排队。报告写 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result-fd-eval-remeasure.md`。
