from .core import *
from .rig import HeadShape,Face,Eye,sph
import bmesh
RG=np.random.RandomState
POND=(20.,-3.); PONDR=4.6; ROADY=6.2; ROADW=1.9
def terr(x,y):
    r=np.hypot(x,y); m=ss(27,62,r); h=3.2+3.0*np.sin(x*.052+1.0)*np.cos(y*.047-.4)+2.2*np.sin(x*.021+y*.034+2.)+1.2*np.sin(x*.11+y*.07); far=ss(80,150,r)*7
    rd=1-ss(3.5,14,np.abs(y-ROADY)); return m*np.maximum(h,-.5)*(1-.92*rd*(1-ss(70,120,r)))+far-.55*(1-ss(PONDR*.78,PONDR*1.06,np.hypot(x-POND[0],y-POND[1])))
def ground():
    r=np.concatenate([np.linspace(0,34,60)[1:],np.geomspace(35,190,48)]); n=220; a=np.arange(n)*2*pi/n; X=(r[:,None]*np.cos(a)).ravel(); Y=(r[:,None]*np.sin(a)).ravel(); X=np.r_[X,0];Y=np.r_[Y,0]; Z=terr(X,Y); m=len(r)
    F=[grid_faces(m,n)[:,::-1],np.stack([np.arange(n),(np.arange(n)+1)%n,np.full(n,m*n)],1)]; g=C('#5fc832'); rr=np.hypot(X,Y); col=np.tile(g,(len(X),1))
    # patchwork hills
    u=X*.045+.35*np.sin(Y*.05); v=Y*.05+.35*np.sin(X*.045); pid=(np.floor(u)*7+np.floor(v)*13).astype(int)%6; pal=np.array([C(q) for q in('#7ad63c','#a5e04a','#4fb82f','#e8dd4a','#8fdc55','#63c94a')]); w=ss(40,60,rr)*(1-ss(110,170,rr)*.3); col=mix(col,pal[pid],w[:,None]*.85); col=mix(col,C('#9fdcc0'),(ss(100,190,rr)*.65)[:,None])
    pd=np.hypot(X-POND[0],Y-POND[1]); col=mix(col,C('#d9b777'),(1-ss(PONDR*1.02,PONDR*1.13,pd))[:,None])
    return mk('Ground',np.stack([X,Y,Z],1),F,col,'grass')
def road():
    x=np.linspace(-150,150,240); cs=np.array([-1.16,-1.0,-.93,-.55,-.35,.35,.55,.93,1.0,1.16]); n=len(cs); wob=.12*np.sin(x*.9)+.08*np.sin(x*2.3); Y=ROADY+cs*ROADW*1.0+np.where(np.abs(cs)>.9,wob[:,None]*np.sign(cs),0); X=np.repeat(x[:,None],n,1); Z=terr(X,Y)+.035-.03*(np.abs(cs)>1.1)
    c1,c2,c3=C('#f0cf94'),C('#dcb273'),C('#b98a4c'); fc=[c3,c1,c1,c2,c1,c2,c1,c1,c3]; return mk('Road',np.stack([X,Y,Z],-1).reshape(-1,3),grid_faces(240,n,False)[:, ::-1],np.tile(np.array(fc),(239,1)),'matte')
# ---------- props
def cloud(seed):
    rg=RG(seed); p=[(ell((0,0,0),(1.5,.8,.62)),'#ffffff')]
    for i in range(9): x=rg.uniform(-1.6,1.6); r=rg.uniform(.45,.85)*(1-.25*abs(x)/1.6); p.append((ell((x,rg.uniform(-.35,.35),rg.uniform(-.05,.55)*(1-abs(x)/2.2)),(r,r*.9,r*.85)),'#ffffff'))
    ex=lambda q,d:np.maximum(d,-(q[:,2]+.38)*.8); o=mksdf('Cloud',p,'cloud',None,k=.16,res=.085,lo=(-2.9,-1.4,-.8),hi=(2.9,1.4,1.6),extra=ex); return o
