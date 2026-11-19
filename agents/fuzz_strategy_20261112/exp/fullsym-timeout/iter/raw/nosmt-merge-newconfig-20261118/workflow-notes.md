# 执行过程说明

1. 新测试后的首次构建报两个缺字段错误，尚未执行测试；修复后构建和限定回归通过。
2. resident最初误筛选isarch::resident_tests::得到0项，核对列表后实际执行isarch::resident::tests的3项，0项不算PASS。
3. 实验后第一次相对路径整理误将相对路径再对绝对cwd调用relative_to，第二次宽泛解析verbose日志的无关JSON行遇stdout/stderr交错。修正后仅解析所需诊断，全部相关诊断完整。两次后处理失败均未重跑实验或修改生产代码。
4. 历史长测与PMP=2证据不移署fc7cc763。新LOAD只有一次30秒短跑，退出124无manifest；缓存未认证标记由现有路径缓存回归另验。
