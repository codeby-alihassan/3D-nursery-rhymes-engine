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
from mathutils import Vector
T=[]; R=[]
for f in fr:
    shots.render_beat(S,f2b(f)); bpy.context.view_layer.update(); t=time.time(); worst=0.; who=''
    sh=[o for o in bus if not o.hide_render and 'Shell' in o.name]
    tr=[(BVHTree.FromPolygons(w.tolist(),P(o)),w.min(0),w.max(0)) for o in sh for w in [geo(o)]]
    for name,c in S.c.items():
        if name not in S.used or not isinstance(c,Biped): continue
        for k in (0,1):
            for h in kids(c.hand[k]):
                if h.hide_render: continue
                v=geo(h)
                for b,lo,hi in tr:
                    for p in v[((v>lo-.01)&(v<hi+.01)).all(1)][::2]:
                        q,n,_,d=b.find_nearest(Vector(p.tolist()),.3)
                        if q is not None and (Vector(p.tolist())-q).dot(n)<0 and d>worst: worst=d; who=name+'LR'[k]
    T.append(time.time()-t); R.append((f,round(worst*1000),who))
m=sorted(r[1] for r in R)
print(sys.argv[1].upper(),'depth mm: median',m[len(m)//2],'max',m[-1],'frames >10mm',sum(x>10 for x in m),'>20mm',sum(x>20 for x in m),'>40mm',sum(x>40 for x in m),'s/frame',round(float(np.mean(T)),3),flush=True)
print(sys.argv[1].upper(),[r for r in R if r[1]>5],flush=True)
