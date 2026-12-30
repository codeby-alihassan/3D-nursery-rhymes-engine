"""Second half: chorus 2 to the goodbye."""
from .shots import *
from .shots import SH,shot,eb,count
PX,PY=20.,-3.; WZ=-.10
# =============================================================== CHORUS 2
@shot(136,140)
def t01(S,b):
    x=-14+(b-136)*2.5; M_=driveM(S,b,x); a=lambda p:ap(M_,p); S.camk([(136,a((1.9,-5.6,1.0)),a((0,-.6,1.72)),28),(140,a((-1.3,-5.9,2.7)),a((0,-.4,1.75)),29)],bump=.05,shake=.02)
    bus_at(S,(x,6.2,0),H,cues=[],roll_wheel=x/.42,mo=.8,hop=.10*abs(math.sin(pi*b)))
    for i,(n,st) in enumerate((('leo',(.46,-.66,.97)),('mimi',(-.46,-.66,.97)),('cow',(.48,.12,1.05)),('horse',(-.48,.12,1.05)),('sheep',(0,.95,1.10)))): S.act(n,lambda q,i=i:(jump(roll(q+i*.25),q,135.1,.9,.12),(0,0,0),0.),seat=st)
    S.act('chick1',lambda q:(hop(q),(0,0,0),0.),seat=(0,-1.55,1.33),sc=.85); confetti(S,136,a((-1.4,-2,1.)),120,7.5,1); confetti(S,136,a((1.4,-2,1.)),120,7.5,2)
@shot(140,144)
def t02(S,b):
    v=2.7; x=-6+(b-140)*v; j=np.clip((b-142)/1.0,0,1); z=4*j*(1-j)*1.05; S.camk([(140,(x+3.4,-1.0,.8),(x+.2,6.2,1.6),25),(142,(x+1.4,-1.8,.5),(x+.2,6.2,1.9),25),(144,(x+.4,-2.2,.6),(x-.2,6.2,1.8),25)],bump=.05,shake=.02)
    bus_at(S,(x,6.2,0),H,cues=[142],hop=z,pitch=-.17*math.sin(2*pi*j),roll_wheel=x/.42*1.2,mo=.9,wide=.6*(0<j<1),sq=-.14*math.exp(-(b-143)*4)*(b>143)-.10*ease(b,141.5,141.9)*(b<142))
    for i,(n,st) in enumerate((('leo',(.46,-.74,.97)),('mimi',(-.46,-.10,.97)),('cow',(-.30,1.02,1.02)),('horse',(.46,.46,1.05)))): S.act(n,lambda q,i=i:(jump(roll(q+i*.25) if q<141.8 else groove(q,1),q,142.05,1.05,.25),(0,0,0),-H),seat=st)
    for i,n in enumerate(('duck1','duck2','duck3')): S.act(n,lambda q,i=i:(A(run(q+i*.3,2.,.7),lz=.8+.3*math.sin(q*12+i),rz=.8-.3*math.sin(q*12+i)),(x-3.7-.85*i+(q-b)*v,5.2+.4*(i%2),4*np.clip(q-142.4-i*.15,0,1)*(1-np.clip(q-142.4-i*.15,0,1))*.8),H),sc=1.15,look=None)
    W(S,'GO!',141.95,143.8,x=-.68,y=.72,size=.36,cols=PNK,rot=.1); stars(S,142,(x-1.5,5.4,.6),16,4.,4,.12); dust(S,143,(x+1.3,5.2,0),12,2.); dust(S,143,(x-1.3,5.2,0),12,2.,3); [dust(S,140+i*.5,(-6+i*.5*v-2.,5.2,0),4,1.,i) for i in range(4)]
@shot(144,148)
def t03(S,b):
    an=(b-144)*.22; S.camk([(144,(3.1*math.sin(an),-3.1*math.cos(an)+.2,4.4),(0,.25,.55),25),(148,(4.3*math.sin(an),-4.3*math.cos(an)+.2,3.0),(0,.1,.7),25)],bump=.03,roll=.10*side(b/2))
    N=('mimi','cow','leo','horse','sheep')
    for i,n in enumerate(N): th=2*pi*i/5+(b-144)*.30; f=lambda q,i=i:(wiggle(q) if i%2==0 else mir(wiggle(q)),(1.35*math.sin(2*pi*i/5+(q-144)*.30),-1.35*math.cos(2*pi*i/5+(q-144)*.30),0),an); S.act(n,f)
    S.act('duck2',lambda q:(spin(flap(q,1.),q,144,148,3,False),(0,0,0),0.),look=None,sc=1.2); [S.act(n,lambda q,i=i:(hop(q+i*.5),(2.35*math.sin(2*pi*(i+.5)/4-(q-144)*.35),-2.35*math.cos(2*pi*(i+.5)/4-(q-144)*.35),0),an)) for i,n in enumerate(('hen1','duck1','hen2','duck3'))]
@shot(148,152)
def t04(S,b):
    S.camk([(148,(1.9,-3.7,.40),(-.1,0,1.10),24),(152,(-.3,-3.5,.45),(0,0,1.15),24)],bump=.05,roll=.05*side(b/2))
    for i,(n,x,y) in enumerate((('mimi',-.62,-.2),('leo',.62,-.2),('cow',-1.95,.6),('horse',1.95,.6),('sheep',0,1.0))): S.act(n,at(lambda q,i=i:tofro(q+(i>1)),x,y,.12*(-1 if x>0 else 1)))
    bus_at(S,(0,6.2,0),0.,pitch=.09*side(b),hop=.0)
@shot(152,156)
def t05(S,b):
    S.camk([(152,(-2.3,-1.9,1.7),(.05,2.3,1.82),25),(155.9,(-1.2,-2.5,1.5),(.0,2.3,1.80),25)],bump=.13); bus_at(S,(0,3.9,0),.15); beepfx(S,[152,153,154])
    for i,(n,x) in enumerate((('duck1',-.6),('duck2',0),('duck3',.6))): S.act(n,lambda q,i=i:(jump(groove(q,1),q,152+i-.04,.85,.55),(0,0,0),-.1),seat=(x,-1.0,2.88),sing=1.2,sc=1.1)
    S.act('mimi',lambda q:(jump(groove(q,1),q,152.9,.8,.1),(0,0,0),0.),seat=1); S.act('leo',lambda q:(honk(q,[152,153,154]),(0,0,0),0.),seat=0); [W(S,'BEEP!',q,q+1 if q<154 else 156,x=x,y=-.84,size=.28,cols=c,rot=r) for q,x,c,r in((152,-.3,YEL,.05),(153,.3,BLU,-.05),(154,0,PNK,0))]
@shot(156,159)
def t06(S,b):
    S.camk([(156,(0,-3.2,1.2),(0,1,1.55),25),(159,(0,-2.5,1.2),(0,1,1.62),25)],bump=.12); bus_at(S,(0,3.9,0),0.); beepfx(S,[156,157,158])
    pk=lambda q,cs:max([eb((q-c+.25)/.35)*(1-ease(q,c+.55,c+.85)) if c<158 else eb((q-c+.25)/.35) for c in cs]+[0])
    for n,sd,cs in(('mimi',-1,[156,158]),('leo',1,[157,158])): S.act(n,lambda q,sd=sd,cs=cs:((lambda w:A(BL(P(HB,mo=.5),w,lx=.85,ly=.3,lz=.65,rx=.85,ry=.3,rz=.65,mo=.9),hz=-.17*(1-w),cx=.22*(1-w),lean=sd*.16*w,z=.34*pulse(q,cs,.8,.08),wide=.6*w))(pk(q,cs)),(sd*1.72,.95,0),-sd*.12),look='cam')
    for q,k in((156,'star'),(157,'heart'),(158,'note')): [stars(S,q,ap(S.bus.Mb,[sd*.8,-1.8,3.0]),9,3.4,int(q)+sd,.12,k,2.4) for sd in(1,-1)]
    [W(S,'TOOT!',q,q+1,x=x,y=-.84,size=.28,cols=c,rot=r) for q,x,c,r in((156,-.25,GRN,.05),(157,.25,PUR,-.05),(158,0,YEL,0))]
