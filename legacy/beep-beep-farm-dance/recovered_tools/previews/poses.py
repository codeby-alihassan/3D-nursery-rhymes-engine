# contact sheet of dance poses (kid or animal), rendered as rows of clones in time
import sys,time; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.core import *; from bb import look,rig,chars,moves as M; from bb.rig import P; from PIL import Image
S='/tmp/claude-0/s/374074741004/scratchpad/prev/'; which=sys.argv[1]; mv=sys.argv[2].split(',')
sc=look.setup(300,340,6,2); look.sky(); look.sun(); look.sun((1.1,0,-.6),.9,.5,'#ffe9d0',False,'Fill'); cam=look.camera()
V=np.array([[-30,-30,0],[30,-30,0],[30,30,0],[-30,30,0.]]); mk('Floor',V,np.array([[0,1,2,3]]),'#7fd05a','grass')
c=getattr(chars,'make_'+which)() if which in('mimi','leo','cow','sheep','horse') else chars.Bird(which,'duck'); k=1 if which in('mimi','leo','cow','sheep','horse') else .42
look.aim(cam,(.5*k,-4.3*k,1.2*k),(0,0,.82*k),0,58)
D=dict(groove0=lambda b:M.groove(b,0),groove1=lambda b:M.groove(b,1),groove2=lambda b:M.groove(b,2),groove3=lambda b:M.groove(b,3),groove4=lambda b:M.groove(b,4),groove5=lambda b:M.groove(b,5),roll=M.roll,wiggle=M.wiggle,tofro=M.tofro,clap=lambda b:M.clap(M.groove(b),b,[0,1,2]),stomp=lambda b:M.stomp(M.groove(b,3,.4),b,[0,1,2]),jump=lambda b:M.jump(M.groove(b),b,.3,1.),wave=lambda b:M.wave(M.groove(b),b),beckon=M.beckon,look=M.look,honk=lambda b:M.honk(b,[0,1]),toot=lambda b:M.toot(b,[0,1]),waddle=M.waddle,flap=M.flap,horns=M.horns,buzz=M.buzz,ground=lambda b:M.ground(M.groove(b),b,.9,2.),run=M.run,tap=M.tap,hop=M.hop,hug=lambda b:M.hug(M.groove(b)))
def fr(n): return (lambda b:list(M.FREEZE.values())[n])
B0=[-.25,0,.25,.5,.75,1.,1.25]
rows=[]
for m in mv:
    f=(lambda q:(lambda b:list(M.FREEZE.values())[int(round((b+.25)*4))%8]))(0) if m=='freeze' else D[m]; r=Image.new('RGB',(300*7,340))
    for i,b in enumerate(B0):
        h=[]
        for q in range(15,-1,-1): v=f(b-q*.0767) if m!='freeze' else f(b); g=lambda n:v[rig.IX[n]]; h.append((g('hx')+.9*g('lean'),g('hy')+.9*g('pitch'),g('z')+g('hz')+g('sq')*.8,g('spin')+g('cz')*.6))
        c.set(f(b),(0,0,0),.12,1,np.array(h)); sc.render.filepath=S+f'p_{which}_{m}_{i}.png'; bpy.ops.render.render(write_still=True); r.paste(Image.open(sc.render.filepath).convert('RGB'),(300*i,0))
    rows.append(r)
o=Image.new('RGB',(2100,340*len(rows))); [o.paste(r,(0,340*i)) for i,r in enumerate(rows)]; o.save(S+f'poses_{which}_{sys.argv[3]}.png')
