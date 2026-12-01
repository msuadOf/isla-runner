"""覆盖共用 SMT 解析、语义对照、具体求值和查询生成。"""
import json
import tempfile
import unittest
from pathlib import Path

from evaluate import Program
from inspect_dag import compare, coverage, shape
from references import strata

TRACE = """(declare-const v0 (_ BitVec 8))
(declare-const v1 Bool)
(define-const v2 (_ BitVec 8) (bvadd v0 #x01))
(assert (or (not v1) (= v2 #x04)))
"""
INPUT = {"smtlib": "v0", "type": {"kind": "bitvector", "width": 8}}
OUTPUT = {"smtlib": "v2", "type": {"kind": "bitvector", "width": 8}}
STATE = {"pre": {"x": INPUT}, "post": {"x": OUTPUT}, "result": OUTPUT, "memory": []}
REFERENCE = {"sample_id": 2, "pre_registers": {"x": {"bits": "00000011"}},
             "post_registers": {"x": {"bits": "00000100"}}, "result": {"bits": "00000100"},
             "pre_memory": [], "post_memory": []}


class DagAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.left = self.write("left")
        self.right = self.write("right", step=8)

    def write(self, directory, step=0):
        target = self.dir / directory
        target.mkdir()
        trace = TRACE
        state = json.dumps(STATE)
        if step:
            for i in range(3):
                trace = trace.replace(f"v{i}", f"v{i + step}")
                state = state.replace(f"v{i}", f"v{i + step}")
        (target / "trace-6.smt2").write_text(trace)
        defs = [{"kind": kind, "sequence": i, "trace_index": i, "smtlib": line, "source": "test.sail"}
                for i, (kind, line) in enumerate(zip(
                    ["declare_const", "declare_const", "define_const", "assert"], trace.splitlines()))]
        (target / "dag-6.json").write_text(json.dumps({
            "schema_version": 3, "terminal": "Normal", "path_signature": 6, "guards": [], "declarations": [],
            "state": json.loads(state), "definitions": defs}))
        return target

    def test_shape_and_equivalence(self):
        self.assertEqual(shape(self.left / "dag-6.json")["definitions"]["assert"], 1)
        self.assertTrue(compare(self.left / "dag-6.json", self.right / "dag-6.json")["equivalent"])
        trace = self.right / "trace-6.smt2"
        trace.write_text(trace.read_text().replace("#x01", "#x02"))
        self.assertFalse(compare(self.left / "dag-6.json", self.right / "dag-6.json")["equivalent"])

    def test_assertions_and_concrete_state(self):
        program = Program(STATE, TRACE.splitlines(), {})
        self.assertEqual(program.check(REFERENCE)["status"], "match")
        bad = {**REFERENCE, "pre_registers": {"x": {"bits": "00000100"}}}
        self.assertEqual(program.check(bad)["status"], "difference")
        rejected = Program(STATE, [*TRACE.splitlines(), "(assert false)"], {})
        self.assertEqual(rejected.check(REFERENCE)["status"], "rejected")

    def test_coverage(self):
        trace = self.left / "trace-6.smt2"
        whole = self.dir / "whole.smt2"
        per = self.dir / "per.smt2"
        coverage(trace, whole, set(), "", "overall")
        coverage(trace, per, set(), "", "per-assert")
        self.assertIn("(assert (not (and true (or (not v1) (= v2 #x04)))))", whole.read_text())
        self.assertIn("(push 1)\n(assert (not (or (not v1) (= v2 #x04))))\n(check-sat)\n(pop 1)", per.read_text())

    def test_internal_completion_does_not_determine_observations(self):
        trace = [*TRACE.splitlines(), "(declare-const v3 (_ BitVec 8))", "(declare-const v4 (_ BitVec 8))",
                 "(declare-const v5 (_ BitVec 8))", "(assert (or (= v3 #x03) (or (= v3 #x05) false)))",
                 "(assert (= v4 v5))"]
        self.assertEqual(Program(STATE, trace, {}).check(REFERENCE)["status"], "match")
        observed = {**STATE, "result": {**OUTPUT, "smtlib": "v3"}}
        self.assertEqual(Program(observed, trace, {}).check(REFERENCE)["status"], "unknown")

    def test_strata_uses_explicit_fields(self):
        self.assertEqual(strata({"group": "sv"}, ["/group"]), ('"sv"',))
        with self.assertRaises(KeyError):
            strata({}, ["/group"])

    def test_guarded_value_uses_only_the_active_arm(self):
        condition = {"smtlib": "v1", "type": {"kind": "bool"}}
        selected = {"guarded": {"condition": condition, "then": OUTPUT, "else": {"poison": True}}}
        state = {**STATE, "pre": {**STATE["pre"], "flag": condition}, "result": selected}
        reference = {**REFERENCE, "pre_registers": {**REFERENCE["pre_registers"], "flag": {"bool": True}}}
        self.assertEqual(Program(state, TRACE.splitlines(), {}).check(reference)["status"], "match")


if __name__ == "__main__":
    unittest.main()
