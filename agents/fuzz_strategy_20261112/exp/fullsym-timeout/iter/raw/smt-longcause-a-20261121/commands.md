# smt-long3 查因 A 的复现命令

原轮为父仓 `a3ba3310`、Isla `5af7617e`、冻结还原版 IR（Sail-RISC-V `2edce019`）及官方 Z3 5.4.0 `d6c9b4fbb`。探针使用同一 release 二进制、同一 IR 与配置，逐路径预算 1200 秒，单次求解沿原缺省。各档本机 T32，窗口外给 5 秒收尾。

```sh
bash run-probe.sh STORE 30 --slow-query-dump-dir queries --slow-query-threshold 1s --slow-query-dump-limit 24
bash run-probe.sh STORE 120 --slow-query-dump-dir queries --slow-query-threshold 3s --slow-query-dump-limit 384
bash run-probe.sh STORE 300 --slow-query-dump-dir queries --slow-query-threshold 2s --slow-query-dump-limit 1024 --region-bool-proof-profile true
python3 analyze-long3.py
python3 analyze-formulas.py
```

冷重放每项是单个新 Z3 求解器。以下命令从父仓根目录运行。首档 Z3 30 秒，外限 34 秒。仅三个首档完整公式到限时，补 Z3 120 秒，外限 125 秒。

```sh
raw=agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/raw/smt-longcause-a-20261121
z3_prefix="$HOME/.local/opt/z3-official-d6c9b4fbb"
replay=.worktree/isla-smt-longcause-a-20261121/cold-replay
/usr/bin/gcc -O2 -Wall -Wextra -Werror -I"$z3_prefix/include" -L"$z3_prefix/lib" \
  -Wl,-rpath,"$z3_prefix/lib" -o "$replay" "$raw/cold-replay.c" -lz3 -ldl -lm

for case in 429 406 412 453 423
do
  for mode in full prefix goal flip exclusive
  do
    timeout --kill-after=2s 32s "$replay" "$raw/store-300s/queries/query-$case.smt2" 30000 "$mode"
  done
done
for case in 429 453 423
do
  timeout --kill-after=2s 123s "$replay" "$raw/store-300s/queries/query-$case.smt2" 120000 full
done
python3 "$raw/run-ablation.py"
python3 "$raw/profile-replay.py"
python3 "$raw/audit-exit.py"
```

重放输出保存至 `offline/`，每份最后一行是外层程序的退出码。首次 300 秒档把 `--region-bool-proof-profile` 写成裸开关，参数解析退出 1，日志保留在 `store-300s-cli-error/`。`perf stat` 被本机 `perf_event_paranoid=4` 禁用，改用离线进程自身每 5 ms CPU 时间记录一个指令地址，分类依据匹配到的 Z3 符号。没有改动主机设置。
