"""模拟 /proc 采样：只动态扣除他人占用，保留预留和已预约。"""
import unittest
from scheduler.native.cpu import CPUWindow
from scheduler.native.qos import QoS


def sample(t, busy, own):
    return dict(monotonic=t, hz=100, busy_ticks=int(busy*100),
                own_ticks={'100:10': int(own*100)}, uptime_ticks=int(t*100))


class CPUAdmissionTests(unittest.TestCase):
    def test_other_usage_excludes_our_cpu_and_bookings_are_not_deducted_twice(self):
        window=CPUWindow(window=30,hysteresis=1,min_interval=1)
        self.assertIsNone(window.update(sample(0,0,0)))
        value=window.update(sample(30,30*20,30*12))
        self.assertAlmostEqual(value['other_cores'],8)
        q=QoS([dict(name='node',cpus=48,priority=1,weight=1,reserved_cores=4)])
        node=q.nodes['node'];node.update(external=8,own_cores=12)
        q.reserve('existing',12)
        self.assertAlmostEqual(q.free_cores(node),24)

    def test_rolling_average_and_hysteresis_on_increase_and_decrease(self):
        w=CPUWindow(window=30,hysteresis=1,min_interval=1)
        w.update(sample(0,0,0))
        self.assertEqual(w.update(sample(30,300,0))['other_cores'],10)
        self.assertEqual(w.update(sample(60,612,0))['other_cores'],10)
        self.assertEqual(w.update(sample(90,1212,0))['other_cores'],20)
        self.assertEqual(w.update(sample(120,1272,0))['other_cores'],2)

    def test_failure_falls_back_without_releasing_existing_reservations(self):
        q=QoS([dict(name='node',cpus=48,priority=1,weight=1,reserved_cores=4,external_cores=12)])
        q.reserve('job',16)
        node=q.nodes['node'];node.update(external=25,own_cores=16)
        CPUWindow.fallback(node)
        self.assertEqual(node['external'],25)  # 失败时不因失去高负载证据突然放大容量
        self.assertEqual(node['reserved'],16)
        self.assertEqual(q.free_cores(node),3)
        self.assertIn('job',q.leases)

    def test_first_sample_counter_reset_and_too_short_interval_are_untrusted(self):
        w=CPUWindow(min_interval=1)
        self.assertIsNone(w.update(sample(10,50,20)))
        self.assertIsNone(w.update(sample(10.1,51,21)))
        with self.assertRaises(ValueError):w.update(sample(20,1,0))

    def test_new_own_process_ticks_are_counted_only_if_started_in_window(self):
        w=CPUWindow(min_interval=1)
        a=sample(10,100,20);w.update(a)
        b=sample(40,700,20);b['own_ticks']['200:1100']=30000
        self.assertAlmostEqual(w.update(b)['other_cores'],10)

    def test_drain_node_never_accepts_new_reservations(self):
        q=QoS([dict(name='node',cpus=48,priority=1,weight=1)])
        q.reserve('running',16);q.nodes['node']['draining']=True
        self.assertIsNone(q.reserve('new',1))
        self.assertEqual(q.nodes['node']['reserved'],16)

    def test_raw_proc_stat_differences_and_process_tree_identity(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from scheduler.native.worker import cpu_usage
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'native';base.mkdir();proc=root/'proc';proc.mkdir()
            def write_stat(pid,parent,start,ticks):
                directory=proc/str(pid);directory.mkdir(exist_ok=True)
                fields=['S',str(parent)]+['0']*17+[str(start)]
                fields[11]=str(ticks);fields[12]='0'
                (directory/'stat').write_text(f'{pid} (worker name) '+' '.join(fields))
            (proc/'stat').write_text('cpu 0 0 0 0 0 0 0 0\n')
            (proc/'uptime').write_text('1 0\n')
            write_stat(10,0,10,0);write_stat(20,10,20,0);write_stat(30,0,30,0)
            with patch('scheduler.native.worker.time.monotonic',return_value=1):a=cpu_usage(base,dict(roots=[dict(pid=10,start='10')]),proc)
            (proc/'stat').write_text('cpu 60000 0 0 84000 0 0 0 0\n')
            (proc/'uptime').write_text('31 0\n');write_stat(10,0,10,12000);write_stat(20,10,20,24000)
            with patch('scheduler.native.worker.time.monotonic',return_value=31):b=cpu_usage(base,dict(roots=[dict(pid=10,start='10')]),proc)
            a['hz']=b['hz']=100
            w=CPUWindow(min_interval=1);w.update(a);value=w.update(b)
            self.assertAlmostEqual(value['own_cores'],12)
            self.assertAlmostEqual(value['other_cores'],8)
            self.assertNotIn('30:30',b['own_ticks'])

    def test_nonfinite_measurements_are_rejected_for_static_fallback(self):
        for field,value in [('monotonic',float('nan')),('busy_ticks',float('inf')),('hz',0)]:
            w=CPUWindow();bad=sample(0,0,0);bad[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):w.update(bad)

    def test_overload_admission_is_finite_and_never_negative(self):
        import math
        q=QoS([dict(name='node',cpus=48,priority=1,weight=1,reserved_cores=12)])
        node=q.nodes['node'];node.update(external=40,own_cores=32,reserved=32)
        self.assertEqual(q.free_cores(node),0)
        self.assertTrue(math.isfinite(q.free_cores(node)))