SPL=(('mimi',-1.3,0,1),('leo',0.,-.15,1),('cow',1.35,0,5),('sheep',2.55,.45,1))
@shot(159,164)
def t07(S,b):
    S.camk([(159,(PX+.7,PY-11.6,.55),(PX+.6,PY-6.4,1.35),26),(164,(PX+.6,PY-10.6,.40),(PX+.6,PY-6.4,1.45),25)],bump=.05)
    for i,(n,x,y,k) in enumerate(SPL): S.act(n,at((lambda q,k=k,i=i:jump(jump(groove(q,k),q,160.9,1.05,.65),q,162.75,1.2,.95)),PX+x,PY-6.4+y)); S.fx.prop(f'puddle#{i}',T(PX+x,PY-6.42+y,.012)@Sc(.50)); splash(S,161.98,(PX+x,PY-6.45+y,.03),16,.6,i,.0)
    [S.act(n,at(lambda q,i=i:jump(hop(q),q,160.9+.1*i,1.,.4),PX+x,PY-5.45)) for i,(n,x) in enumerate((('duck1',-.7),('duck2',.7),('duck3',1.95)))]; W(S,'JUMP!',160.9,163,x=0,y=.72,size=.38,cols=BLU)
@shot(164,168)
def t08(S,b):
    S.camk([(164,(PX+3.7,PY-9.0,.34),(PX+.75,PY-6.35,.92),25),(168,(PX+2.3,PY-9.7,.55),(PX+.65,PY-6.35,.95),25)],bump=.08)
    for i,(n,x,y,k) in enumerate(SPL): S.act(n,at((lambda q,k=k,i=i:stomp(jump(groove(q,k,.6),q,162.75,1.2,.95),q,[165,166,167] if i%2 else [165,166,167])),PX+x,PY-6.4+y)); S.fx.prop(f'puddle#{i}',T(PX+x,PY-6.42+y,.012)@Sc(.50)); [splash(S,q,(PX+x,PY-6.45+y,.03),26 if q==163.95 else 12,1.05 if q==163.95 else .6,i*5+int(q),.0) for q in(163.95,165,166,167)]
    [S.act(n,at(lambda q,i=i:P(HB,mo=.7,wide=1.,br=1.,lz=.5+.4*math.sin(q*14),rz=.5+.4*math.sin(q*14),hz=-.02),PX+x,PY-5.45)) for i,(n,x) in enumerate((('duck1',-.7),('duck2',.7),('duck3',1.95)))]
# =============================================================== DUCKS
DK=(('duck1',-1.15,-2.75),('duck2',0.,-3.05),('duck3',1.15,-2.75))
def ripple(S,p,q0,n=6,r=.35): [S.fx.rings(S.b,q0+i,np.asarray(p,float)+[0,0,.015],(0,0,1),n=1,r=r,d=0.,col='#dff6ff',life=1.3) for i in range(n)]
@shot(168,172)
def t09(S,b):
    S.camk([(168,(PX,PY-5.75,.62),(PX,PY-2.8,.40),33),(172,(PX,PY-5.15,.58),(PX,PY-2.8,.42),33)],bump=.07)
    for i,(n,x,y) in enumerate(DK):
        q0=168+i; S.act(n,lambda q,x=x,y=y,q0=q0:(A(groove(q,1) if q>q0+.6 else P(HB,lx=1,rx=1,lz=1.,rz=1.),z=.32*pulse(q,[q0],.8),sq=.10*pulse(q,[q0],.7),mo=.9*pulse(q,[168,169,170],.6) if q>=q0 else 0),(PX+x,PY+y,WZ-1.45+1.33*eb((q-q0+.18)/.4)+.02*math.sin(q*3+x)),0.),sc=1.35)
        splash(S,q0-.05,(PX+x,PY+y-.1,WZ),24,.75,i,WZ); ripple(S,(PX+x,PY+y,WZ),q0)
        W(S,'QUACK!',q0,q0+1 if i<2 else 172,x=[-.55,0,.55][i],y=-.82,size=.27,cols=[BLU,PNK,GRN][i],rot=[.08,0,-.08][i])
@shot(172,176)
def t10(S,b):
    S.camk([(172,(PX-.9,PY-8.3,.75),(PX,PY-3.6,.75),26),(176,(PX+.5,PY-7.6,.70),(PX,PY-3.6,.80),26)],bump=.08); J=[172,173,174]
    kj=lambda q:jump(jump(jump(groove(q,5),q,171.15,.85,.4),q,172.2,.8,.42),q,173.2,.8,.48)
    for n,x in(('mimi',-1.35),('leo',1.35)): S.act(n,at(kj,PX+x,PY-3.75,0,-.17)); [splash(S,q,(PX+x,PY-3.85,WZ),40,1.05,int(q+x*3),WZ) for q in J]
    for i,(n,x,y) in enumerate(DK): S.act(n,lambda q,x=x,y=y,i=i:(A(flap(q,1.),z=.22*pulse(q-.12,J,.7),lz=.5,rz=.5),(PX+x*.72,PY-2.6+.3*(i%2),WZ-.12+.03*math.sin(q*3+i)),0.),sc=1.25); [ripple(S,(PX+x,PY-3.75,WZ),q,3,.5) for q in J] if i<1 else None
    [W(S,'SPLASH!',q,q+1 if q<174 else 176,x=x,y=.74,size=.26+.04*(q-172),cols=c,rot=r) for q,x,c,r in((172,-.45,BLU,.08),(173,.45,GRN,-.08),(174,0,BLU,0))]
@shot(176,181)
def t11(S,b):
    S.camk([(176,(PX+.3,PY-5.5,.80),(PX,PY-2.2,.58),30),(181,(PX-.3,PY-5.2,.70),(PX,PY-2.0,.62),30)],bump=.06)
    L=(('duck1',178,1,-1.10,-2.75),('duck2',179,-1,0.,-2.35),('duck3',180,1,1.10,-2.75))
    for n,q0,sd,x0,y in L:
        U=lambda q,q0=q0:max(0.,q-q0+.1); X=lambda q,U=U,sd=sd,x0=x0:x0+sd*3.1*U(q)**1.6
        def f(q,U=U,X=X,sd=sd,y=y,q0=q0):
            u=U(q); wind=ease(q,q0-.9,q0-.2)*(u<=0); mv=u>0; t_=ease(q,q0-.8,q0-.3)
            v=A(run(q*1.0,3.,.5),lz=1.0,rz=1.0,ly=-.5,ry=-.5,pitch=.22,mo=.8,z=.10) if mv else A(groove(q,1)*(1-wind)+P(HB,lz=.9,rz=.9,ly=-.6,ry=-.6,mo=.5)*wind,pitch=-.16*wind,hz=-.03*wind,sq=-.08*wind)
            return v,(PX+X(q)-sd*.16*wind,PY+y,WZ-.10+.02*math.sin(q*3+y)),sd*H*.72*t_
        u=U(b)
        if u<1.9: S.act(n,f,sc=1.3,look=None if u>0 else 'cam')
        if u<=0: ripple(S,(PX+X(b),PY+y,WZ),math.floor(b)-1,2,.4)
        for k in range(10): qk=q0-.05+k*.09; S.fx.burst('drop',b,qk,(PX+X(qk)-sd*.25,PY+y,WZ+.02),n=11,spd=2.9,dir=(-sd*.7,0,1),cone=.7,g=-8,life=1.3,size=.036,seed=k,cols=['#7fd8ff','#e4f8ff'],floor=WZ,grow=.04)
    tx=lambda q:sum([s_*pulse(q-.2,[c_],1.) for c_,s_ in((178,1),(179,-1),(180,1))])
    for n,x in(('mimi',-.95),('leo',.95)): S.act(n,at(lambda q,x=x:A(jump(groove(q,5,.7),q,180.05,.8,.18),nz=.75*tx(q),cz=.4*tx(q),lean=.06*tx(q),mo=.6,wide=.6*abs(tx(q))),PX+x,PY-.9,0,-.17),look=None if b>177.9 else 'cam')
    ripple(S,(PX-.95,PY-.9,WZ),math.floor(b)-1,2,.45); ripple(S,(PX+.95,PY-.9,WZ),math.floor(b)-1,2,.45); W(S,'DASH!',177.95,181,x=0,y=.86,size=.24,cols=YEL)
