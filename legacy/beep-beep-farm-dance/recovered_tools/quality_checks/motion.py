# pose every frame (no rendering) and look for pops, sinking feet, overlaps, characters inside the bus or the lens
import sys,pickle; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import bb.rig as rig, bb.chars as ch
from bb.stage import *; from bb import shots; from bb.timing import *
S=Stage(64,36,1,1); no=lambda *a,**k:None
for md in(rig,ch):
    for nm in('upd',): setattr(md,nm,no)
S.w.set=no; S.fx.flush=no; S.sun.set=no
for f_ in('update',): setattr(rig.Face,f_,no); setattr(rig.Eye,f_,no)
k,n=int(sys.argv[1]),int(sys.argv[2]); a=int(sys.argv[3]) if len(sys.argv)>3 else 0; z=int(sys.argv[4]) if len(sys.argv)>4 else NFRAMES
R=[]; F=range(a+(z-a)*k//n,a+(z-a)*(k+1)//n)
O=Stage.act; seat={}
def act(s,name,*A_,**K_): seat[name]=K_.get('seat') is not None; return O(s,name,*A_,**K_)
Stage.act=act
for f in F:
    seat.clear(); b=f2b(f)
    try: nm=shots.render_beat(S,b)
    except Exception as e: print('ERR',f,b,repr(e)); continue
    d={}
    for q in S.used:
        if q not in S.c: continue
        c=S.c[q]; r=np.array(c.root.matrix_basis); bp=isinstance(c,rig.Biped)
        if bp: hd=r@np.array(c.head.matrix_basis); pts=[hd[:3,3],(r@np.array(c.hand[0].matrix_basis))[:3,3],(r@np.array(c.hand[1].matrix_basis))[:3,3]]; ft=[(r@np.array(q_.matrix_basis))[:3,3] for q_ in c.boot]
        else: hd=r@np.array(c.body.matrix_basis)@np.array(c.head.matrix_basis)@np.array(c.hd.matrix_basis); pts=[hd[:3,3]]; ft=[r[:3,3]]
        d[q]=(np.array(pts),np.array(ft),seat.get(q,False),r)
    R.append((f,b,nm,d,np.array(S.camM),np.array(S.bus.Mb) if 'bus' in S.used else None,S.lens))
pickle.dump(R,open(f'/tmp/claude-0/s/374074741004/scratchpad/mo_{k}.pkl','wb')); print('part',k,len(R))
