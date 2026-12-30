import sys,time,os; sys.path.insert(0,'/home/user/beepbeep/scripts'); BROKEN=sys.argv[1]=='broken'
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import bb.stage as st
if BROKEN:
    src=open(st.__file__).read(); assert 'for _ in range(2):' in src; src=src.replace('for _ in range(2):','for _ in range(0):'); exec(compile(src,st.__file__,'exec'),st.__dict__)
from bb import shots; from bb.timing import *; from bb.rig import Biped
import numpy as np; from mathutils.bvhtree import BVHTree
S=st.Stage(320,180,1,4)
def kids(o):
    r=[]; q=[o]
    while q:
        x=q.pop(); q+=list(x.children)
        if x.type=='MESH': r.append(x)
    return r
root=None
for k in ('root','r','body','o'):
    if hasattr(S.bus,k): root=getattr(S.bus,k); break
while root.parent: root=root.parent
bus=kids(root); print('BUSPARTS',len(bus),sum(len(o.data.polygons) for o in bus),flush=True)
def geo(o):
    m=np.array(o.matrix_world); n=len(o.data.vertices); v=np.empty(n*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]; return v
polys={}
def P(o):
    if o.name not in polys: polys[o.name]=[tuple(p.vertices) for p in o.data.polygons]
    return polys[o.name]
fr=sorted(int(''.join(c for c in n if c.isdigit())) for n in os.listdir('old_bus'))[::3]
bad=[]; T=[]; Tp=[]
for f in fr:
    t=time.time(); shots.render_beat(S,f2b(f)); bpy.context.view_layer.update(); Tp.append(time.time()-t); t=time.time(); hit={}
    B=[(o,geo(o)) for o in bus if not o.hide_render]; B=[(o,v,v.min(0),v.max(0)) for o,v in B if len(v)]
    for name,c in S.c.items():
        if name not in S.used or not isinstance(c,Biped): continue
        for k in (0,1):
            for h in kids(c.hand[k]) if hasattr(c.hand[k],'children') else []:
                if h.hide_render: continue
                v=geo(h); lo,hi=v.min(0),v.max(0); ht=None
                for o,w,a,b in B:
                    if (a>hi).any() or (b<lo).any(): continue
                    ht=ht or BVHTree.FromPolygons(v.tolist(),P(h)); n=len(ht.overlap(BVHTree.FromPolygons(w.tolist(),P(o))))
                    if n: hit[(name,'LR'[k],o.name)]=hit.get((name,'LR'[k],o.name),0)+n
    T.append(time.time()-t)
    if hit: bad.append((f,hit))
from collections import Counter
C=Counter(k[2].split('.')[0] for _,h in bad for k in h)
print(sys.argv[1].upper(),'frames',len(fr),'flagged',len(bad),'check s/frame',round(float(np.mean(T)),3),'pose s/frame',round(float(np.mean(Tp)),3),'parts',C.most_common(8),flush=True)
D=[f for f,h in bad if any('Shell' in k[2] for k in h)]; W=[f for f,h in bad if any('Steer' in k[2] for k in h)]
N={}
for f,h in bad:
    for k,n in h.items():
        if 'Shell' in k[2]: N[k[0]]=N.get(k[0],0)+1
print(sys.argv[1].upper(),'body-hit frames',len(D),'of',len(fr),D,'who',N,'wheel frames',len(W),flush=True)