@shot(181,184)
def t12(S,b):
    S.camk([(181,(PX+.25,PY-5.1,.62),(PX,PY-2.9,.62),40),(184,(PX-.12,PY-4.85,.62),(PX,PY-2.9,.62),40)],bump=.09)
    S.act('duck2',lambda q:(A(P(HB,lz=.2,rz=.2,lx=.8,rx=.8),mo=1.0*pulse(q,[181,182],.55,.1),z=.10*pulse(q,[181,182],.6),ny=.22*side(q),wide=.7*pulse(q,[181,182],.8),sq=.12*pulse(q,[181,182],.5),bl=1.*(183.0<q<183.35),hz=-.03*(.5+.5*math.cos(2*pi*q))),(PX,PY-2.9,WZ-.12),0.),sc=1.45,blink=False); ripple(S,(PX,PY-2.9,WZ),181,3); [W(S,'QUACK!',q,q+1 if q<182 else 184,x=x,y=-.80,size=.30,cols=c,rot=r) for q,x,c,r in((181,-.35,PNK,.06),(182,.35,BLU,-.06))]
    S.act('duck1',lambda q:(groove(q,1),(PX-1.15,PY-1.7,WZ-.12),.2),sc=1.25); S.act('duck3',lambda q:(groove(q,1),(PX+1.15,PY-1.7,WZ-.12),-.2),sc=1.25); [stars(S,q,(PX,PY-3.1,1.1),8,2.4,int(q),.06) for q in(181,182)]
@shot(184,191)
def t13(S,b):
    tr=lambda q:-.95*ease(q,184,187.4)+1.9*ease(q,187.6,191); fc=lambda q:-.55*ease(q,183.6,184.3)+1.1*ease(q,187.4,188.0)
    S.camk([(184,(PX+.4,PY-10.9,.75),(PX-.2,PY-6.4,.92),28),(187.5,(PX-.6,PY-10.5,.62),(PX-.7,PY-6.4,.92),28),(191,(PX+.5,PY-10.7,.75),(PX+.6,PY-6.4,.92),28)],bump=.04)
    for i,(n,x) in enumerate((('duck1',-2.05),('leo',-1.1),('duck2',0.),('mimi',1.1),('duck3',2.05))): S.act(n,lambda q,x=x,i=i:(waddle(q,1.15),(PX+x+tr(q),PY-6.5-.15*(i%2),0),fc(q)),sc=1.45 if n[0]=='d' else 1.)
    W(S,'LEFT',185.9,187.6,x=-.5,y=.72,size=.32,cols=PNK,rot=.1); W(S,'RIGHT',189.9,191,x=.5,y=.72,size=.32,cols=BLU,rot=-.1)
    S.act('chick1',lambda q:(waddle(q*1.,1.4),(PX+3.0+tr(q),PY-6.0,0),fc(q)),sc=.9)
@shot(191,197)
def t14(S,b):
    up=ease(b,193.6,196.2); S.camk([(191,(PX+.4,PY-3.9,3.7),(PX,PY-.7,.1),26),(193.6,(PX-.5,PY-4.6,3.0),(PX,PY-.6,.2),26),(196.4,(PX-.2,PY-6.4,.8),(PX,PY+1,1.25),25)],bump=.03)
    for i,n in enumerate(('duck1','duck2','duck3')): S.act(n,lambda q,i=i:(A(P(HB,lx=.9,rx=.9,lz=.8+.35*math.sin(pi*q),rz=.8+.35*math.sin(pi*q)),ny=.15*side(q),z=.10*abs(math.sin(pi*q)),spin=0 if q<194 else 2*pi*ease(q,194,195.6)),(PX+1.25*math.sin(2*pi*i/3+(q-191)*.55),PY-.8-1.25*math.cos(2*pi*i/3+(q-191)*.55),WZ-.10),2*pi*i/3+(q-191)*.55),sc=1.35); ripple(S,(PX+1.25*math.sin(2*pi*i/3+(b-191)*.55),PY-.8-1.25*math.cos(2*pi*i/3+(b-191)*.55),WZ),math.floor(b)-1,2,.35)
    for i in range(12): S.fx.burst('drop',b,191+i*.5,(PX,PY-.8,WZ),n=12,spd=4.4,dir=(0,0,1),cone=.35,g=-8,life=1.9,size=.034,seed=i,cols=['#7fd8ff','#e4f8ff','#ffd9ee'],floor=WZ)
    S.act('mimi',at(lambda q:jump(groove(q,1),q,194,1.,.4),PX-1.,PY+5.4,0,.03)); S.act('leo',at(lambda q:jump(groove(q,1),q,194.4,1.,.4),PX+1.,PY+5.4,0,.03)); S.act('cow',at(G(5),PX+2.5,PY+5.7)); S.act('sheep',at(G(1),PX-2.5,PY+5.7))
# =============================================================== HORSE
def gallop(q): u=q*2; ph=2*pi*q; v=run(q,1.,1.35); return A(v,z=.20*abs(math.sin(ph)),pitch=.10*math.cos(ph*2),nx=-.10*math.cos(ph*2),mo=.5)
@shot(197,202)
def t15(S,b):
    v=2.7; x=-9+(b-197)*v; S.camk([(197,(x+4.4,-1.6,1.0),(x+1.5,4.6,1.35),26),(200,(x+2.0,-1.7,.7),(x+1.4,4.6,1.4),26),(202,(x+5.0,-.9,.9),(x+1.9,4.6,1.3),27)],bump=.04,shake=.02)
    bus_at(S,(x-.6,6.4,0),H,cues=[199],roll_wheel=x/.42,hop=.10*abs(math.sin(pi*b)),mo=.7); S.act('horse',lambda q:(gallop(q),(x+3.4+(q-b)*v+.4*math.sin(q*.9),4.6,0),H*.82),sc=1.12)
    S.act('leo',lambda q:(hooray(q,197.4+2*math.floor((q-197)/2)) if False else jump(groove(q,1),q,198.9,.9,.12),(0,0,0),-H),seat=0); S.act('mimi',lambda q:(clap(groove(q,1),q,[197,198,199,200,201,202]),(0,0,0),-H),seat=2); [dust(S,197+i*.5,(-9+i*.5*v+2.9,4.5,0),6,1.2,i) for i in range(10)]
@shot(202,206)
def t16(S,b):
    u=lambda q:np.clip((q-203.15)/1.7,0,1); x=lambda q:-5.2+(q-202)*2.4 if q<203.15 else (-2.44+5.0*u(q) if q<204.85 else 2.56+(q-204.85)*1.9*max(0,1-(q-204.85)*.45)); z=lambda q:4*u(q)*(1-u(q))*1.42
    S.camk([(202,(1.5,-3.9,.45),(-2.0,0,1.05),25),(203.6,(1.2,-4.0,.40),(-.2,0,1.62),23),(205,(-.5,-3.7,.45),(1.5,0,1.25),25),(206,(.2,-3.2,.7),(2.5,0,1.1),28)],bump=.03,shake=.015)
    S.act('horse',lambda q:((jump(gallop(q),q,203.15,1.7,0.,.8) if 203<q<205.2 else gallop(q) if q<205 else wave(groove(q,1),q)),(x(q),0,z(q)),H*.75 if q<205 else mix(H*.75,.0,ease(q,205,205.5))),sc=1.12,look='cam')
    for i,(xx,yy) in enumerate(((-.5,.0),(.5,.0),(0,.0))): S.fx.prop(f'crate#{i}',T(xx,yy,[0,0,.59][i])@Rz([.05,-.06,.12][i])@Sc(1.0))
    S.act('duck1',lambda q:(A(P(HB,mo=.5,wide=1.,br=1.),nx=-.35*math.sin(pi*u(q)),sq=-.12*math.sin(pi*u(q))),(-.0,0,1.18),0.),look=(x(b),0,z(b)+1.1)); [stars(S,203.2+i*.3,(x(203.2+i*.3),0,z(203.2+i*.3)+.5),5,1.6,i,.08) for i in range(6)]; dust(S,203.15,(x(203.15),0,0),10,1.4); dust(S,204.85,(2.5,0,0),12,1.6)
    S.act('mimi',at(lambda q:jump(groove(q,1),q,204,1.1,.45),1.5,2.3,-.1)); S.act('leo',at(lambda q:jump(groove(q,1),q,204.1,1.1,.45),3.6,1.7,-.2)); S.act('sheep',at(lambda q:jump(hop(q),q,204,1.,.35),-1.2,2.4,.2))
