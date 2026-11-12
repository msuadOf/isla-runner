#!/usr/bin/env python3
"""强制走本机四槽，沿用与远程包装一致的退出与记录方式。"""
import os,sys
from pathlib import Path
script=Path(__file__).with_name('emu.py')
os.environ['REMOTE_EMU_NODE']='local'
os.execv(str(script),[str(script)]+sys.argv[1:])
