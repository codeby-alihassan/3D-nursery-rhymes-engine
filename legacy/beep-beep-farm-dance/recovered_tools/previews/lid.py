import sys,os; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots
from bb.rig import IX
S=Stage(64,36,1,2); import bb.stage as st
o=Stage.act; log={}
def act(s,name,*a,**k): v=o(s,name,*a,**k); log[name]=v; return v
Stage.act=act
for b in (0,1.5,2.5,34,94,101,102.5,293,336.1):
    log.clear(); shots.render_beat(S,b); print(b,{n:{k:round(float(v[IX[k]]),2) for k in('bl','hp','wide','gz','nx','mo','mr')} for n,v in log.items() if n in('mimi','leo')})
