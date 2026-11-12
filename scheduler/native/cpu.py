"""CPU 差分窗口：总占用减去同一窗口内本调度器进程树占用。"""
from collections import deque
import math


class CPUWindow:
    def __init__(self, window=45, hysteresis=1, min_interval=5, min_window=30):
        self.min_window=min_window
        self.window=window
        self.hysteresis=hysteresis
        self.min_interval=min_interval
        self.samples=deque()
        self.published=None

    def update(self, sample):
        values=[sample['monotonic'],sample['hz'],sample['busy_ticks'],sample['uptime_ticks'],*sample['own_ticks'].values()]
        if not all(math.isfinite(v) and v>=0 for v in values) or sample['hz']<=0:
            raise ValueError('CPU 采样必须为有限非负值，tick 频率必须为正数')
        if self.samples:
            previous=self.samples[-1]
            if sample['busy_ticks'] < previous['busy_ticks'] or sample['monotonic'] <= previous['monotonic']:
                self.samples.clear()
                raise ValueError('CPU 计数器或时钟重置')
            if sample['monotonic']-previous['monotonic'] < self.min_interval:
                return None
        self.samples.append(sample)
        cutoff=sample['monotonic']-self.window
        while len(self.samples)>2 and self.samples[1]['monotonic'] <= cutoff:
            self.samples.popleft()
        if len(self.samples)<2:return None
        before=self.samples[0];seconds=sample['monotonic']-before['monotonic'];hz=sample['hz']
        if seconds<self.min_window:return None
        if hz != before['hz']:raise ValueError('CPU tick 频率变化')
        own=0
        for identity,ticks in sample['own_ticks'].items():
            old=before['own_ticks'].get(identity)
            if old is None:
                if int(identity.rsplit(':',1)[1]) < before['uptime_ticks']:
                    raise ValueError('新发现的既有任务缺少 CPU 前态')
                old=0
            if ticks<old:raise ValueError('任务 CPU 计数器重置')
            own += ticks-old
        busy=(sample['busy_ticks']-before['busy_ticks'])/hz/seconds
        ours=own/hz/seconds
        if not math.isfinite(busy) or not math.isfinite(ours):
            raise ValueError('CPU 差分结果不是有限值')
        other=max(0,busy-ours)
        if self.published is None or abs(other-self.published)>=self.hysteresis:
            self.published=other
        return dict(other_cores=self.published,own_cores=ours,total_busy_cores=busy,window_seconds=seconds)

    @staticmethod
    def fallback(node):
        # 失去采样时保留最近较高估计，不凭一次查询失败突然多派任务。
        node['external']=max(node.get('external',0),node.get('external_cores',0))
        node['cpu_fallback']=True
