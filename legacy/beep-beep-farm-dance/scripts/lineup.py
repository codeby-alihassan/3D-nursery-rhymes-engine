import sys,time; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.core import *; from bb import look,rig,chars; from bb.rig import P
which=sys.argv[1]; out=sys.argv[2]; w=int(sys.argv[3]); h=int(sys.argv[4]); spp=int(sys.argv[5]); th=int(sys.argv[6]) if len(sys.argv)>6 else 2
sc=look.setup(w,h,spp,th); look.sky(); look.sun(); look.sun((1.1,0,-.6),.9,.5,'#ffe9d0',False,'Fill'); cam=look.camera()
V=np.array([[-30,-30,0],[30,-30,0],[30,30,0],[-30,30,0.]]); mk('Floor',V,np.array([[0,1,2,3]]),'#7fd05a','grass')
hist=np.zeros((14,4)); up=P(lx=.55,ly=.1,lz=.95,rx=.95,ry=.3,rz=.35,mo=.75,ms=1.,ny=.12,cy=-.06,hx=.02,br=.5)
t=time.time()
def B(n):
    if n in('mimi','leo','cow','sheep','horse'): return getattr(chars,'make_'+n)()
    if n=='duck': return chars.Bird('Duck1','duck')
    if n=='hen': return chars.Bird('Hen1','hen','#ffffff','#ffe3b8','#ff7a3c')
    if n=='chick': return chars.Bird('Chick1','chick','#ffe14d','#ffd21f')
    if n=='bus': return chars.Bus()
if which=='kids':
    a,b=B('mimi'),B('leo'); a.set(up,(-.48,0,0),.0,1,hist); b.set(P(up,ny=-.1,mo=.0,ms=1.,hp=0,lz=.2,lx=.9,rz=-.84,rx=.42),(.48,0,0),0,1,hist); look.aim(cam,(0,-4.2,1.15),(0,0,.80),0,55)
elif which=='faces':
    a,b=B('mimi'),B('leo'); a.set(up,(-.42,0,0),.12,1,hist); b.set(P(up,ny=-.1,mo=.05,hp=1.,ms=1.),(.42,0,0),-.12,1,hist); look.aim(cam,(0,-3.6,1.2),(0,0,1.12),0,95)
elif which=='animals':
    for i,n in enumerate(('cow','sheep','horse')): c=B(n); c.set(P(up,ny=0,mo=.6 if i!=1 else .1),(-1.0+i*1.0,0,0),0,1,hist)
    look.aim(cam,(0,-4.2,1.15),(0,0,.80),0,48)
elif which=='birds':
    for i,n in enumerate(('duck','hen','chick')): c=B(n); c.set(P(up,ny=0,mo=.8 if i!=1 else 0,lz=.1 if i else .9),(-.55+i*.55,0,0),0,1 if i<2 else .7,hist)
    look.aim(cam,(0,-3.2,.8),(0,0,.36),0,65)
elif which=='bus':
    c=B('bus'); c.set(mo=.6,face=.45); look.aim(cam,(-.6,-9.5,2.0),(0,0,1.45),0,50)
print('build',time.time()-t); t=time.time(); sc.render.filepath=out; bpy.ops.render.render(write_still=True); print('render',time.time()-t)
