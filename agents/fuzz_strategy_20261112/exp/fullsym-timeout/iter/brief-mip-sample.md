# 简报：--check-samples 因样本缺前态寄存器 mip 而拒收（只读调查）

## 背景
long11 B-retry 的 LOAD 缓存读回后，对既有 LOAD 样例跑 `--check-samples`，缓存加载和 DTO 重建完成后因"样例缺少前态寄存器 `mip`"停止：1 个未接纳样例、0 个不一致、`judged.jsonl` 0 行（见 `agents/fuzz_strategy_20261112/exp/fullsym-timeout/iter/result.md` 约第 15004 行）。用户的判断：前态本应全符号，没约束的寄存器取任意值都合法，样本缺它不应拒收，补任意值即可。

## 要回答（只读，不改源码、不跑 cargo/isarch/scheduler，只新建报告 `result-mip-sample.md`，中文先结论后例子）
1. `--check-samples` 加载样本的代码在哪（`isla/src/isarch/` 下 grep "样例缺少前态寄存器" 或同义字符串，给文件:行号）；"缺寄存器就拒收"是有意的校验还是没处理缺省？拒收条件的完整判据是什么（要求样本含 DAG 读到的全部寄存器，还是含配置里列出的全部前态寄存器）？
2. 该 LOAD 样例是怎样导出的、为何没有 `mip`（样例文件路径、导出它的配置里有没有 `mip`；fullsym 配置 `isla/configs/riscv64_xiangshan_fullsym.toml` 是否把 `mip` 当前态符号）。
3. `mip` 的值会不会影响 LOAD 的 DAG 叶子（DAG 里有没有对 mip 的读取／分支）。若无影响，补任意值（如 0）对 judge 无害；若有，补值的选取需要什么原则。
4. 给出最小改法：在哪个函数里把缺失寄存器补成（默认 0／随机／取 DAG 约束下的任一值），保持"Isla 通用"（不硬编码寄存器名，按"样本未给出的前态寄存器 = 无约束"通用处理），并列出需要的测试用例清单。只写意见。

## 硬性规则
中文；不删除文件；不算哈希；不留脱离会话进程（不用 nohup、setsid、&）；单步 30 分钟无进展停下写明卡点；git 写操作由 Claude 做。汇报先结论后例子。