@shot(206,211)
def t17(S,b):
    S.camk([(206,(-1.5,-3.9,.55),(0,0,1.0),27),(211,(1.4,-3.5,.60),(0,0,1.0),27)],bump=.05)
    S.act('horse',at(tap,0,-.35),sc=1.05); c=[206+i for i in range(6)]; S.act('mimi',at(lambda q:clap(groove(q,0),q,c),-1.45,.35,.2)); S.act('leo',at(lambda q:clap(groove(q,0),q,c),1.45,.35,-.2)); S.act('cow',at(lambda q:clap(groove(q,0),q,c),-2.75,.9,.2)); S.act('sheep',at(lambda q:hop(q),2.75,.9,-.2))
    [dust(S,206+i*.5,((.12 if i%2 else -.12),-.45,0),3,.7,i) for i in range(10)]; bus_at(S,(-.4,6.4,0),0.,cues=[])
@shot(211,216)
def t18(S,b):
    S.camk([(211,(.7,-2.6,.85),(0,0,1.12),29),(213.6,(-.3,-2.35,.95),(0,0,1.14),30),(216,(0,-3.7,.7),(0,0,1.1),26)],bump=.07)
    def f(q):
        w=1-ease(q,213.6,214.1); hb=math.cos(2*pi*q); v=P(HB,lx=.72,ly=.5,lz=-.1+.25*hb,rx=.72,ry=.5,rz=-.1-.25*hb); v=A(bob(v,q,1.4),nx=.38*hb*w,cx=.18*hb*w,cz=.14*side(q/2)*w); return spin(jump(v,q,214.95,1.,.5),q,213.7,214.9,1)
    S.act('horse',at(f,0,0),sc=1.05,look='cam'); mm=lambda q:A(groove(q,0),nx=.32*math.cos(2*pi*q)*(1-ease(q,213.6,214)),z=0) if q<214 else jump(groove(q,1),q,214.95,1.,.45)
    S.act('mimi',at(mm,-1.2,.75)); S.act('leo',at(mm,1.2,.75)); [stars(S,q,(0,0,1.5),10,3.,int(q),.08) for q in(212,214)]; confetti(S,215,(0,1.2,.4),90,7,3)
# =============================================================== SHEEP
SX,SY=-3.2,0.
@shot(216,220)
def t19(S,b):
    S.camk([(216,(-.8,-2.6,1.0),(SX,SY,1.0),30),(218,(-1.15,-2.1,1.05),(SX,SY,1.05),30),(220,(-1.3,-2.6,1.05),(SX,SY,1.05),29)],bump=.09); fc=.75
    gr=lambda q:1+.09*eb((q-215.95)/.3)+.09*eb((q-216.95)/.3)+.12*eb((q-217.95)/.3)-.24*ease(q,218.75,219.0)
    S.act('sheep',lambda q:(A(P(HB,lx=.9,ly=.2,lz=.2,rx=.9,ry=.2,rz=.2,mw=.36),z=.13*pulse(q,[216,217,218],.6),sq=.08*pulse(q,[216,217,218],.6),nx=-.2*pulse(q,[216,217,218],.7),ny=.12*side(q),wide=.6*pulse(q,[216,217,218],.8),hp=1. if q>219 else 0.),(SX,SY,0),fc),sc=gr(b)); 
    [S.fx.burst('puff',b,q,(SX,SY,.75),n=n,spd=2.6,dir=(0,0,.6),cone=1.7,g=-.5,k=2.2,life=3.2,size=.085,seed=int(q*3)) for q,n in((216,7),(217,9),(218,11),(218.8,34))]
    [W(S,'BAA!',q,q+1 if q<218 else 220,x=x,y=y,size=.28+.04*(q-216),cols=c,rot=r) for q,x,y,c,r in((216,-.60,.60,PNK,.1),(217,.60,.60,BLU,-.1),(218,0,-.80,YEL,0))]
@shot(220,224)
def t20(S,b):
    S.camk([(220,(SX-.6,-2.6,1.0),(SX,0,.95),31),(224,(SX+.5,-2.45,1.0),(SX,0,.97),31)],bump=.04)
    sq=lambda q:pulse(q,[220,221,222,223],.8); S.act('sheep',at(lambda q:A(P(HB,lx=.95,ly=.3,lz=.1+.15*side(q),rx=.95,ry=.3,rz=.1-.15*side(q),mo=.45,hp=1.),sq=-.05*sq(q),ny=.10*side(q),hx=.02*side(q),hz=-.03*sq(q)),SX,0),sc=1.06)
    S.act('mimi',lambda q:(A(P(HB,lx=.55,ly=.85,lz=.05,rx=.55,ry=.85,rz=.05,hp=1.,mo=.4),cx=.18,ny=-.25,pitch=.06*sq(q),hz=-.03*sq(q)),(SX-.74,-.20,0),.78),look=None); S.act('leo',lambda q:(A(P(HB,lx=.55,ly=.85,lz=.05,rx=.55,ry=.85,rz=.05,hp=1.,mo=.4),cx=.18,ny=.25,pitch=.06*sq(q-.5),hz=-.03*sq(q-.5)),(SX+.74,-.20,0),-.78),look=None)
    [S.fx.burst('puff',b,220+i*.5,(SX+(-1)**i*.35,-.25,.8),n=5,spd=1.6,dir=(0,-.3,.8),cone=1.4,g=.15,k=2,life=3.,size=.06,seed=i) for i in range(8)]; [S.fx.burst('heart',b,220.5+i,(SX,-.2,1.5),n=3,spd=1.2,g=.6,life=2.5,size=.09,seed=i,cols=PNK+RED) for i in range(4)]
@shot(224,229)
def t21(S,b):
    S.camk([(224,(-.9,-3.5,.30),(0,0,1.75),22),(229,(.9,-3.5,.32),(0,0,1.8),22)],bump=.02); S.sunp=((2.5,40,24),13,0.); S.sune=(.6,pulse(b,[224,226,228],1.2))
    for i,(n,x,y) in enumerate((('mimi',-1.05,-.1),('sheep',0,.15),('leo',1.05,-.1),('cow',-2.3,.8),('horse',2.3,.8))):
        o=0. if i in(0,2,4) else 1.; S.act(n,at((lambda q,o=o:(lambda k:jump(groove(q,1),q,k+.02,1.5,.95) if True else 0)(224+o+2*math.floor((q-224-o+.55)/2))),x,y)); [dust(S,223.5+o+2*k+.02+2*0,(x,y-.1,0),5,1.,i) for k in range(1,3)]
@shot(229,232)
def t22(S,b):
    S.camk([(229,(1.7,-4.0,.75),(.05,0,1.05),27),(232,(.6,-4.1,.7),(.05,0,1.05),27)],bump=.06)
    [S.act(n,lambda q,i=i,n=n:(A(hop(q+i*.25,1.,.28),mo=.8*pulse(q,[229,230],.7) if n=='sheep' else 0),(2.0-1.0*i+.35*(q-230.5),-.25+.22*abs(i-1),0),.35),sc=1.05 if n=='sheep' else 1.) for i,n in enumerate(('leo','sheep','mimi','cow','horse'))]
    [W(S,'BAA!',q,q+1 if q<230 else 232,x=x,y=.68,size=.30,cols=c,rot=r) for q,x,c,r in((229,-.5,GRN,.08),(230,.45,PNK,-.08))]
