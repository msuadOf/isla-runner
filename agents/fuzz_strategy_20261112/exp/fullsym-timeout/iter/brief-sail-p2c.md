# sail-p2c：收尾 Sail P2 还原（前两轮 sail-p2、sail-p2b 最后阶段被内容过滤误拦）

读 `brief-sail-p2.md`、`brief-sail-p2b.md` 和日志 /home/baiyifan/.codex-supervisor/logs/sail-p2b.log 末尾。已完成：六组固定输入在原版/候选 IR 上 `--check-samples` 通过；段字段检查点唯一性（原 4 个允许多 nf，候选 32 个唯一）。
只做收尾：把 Sail 工作树里已有改动提交到分支 `fix/sail-revert-p2-20261121`（可 git commit，不 merge、不 push）；在 result.md 追加“Sail P2 还原”章节（改了哪些 assert、内外层重复的实例或“无记录”结论、assert_nfields 问题的根因、验证证据、建议是否合入）；回合内不再做大规模新实验。措辞中性：这是模型建模语义的等价改写与形式验证。先结论后例子，中文。
