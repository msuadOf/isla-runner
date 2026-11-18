# T4 中止交接（2026-11-14）

本会话按最初 brief-local.md 的 T4 启动过本机批次。后由外部会话中止主进程、将目录移动到 runs-T4-aborted/，并更新 brief-local.md 为 T32／新 Codex 接续。本会话不再启动任务、不写最终 result.md 或 findings，避免与 T32 会话冲突。

- T4 参考：ecfg_load、satp_load、pmp_load、clint_load 已正常结束；不计入新版 T32 结果。
- 原 priv.toml／combined5.toml 的 `cur_privilege = "symbolic"` 导致探索前 panic：该声明仅支持位向量，不支持 Enum。两项均已发生原始失败，日志在归档目录。
- 已在 inputs/ 保留 priv-original-invalid.toml、combined5-original-invalid.toml，并从有效 priv.toml／combined5.toml 删除该无效声明。其余默认值中没有 cur_privilege，也没有 allowed 限制，因此自然初态为完整符号枚举，未缩窄输入域。具体修正见 local-config-corrections.json；target.rs:185 的 panic 是依据。无需修改 Rust。
- 外部中止主进程时 instruction_load／fullsym_load 子进程尚活着，本会话按 payload-process.json、/proc/cwd 核验身份后向其 timeout 进程组发 TERM，现已无活跃 T4 payload。记录见 local-T4-aborted-cleanup.json。没有触碰 T1 或新 T32 会话。
- inputs/run-local.py／analyze-local.py 是本会话所写，仍为 T4。T32 会话须改线程字段和实际 bench 的 `-T` 参数；driver.py 中的 300 秒是描述字段，真正预算由外层 timeout 360s 实施。
- 先前 local-runtime-summary.json 是运行中 T4 快照，可能包含原始失败，禁止作为 T32 汇总。T32 应重新生成。

原本机批次未跑到 ecfg_store／fullsym_store；没有写出整批完成摘要或结论。最初 T4 uptime 记在 local-uptime-before.txt，中止清理后的 uptime 在 local-T4-aborted-cleanup.json。T32 正式批次需重新记前后 uptime。