def foliage(col,seed,shape='round',fruit=None):
    rg=RG(seed); pr=[]; c0=C(col); L=[]
    if shape=='round': L=[((0,0,2.35),1.0)]+[((math.cos(a)*.62,math.sin(a)*.62,2.0+rg.uniform(-.1,.45)),rg.uniform(.55,.72)) for a in np.arange(7)*2*pi/7]+[((0,0,3.0),.62)]
    elif shape=='tall': L=[((0,0,1.5+.55*i),.85-.15*i) for i in range(5)]
    else: L=[((0,0,1.9),.95),((.55,.1,2.3),.7),((-.55,0,2.35),.68),((0,.2,2.9),.62)]
    P=[(ell(c,(r,r,r*.92)),c0*rg.uniform(.88,1.16)) for c,r in L]
    bmp=lambda q,d:d-.035*np.sin(q[:,0]*8+1)*np.sin(q[:,1]*8)*np.sin(q[:,2]*8+2)
    V,F,cc,N=sdf(P,k=.18,res=.075,lo=(-1.7,-1.7,.6),hi=(1.7,1.7,4.2),extra=bmp); cc=cc*(.78+.32*ss(1.2,3.2,V[:,2]))[:,None]; a=V[F[:200]]; fn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); F=F if (fn*N[F[:200,0]]).sum()>0 else F[:,::-1]
    T_=tubeg(np.array([(0,0,-.2),(0,0,.1),(.03,0,.7),(0,0,1.5)]),np.array([.30,.21,.16,.15]),12); parts=[(V,F,cc),(*T_,'#9a5f33')]
    if fruit:
        for _ in range(16): i=rg.randint(len(V)); v,f=uvs(10); parts.append((v*.10+V[i]+N[i]*.02,f,fruit))
    return mkm('Tree',parts,'fur')
def flower(kind,col):
    pr=[(*tubeg(bez((0,0,0),(.01,0,.12),(.0,.0,.24),n=5),np.full(5,.010),6),'#3ea32c')]
    for s in(1,-1): v,f=uvs(8); pr.append((ap(T(s*.035,0,.08)@Ry(-s*.8),v*np.array([.045,.018,.008])),f,'#4fbd35'))
    if kind=='daisy':
        for i in range(6): a=i*pi/3; v,f=uvs(8); pr.append((ap(T(0,-.01,.25)@Rx(.75)@Rz(a)@T(.042,0,0),v*np.array([.036,.022,.010])),f,col))
        v,f=uvs(8); pr.append((ap(T(0,-.01,.25)@Rx(.75),v*np.array([.026,.026,.018])),f,'#ffc21a'))
    else:
        v,f=uvs(10); q=v*np.array([.040,.040,.055]); q[:,:2]*=(1-.35*np.clip(v[:,2],0,1))[:,None]; pr.append((q+np.array([0,0,.265]),f,col))
        for i in range(3): a=i*2*pi/3; v,f=uvs(8); pr.append((ap(T(0,0,.28)@Rz(a)@T(.026,0,0)@Ry(.25),v*np.array([.014,.030,.055])),f,C(col)*.9))
    return mkm('Flw',pr,'fur')
def tufts(seed,size=3.0,n=170):
    rg=RG(seed); pr=[]; Vs=[];Fs=[];Cs=[];o=0
    for _ in range(n):
        c=np.r_[rg.uniform(-size/2,size/2,2),0]; g=mix(C('#4fb62c'),C('#93e04a'),rg.rand())
        for k in range(rg.randint(3,6)):
            a=rg.uniform(0,2*pi); h=rg.uniform(.05,.115); w=.011; d=np.array([math.cos(a),math.sin(a),0]); s=np.array([-d[1],d[0],0])*w; l=d*h*rg.uniform(.2,.7); b=c+d*.012
            Vs+= [b-s,b+s,b+l*.4+[0,0,h*.6]+s*.8,b+l*.4+[0,0,h*.6]-s*.8,b+l+[0,0,h]]; Fs.append([[o,o+1,o+2],[o,o+2,o+3],[o+3,o+2,o+4]]); Cs+=[g*.75]*2+[g]*2+[g*1.25]; o+=5
    return mk('Tufts',np.array(Vs),np.concatenate(Fs),np.array(Cs),'fur')
def inst(o,M,parent=None):
    q=bpy.data.objects.new(o.name,o.data); link(q,parent); setm(q,M); return q
