# 此次 filter 只检验输入协议，不是硬件接纳率

`probe-mutants.jsonl` 来自 `SolverMutator` 的输入协议：它刻意清空 result、后态与路径身份，须经 judge 重新取得。122份 menvcfg 非零属于有效前态排除记录；余6份因 result=null 被L1拒绝，不能解释为6份硬件不支持，也不能由此宣布128份全部不可执行。正式流程必须先 judge，再做L1完整过滤。
