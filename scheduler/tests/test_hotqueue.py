"""队列修订只改变未启动项，稳定 ID 阻止重复提交与重复统计。"""
import copy
import json
import unittest
from pathlib import Path
from scheduler.native.queue import QueueState

ENTRY=dict(id='A',cwd='/tmp',argv=['isarch','-T','1','solve-state','--clause=A'],priority=0)

class QueueTests(unittest.TestCase):
    def test_append_remove_and_priority_preserve_active_and_completed(self):
        q=QueueState([ENTRY],lambda item:item)
        q.apply([ENTRY,dict(ENTRY,id='B',priority=5,argv=['isarch','-T','1','--clause=B'])])
        self.assertEqual([e['id'] for e in q.pending()],['B','A'])
        q.started('B');q.apply([dict(ENTRY,priority=8)])
        self.assertIn('B',q.active)
        self.assertEqual([e['id'] for e in q.pending()],['A'])
        q.finished('B');q.apply([ENTRY,dict(ENTRY,id='B',argv=['isarch','-T','1','--clause=B'])])
        self.assertEqual([e['id'] for e in q.pending()],['A'])

    def test_bad_revision_has_no_partial_effect(self):
        q=QueueState([ENTRY],lambda item:item)
        with self.assertRaises(ValueError):q.apply([dict(ENTRY,priority=9),dict(ENTRY)])
        self.assertEqual(q.pending()[0]['priority'],0)

    def test_running_argv_change_ignored_but_explicit_cancel_remains(self):
        q=QueueState([ENTRY],lambda item:item);q.started('A')
        changed=dict(ENTRY,argv=['isarch','-T','8','--clause=A'],cancel=True)
        q.apply([changed])
        self.assertEqual(q.active['A']['argv'],ENTRY['argv'])
        self.assertEqual(q.explicit_cancels(),['A'])

    def test_clause_object_compatible_with_template(self):
        q=QueueState([ENTRY],lambda item:item)
        q.apply(dict(clauses=[dict(clause='B',priority=4)]))
        item=q.pending()[0]
        self.assertEqual(item['id'],'B');self.assertIn('--clause=B',item['argv'])

    def test_completed_id_cannot_be_reused_for_different_clause(self):
        q=QueueState([ENTRY],lambda item:item);q.started('A');q.finished('A')
        with self.assertRaises(ValueError):q.apply([dict(ENTRY,argv=['isarch','-T','1','--clause=B'])])

    def test_equal_form_cache_output_is_not_shared_when_cloning_clause(self):
        source=dict(ENTRY,argv=[*ENTRY['argv'],'--path-cache-write=cache/A'])
        q=QueueState([source],lambda item:item);q.apply(dict(clauses=[dict(clause='B')]))
        self.assertIn('--path-cache-write=cache/B',q.pending()[0]['argv'])