def barn():
    pr=[];R='#e23b34';W='#ffffff'; A=lambda c,s,col,r=.05,M=None:pr.append((*boxg(c,s,r,2,M),col))
    # walls (door opening on the front, -y)
    A((-2.75,0,1.9),(2.1,7,3.8),R); A((2.75,0,1.9),(2.1,7,3.8),R); A((0,.6,1.9),(5.4,5.8,3.8),'#8f2420'); A((0,0,3.35),(5.5,7,.95),R)
    for i in range(5): z0=3.8+i*.5; w=[7.5,6.7,5.4,3.6,1.8][i]; A((0,0,z0+.25),(w,7,.52),R)
    for s in(1,-1): # roof gambrel
        A((0,0,0),(1.7,7.7,.22),'#5a6ea8',.05,T(s*3.45,0,4.35)@Ry(s*1.05)); A((0,0,0),(3.4,7.7,.22),'#6d82c0',.05,T(s*1.55,0,5.75)@Ry(s*.50))
        A((0,0,0),(1.7,.16,.26),W,.04,T(s*3.45,-3.86,4.35)@Ry(s*1.05)); A((0,0,0),(3.4,.16,.26),W,.04,T(s*1.55,-3.86,5.75)@Ry(s*.50))
        A((s*3.75,-3.55,1.9),(.22,.16,3.8),W); A((s*1.62,-3.56,1.45),(.20,.16,2.9),W)
        # open doors
        D=T(s*2.55,-3.72,1.42); A((0,0,0),(1.75,.10,2.75),'#f0554a',.03,D)
        for z in(-1.3,1.3): A((0,0,0),(1.8,.16,.16),W,.03,D@T(0,0,z))
        for x in(-.82,.82): A((0,0,0),(.16,.16,2.75),W,.03,D@T(x,0,0))
        for q in(1,-1): A((0,0,0),(.13,.13,3.05),W,.03,D@Ry(q*.55))
    A((0,-3.56,2.92),(3.4,.16,.22),W)
    # loft window
    A((0,-3.50,4.75),(1.7,.14,1.5),W,.1); A((0,-3.56,4.75),(1.35,.10,1.15),'#5b1d18',.05); A((0,-3.62,4.35),(1.25,.25,.35),'#ffd04a',.1)
    v,f=uvs(24); pr.append((v*np.array([.42,.08,.42])+np.array([0,-3.55,6.15]),f,W)); pr.append((v*np.array([.33,.10,.33])+np.array([0,-3.57,6.15]),f,'#ffd21f'))
    return mkm('Barn',pr,'cloth')
def silo():
    pr=[(*cylg((0,0,0),(0,0,6.5),1.5,m=30,bev=.05),'#dfe8f5')]; v,f=uvs(30); q=v.copy(); q[:,2]=np.maximum(q[:,2],0); pr.append((q*np.array([1.62,1.62,1.5])+np.array([0,0,6.45]),f,'#ff6b5e'))
    for z in np.arange(.8,6.4,.95): pr.append((*cylg((0,0,z),(0,0,z+.14),1.56,m=30,bev=.03),'#a9bfe0'))
    return mkm('Silo',pr,'plastic')
class Windmill:
    def __init__(s,M):
        s.r=empty('Windmill'); setm(s.r,M); pr=[(*tubeg(np.array([(0,0,0),(0,0,.1),(0,0,2.5),(0,0,5.6),(0,0,5.7)]),np.array([1.75,1.72,1.4,1.05,1.0]),26),'#fff1d6'),(*tubeg(np.array([(0,0,5.6),(0,0,5.75),(0,0,6.5),(0,0,7.2)]),np.array([1.25,1.2,.75,.05]),26),'#ff5a4e')]
        for z in(1.2,3.0,4.6): v,f=uvs(16); pr.append((v*np.array([.33,.1,.42])+np.array([0,-1.55+z*.105,z]),f,'#5fb7ee'))
        pr.append((*boxg((0,-1.72,.75),(.9,.2,1.5),.08),'#a35a2a')); mkm('Tower',pr,'cloth',s.r); s.b=empty('Blades',s.r); pr=[(*cylg((0,.3,0),(0,-.25,0),.22,m=18),'#ffcf2e')]
        for i in range(4):
            a=i*pi/2; c=['#ff6fae','#ffd21f','#3fc3e8','#7ed957'][i]; pr.append((*boxg((0,0,0),(.10,.08,3.0),.02,1,Ry(a)@T(0,-.1,1.5)),'#a35a2a')); pr.append((*boxg((0,0,0),(.75,.04,2.1),.02,1,Ry(a)@T(.28,-.1,1.9)),c))
            for k in range(4): pr.append((*boxg((0,0,0),(.78,.06,.05),.01,1,Ry(a)@T(.28,-.12,1.1+.55*k)),'#ffffff'))
        mkm('BladeM',pr,'cloth',s.b)
    def set(s,ang): setm(s.b,T(0,-1.35,5.65)@Ry(ang))
def fence():
    pr=[]
    for x in(-1,0): 
        for dx in(0,.5): pr.append((*boxg((x+dx+.25,0,.42),(.13,.06,.84),.04,2),'#ffffff')); v,f=uvs(8); pr.append((v*np.array([.065,.03,.07])+np.array([x+dx+.25,0,.84]),f,'#ffffff'))
    for z in(.30,.62): pr.append((*boxg((0,.045,z),(2.0,.05,.09),.02,1),'#f2f2f2'))
    return mkm('Fence',pr,'cloth')
