# 香山全符号基础配置 LOAD／STORE 实测

**brief指定的78a2f132基础配置（低端PMA仍为hole）下，LOAD／STORE都没有在两小时内完成。** 两项由122分钟外限结束，实际7323.804／7325.243秒、退出124、均无manifest或完整DAG；RSS采样峰值7.808／9.121GiB，OOM事件0。旧fullsym对照两项均complete；STORE六份新代表已全部judge通过，LOAD抽查仍在运行。平台逐项归因尚未收齐，不提前给出最大新增项的最终裁决。

执行范围、分阶段归因及抽查要求见 [brief.md](brief.md)、[现行计划修订](plan.md#2026-11-15-新版-brief-执行修订)。精确命令与RSS采样位于 `raw/primary-load/`、`raw/primary-store/`；来源和构建见 [provenance.json](raw/provenance.json)、[build.log](raw/build.log)。

主运行直接用 `isla/configs/riscv64_xiangshan_fullsym.toml`，不加覆盖配置或前态约束。指令字段符号化已在两份 raw.log 的 fun_args 记录中确认。每项T32/default/path merging/DAG-only/both/summary，程序120m、外限122m及30s信号清理，独立24GiB／禁swap的systemd scope。

平台阶梯归因及其余语义抽查仍在执行中，不写整体PASS。最终报告将替换本段进行中记录。

## 已确认的阶段结果

旧fullsym STORE（`ladder0-store`）已完整退出：3271.145秒，退出0，complete，正常／模型异常2059／152，全部执行错误／超时／未完成／遗漏／pending均0。区域尝试68439、成功63172、拒绝5267，与3d相同；采样scope进程RSS峰值4.540GiB。新代表导出／judge正在接续，尚不写语义PASS。

旧fullsym STORE 有限语义抽查完成：五分钟有界导出14份完整JSON记录，选6份新正常终态代表；完整judge631.414秒／退出0，6/6通过，接纳路径唯一、守卫／后态唯一，完整result及全部前后态逐字段一致，ret_val显示差异0。只证明这六份输入，不是全域证明。[逐字段汇总](raw/ladder0-store-judge/semantic-summary.json)。

旧fullsym LOAD 已完整退出：6018.568秒（100.309分钟），退出0，complete，正常／模型异常3193／342，全部执行错误／超时／未完成／遗漏／pending均0。区域尝试／成功／拒绝135291／125312／9979，与3d相同；采样scope进程RSS峰值5.161GiB。新代表导出及六份judge接续中，尚不写此LOAD的语义PASS。

仅开非对齐的STORE（ladder1-store）在2503.394秒退出134，未取得manifest；OOM0。原生日志显示终态查询单次CheckSat 60秒超时，`isla/src/isarch/exec.rs:2010` 的终态查询分支直接触发panic。这是Isla运行失败，未归为Sail模型异常终态，也不是两小时预算耗尽；本轮不改源码、不提高SMT预算、不重跑。该项不做无完整DAG的语义签收。

版本限定：运行期间主线推进到1205968e，其中a9c1181a把低端PMA从hole改为MMIO。本批按brief固定78a2f132及原九段PMA，未替换在途二进制／配置；结果不作为新版PMA的验收。差异见 [外部变更记录](raw/external-source-change.json)。非对齐STORE失败位置按冻结78源码核对，是match的非Sat／Unsat分支直接panic，早前“expect”的用语已更正。

旧fullsym LOAD 有限语义抽查通过：五分钟有界导出11份完整JSON，选6份新正常终态代表，完整judge1009.589秒／退出0，6/6通过；唯一接纳且一致、guard_unique／post_unique均true，完整result和全部前后态逐字段一致，ret_val显示差异0。仅六份具体输入，不是全域证明。[汇总](raw/ladder0-load-judge/semantic-summary.json)。

仅开非对齐的LOAD也在5133.626秒／134终止，无manifest；OOM0，RSS采样峰值11.882GiB。冻结exec.rs:2010的终态CheckSat单次60s超时（wall62.340s）触发直接panic，与非对齐STORE同类；不是两小时整条预算耗尽或Sail模型异常终态。本轮不改源码／预算、不重跑。PMP两项与PMA两项继续运行。

累计加入PMP的STORE（ladder2-store）外限结束：7325.252秒／124，无manifest，RSS采样峰值7.602GiB、OOM0，scope为空。最后同组完整periodic及原生统计已提取；该项不签完整性或无DAG语义。CLINT STORE已启动，其余阶梯继续。

累计加入PMP的LOAD（ladder2-load）已外限124：7322.664秒，无manifest，RSS采样峰值9.047GiB、OOM0、scope为空。PMP两项均未完整，仍只有旧fullsym两项取得complete。最后CLINT LOAD已启动；后续不追加探索，继续等待各原预算结束。

累计加入九段PMA的STORE（ladder3-store）已外限124：7326.774秒，无manifest，RSS采样峰值7.826GiB、OOM0、scope为空。仅PMA LOAD及CLINT两项仍运行，无待启动探索。

PMA LOAD最终：7324.381秒／124，无manifest，OOM0、scope为空；仅CLINT两项仍运行。

CLINT STORE最终：7322.138秒／124，无manifest、OOM0、scope为空，仅CLINT LOAD仍运行。
