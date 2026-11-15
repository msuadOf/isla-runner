"""静态优先级、平滑加权轮询与任务半数线程门槛。调用者持有事务锁。"""
from collections import Counter
import time

class QoS:
    def __init__(self, nodes, dispatch_cooldown_seconds=0):
        self.nodes = {n['name']: dict(n, reserved=0, credit=0, online=True,
                                     external=n.get('external_cores', 0)) for n in nodes}
        self.leases = {}
        # 纯资源计算可不设冷却；controller 传入实际派发默认值。
        self.dispatch_cooldown_seconds = dispatch_cooldown_seconds
        self.last_dispatch = {}

    def reserve(self, lease, cores, nodes=None):
        if cores <= 0 or lease in self.leases:
            raise ValueError('非法需求或重复预约')
        now = time.monotonic()
        threshold = max(1, cores // 2)
        job_counts = Counter(name for name, _ in self.leases.values())
        eligible = [n for n in self.nodes.values() if (nodes is None or n['name'] in nodes) and n['online'] and not n.get('draining',False) and not n.get('drained',False) and not n.get('drain_releasing',False) and not n.get('resource_paused', False) and cores <= n['cpus']
                    and now - self.last_dispatch.get(n['name'], float('-inf')) >= n.get('dispatch_cooldown_seconds', self.dispatch_cooldown_seconds)
                    and (not n.get('max_jobs', 0) or job_counts[n['name']] < n['max_jobs'])
                    and self.free_cores(n) >= threshold]
        if not eligible:
            return None
        priority = max(n['priority'] for n in eligible)
        peers = [n for n in eligible if n['priority'] == priority]
        for node in peers:
            node['credit'] += node['weight']
        chosen = max(peers, key=lambda n: n['credit'])
        chosen['credit'] -= sum(n['weight'] for n in peers)
        self.last_dispatch[chosen['name']] = now
        chosen['reserved'] += cores
        self.leases[lease] = (chosen['name'], cores)
        return chosen['name']

    @staticmethod
    def free_cores(node):
        own=max(node.get('reserved',0),node.get('own_cores',0))
        return max(0,node['cpus']-node.get('external',0)-node.get('reserved_cores',0)-own)

    def release(self, lease):
        reservation = self.leases.pop(lease, None)
        if reservation is not None:
            name, cores = reservation
            self.nodes[name]['reserved'] -= cores

    def possible(self, cores):
        return any(cores <= n['cpus'] for n in self.nodes.values())