def hay():
    n=30; pr=[(*cylg((-.45,0,.55),(.45,0,.55),.55,m=n,bev=.06),'#f7c948')]; t=np.linspace(0,5*2*pi,90); r=np.linspace(.05,.5,90)
    for s in(1,-1): pr.append((*tubeg(np.stack([np.full(90,s*.455),r*np.cos(t),.55+r*np.sin(t)],1),np.full(90,.014),5),'#d99a22'))
    for x in(-.2,.2): pr.append((*cylg((x-.03,0,.55),(x+.03,0,.55),.562,m=n,bev=.005),'#c9822b'))
    return mkm('Hay',pr,'fur')
def pumpkin():
    v,f=uvs(40); a=np.arctan2(v[:,1],v[:,0]); q=v*np.array([.34,.34,.26])*(1-.10*np.abs(np.cos(a*4.5))**.6*np.sqrt(np.clip(1-v[:,2]**2,0,1)))[:,None]; q[:,2]+=.24; return mkm('Pumpkin',[(q,f,'#ff8a1f'),(*tubeg(bez((0,0,.45),(0,0,.58),(.08,0,.62),n=6),np.linspace(.05,.03,6),8),'#4f9a34')],'plastic')
def balloon(col):
    v,f=uvs(24); q=v*np.array([.26,.26,.32]); q[:,:2]*=(1-.22*np.clip(-v[:,2],0,1)**2)[:,None]; t=np.linspace(0,1,8); return mkm('Balloon',[(q,f,col),(*tubeg(np.array([(0,0,-.31),(0,0,-.35)]),np.array([.015,.045]),8),C(col)*.8),(*tubeg(np.stack([.03*np.sin(t*6),t*0,-.35-t*1.1],1),np.full(8,.006),4),'#ffffff')],'gloss')
def airballoon():
    n=48; v,f=uvs(n); a=np.arctan2(v[:,1],v[:,0]); q=v*np.array([1.6,1.6,1.85]); q[:,:2]*=(1-.35*np.clip(-v[:,2],0,1)**1.5)[:,None]; pal=np.array([C(c) for c in('#ff4f93','#ffcf2e','#22b8cf','#ffffff')]); fa=a[f].mean(1); k=np.floor((np.arctan2(v[f].mean(1)[:,1],v[f].mean(1)[:,0])+pi)/(2*pi)*16).astype(int)%4
    e=empty('AirBalloon'); mk('Env',q,f,pal[k],'cloth',e); pr=[(*boxg((0,0,-2.75),(.7,.7,.5),.1,3),'#b8743a'),(*boxg((0,0,-2.5),(.78,.78,.1),.04,2),'#8a4f22')]
    for x in(.3,-.3):
        for y in(.3,-.3): pr.append((*cylg((x,y,-2.5),(x*1.9,y*1.9,-1.45),.018,m=5,bev=.002),'#8a4f22'))
    mkm('Basket',pr,'cloth',e); return e
class SunChar:
    """smiling sun: same face system as the kids"""
    def __init__(s):
        s.root=empty('SunChar'); s.sh=HeadShape((1,1,1)); e=empty('SunFace',s.root); setm(e,S(.36)); 
        def col(d): v=np.tile(C('#ffd21f'),(len(d),1)); 
        def colf(d):
            v=np.tile(C('#ffd42a'),(len(d),1))
            for sg in(1,-1): v=mix(v,C('#ff8a3c'),(.8*np.exp(-(np.arccos(np.clip(d@sph(sg*.75,-.22),-1,1))/.17)**2))[:,None])
            return v
        s.face=Face(s.sh,e,colf,mel=-.36,mt='sunny',lip='#ff9a2e'); s.eyes=[Eye(e,s.sh.frame(sd*.36,.14,-.10),(.17,.13,.24),'#5a2c0a','#ffbe1a','#a85a00',sd) for sd in(1,-1)]
        s.ray=empty('Rays',s.root); pr=[]
        for i in range(14): a=i*2*pi/14; L=.62 if i%2 else .54; pr.append((*tubeg(np.array([(0,0,.30),(0,0,.40),(0,0,L*.85),(0,0,L)]),np.array([.075,.075,.03,.006]),10),['#ffb300','#ff8f1f'][i%2])); pr[-1]=(ap(Ry(a),pr[-1][0]),pr[-1][1],pr[-1][2])
        mkm('RayM',pr,'sunny',s.ray)
    def set(s,pos,scale,face,b,mo=.4,hp=0.):
        setm(s.root,T(*pos)@Rz(face)@Ry(.07*math.sin(b*pi))@S(scale)); setm(s.ray,Ry(b*.10)@S(1+.07*math.cos(b*2*pi))); s.face.update(mo,.36,1.,0); 
        for e in s.eyes: e.update(0,hp,0,-.1,0)
    def show(s,on): 
        from .rig import Biped; Biped.show(s,on)
