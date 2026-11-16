#!/usr/bin/env python3
"""独立持有 proxy、controller、日志与本机 owner；失去控制后有期限清理。"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scheduler.native.common import atomic_json, process_identity
from scheduler.native.handover import DriverOwners, alive, read
from scheduler.native.durable import signal_identity


class Guardian:
    def __init__(self,run,grace):
        self.run=Path(run);self.grace=grace;self.children={};self.records={};self.logs={}
        self.driver=None;self.epoch=0;self.heartbeat=0;self.driver_deadline=None;self.controller_deadline=None
        self.stopping=False;self.stop_started=None;self.started=time.monotonic()
        self.owners=DriverOwners(run,publish_driver=False)
        self.record=dict(pid=os.getpid(),start=process_identity(os.getpid()),address='isla-'+uuid.uuid4().hex,
                         secret=uuid.uuid4().hex,protocol=1,grace=grace,recovery_deadline=None)
        self.server=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.server.bind('\0'+self.record['address']);self.server.listen();self.server.settimeout(.05)
        atomic_json(self.run/'guardian.json',self.record);os.chmod(self.run/'guardian.json',0o600)

    def save(self):atomic_json(self.run/'guardian-children.json',self.records)

    def reap(self):
        for key,child in list(self.children.items()):
            code=child.poll()
            if code is not None and self.records[key].get('return_code') is None:
                self.records[key]['return_code']=code if code>=0 else 128-code
                self.logs.pop(key).close();self.save()

    def command(self,request):
        action=request['action']
        if self.stopping and action in ('claim','spawn','heartbeat'):
            raise RuntimeError('执行管理进程已经开始清理，拒绝重新认领')
        if action=='claim':
            candidate=dict(pid=request['pid'],start=request['start'])
            if self.driver and alive(self.driver) and self.driver['pid']!=candidate['pid']:
                raise RuntimeError('原 driver 仍存活，不能抢占')
            if not alive(candidate):raise RuntimeError('新 driver 身份无效')
            self.epoch+=1;self.driver=dict(candidate,generation=self.epoch)
            self.heartbeat=time.monotonic();self.driver_deadline=None
            atomic_json(self.run/'driver.json',self.driver)
            return self.driver
        if action=='clients':return {k[7:]:v for k,v in self.records.items() if k.startswith('client:')}
        if action=='status':return self.records.get(request['key'],{})
        if action=='fence-driver':
            if request.get('generation')!=self.epoch:raise RuntimeError('driver 代次已过期')
            if self.driver:signal_identity(self.driver,signal.SIGKILL)
            return True
        if request.get('generation')!=self.epoch:raise RuntimeError('driver 代次已过期')
        if action=='heartbeat':self.heartbeat=time.monotonic();return True
        if action=='spawn':
            key=request['key'];previous=self.records.get(key)
            if previous and (key.startswith('client:') or alive(previous)):
                return previous
            log=Path(request['log']);log.parent.mkdir(parents=True,exist_ok=True)
            stream=log.open('ab')
            child=subprocess.Popen(request['argv'],cwd=request['cwd'],env=request['env'],stdin=subprocess.DEVNULL,
                stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
            self.children[key]=child;self.logs[key]=stream
            record=dict(pid=child.pid,start=process_identity(child.pid),return_code=None,entry=request.get('entry'),log=str(log),
                        argv=request['argv'],cwd=request['cwd'])
            self.records[key]=record;self.save()
            return record
        if action=='signal':
            record=self.records.get(request['key'])
            if record:signal_identity(record,request['number'],group=request['number']==signal.SIGKILL)
            return True
        if action=='fence-controller':
            record=self.records.get('controller')
            if record:signal_identity(record,signal.SIGKILL,group=True)
            return True
        if action=='shutdown':self.stopping=True;return True
        raise ValueError('未知生命周期操作')

    def check_health(self):
        now=time.monotonic();ready=read(self.run/'ready.json')
        if ready and not alive(ready):
            if self.controller_deadline is None:self.controller_deadline=now+self.grace
        elif ready:self.controller_deadline=None
        if self.driver and (not alive(self.driver) or now-self.heartbeat>self.grace):
            if self.driver_deadline is None:self.driver_deadline=now+self.grace
        else:self.driver_deadline=None
        deadline=min([x for x in (self.driver_deadline,self.controller_deadline) if x is not None] or [float('inf')])
        revised=None if deadline==float('inf') else deadline
        if self.record['recovery_deadline']!=revised:
            self.record['recovery_deadline']=revised;atomic_json(self.run/'guardian.json',self.record)
            os.chmod(self.run/'guardian.json',0o600)
        if now>=deadline or (not self.driver and now-self.started>self.grace):
            self.stopping=True
            if self.driver and alive(self.driver):signal_identity(self.driver,signal.SIGKILL)
        if self.stopping:
            (self.run/'stop').touch()
            if self.stop_started is None:
                self.stop_started=now
                for key,record in self.records.items():
                    if key!='driver':signal_identity(record,signal.SIGTERM)
            if now-self.stop_started>40:
                for key,record in self.records.items():
                    if key!='driver':signal_identity(record,signal.SIGKILL,group=True)

    def serve(self):
        while True:
            self.reap();self.owners.service();self.check_health()
            if self.stopping and all(not alive(record) for key,record in self.records.items() if key!='driver'):break
            try:stream,_=self.server.accept()
            except socket.timeout:continue
            with stream:
                stream.settimeout(2);data=b''
                try:
                    while b'\n' not in data:
                        block=stream.recv(65536)
                        if not block:raise RuntimeError('请求中断')
                        data+=block
                        if len(data)>8*1024**2:raise ValueError('请求过大')
                    request=json.loads(data)
                    if request.get('secret')!=self.record['secret']:raise RuntimeError('生命周期凭据不符')
                    value=self.command(request);reply=dict(value=value)
                except Exception as error:reply=dict(error=str(error))
                try:stream.sendall((json.dumps(reply)+'\n').encode())
                except (BrokenPipeError,TimeoutError):pass
        self.reap();self.owners.close();self.server.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True);parser.add_argument('--grace',type=float,default=180)
    args=parser.parse_args()
    with (args.run/'guardian.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        guardian=Guardian(args.run,args.grace)
        def stop(number,frame):guardian.stopping=True
        for number in (signal.SIGTERM,signal.SIGINT):signal.signal(number,stop)
        guardian.serve()


if __name__=='__main__':main()