@shot(232,236)
def t23(S,b):
    S.camk([(232,(.3,-2.75,1.1),(0,0,1.10),30),(236,(-.2,-2.2,1.1),(0,0,1.12),30)],bump=.06); P3=dict(sheep=232,leo=233,mimi=234)
    f=lambda c0:lambda q:A(P(HB,lx=.75,ly=.4,lz=-.1,rx=.75,ry=.4,rz=-.1,mw=.36),z=.12*pulse(q,[c0],.7),nx=-.22*pulse(q,[c0],.8),wide=.7*pulse(q,[c0],1.),br=.6*pulse(q,[c0],1.),ny=.08*side(q),hz=-.03*(.5+.5*math.cos(2*pi*q)),mo=.9*pulse(q,[c0],.9),hp=1. if q>c0+1.3 and int(q)%2==1 and q>235 else 0)
    S.act('sheep',at(f(232),0,-.05),sing=0,joy=0); S.act('leo',at(f(233),.88,0,-.1),sing=0,joy=0); S.act('mimi',at(f(234),-.88,0,.1),sing=0,joy=0); S.onhead('leo','beard',(0,-.335,-.20),.95); S.onhead('mimi','wool',(0,.0,.27),1.25)
    [W(S,'BAA!',q,q+1 if q<234 else 236,x=x,y=.74,size=.26,cols=c,rot=r) for q,x,c,r in((232,0,YEL,0),(233,.55,GRN,-.1),(234,-.55,PNK,.1))]; [S.fx.burst('puff',b,q,(x,-.2,1.1),n=8,spd=2.,cone=1.5,g=-.3,life=2.5,size=.06,seed=int(q)) for q,x in((232,0),(233,.88),(234,-.88))]
@shot(236,240)
def t24(S,b):
    S.camk([(236,(.8,-3.9,.8),(0,0,1.08),26),(240,(-.5,-3.7,.7),(0,0,1.1),26)],bump=.09)
    L=(('leo',0,-.35,236),('cow',-1.1,0,237),('horse',1.1,0,237),('mimi',-2.1,.45,238),('sheep',2.1,.45,238))
    for n,x,y,q0 in L:
        if b>q0-.8: S.act(n,leap(lambda q:groove(q,1),x*(3.6 if abs(x)<1.5 else 2.3) if x else 0,x,y,q0,.75,.6,y0=y+(0 if x else 2.4)))
        dust(S,q0,(x,y-.1,0),8,1.2,int(q0)); 
    [W(S,str(i+1),236+i-.08,237+i if i<2 else 239.9,x=[-.62,.62,0][i],y=[.50,.50,.72][i],size=.42,cols=[c]) for i,c in enumerate(('#ff4f93','#22b8cf','#ffb300'))]; bus_at(S,(0,6.2,0),0.)
@shot(240,248)
def t25(S,b):
    y=lambda q:1.6-2.6*np.clip((q-240)/4.6,0,1); cr=lambda q:ease(q,244.6,247.6); S.camk([(240,(1.4,-3.7,1.4),(0,1.0,1.0),27),(244.6,(-.4,-5.0,.7),(0,-1.0,1.0),26),(247.7,(0,-3.7,.55),(0,-1.0,.98),25)],bump=.04,shake=.012+.03*cr(b))
    for i,(n,x,yy) in enumerate((('mimi',-.62,-.25),('leo',.62,-.25),('cow',-1.85,.25),('horse',1.85,.25),('sheep',0,.6),('duck1',-1.25,-.6),('hen1',1.25,-.6))):
        S.act(n,lambda q,i=i,x=x,yy=yy:((A(run(q/2,1.,.9),lx=.35,rx=.35,lz=.55+.5*math.sin(pi*q),rz=.55-.5*math.sin(pi*q),cx=-.12) if q<244.6 else A(P(HB,lx=.7,ly=.4,lz=.1+.12*math.sin(q*24),rx=.7,ry=.4,rz=.1-.12*math.sin(q*24),mo=.4,wide=.6*cr(q),br=.6),hz=-.17*cr(q),cx=.28*cr(q),nx=-.18*cr(q),hx=.012*math.sin(q*30+i)*cr(q))),(x,y(q)+yy,0),0.))
    bus_at(S,(0,y(b)+4.6,0),0.,cues=[],sq=-.12*cr(b),wide=.5*cr(b),roll=.03*side(b)+.012*math.sin(b*34)*cr(b)); [S.fx.burst('note',b,240+i*.6,((-1)**i*1.7,.6,1.4),n=2,spd=1.4,g=.5,life=2.4,size=.12,seed=i+60) for i in range(7)]
# =============================================================== STOP / FREEZE
def palm(v,s,w): return BL(v,w,**{s+'x':.86,s+'y':.62,s+'z':.52,s+'t':.0,'fist':0.})
@shot(248,250)
def t26(S,b):
    S.camk([(0,(-.12,-2.35,1.1),(0,0,1.03),30)],bump=.14); f=lambda q:A(palm(P(HB,lx=.25,ly=.1,lz=-.5,mo=.7,mr=.5,br=.9,wide=.7),'r',ease(q,247.7,248.05)),cx=.10*ease(q,247.7,248.05),ny=.10,z=.05*pulse(q,[248],.5)); S.act('mimi',at(f,-.05,0,.08)); W(S,'STOP!',247.95,250,x=.0,y=-.84,size=.34,cols=RED); S.act('cow',at(lambda q:FREEZE['egypt'],1.25,1.6)); S.act('sheep',at(lambda q:FREEZE['tilt'],-1.35,1.8))
@shot(250,252)
def t27(S,b):
    S.camk([(0,(.12,-2.35,1.15),(0,0,1.08),30)],bump=.14,roll=-.05); f=lambda q:A(palm(P(HB,rx=.25,ry=.1,rz=-.5,mo=.7,mr=.5,br=.9,wide=.9),'l',ease(q,249.7,250.05)),cx=.10*ease(q,249.7,250.05),ny=-.10,z=.05*pulse(q,[250],.5)); S.act('leo',at(f,.05,0,-.08)); W(S,'STOP!',249.95,252,x=0,y=-.84,size=.34,cols=RED); S.act('horse',at(lambda q:FREEZE['robot'],-1.25,1.6)); S.act('duck1',at(lambda q:FREEZE['flamingo'],1.15,.9),sc=1.2)
FZ=(('mimi',-.75,-.3,'flamingo'),('leo',.75,-.3,'disco'),('cow',-2.15,.45,'ballet'),('horse',2.15,.45,'egypt'),('sheep',0,.95,'star'),('duck1',-1.5,-.95,'tilt'),('hen1',1.5,-.95,'star'))
@shot(252,256)
def t28(S,b):
    S.camk([(252,(-1.2,-4.6,1.0),(0,0,1.0),26),(254.1,(.0,-4.1,.75),(0,0,1.02),26),(256,(.25,-3.9,.75),(0,0,1.02),26)],bump=.06 if b<254 else 0,shake=.012 if b<254 else .004)
    for i,(n,x,y,k) in enumerate(FZ): S.act(n,at((lambda q,k=k,i=i:(lambda w:groove(min(q,254.),[4,0,5,3,1,1,1][i],1.3)*(1-w)+FREEZE[k]*w)(ease(q,253.7,254.05))),x,y),sing=1 if b<253.9 else 0,joy=1 if b<253.9 else 0,blink=b<253.7)
    bus_at(S,(0,5.8,0),0.,cues=[],dance=1. if b<254 else 0.,roll=.05*side(b) if b<254 else .10,mo=.4,wide=.0 if b<254 else .9); W(S,'FREEZE!',253.95,256,x=0,y=.76,size=.36,cols=BLU,wob=0.)
def bees(S,b,c,r=.9,n=4):
    for i in range(n): a_=b*1.15+i*2*pi/n; q=np.array([c[0]+r*1.25*math.sin(a_),c[1]+.15+.40*math.cos(a_),c[2]+.12*math.sin(b*2.3+i*2)+.05*math.sin(b*21+i)]); S.bees[i].set(q,a_+H*(1 if True else 0),S.t,1.75); S.used.add(f'bee{i}')