class Bee:
    def __init__(s):
        s.root=empty('Bee'); pr=[]; v,f=uvs(20); c=np.where(((v[:,1]*5+.5).astype(int)%2==0)[:,None],C('#ffc91f'),C('#33241c')); c[v[:,1]<-.35]=C('#ffc91f'); pr.append((v*np.array([.060,.085,.060]),f,c))
        for x in(.028,-.028): w,g=uvs(12); pr.append((w*np.array([.018,.012,.024])+np.array([x,-.072,.016]),g,'#20140e')); pr.append((w*.007+np.array([x-.004,-.085,.024]),g,'#ffffff')); pr.append((*tubeg(bez((x*.6,-.06,.045),(x*.8,-.08,.09),(x*1.3,-.10,.10),n=5),np.full(5,.005),5),'#33241c'))
        for x in(.040,-.040): w,g=uvs(10); pr.append((w*np.array([.012,.008,.008])+np.array([x,-.068,-.010]),g,'#ff8a7a'))
        mkm('BeeB',pr,'plastic',s.root); s.w=[]
        for sd in(1,-1): e=empty('BW',s.root); w,g=uvs(12); mk('BWm',w*np.array([.055,.030,.006])+np.array([sd*.055,0,0]),g,'#e8f7ff','bubble2',e); s.w.append((e,sd))
    def set(s,pos,face,t,scale=1.3):
        s.show(True)
        setm(s.root,T(*pos)@Rz(face)@Ry(.2*math.sin(t*9))@S(scale))
        for e,sd in s.w: setm(e,T(sd*.02,.01,.05)@Rz(-sd*.3)@Ry(-sd*(.35+.6*math.sin(t*70))))
    def show(s,on): 
        from .rig import Biped; Biped.show(s,on)
class Butterfly:
    def __init__(s,col='#ff6fae',col2='#ffd21f'):
        s.root=empty('Bfly'); mkm('BfB',[(*tubeg(np.array([(0,-.05,0),(0,-.03,0),(0,.05,0)]),np.array([.010,.013,.006]),8),'#4a2a55')],'plastic',s.root); s.w=[]
        for sd in(1,-1): e=empty('BfW',s.root); v,g=uvs(14); mkm('BfWm',[(v*np.array([.060,.045,.004])+np.array([sd*.058,-.025,0]),g,col),(v*np.array([.042,.036,.004])+np.array([sd*.045,.040,0]),g,col2),(v*np.array([.022,.016,.006])+np.array([sd*.070,-.030,0]),g,'#ffffff')],'fur',e); s.w.append((e,sd))
    def set(s,pos,face,t,scale=1.4,flap=9.):
        s.show(True)
        setm(s.root,T(*pos)@Rz(face)@Rx(-.5)@S(scale))
        for e,sd in s.w: setm(e,Ry(-sd*(.55+.65*math.sin(t*flap))))
    def show(s,on): 
        from .rig import Biped; Biped.show(s,on)
