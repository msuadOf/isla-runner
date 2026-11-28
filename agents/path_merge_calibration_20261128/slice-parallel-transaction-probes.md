# 循环片间并行的事务红测

在 Isla `9287f43d` 上复现。以下补丁只加入测试，在独立 Isla 工作树中应用。将 `report_dir` 指向本文所在目录后，从该 Isla 工作树执行以下命令。Cargo 按该机器现有方式配置官方 Z3。

```sh
sed -n '/^```diff$/,/^```$/p' "$report_dir/slice-parallel-transaction-probes.md" | sed '1d;$d' | git apply
cargo test --locked -p isla-lib --lib slice_parallel_probe -- --nocapture
sed -n '/^```diff$/,/^```$/p' "$report_dir/slice-parallel-transaction-probes.md" | sed '1d;$d' | git apply -R
```

预期在现有基点退出 101，三项测试均到达断言。双前沿导出返回 `None`。回滚后周期数为 1，预期 0。延迟出口标记仍有 0、1，预期只有 0，远端阻塞计数也仍存在。双前沿测试调用现有单臂接口以复现限制，实现 B2 时，应改用新交付接口测试两个前沿及共同前缀。 [报告](result-slice-parallel.md)

```diff
diff --git a/isla-lib/src/smt/deferred_assertions/tests.rs b/isla-lib/src/smt/deferred_assertions/tests.rs
index 60ac9b07..f7ef6e40 100644
--- a/isla-lib/src/smt/deferred_assertions/tests.rs
+++ b/isla-lib/src/smt/deferred_assertions/tests.rs
@@ -407,3 +407,57 @@ fn deferred_assertion_is_certified_after_its_arm_has_no_normal_exit() {
     });
     solver.rollback_transaction(root);
 }
+
+#[test]
+fn slice_parallel_probe_rollback_restores_imported_deferred_metadata() {
+    configure_tastic(Tactic::Qfaufbv);
+    let ctx = Context::new(Config::new());
+    let remote_ctx = Context::new(Config::new());
+    let info = SourceLoc::unknown();
+    let mut solver = Solver::<B64>::new(&ctx);
+    let mut worker = Solver::from_checkpoint(&remote_ctx, solver.arm_entry_checkpoint());
+    let remote_root = worker.start_transaction();
+    let (mut suffix, delivery) = worker.with_deferred_region_queries(|worker| {
+        let owner = worker.new_logical_arm(None);
+        worker.with_logical_arm(owner, |worker| {
+            worker.assert_region_exit(Exp::Bool(true));
+            worker.note_deferred_mandatory_query("remote", info, false);
+        });
+        (worker.export_arm_suffix(owner).unwrap(), worker.take_arm_assertions())
+    });
+    worker.rollback_transaction(remote_root);
+
+    let root = solver.start_transaction();
+    solver.with_deferred_region_queries(|solver| {
+        solver.assert_region_exit(Exp::Bool(true));
+        solver.note_deferred_mandatory_query("parent", info, false);
+        let before = solver.deferred_assertions.as_ref().unwrap();
+        let prior_markers = before.arm.exit_constraints.clone();
+        let prior_blocked = before.arm.blocked.clone();
+        let ancestor = solver.start_transaction();
+        solver.start_transaction();
+
+        let remote_start = suffix.iter().find_map(|item| item.event.defines()).unwrap();
+        let local = Sym::from_u32(solver.next_join_symbol());
+        let remap = SymRemap::from_pairs([(remote_start, local)]);
+        let mut delivery = delivery.unwrap();
+        delivery.remap_symbols(&remap);
+        for item in &mut suffix {
+            item.event = remap.event(&item.event);
+        }
+        let owner = solver.new_logical_arm(None);
+        solver.import_arm_assertions(Some(delivery), &mut suffix);
+        solver.import_arm_suffix(owner, suffix);
+        solver.commit_transaction();
+        assert!(solver.decls.contains_key(&local));
+        solver.rollback_transaction(ancestor);
+        assert!(!solver.decls.contains_key(&local));
+        let after = solver.deferred_assertions.as_ref().unwrap();
+        assert_eq!(
+            (after.arm.exit_constraints.clone(), after.arm.blocked.clone()),
+            (prior_markers, prior_blocked),
+            "回滚必须恢复父层出口标记及阻塞记录",
+        );
+    });
+    solver.rollback_transaction(root);
+}
diff --git a/isla-lib/src/smt/transaction_tests.rs b/isla-lib/src/smt/transaction_tests.rs
index 9c1e1f35..3be5d46d 100644
--- a/isla-lib/src/smt/transaction_tests.rs
+++ b/isla-lib/src/smt/transaction_tests.rs
@@ -1407,3 +1407,65 @@ fn region_arm_deferred_input_fact_and_exit_marker() {
     assert_eq!(baseline.obligations.len(), imported.obligations.len());
     assert_eq!(baseline.input_facts.len(), imported.input_facts.len());
 }
+
+#[test]
+fn slice_parallel_probe_can_project_two_arrivals_with_interleaved_events() {
+    configure_tastic(Tactic::Qfaufbv);
+    let ctx = Context::new(Config::new());
+    let loc = SourceLoc::unknown();
+    let mut worker = Solver::<B64>::new(&ctx);
+    let choice = worker.declare_const(Ty::Bool, loc);
+    let root = worker.start_transaction();
+    let parent = worker.new_logical_arm(None);
+    let register = Name::from_u32(40);
+    worker.with_logical_arm(parent, |worker| {
+        worker.add_region_register_read(Event::ReadReg(register, vec![], Val::I64(0)), 0, true);
+    });
+    let arrivals = [worker.new_logical_arm(Some(parent)), worker.new_logical_arm(Some(parent))];
+    for (arrival, (datum, guard)) in arrivals.into_iter().zip([(11, Var(choice)), (22, Not(Box::new(Var(choice))))]) {
+        worker.start_transaction_with_guard(Some(guard.clone()));
+        worker.with_logical_arm(arrival, |worker| {
+            let success = worker.define_const(Bool(true), loc);
+            worker.add_event(Event::WriteMem {
+                value: success,
+                write_kind: Val::Unit,
+                address: Val::Bits(B64::from_u64(8)),
+                data: Val::Bits(B64::new(datum, 8)),
+                bytes: 1,
+                tag_value: None,
+                opts: WriteOpts::default(),
+                region: "RAM",
+            });
+            worker.cycle_count();
+            worker.add_region_register_read(Event::ReadReg(register, vec![], Val::I64(0)), 1, true);
+            worker.commit_transaction();
+        });
+    }
+
+    // 以两个独立到达前沿为参照，现有导出接口无法交付这份后缀。
+    let [left, right] = arrivals;
+    let left_projection = worker.export_arm_suffix(left);
+    let right_projection = worker.export_arm_suffix(right);
+    worker.rollback_transaction(root);
+    assert!(left_projection.is_some() && right_projection.is_some(), "两处到达必须能导出");
+}
+
+#[test]
+fn slice_parallel_probe_ancestor_rollback_removes_join_sources() {
+    configure_tastic(Tactic::Qfaufbv);
+    let ctx = Context::new(Config::new());
+    let mut solver = Solver::<B64>::new(&ctx);
+    let root = solver.start_transaction();
+    let owner = solver.new_logical_arm(None);
+    let sibling = solver.new_logical_arm(None);
+    solver.with_logical_arm(sibling, |solver| solver.cycle_count());
+
+    let rejected = solver.start_transaction();
+    let imported = solver.new_logical_arm(None);
+    solver.join_logical_arm(imported, [sibling]);
+    solver.join_logical_arm(owner, [imported]);
+    solver.rollback_transaction(rejected);
+    let after = solver.with_logical_arm(owner, |solver| solver.arm_error_snapshot(owner).0);
+    solver.rollback_transaction(root);
+    assert_eq!(after.cycles, 0, "内层回滚必须撤销连接到既有逻辑臂的 sources");
+}
```