@shot(256,260)
def t29(S,b): S.camk([(256,(-.7,-3.0,1.1),(0,0,1.12),30),(260,(.6,-2.7,1.1),(0,0,1.14),30)],bump=.04); S.act('mimi',at(buzz,-.58,0,.08)); S.act('leo',at(m(buzz),.58,0,-.08)); bees(S,b,(0,-.2,1.80),1.0)
@shot(260,264)
def t30(S,b):
    S.camk([(260,(.6,-3.7,.9),(0,0,1.05),27),(264,(-.5,-3.4,.95),(0,0,1.08),27)],bump=.04)
    for i,(n,x,y) in enumerate((('cow',0,-.15),('mimi',-1.15,.15),('leo',1.15,.15),('horse',-2.3,.7),('sheep',2.3,.7))): S.act(n,at(lambda q,i=i:SET(buzz(q),**(dict(gz=-.5,wide=.6) if i==0 and q>261.6 else {})),x,y),look='cam')
    M_=np.array(S.c['cow'].root.matrix_basis)@np.array(S.c['cow'].head.matrix_basis); bees(S,b,(0,-.1,1.78),1.3); w=ease(b,261,261.7); p=ap(M_,[0,-.50,-.02]); a_=b*1.15; q0=np.array([1.6*math.sin(a_),-.65+.45*math.cos(a_),1.6]); S.bees[0].set(mix(q0,p,w),mix(a_+H,.4,w),S.t,1.75)
@shot(264,268)
def t31(S,b):
    S.camk([(264,(.9,-3.5,.9),(0,0,1.12),28),(268,(-.2,-3.2,.9),(0,0,1.12),28)],bump=.08); J=[264,265,266]
    f=lambda k:lambda q:jump(point(groove(q,0,.7),q,'lr'[k],.8,.8),q,263.95+k%2,.8,.25) if q<266.8 else A(groove(q,0),cz=.35*ease(q,267,267.8),hz=-.05*ease(q,267,267.8))
    S.act('mimi',at(f(0),-.75,0)); S.act('leo',at(f(1),.75,0)); S.act('sheep',at(f(1),0,1.0)); S.act('cow',at(f(0),-2.0,.7)); S.act('horse',at(f(1),2.0,.7)); [W(S,str(i+1),264+i-.08,265+i if i<2 else 267.6,x=[-.6,.6,0][i],y=.62,size=.50,cols=[c]) for i,c in enumerate(('#7ed957','#ff4f93','#8e4dff'))]
@shot(268,272)
def t32(S,b):
    an=1.2*ease(b,267.6,271.8)-.6; S.camk([(0,(4.2*math.sin(an),-4.2*math.cos(an),1.5),(0,.2,1.0),26)],bump=.04)
    for i,(n,x,y) in enumerate(ROW5): S.act(n,at((lambda q,i=i:jump(spin(groove(q,1),q,267.8,270.1,2 if i%2 else 1),q,270.8,.9,.35)),x,y))
    [S.act(n,at(lambda q,i=i:spin(groove(q,1),q,267.9,270.2,3,False),x,-.95),sc=1.1) for i,(n,x) in enumerate((('duck1',-1.5),('hen1',1.5)))]; bus_at(S,(0,6.4,0),2*pi*ease(b,267.9,270.4)); [stars(S,270,(x,y,1.5),7,2.5,i,.07) for i,(n,x,y) in enumerate(ROW5)]
@shot(272,276)
def t33(S,b):
    S.camk([(272,(.0,-2.9,.28),(0,0,1.85),21),(276,(.0,-3.3,.28),(0,0,1.8),21)],bump=.06); S.sunp=((11,40,26),10,-.2)
    for i,(n,x,y) in enumerate((('mimi',-.75,-.1),('leo',.75,-.1),('horse',-2.0,.6),('cow',2.0,.6),('sheep',0,1.2))): S.act(n,at((lambda q:jump(jump(groove(q,1),q,272.05,1.45,1.05),q,274.05,1.45,1.25)),x,y)); [dust(S,q,(x,y-.1,0),6,1.2,i) for q in(273.5,275.5)]
    W(S,'JUMP!',272,275.8,x=0,y=.76,size=.36,cols=GRN)
@shot(276,280)
def t34(S,b):
    S.camk([(276,(.5,-3.7,2.5),(0,-.1,.55),28),(279.4,(-.2,-3.0,1.2),(0,-.1,.55),28),(280,(-.2,-3.0,1.1),(0,-.1,.6),28)],bump=.02)
    for i,(n,x,y) in enumerate((('mimi',-.72,-.1),('leo',.72,-.1),('horse',-2.0,.6),('cow',2.0,.6),('sheep',0,.9))): S.act(n,at((lambda q:ground(groove(q,0),q,276.6,281)),x,y)); dust(S,276.6,(x,y-.35,0),6,1.,i)
    S.act('duck2',at(lambda q:ground(groove(q,0),q,276.6,281),0,-1.0),sc=1.1); [stars(S,276.6,(x,-.6,.1),7,2.2,int(x*4)+9,.05) for x in(-.72,.72)]
FF=(('mimi',-.78,-.3,'star'),('leo',.78,-.3,'flamingo'),('cow',-2.2,.4,'disco'),('horse',2.2,.4,'ballet'),('sheep',0,.95,'muscle'),('duck1',-1.5,-1.0,'tilt'),('duck2',0,-1.05,'star'),('hen1',1.5,-1.0,'egypt'))
def fpose(q,k,z=0.,cr=True):
    w=ease(q,279.75,280.05); v=ground(P(HB),q,276.6,290)*(1-w)+FREEZE[k]*w if q<280.05 else FREEZE[k]; wob=math.exp(-max(q-280.05,0)*2.2)*math.sin((q-280.05)*13)*(q>280.05); return A(v,lean=.05*wob,ny=.08*wob)