def tuft_ok(x,y): return np.hypot(x-POND[0],y-POND[1])>PONDR*1.25+1.0 and abs(y-ROADY)>ROADW*1.15+1.35
import os as _os
_p=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'campath.npy'); CAMP=np.load(_p) if _os.path.exists(_p) else np.zeros((0,3))
class World:
    def __init__(s,lite=False):
        for k,(em,bs) in dict(cloud=(.42,'#ffffff'),sunny=(.75,'#ffffff')).items():
            m=mat(k); nt=m.node_tree; o=nt.nodes['Principled BSDF'].inputs; a=[n for n in nt.nodes if n.type=='ATTRIBUTE'][0]; nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=em; o['Roughness'].default_value=1
        m=mat('bubble2'); o=m.node_tree.nodes['Principled BSDF'].inputs; o['Alpha'].default_value=.7
        ground(); road(); rg=RG(11); s.mv=[]
        # pond
        n=60;a=np.arange(n)*2*pi/n; rr=np.linspace(0,1,12)[1:]; V=np.concatenate([np.stack([np.cos(a)*r,np.sin(a)*r,np.zeros(n)],1) for r in rr]+[np.zeros((1,3))])*np.array([PONDR*1.04,PONDR*1.04,1]); d=np.linalg.norm(V[:,:2],axis=1)/PONDR; col=mix(C('#2fa8ee'),C('#9be8f5'),ss(.55,1.05,d)[:,None]); s.pond=mk('Pond',V,[grid_faces(11,n)[:, ::-1],np.stack([np.arange(n),(np.arange(n)+1)%n,np.full(n,11*n)],1)],col,'water'); setm(s.pond,T(*POND,-.10))
        a=np.arange(120)*2*pi/120; prof=np.array([(.93,-.30),(.985,-.115),(1.02,-.045),(1.07,.012),(1.12,.010),(1.17,-.05)]); wb=1+.012*np.sin(a*5)+.008*np.sin(a*11+1); V=np.concatenate([np.stack([PONDR*r*wb*np.cos(a),PONDR*r*wb*np.sin(a),np.full(120,z)],1) for r,z in prof]); mk('Sand',V+np.array([*POND,0]),grid_faces(6,120)[:, ::-1],np.repeat(np.array([C(c) for c in('#c99f5f','#dcb87a','#eccf96','#f0d6a0','#d8c27c','#8cc84a')]),120,0),'matte')
        pr=[]
        for i in range(34):
            a_=i*2*pi/34+rg.uniform(-.05,.05)
            if -2.3<a_-2*pi*(a_>pi)<-.85: continue
            r=PONDR*rg.uniform(1.04,1.10); v,f=uvs(12); z=rg.uniform(.13,.26); pr.append((ap(Rz(rg.rand()*6),v*np.array([z*1.3,z,z*.8]))+np.array([POND[0]+r*math.cos(a_),POND[1]+r*math.sin(a_),-.02]),f,['#c9cfd8','#b5bcc9','#dcdfe6'][i%3]))
        for x,y,q in((2.6,1.6,.42),(3.0,.6,.30),(-2.9,1.4,.38),(-3.3,.4,.26)):
            v,f=uvs(20); w=v*np.array([q,q,.02]); w[:,2]+=.02; pr.append((w+np.array([POND[0]+x,POND[1]+y,-.09]),f,'#4fbf4a')); 
            if q>.35:
                for k in range(8): b=k*2*pi/8; pr.append((ap(T(POND[0]+x,POND[1]+y,.0)@Rz(b)@T(.09,0,.02)@Ry(-.7),uvs(8)[0]*np.array([.10,.045,.02])),uvs(8)[1],'#ff8fc7'))
        mkm('PondRim',pr,'plastic')
        # hedge of reeds
        pr=[]
        for i in range(26): a_=rg.uniform(.5,2.6); r=PONDR*rg.uniform(1.0,1.12); x,y=POND[0]+r*math.cos(a_),POND[1]+r*math.sin(a_); h=rg.uniform(.7,1.25); pr.append((*tubeg(bez((x,y,-.1),(x,y,h*.6),(x+rg.uniform(-.12,.12),y,h),n=6),np.full(6,.018),5),'#4fae3a')); v,f=uvs(8); pr.append((v*np.array([.045,.045,.13])+np.array([x+rg.uniform(-.05,.05),y,h]),f,'#9a5f33'))
        mkm('Reeds',pr,'cloth')
        b=barn(); setm(b,T(-10,16.5,0)@Rz(.12)); b=silo(); setm(b,T(-15.8,18.5,0)); s.mill=Windmill(T(11.5,19.5,0)@Rz(-.15))
        T_=[foliage('#5cc935',1),foliage('#3fb04a',2),foliage('#ff9ccf',3,'b'),foliage('#7fd63f',4,'tall'),foliage('#4fbf3a',5,'round','#ff3b30'),foliage('#ffb84a',6,'b')]
        for t in T_: t.hide_render=t.hide_viewport=True
        spots=[(-5.0,12.5,0),(-18.5,12,4),(4.5,13.5,2),(7.5,15,4),(16.5,14,1),(20,12.5,2),(24,10.5,0),(-22,14,2),(-25,10.5,3),(1.0,17,3),(2.8,20,3),(-3.5,21,1),(15,4,-1),(27,3,1),(26,-1,2),(28,-6,0),(24.5,4,4),(17.5,4.4,-1),(-27,1,1),(-28,-5,4),(-26,5,2),(-14,-13,0),(14,-14,4),(-20,-15,2),(5,-22,1),(-6,-24,0)]
        for i in range(70):
            a_=rg.uniform(0,2*pi); r=rg.uniform(31,95); x,y=r*math.cos(a_),r*math.sin(a_)
            if abs(y-ROADY)<5: continue
            spots.append((x,y,rg.choice([0,1,3,3,4,2,5,1,0])))
        for x,y,k in spots:
            if k<0: continue
            o=inst(T_[k],T(x,y,float(terr(x,y))-.05)@Rz(rg.rand()*6)@S(rg.uniform(.95,1.45))); o.hide_render=False
        # clouds / rainbow / balloon
        cl=[cloud(i) for i in range(3)]
        for c in cl: c.hide_render=c.hide_viewport=True
        for i in range(20): a_=i*2*pi/20+rg.uniform(-.1,.1); r=rg.uniform(85,130); s.mv.append((inst(cl[i%3],np.eye(4)),a_,r,rg.uniform(20,46),rg.uniform(4.5,8.5)))
        t=np.linspace(0,pi,70); pr=[]
        for i,c in enumerate(('#ff5a5a','#ff9f3c','#ffe14d','#6fdc5a','#4fb8ff','#9a7bff')): R=58-i*1.9; pr.append((*tubeg(np.stack([R*np.cos(t),np.zeros(70),R*np.sin(t)],1),np.full(70,1.0),8),mix(C(c),C('#cfeaff'),.30)))
        rb=mkm('Rainbow',pr,'emit'); setm(rb,T(26,140,-6))
        s.air=[(airballoon(),(-16,48,17),1.5),(airballoon(),(24,62,22),1.7)]
        # fences
        f=fence(); f.hide_render=f.hide_viewport=True
        for x in range(-36,40,2):
            if -13<x<-6: continue
            inst(f,T(x,9.6,float(terr(x,9.6))))
        s.pf=[]
        for x in range(-24,-9,2): inst(f,T(x,1.6,0)); 
        for y in range(-8,2,2): inst(f,T(-25,y+.6,0)@Rz(pi/2))
        h=hay(); h.hide_render=h.hide_viewport=True
        for x,y,r in((-5.6,10.9,.3),(-4.3,11.4,-.5),(-14.2,11.6,.8),(-13.0,.7,.2),(5.2,10.8,1.0),(6.4,11.2,.3),(-21.6,.6,-.4)): inst(h,T(x,y,0)@Rz(r))
        p=pumpkin(); p.hide_render=p.hide_viewport=True
        for x,y,q in((-6.6,10.3,1.),(-6.0,9.95,.7),(-7.0,10.0,.6),(4.4,10.4,.9),(3.9,10.2,.6),(-14.2,.7,.8)): inst(p,T(x,y,0)@S(q)@Rz(x))
        # flowers + tufts
        fl=[flower(k,c) for k,c in(('daisy','#ffffff'),('daisy','#ff7ab8'),('tulip','#ff4f5e'),('tulip','#ffcf2e'),('tulip','#a56bff'),('daisy','#8fd3ff'))]
        for q in fl: q.hide_render=q.hide_viewport=True
        def near(x,y): return np.hypot(x,y)<3.0 or (abs(x)<5.0 and -2.9<y<4.1) or (-19.5<x<-14.5 and -2.4<y<.9)
        for i in range(520):
            if i<360: x,y=rg.uniform(-27,27),rg.uniform(-11,12)
            else: x,y=rg.choice([-1,1])*rg.uniform(3.2,8),rg.uniform(-3,4.0)
            if near(x,y) or not tuft_ok(x,y) or (-13<x<-7 and 8<y<13): continue
            c=rg.randint(6)
            for _ in range(rg.randint(1,3)):
                fx_,fy_,ro,sz=x+rg.normal()*.25,y+rg.normal()*.25,rg.uniform(-.6,.6),rg.uniform(1.0,1.7)
                if len(CAMP) and np.any(np.hypot(CAMP[:,0]-fx_,CAMP[:,1]-fy_)<CAMP[:,2]): continue   # never let a flower block the lens
                inst(fl[c],T(fx_,fy_,-.01)@Rz(ro)@S(sz))
        if not lite:
            tf=[tufts(i) for i in range(3)]
            for q in tf: q.hide_render=q.hide_viewport=True
            for x in np.arange(-28,29,3.0):
                for y in np.arange(-12,13,3.0):
                    if tuft_ok(x,y) and not(-14<x<-6 and y>9): inst(tf[rg.randint(3)],T(x,y,0)@Rz(rg.randint(4)*pi/2))
        # party kit
        s.party=empty('Party'); cols=['#ff4f93','#ffcf2e','#22b8cf','#7ed957','#8e4dff','#ff7a3c']; pr=[]; poles=[(-6.2,3.4),(-2.2,4.4),(2.2,4.4),(6.2,3.4)]
        for i,(x,y) in enumerate(poles):
            for k in range(8): pr.append((*cylg((x,y,k*.45),(x,y,(k+1)*.45),.065,m=10,bev=.004),['#ffffff','#ff4f93'][k%2]))
            v,g=uvs(14); pr.append((v*.14+np.array([x,y,3.68]),g,'#ffcf2e'))
        def bunt(p0,p1,sag,n):
            t=np.linspace(0,1,40); P=np.array(p0)*(1-t)[:,None]+np.array(p1)*t[:,None]; P[:,2]-=sag*4*t*(1-t); pr.append((*tubeg(P,np.full(40,.012),4),'#ffffff')); d=nrm(np.array(p1)-np.array(p0))
            for i in range(n): u=(i+.5)/n; c=np.array(p0)*(1-u)+np.array(p1)*u; c[2]-=sag*4*u*(1-u); w=.16; V=np.array([c-d*w,c+d*w,c+np.array([0,0,-.40]),c-d*w+[0,.02,0],c+d*w+[0,.02,0],c+np.array([0,.02,-.40])]); pr.append((V,[np.array([[0,2,1],[3,4,5]]),np.array([[0,1,4,3],[1,2,5,4],[2,0,3,5]])],cols[i%6]))
        for a_,b_ in zip(poles[:-1],poles[1:]): bunt((*a_,3.6),(*b_,3.6),.55,10)
        mkm('Bunting',pr,'cloth',s.party); s.bal=[]
        bl=[balloon(c) for c in cols]
        for q in bl: q.parent=s.party; q.hide_render=q.hide_viewport=True
        for i,(x,y) in enumerate(poles+[(-7.6,1.2),(7.6,1.2)]):
            for k in range(4): o=inst(bl[(i*2+k)%6],np.eye(4),s.party); s.bal.append((o,x+[-.28,.28,0,.12][k],y-.12+[.0,.05,-.15,.2][k],(3.75 if i<4 else 1.7)+[.35,.42,.75,.2][k],i+k))
        # light-up dance floor
        s.nx,s.ny=12,8; q=.72; V=[];F=[]
        parts=[boxg(((i-s.nx/2+.5)*q,(j-s.ny/2+.5)*q,.045),(q*.94,q*.94,.09),.02,1) for i in range(s.nx) for j in range(s.ny)]; VV,FF,_=merge([(a,b,'#ffffff') for a,b in parts]); s.fl=mk('DanceFloor',VV,FF,'#ffffff','floor',s.party); setm(s.fl,T(0,.6,0)); s.fln=len(parts[0][0]); mkm('FloorBase',[(*boxg((0,.6,.02),(s.nx*q+.25,s.ny*q+.25,.10),.04,2),'#ffffff')],'plastic',s.party)
        m=mat('floor'); nt=m.node_tree; o=nt.nodes['Principled BSDF'].inputs; a=[n for n in nt.nodes if n.type=='ATTRIBUTE'][0]; nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=.38; o['Roughness'].default_value=.25
        s.pal=np.array([C(c) for c in('#ff4f93','#ffcf2e','#22b8cf','#7ed957','#8e4dff','#ff7a3c')]); s.party_on=None
    def set(s,t,b,party=False):
        s.mill.set(t*.9)
        for o,a,r,z,sc in s.mv: a=a+t*.0022; setm(o,T(r*math.cos(a),r*math.sin(a),z)@Rz(a-pi/2)@S(sc))
        for i,(o,p,sc) in enumerate(s.air): setm(o,T(p[0]+t*.04,p[1],p[2]+.6*math.sin(t*.5+i*2))@Rz(t*.1)@S(sc))
        n=[x for x in mat('water').node_tree.nodes if x.name=='wn'][0]; n.inputs['W'].default_value=t*.6
        if s.party_on!=party:
            s.party_on=party
            for c in s.party.children: 
                if c.data and not (c.name.startswith('Balloon') and np.allclose(np.array(c.matrix_basis),np.eye(4)) and c not in [q[0] for q in s.bal]): c.hide_render=c.hide_viewport=not party
        if party:
            for o,x,y,z,k in s.bal: setm(o,T(x+.05*math.sin(t*1.7+k),y,z+.05*math.sin(t*2.1+k*1.3))@Ry(.12*math.sin(t*1.7+k)))
            bi=int(math.floor(b)); u=b-bi; i=np.arange(s.nx)[:,None]; j=np.arange(s.ny)[None]; mode=(bi//8)%3
            k=(i+j+bi)%6 if mode==0 else ((np.maximum(np.abs(i-s.nx/2+.5),np.abs(j-s.ny/2+.5)).astype(int)-bi)%6 if mode==1 else (i//2*5+j//2*3+bi*7)%6); c=s.pal[k.ravel()]*(.72+.65*math.exp(-u*4)*(((i+j+bi)%2)==0).ravel()[:,None]); cc=np.repeat(np.concatenate([c,np.ones((len(c),1))],1),s.fln,0).astype(np.float32); s.fl.data.color_attributes['Col'].data.foreach_set('color',cc.ravel()); s.fl.data.update()
