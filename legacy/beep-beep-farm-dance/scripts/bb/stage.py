"""Cast, camera and per-frame bookkeeping. Anything not used by the current shot is hidden."""
from .core import *
from . import look as LK,rig,chars,world,moves as M
from .fx import FX
from .rig import P,IX,Biped
from .core import S as Sc
from .timing import *
SUNP=(9,40,17)
def nz3(t,s=0): return np.array([math.sin(t*1.7+s)+.5*math.sin(t*3.1+s*2),math.sin(t*1.3+s+2)+.5*math.sin(t*2.7+s),math.sin(t*1.9+s+4)+.5*math.sin(t*2.3)])*.66
class Stage:
    def __init__(s,w=1280,h=720,spp=4,threads=2):
        s.sc=LK.setup(w,h,spp,threads); LK.sky(); LK.sun(); LK.sun((1.1,0,-.6),.9,.5,'#ffe9d0',False,'Fill'); s.cam=LK.camera(); s.w=world.World(); s.sun=world.SunChar(); s.fx=FX()
        s.c=dict(mimi=chars.make_mimi(),leo=chars.make_leo(),cow=chars.make_cow(),sheep=chars.make_sheep(),horse=chars.make_horse()); Bd=chars.Bird
        s.c.update(duck1=Bd('Duck1','duck'),duck2=Bd('Duck2','duck',acc='#ff4f93'),duck3=Bd('Duck3','duck',acc='#38b54a'),hen1=Bd('Hen1','hen','#ffffff','#ffe3b8','#ff7a3c'),hen2=Bd('Hen2','hen','#ffb26b','#e8813a','#8e4dff'),chick1=Bd('Chick1','chick','#ffe14d','#ffd21f'),chick2=Bd('Chick2','chick','#ffe98a','#ffd84d'))
        s.bus=chars.Bus(); s.bus.set(); s.bees=[world.Bee() for _ in range(4)]; s.bf=[world.Butterfly(),world.Butterfly('#4fb8ff','#ffffff')]; s.seed={k:i+1 for i,k in enumerate(s.c)}; s.hats={}
    def begin(s,b): s.b=b; s.t=b2t(b); s.used=set(); s.party=False; s.rm=0.; s.sunp=(SUNP,9,-.12); s.sune=(.35,0.)
    # ---- camera
    def camk(s,keys,lens=None,shake=.012,bump=0.,ease=True,roll=0.):
        """keys: [(beat,pos,target,lens)]"""
        b=s.b; K=keys; i=0
        while i<len(K)-2 and b>K[i+1][0]: i+=1
        if len(K)==1: p,q,l=K[0][1:4]
        else:
            u=np.clip((b-K[i][0])/(K[i+1][0]-K[i][0]),0,1); u=u*u*(3-2*u) if ease else u; p,q,l=[mix(np.asarray(K[i][j],float),np.asarray(K[i+1][j],float),u) for j in(1,2,3)]
        p=np.asarray(p,float);q=np.asarray(q,float); n=nz3(s.t*.9,3); e=math.exp(-(b-math.floor(b))*4.5)*bump; d=nrm(q-p); p=p+n*shake+d*e; q=q+nz3(s.t*.8,9)*shake; s.camM=LK.aim(s.cam,p,q,roll,float(l)); s.camp=p; s.lens=float(l); return p
    # ---- actors
    dry=None; busq=None
    KS=np.array([.10,.23,.34,.23,.10])
    def _drive(s,fn,b):
        """sample the move around b: a symmetric 5-frame blend removes one-frame pops without any lag; the last 16 frames drive hair, ears and skirts"""
        dt=1/(FPS*B); W=np.array([np.concatenate([np.asarray(v,float),np.asarray(w,float),[f]]) for v,w,f in (fn(b+k*dt)[:3] for k in range(-17,3))]); Z=sum(k*W[i:i+16] for i,k in enumerate(s.KS)); n=W.shape[1]-4; V=Z[:,:n]; w=Z[:,n:n+3]; f=Z[:,-1]; g=lambda k:V[:,IX[k]]
        yaw=f+g('spin'); c,sn=np.cos(yaw),np.sin(yaw); q=np.stack([w[:,0]*c+w[:,1]*sn+g('hx')+.9*g('lean')+.5*g('cy'),-(-w[:,0]*sn+w[:,1]*c)+g('hy')+.9*g('pitch')+.4*g('cx'),w[:,2]+g('z')+g('hz')+g('sq')*.8,yaw+g('hrz')*.3+g('cz')*.6+g('nz')*.7],1)
        return q,V[-1].copy(),w[-1].copy(),float(f[-1])
    def act(s,name,fn,sc=1.,look='cam',sing=1.,seat=None,blink=True,joy=1.):
        if s.dry is not None: return
        c=s.c[name]; c.show(True); b=s.b; H,v,w,f=s._drive(fn,b); I=IX
        if sing>0:
            o,mw,mr=M.sing(b); o*=sing
            if o>v[I['mo']]: k=min(1,o*3); v[I['mo']]=o; v[I['mw']]=mix(v[I['mw']],mw,k); v[I['mr']]=mix(v[I['mr']],mr,k)
        quiet=all(abs(b-x)>.9 for x,_ in LYRICS if abs(b-x)<3); v[I['mo']]=max(v[I['mo']],.42*float(joy if quiet else 0))
        if blink and not (b>341.6 and name in ('mimi','leo')): v[I['bl']]=max(v[I['bl']],M.blink(b,s.seed[name]))
        hb=1.15*sc if isinstance(c,Biped) else .5*sc
        if look is not None:
            tg=s.camp if isinstance(look,str) else np.asarray(look,float); p0=np.asarray(w,float)+[0,0,hb+v[I['z']]]
            if seat is not None: Ms=s.bus.seat(seat,None); p0=ap(Ms@Rz(0),[w[0],w[1],w[2]+hb]); base=math.atan2(Ms[0,1]*-1,Ms[1,1])  # bus yaw
            else: base=0.
            d=tg-p0; yaw=math.atan2(d[0],-d[1])-(base+f+v[I['spin']]+.5*v[I['cz']]+v[I['nz']]); yaw=(yaw+pi)%(2*pi)-pi
            if abs(yaw)<1.9: nk=np.clip(yaw,-.95,.95)*.55; v[I['nz']]+=nk; yaw-=nk; v[I['gx']]+=np.clip(yaw/.42,-.75,.75)
            el=math.atan2(d[2],math.hypot(d[0],d[1])); v[I['nx']]-=np.clip(el,-.5,.6)*.45; v[I['gz']]+=np.clip((el*.55+.5*v[I['cx']]+v[I['nx']]*.4)/.38,-.7,.7)
        zs=None if seat is None else .97 if isinstance(seat,int) else float(seat[2]); ins=zs is not None and .9<zs<1.2 and isinstance(c,Biped)
        if ins:
            for n,lo in (('z',-.03),('hz',-.04),('sq',-.05)): v[I[n]]=max(v[I[n]],lo)
            top={'leo':.05,'horse':.04,'cow':.08}.get(name,.15); up=max(v[I['z']],0); v[I['z']]=min(v[I['z']],0)+top*(1-math.exp(-up/top)); v[I['sq']]=min(v[I['sq']],.05)   # headroom under the roof
        c.set(v,w,f,sc,H)
        if ins:   # riders: hands rest on the dashboard, never pass through it (its top is .52 above their feet)
            for _ in range(2):
                R=np.array(c.root.matrix_basis); L=(c.g['la']+c.g['lb'])*sc; low=[.615-(zs-.97)-float((R@np.array(c.hand[k].matrix_basis))[2,3]) for k in (0,1)]
                if max(low)<=.004: break
                for n,d in zip(('lz','rz'),low): v[I[n]]+=max(d,0)/L
                c.set(v,w,f,sc,H)
        if seat is not None: setm(c.root,s.bus.seat(seat,None)@np.array(c.root.matrix_basis))
        s.used.add(name); return v
    def headM(s,name):
        c=s.c[name]; bpy.context.view_layer.update(); return np.array((c.head if isinstance(c,Biped) else c.hd).matrix_world)
    def handM(s,name,k=0): c=s.c[name]; return np.array(c.root.matrix_basis)@np.array(c.hand[k].matrix_basis)
    def hat(s,name,kind):
        if s.dry is not None: return
        c=s.c[name]; bp=isinstance(c,Biped); M_=np.array(c.root.matrix_basis)@(np.array(c.head.matrix_basis) if bp else np.array(c.body.matrix_basis)@np.array(c.head.matrix_basis)@np.array(c.hd.matrix_basis)); o={'mimi':(0,.0,.36),'leo':(-.02,.03,.47),'cow':(0,.02,.40),'sheep':(0,.03,.40),'horse':(0,.03,.38)}.get(name,(0,.02,.165)); s.fx.prop(f'{kind}#{name}',M_@T(*o)@Ry(.12)@Sc(1. if bp else .55)); return M_
    def onhead(s,name,prop,off,k=1.):
        if s.dry is not None: return
        c=s.c[name]; bp=isinstance(c,Biped); M_=np.array(c.root.matrix_basis)@(np.array(c.head.matrix_basis) if bp else np.array(c.body.matrix_basis)@np.array(c.head.matrix_basis)@np.array(c.hd.matrix_basis)); s.fx.prop(f'{prop}#{name}',M_@T(*off)@Sc(k))
    def camchar(s,name,v,x,y,d,sc):
        """place a character directly in front of the lens (x,y in camera units)"""
        if s.dry is not None: return
        c=s.c[name]; c.show(True); c.set(v,(0,0,0),0.,1.); setm(c.root,s.camM@T(x,y,-d)@Rx(-pi/2)@Sc(sc)@np.array(c.root.matrix_basis)); s.used.add(name)
    def crew(s,L,**k):
        for name,fn in L: s.act(name,fn,**k)
    def drive_bus(s,**k):
        if s.dry is not None: s.dry.append(k); return
        if s.busq: r=s.busq; k={q:sum(w*np.asarray(x[q],float) for w,x in zip(s.KS,(r[0],r[1],k,r[2],r[3]))) for q in k}; k={q:(v if np.ndim(v) else float(v)) for q,v in k.items()}
        s.bus.show(True); s.bus.set(**k); s.used.add('bus')
    def end(s):
        for k,c in s.c.items(): c.show(k in s.used)
        s.bus.show('bus' in s.used)
        for i,q in enumerate(s.bees): q.show(f'bee{i}' in s.used)
        for i,q in enumerate(s.bf): q.show(f'bf{i}' in s.used)
        (p,k,yw),(mo,hp)=s.sunp,s.sune; s.sun.set(p,k,yw,s.b,mo,hp); s.w.set(s.t,s.b,s.party); s.fx.flush(s.camM,s.lens)