def frozen_confetti(S,b,c=(0,0),n=170):
    q=min(b,280.95); 
    for i,x in enumerate((-1.8,1.8)): confetti(S,280,(c[0]+x,c[1]+.9,.3),n//2,8.0,70+i,9.)
@shot(280,285.6)
def t35(S,b):
    an=mix(-.62,.62,ease(b,280,286.2)); S.camk([(0,(4.4*math.sin(an),-4.4*math.cos(an)+.1,.80),(0,.1,1.08),25)],shake=.004,bump=0)
    for i,(n,x,y,k) in enumerate(FF): S.act(n,at(lambda q,k=k:fpose(q,k),x,y),sing=0,joy=0,blink=False,look=None)
    B0=S.b; S.b=280+min(b-280,.95); [confetti(S,280,(x,.9,.3),85,8.,70+i,12.) for i,x in enumerate((-1.8,1.8))]; stars(S,280,(0,.2,1.),12,4.5,3,.09,life=12.); S.b=B0
    bus_at(S,(0,5.8,0),0.,cues=[],dance=0.,mo=.55,wide=1.,sm=.6,roll=-.10,hop=.0,bl=0.)
@shot(285.6,289)
def t36(S,b):
    S.camk([(285.6,(.55,-1.95,1.12),(.78,-.3,1.14),36),(289,(.70,-1.72,1.14),(.78,-.3,1.16),36)],shake=.004)
    ld=ease(b,286.4,287.3); f=lambda q:(SET(fpose(q,'flamingo'),mo=.0,ms=.2,mr=0.,mw=.22,gx=0,gz=-.35*ld,wide=.8,br=.9+.3*pulse(q,[288],.6),lean=.04+.02*math.sin(q*1.7)),(.78,-.3,0),0.); S.act('leo',f,sing=0,joy=0,blink=False,look=None)
    hd=S.c['leo']; M_=np.array(hd.root.matrix_basis)@np.array(hd.head.matrix_basis); nose_=ap(M_,[0,-.425,-.075]); a_=(b-285.6); st=np.array([.78-.95+.4*math.sin(a_*2.6),-.95+.2*math.cos(a_*3),1.75-.12*a_+.08*math.sin(a_*7)]); S.bf[0].set(mix(st,nose_,ld),.3*(1-ld),S.t,mix(1.35,.95,ld),mix(16.,4.,ld)); S.used.add('bf0')
    if ld>.5: # cross-eyed look at the butterfly
        for e,sd in zip(hd.eyes,(1,-1)): e.update(0,0,-sd*.75*ease(b,287.1,287.6),-.18,.7)
    for n,x,y,k in FF:
        if n in('horse','sheep','duck2'): S.act(n,at(lambda q,k=k:fpose(q,k),x,y),sing=0,joy=0,blink=False,look=None)
    B0=S.b; S.b=280.95; confetti(S,280,(1.8,.9,.3),85,8.,71,12.); S.b=B0
@shot(289,292)
def t37(S,b):
    S.camk([(289,(-.75,-4.0,.50),(-.75,-1,.84),29),(292,(-.75,-3.5,.50),(-.75,-1,.80),29)],shake=.003)
    lk=.8*ease(b,289.5,289.8)-1.6*ease(b,290.3,290.6)+.8*ease(b,291,291.2)
    for n,x,y,k in FF: 
        if n in('duck1','duck2'): S.act(n,at(lambda q,k=k,n=n:SET(fpose(q,k),gx=lk*(1 if n=='duck1' else -1),bl=1.*(290.75<q<290.95),mo=.25 if n=='duck1' else .5,lean=(.17+.05*math.sin(q*4.4)*ease(q,289.4,290.5)) if n=='duck1' else 0.,wide=.7),x,y),sing=0,joy=0,blink=False,look=None,sc=1.)
        else: S.act(n,at(lambda q,k=k:fpose(q,k),x,y),sing=0,joy=0,blink=False,look=None)
    B0=S.b; S.b=280.95; [confetti(S,280,(x,.9,.3),85,8.,70+i,12.) for i,x in enumerate((-1.8,1.8))]; S.b=B0
# =============================================================== FINALE
FL=.09
HATS=dict(mimi='hat0',leo='hat1',cow='hat2',sheep='hat3',horse='hat0',duck1='hat1',duck2='hat2',duck3='hat3',hen1='hat3',hen2='hat1',chick1='hat0',chick2='hat2')
def hats(S):
    for n in list(S.used):
        if n in HATS: S.hat(n,HATS[n])
PT=(('mimi',-.78,-1.0),('leo',.78,-1.0),('cow',-2.25,-.25),('horse',2.25,-.25),('sheep',0,.55),('duck1',-1.5,-1.75),('duck2',0,-1.85),('duck3',1.5,-1.75),('hen1',-3.35,-.9),('hen2',3.35,-.9),('chick1',-.75,-1.9),('chick2',.75,-1.9))
def party(S,mv,face=0.,only=None,bus=True,rain=True,**k):
    S.party=True
    for i,(n,x,y) in enumerate(PT):
        if only and n not in only: continue
        S.act(n,at(mv(i,n),x,y,face,FL),sc=.8 if n[:2]=='ch' else 1.,**k)
    hats(S)
    if bus: bus_at(S,(0,7.0,0),0.,roll=.06*side(S.b))
    if rain: S.fx.rain('conf',S.b,(0,0,0),(10,6,5.5),n=230,v=1.05,sz=.07)
@shot(292,296)
def u01(S,b):
    S.party=True; S.camk([(292,(0,-3.35,1.25),(0,-1,1.22),32),(295,(0,-3.6,1.2),(0,-1,1.18),30),(296,(0,-3.75,1.0),(0,-1,1.12),29)],shake=.006)
    f=lambda q:A(roll(q,.7),hz=-.12*ease(q,295.2,295.8),cx=.15*ease(q,295.2,295.8),wide=.5*ease(q,294.9,295.4)); S.act('mimi',at(f,-.52,-1.,.08,FL),blink=False); S.act('leo',at(m(f),.52,-1.,-.08,FL),blink=False); hats(S)
    g=ease(b,293.8,294.8); [S.act(n,at(lambda q:A(FREEZE[k]*(1-ease(q,293.8,294.4))+roll(q)*ease(q,293.8,294.4),hz=-.1*ease(q,295.2,295.8)),x,y,0,FL)) for n,x,y,k in(('cow',-1.9,.6,'disco'),('sheep',0,.9,'muscle'),('horse',1.9,.6,'ballet'))]; hats(S)
@shot(296,301)
def u02(S,b):
    S.camk([(296,(0,-4.7,.8),(0,0,1.40),25),(298.4,(-1.1,-5.3,1.5),(0,-.2,1.28),26),(301,(-2.3,-5.4,2.6),(0,-.1,1.05),26)],bump=.08); S.sunp=((13,40,20),10,-.2)
    party(S,lambda i,n:(lambda q:jump(groove(q,1),q,295.85,1.1,.6) if q<297.6 else (wiggle(q) if i<5 else flap(q,1.))),face=0.)
    for i,x in enumerate((-3.6,-1.2,1.2,3.6)): confetti(S,296,(x,1.5,.4),85,9.5,90+i,5.); confetti(S,300,(x,1.5,.4),30,9.,190+i,4.)
    stars(S,296,(0,-.5,1.5),20,6.,8,.12); W(S,'GO!',295.95,297.9,x=0,y=-.80,size=.44,cols=YEL)
@shot(301,306)
def u03(S,b):
    S.party=True; i=0 if b<303.5 else 1; S.camk([(301,(-1.2,-1.8,1.2),(0,2.6,1.66),23),(303.5,(-.4,-2.0,1.2),(0,2.6,1.66),23)] if i==0 else [(303.5,(1.7,-1.9,2.2),(0,2.6,1.72),24),(306,(.4,-1.8,2.0),(0,2.6,1.72),24)],bump=.11)
    bus_at(S,(0,4.9,FL-.05),0.); beepfx(S,[301,301.6,302.2,304,305]); S.fx.rain('conf',b,(0,1.5,0),(8,5,5.),n=170,v=1.05,sz=.07)
    S.act('leo',lambda q:(honk(q,[301,301.6,302.2]) if q<303.4 else mir(toot(q,[304,305])),(0,0,0),0.),seat=0); S.act('mimi',lambda q:(groove(q,1) if q<303.4 else toot(q,[304,305]),(0,0,0),0.),seat=1); S.act('sheep',lambda q:(groove(q,5),(0,0,0),0.),seat=(0,.55,1.1))
    [S.act(n,lambda q,j=j:(jump(groove(q,1),q,304+j-.04 if j<2 else 304.95,.9,.5),(0,0,0),0.),seat=(x,-.9,2.88),sc=1.1) for j,(n,x) in enumerate((('duck1',-.6),('duck2',.6),('duck3',0.)))]; hats(S)
    W(S,'BEEP BEEP!',301,303.4,x=0,y=-.86,size=.25); W(S,'TOOT!',304,305,x=-.25,y=-.86,size=.27,cols=BLU,rot=.05); W(S,'TOOT!',305,306,x=.25,y=-.86,size=.27,cols=PNK,rot=-.05); [stars(S,q,ap(S.bus.Mb,[sd*.8,-1.8,3.]),7,3.4,int(q)+sd,.11,'heart' if q==304 else 'star',2.2) for q in(304,305) for sd in(1,-1)]
@shot(306,312)
def u04(S,b):
    S.camk([(306,(-1.4,-4.9,.45),(0,-.4,1.45),22),(309,(0,-4.6,.38),(0,-.4,1.7),22),(312,(1.2,-4.8,.5),(0,-.4,1.4),23)],bump=.06); S.sunp=((13,40,22),10,-.2)
    party(S,lambda i,n:(lambda q:jump(jump(groove(q,[1,1,5,3,1,1,1,1,1,1,1,1][i]),q,307.9,1.3,.85 if i<5 else .22),q,309.9,1.,.5 if i<5 else .16)))
    W(S,'JUMP!',307.9,310,x=0,y=-.86,size=.28,cols=PNK); [confetti(S,308,(x,1.,.3),80,9,40+int(x)) for x in(-3,3)]
@shot(312,316)
def u05(S,b):
    i=int(np.clip(b-312,0,2)); S.camk([(0,*[((-.9,-3.6,1.2),(-.78,-1,1.15),30),((.9,-3.6,1.2),(.78,-1,1.17),30),((0,-5.0,1.3),(0,-.6,1.15),25)][i])],bump=.14)
    party(S,lambda i_,n:(lambda q:clap(groove(q,0),q,[312,313,314],0.) if q<315 else groove(q,1)))
    [[stars(S,q,(x,-1.45,.72),7,2.4,int(q+x*4),.05),S.fx.rays(b,q,(x,-1.45,.72),n=9,r0=.14,L=.20,fan=(-pi*1.18,pi*.18))] for q in(312,313,314) for x in(-.78,.78)]; [W(S,'CLAP!',q,q+1 if q<314 else 316,x=x,y=.74,size=s,cols=c,rot=r) for q,x,s,c,r in((312,.45,.28,YEL,-.08),(313,-.45,.28,BLU,.08),(314,0,.38,PNK,0))]
@shot(316,320)
def u06(S,b):
    S.camk([(316,(-2.0,-3.7,.34),(-.2,-1,.72),23),(320,(.25,-3.9,.42),(.05,-1,.88),23)],bump=.13)
    party(S,lambda i,n:(lambda q:stomp(groove(q,3,.4),q,[316,317,318,319] if i%2==0 else [316,317,318,319])),rain=True); [stars(S,q,(x,y-.2,.15),4,2.6,int(q)*3+j,.055) for q in(316,317,318) for j,(n,x,y) in enumerate(PT[:5])]; W(S,'STOMP!',316,319.6,x=0,y=-.86,size=.27,cols=PNK)
@shot(320,328)
def u07(S,b):
    an=mix(-1.15,1.15,ease(b,319.5,328.5)); r=mix(5.6,4.9,.5-.5*math.cos((b-320)*pi/4)); S.camk([(0,(r*math.sin(an),-.7-r*math.cos(an),1.2+1.0*math.sin((b-320)*pi/8)),(0,-.6,1.02),27)],bump=.05)
    def mv(i,n):
        def f(q): c=int((q-320)//2)%4; v=[groove(q,4),roll(q),groove(q,2),wiggle(q)][c]; v=v if i%2==0 else mir(v); w=ease(q,325.75,326.0) if q<327.4 else 1-ease(q,327.4,327.8); return v*(1-w)+list(FREEZE.values())[i%8]*w
        return f
    party(S,mv,face=an*.75)
@shot(328,330.5)
def u08(S,b):
    S.party=True; S.camk([(328,(0,-2.2,1.25),(0,2.4,1.66),23),(330.5,(0,-1.75,1.25),(0,2.4,1.66),23)],bump=.16); bus_at(S,(0,4.9,FL-.05),0.); beepfx(S,[328,329,330]); S.fx.rain('conf',b,(0,1.5,0),(8,5,5.),n=150,v=1.05,sz=.07)
    for n,sd,k in(('mimi',-1,0),('leo',1,1)): S.act(n,at(lambda q,sd=sd:A(wave(jump(groove(q,1),q,329.9,.9,.4),q,'r' if sd<0 else 'l')),sd*1.75,1.5,-sd*.15,FL))
    [S.act(n,lambda q,j=j:(jump(groove(q,1),q,328+j-.04,.85,.45),(0,0,0),0.),seat=(x,-.9,2.88),sc=1.1) for j,(n,x) in enumerate((('duck1',-.6),('duck2',0),('duck3',.6)))]; hats(S); [W(S,'BEEP!',q,q+1 if q<330 else 330.5,x=x,y=-.86,size=.27,cols=c,rot=r) for q,x,c,r in((328,-.2,YEL,.05),(329,.2,GRN,-.05),(330,0,PNK,0))]
@shot(330.5,333)
def u09(S,b):
    S.camk([(330.5,(0,-4.4,.8),(0,-.5,1.15),24),(331.4,(0,-4.6,.6),(0,-.5,1.2),24),(333,(0,-5.0,.5),(0,-.5,1.6),22)],bump=.05); S.sunp=((13,40,22),10,-.2)
    party(S,lambda i,n:(lambda q:jump(A(groove(q,0),rz=1.0*pulse(q,[330.7,331.1],.35),z=.08*pulse(q,[330.7,331.1],.35)),q,331.5,1.35,.95 if i<5 else .25))); W(S,'HOORAY!',331.5,333,x=0,y=-.86,size=.27); [confetti(S,331.9,(x,1.,.3),70,10,60+int(x)) for x in(-3.2,-1,1,3.2)]
@shot(333,336)
def u10(S,b):
    S.camk([(333,(-.6,-3.7,1.2),(0,-1,1.15),29),(336,(.3,-3.5,1.2),(0,-1,1.17),29)],bump=.05); party(S,lambda i,n:(lambda q:wave(groove(q,1),q,'r' if i%2==0 else 'l') if q<335.2 else A(P(HB,lx=.7,ly=.4,lz=.1,rx=.7,ry=.4,rz=.1),hz=-.13*ease(q,335.2,335.7),cx=.2*ease(q,335.2,335.7))))
FIN=dict(mimi=P(HB,lx=.95,ly=.2,lz=.72,rx=.30,ry=.1,rz=-.55,hx=-.05,ny=.10,mo=.7,frz=.05,frp=.4),leo=P(HB,rx=.95,ry=.2,rz=.72,lx=.30,ly=.1,lz=-.55,hx=.05,ny=-.10,mo=.7,flz=.05,flp=.4),cow=FREEZE['muscle'],horse=FREEZE['ballet'],sheep=FREEZE['star'])
@shot(336,360)
def u11(S,b):
    # final hit, last beep, and everyone waves goodbye until the music file ends
    S.camk([(336,(0,-4.2,1.0),(0,-.2,1.35),24),(338.5,(0,-5.6,1.35),(0,.2,1.55),24),(345,(0,-6.1,2.0),(0,.4,1.58),25)],bump=.10 if b<336.9 else 0,shake=.006); S.sunp=((12.5,40,20),10,-.2); S.sune=(.5,pulse(b,[338],2.))
    def mv(i,n):
        F_=FIN.get(n,FREEZE['star'])
        def f(q):
            w=ease(q,339.2,340.); v=F_ if q>336.2 else P(HB); v=jump(v,q,335.6,.45,.25,arms=False) if q<337.2 else v
            if w>0: g=wave(sway(bob(P(HB,lx=.35,lz=-.6,rx=.35,rz=-.6,mo=.55),q/2,.6),q/2,1.),q/2,'r' if i%2==0 else 'l',1.6); v=v*(1-w)+g*w; v[IX['hp']]=max(0,pulse(q,[341+i%3*.8],1.4)*1.5>.3)
            return v
        return f
    party(S,mv,bus=False,sing=1. if b<338.2 else 0.); lg=float(ss(337.95,338.05,b)*(1-ss(339.0,339.2,b))); bus_at(S,(0,5.6,FL-.05),0.,cues=[],horn=lg*(.85+.15*math.sin(b*60)),mo=max(.45,lg),sq=.12*lg+.012*math.cos(pi*b),wide=.4*lg,roll=.03*math.sin(b*45)*lg+.03*side(b/2),bl=blink(b,42) if b<340.6 or b>341.2 else 1-abs(b-340.9)/.3); [beepfx(S,[q],True,.42) for q in(338,338.35,338.7)]
    for i,x in enumerate((-3.6,-1.2,1.2,3.6)): confetti(S,336,(x,1.6,.4),70,9.5,290+i,6.)
    W(S,'BEEP BEEP!',338,340.2,x=0,y=.80,size=.26,cols=YEL+RED); W(S,'BYE BYE!',340.4,360,x=0,y=.80,size=.32); [S.fx.burst('heart',b,340+i*.7,((-1)**i*(1.+.5*(i%3)),-.9,1.2),n=3,spd=1.3,g=.6,life=2.8,size=.12,seed=i,cols=PNK+RED) for i in range(9)]
