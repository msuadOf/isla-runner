# X1 单 ELF 多槽批跑：测启动税与等价性
问题：emu 每例约 3–4 秒，多数是冷启动。把 k 个独立访存样本装进同一个 ELF 依次执行（每槽自带前态：页表、satp、数据；陷阱后 handler 令 mepc+=4 继续；槽头复位 fflags/vstart 等状态 CSR；槽间 sfence.vma 防 TLB 串扰；任何 STORE 不得写别的槽用到的页表字节），能摊薄多少启动税？批跑结果与逐个单独运行一致吗？
样本来源：/data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/output/fuzz-step8/ 下已有 mutant 与三方回放结果（先读 /data1/baiyifan/snapshots/isla-runner-cow-backup-20261109_112028/.worktree/isla-fuzz/tools/fuzz/step8_evaluate.py、paging_worker.py 和 isla/agents/path_merge_call_support/fuzz-step8.md 弄清文件格式与 agree 的标记）。
步骤：1) 读 difftest-xiangshan/README.md、paging_replay.py、pipeline.py 与上述脚本，弄清单样本回放链怎么生成 ELF、跑 emu、判定。2) 挑 64 个已知与 XiangShan 一致（agree）的 Sv39 LOAD/STORE mutant（记录路径），先逐个单独回放作基线（并确认基线与历史结果一致）。3) 复制并改造回放脚本，实现把 k 个样本装进一个 ELF；测 k=1,2,4,8,16 的墙钟（每个 k 重复≥3 次取中位数），估计启动税与每槽边际耗时。4) 比较批跑与单独运行的逐槽结果（陷阱原因、mepc/mtval 或读到的值、与 Sail 期望）是否一致，统计假阳性。5) 若不可行，写清障碍和最小改动清单，并给出最小可行结论（如只做 k=2 原型）。
参考验收（不为凑数字）：等效吞吐是否≥15×；100 个已知一致样本假阳性是否=0。emu 并发≤4，总 emu 启动≤300。
