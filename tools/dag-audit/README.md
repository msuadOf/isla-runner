# DAG 调试工具

工具读取 `isarch export-dag` 导出的路径缓存，提供形状检查、两版路径关系对照、具体前态求值、覆盖性查询和死叶复核。Python 需要 3.10 或更新版本，使用标准库。原生查询需要 Z3 命令行程序。大型缓存和批处理交给 scheduler，按节点配置执行 32 GiB 内存上限。

## 导出路径缓存

```sh
isarch export-dag dag-new --path-cache-read "$CACHE_NEW" --path-cache-encoding bin
isarch export-dag dag-old --path-cache-read "$CACHE_OLD" --path-cache-encoding bin
```

输出目录须可新建。缓存读取沿用 isarch 的版本检查与 `PathValidator`。子命令从 manifest 恢复名字与枚举环境，可离线导出 B64 和 B129 缓存。读入编码缺省为 `json`。缓存同时保存两种编码时，可用已有的 `--path-cache-crosscheck` 对照。每条路径按其签名写出四个文件。

| 文件 | 内容 |
| --- | --- |
| `dag-<签名>.json` | schema 3。定义次序、守卫坐标、终态、前后态、返回值和带守卫的访存。 |
| `trace-<签名>.smt2` | 主迹的 SMT-LIB2 命令，每行一条，含枚举的 `declare-datatypes`。需查询时追加 `(check-sat)`。 |
| `events-<签名>.tsv` | 按时间顺序记录零起始事件号、事件类型和可用的源位置。制表、换行、回车和反斜杠使用反斜杠转义。 |
| `segments-<签名>.json` | schema 1。每段的路径内编号、父段、起始事件号与事件数，含空段。 |

## 看形状和比较两版关系

```sh
python3 audit.py shape dag-new/dag-0.json
python3 audit.py shape dag-new/dag-0.json --against dag-old/dag-0.json > shape.json
python3 audit.py equiv dag-new/dag-0.json dag-old/dag-0.json > equivalence.json
```

`shape` 汇总各段事件、守卫位置、前后态寄存器、结果构造子和访存宽度。`equiv` 按 SMT 声明顺序和类型对齐自由声明，展开 SSA，依据交换律、布尔幂等、双重否定和同支 ITE 归一化，再比较断言、守卫、终态、状态、返回值和访存。每次显式输入一对路径。结构项相同即证明在该声明对应下等价，出现结构差异时需进一步做语义复核。

## 独立参照与分层抽样

```sh
python3 audit.py reference ref-run --isarch "$ISARCH" --ir "$IR" --config "$CONFIG" \
  --clause STORE --instruction-bits 0x0020b023 --threads 32 --timeout 120
python3 audit.py sample sampled.jsonl ref-run/samples.jsonl \
  --group /result/ctor --count 30 --seed 20261202
python3 audit.py evaluate dag-new/dag-0.json sampled.jsonl checked.jsonl \
  --manifest "$CACHE_NEW/manifest.json" --memory-array v0 --workers 8
```

`reference` 使用给定 IR、TOML 和指令入口，显式关闭路径合并并写出 isarch 样本、原始日志、退出码与耗时。配置可定向限制前态，或用可重复的 `--prestate REG=值` 提供具体寄存器。若配置保留符号输入，Isla 在独立执行后从求解模型取得参照样本。

`sample` 按一个或多个 JSON Pointer 分组，使用固定种子在层内抽样，按层轮转。可重复给出 `--group`，用 `--per-group` 设置层内上限。输出保留原记录来源并生成连续样本号。多个输入文件使用相同的字段规格。

`evaluate` 使用 JSONL 中的 `sample_id`、`pre_registers`、`post_registers`、`result`、`pre_memory` 和 `post_memory`。直接执行工具可另外提供 `memory_events` 数组，按顺序记录 `[方向, 地址, 字节数, 数据整数]`，方向为 `read` 或 `write`。可把独立执行判定为过滤的记录标注为 `expected_rejected: true`。含符号构造子时提供 manifest。按实际声明指定字节数组，只有参照确实定义了缺省初始字节时才传 `--default-byte`。

具体求值执行主迹中的布尔、位向量、枚举和常见字节数组运算。对未定的内部变量尝试构造具体见证，并复核全部断言。前后态、返回值和访存的对照使用在选择内部见证前就能确定的值。工具逐条报告 `match`、`rejected`、`difference`、`unknown` 或 `invalid_pre`。必要断言在可确定条件下为假时记 `rejected`。遇到未实现的算子或见证仍未定时，报告保留相关位置。只在所有记录符合期望时退出 0。

## 覆盖性查询

```sh
python3 audit.py coverage dag-new/trace-0.smt2 overall.smt2 \
  --keep 0,1 --targets 5,6 --assumptions domain.smt2
python3 audit.py coverage dag-new/trace-0.smt2 per-assert.smt2 \
  --keep 0,1 --targets 5,6 --mode per-assert
z3 -smt2 overall.smt2
```

断言序号从零开始，按 SMT 主迹内的 `assert` 计数。基约束由 `--keep` 和可选的 `--assumptions` 提供。整体式询问基约束能否使待检断言合取式为假。逐条式共用同一基约束，用 `push/pop` 逐条询问否定式。缺省检查所有未保留的断言。要把蕴含结果提升为前态覆盖结论，还须确认每个前态都有满足基约束的内部变量补全。已知路径必要条件时，可独立检查候选前态满足基约束且迫使必要条件为假。

## 原生 Z3 死叶复核

```sh
python3 audit.py native-leaves native.jsonl --z3 "$Z3" --timeout 40 \
  --archive leaves.tar.gz --member leaf-17.smt2 --member leaf-42.smt2
python3 audit.py native-leaves native-single.jsonl --query leaf-17.smt2
```

输入为局部判死时保留的 SMT 快照，并带一个 `check-sat`。归档混有其他记录时，按局部判死日志选取成员。工具直接调用原生 Z3，保存各叶的结果、标准输出、标准错误、退出码和耗时。全部选中项为 Unsat 时退出 0。若使用投影快照，复核前提是原失败点的模型可以扩展为投影的模型。

## 按出口原因核对

`exits.py` 从返回值倒推终态值及其引入位置。`load_exit_cases.py` 按 sail-riscv 中 LOAD 的出口原因构造限定前态做参照实跑并抽样；`pte_classes.py` 按页表项字节独立判定页表分支后分层抽样。抽出的样本交给 `audit.py evaluate`。用法与一次完整结果见 `agents/dag_path_count_20261203/exits.md`。

## 自测

```sh
python3 -B -m unittest discover -s .
```
