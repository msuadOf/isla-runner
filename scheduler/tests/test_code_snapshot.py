"""新源码不能改变本轮后续 proxy；不支持的交接必须无副作用。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scheduler.native.snapshot import freeze_code
from scheduler.native.common import SCHEDULER

class SnapshotTests(unittest.TestCase):
    def test_snapshot_is_independent_and_keeps_source_root(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            run=Path(tmp);source=run/'source/scheduler';(source/'native').mkdir(parents=True)
            original=source/'native/proxy.py';original.write_text('version=1\n')
            code=freeze_code(run,source)
            original.write_text('version=2\n')
            self.assertEqual((code/'native/proxy.py').read_text(),'version=1\n')
            self.assertTrue((run/'code-snapshot.json').exists())

    def test_handover_rejected_without_stopping_or_changing_attempts(self):
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            run=Path(tmp);(run/'jobs').mkdir();(run/'ready.json').write_text('{"pid":1}')
            result=subprocess.run([sys.executable,str(SCHEDULER/'scripts/reload.py'),'--run',str(run),'handover'],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,2,result.stderr)
            self.assertFalse((run/'stop').exists());self.assertEqual(list((run/'jobs').iterdir()),[])
            self.assertIn('rejected',(run/'reload-events.jsonl').read_text())

    def test_snapshot_activation_covers_already_imported_subpackages(self):
        import sys
        with tempfile.TemporaryDirectory(dir=SCHEDULER/'runtime') as tmp:
            packages={name:list(module.__path__) for name,module in sys.modules.copy().items()
                      if name in ('scheduler','scheduler.native','scheduler.scripts','scheduler.integration') and hasattr(module,'__path__')}
            try:
                code=freeze_code(Path(tmp),activate=True)
                self.assertEqual(sys.modules['scheduler.native'].__path__,[str(code/'native')])
            finally:
                for name,paths in packages.items():sys.modules[name].__path__=paths
