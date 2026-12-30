"""The film: one function per shot, cut on the beat. S is the stage, b the beat."""
from .stage import *
from .moves import *
from .moves import _vis
SH=[]
def shot(a,c):
    def d(f): SH.append((a,c,f)); return f
    return d
BEEPS=[16,18,22,30,48,49,50,52,53,54,152,153,154,156,157,158,301,301.6,302.2,304,305,328,329,330,338]
KIDS=('mimi','leo'); H=pi/2
def at(mv,x,y,face=0.,z=0.): return lambda b:(mv(b),(x,y,z),face)
def m(mv): return lambda b:mir(mv(b))
def leap(mv,x0,x1,y,land,dur=.95,h=.55,face=0.,y0=None):
    def f(b): u=float(np.clip((b-land+dur)/dur,0,1)); return jump(mv(b),b,land-dur,dur,h),(mix(x0,x1,u),mix(y if y0 is None else y0,y,u),0.),face
    return f
def G(k,a=1.): return lambda b:groove(b,k,a)
def grp(S,L,**k):
    for q in L: S.act(q[0],at(*q[1:]),**k)
def bus_at(S,w,face=0.,cues=BEEPS,dance=1.,wide=0.,**k):
    b=S.b; p=pulse(b,cues,.75,.10); near=min([abs(b-q) if b>=q-.05 else 9 for q in cues]+[9]); c=math.cos(2*pi*b); mo,_,_=sing(b); bl=max(0.,1-abs(near-.12)/.13); s=side(b)
    d=dict(world=w,face=face,z=.05*dance*(.5-.5*c)+.10*p,sq=.030*dance*-c+(.10*p*math.cos(near*7) if p>0 else 0),roll=.035*dance*s,yaw=.05*dance*side(b/2),mo=max(.25+.12*(.5-.5*c),mo*.8,.95*p),sm=1.,bl=max(bl,blink(b,42)),wide=wide+.35*p,horn=p,gx=0.,gz=.1); d.update({q:v for q,v in k.items()}); S.drive_bus(**d); return p
def beepfx(S,cues,rings=True,L=.40):
    b=S.b; M_=S.bus.Mb
    for q in cues:
        for sd in(1,-1):
            S.fx.rays(b,q+.10,ap(M_,[sd*.47,-2.24,1.16]),n=5,r0=.43,L=L*.8,fan=(-.75,.85) if sd>0 else (pi+.75,pi-.85),fr=np.stack([M_[:3,0],M_[:3,2],-M_[:3,1]],1))
            if rings: S.fx.rings(b,q,ap(M_,[sd*.80,-1.80,3.0]),M_[:3,:3]@np.array([sd*.2,-1.,.05]),n=3,r=.24,d=1.0,col=['#ffe14d','#ffffff'][sd>0])
def dust(S,q,p,n=9,k=1.,seed=0): S.fx.burst('puff',S.b,q,p,n=n,spd=1.5*k,dir=(0,0,.4),cone=1.,g=-.3,k=4.,life=1.3,size=.075*k,seed=seed,floor=.03)
def splash(S,q,p,n=44,k=1.,seed=0,floor=-.12):
    S.fx.burst('drop',S.b,q,p,n=n,spd=4.2*k,dir=(0,0,1),cone=.75,g=-9.,k=.9,life=1.7,size=.036*k**.5,seed=seed,cols=['#7fd8ff','#c9f1ff','#4fb8f5'],floor=floor,grow=.04); S.fx.rings(S.b,q,np.asarray(p,float)+[0,0,.02],(0,0,1),n=2,r=.42*k,d=.0,col='#e8fbff',life=1.5)
def confetti(S,q,p,n=140,spd=6.,seed=0,life=5.,dir=(0,0,1),cone=.9,g=-3.2): S.fx.burst('conf',S.b,q,p,n=n,spd=spd,dir=dir,cone=cone,g=g,k=1.9,life=life,size=.075,seed=seed)
def stars(S,q,p,n=12,spd=2.4,seed=0,size=.075,kind='star',life=1.8,cols=None): S.fx.burst(kind,S.b,q,p,n=n,spd=spd,dir=(0,-.3,1),cone=1.4,g=-1.2,k=2.2,life=life,size=size,seed=seed,cols=cols)
W=lambda S,*a,**k:S.fx.word(a[0],S.b,*a[1:],**k)
YEL=['#ffcf2e','#ff9f1c']; PNK=['#ff4f93','#ff7ab8']; BLU=['#22b8cf','#3f8cff']; GRN=['#7ed957','#38b54a']; PUR=['#8e4dff','#b98bff']; RED=['#ff3f3f','#ff7a3c']
# =============================================================== OPENING
@shot(-1,4)
def s01(S,b):
    S.camk([(0,(.10,-2.55,1.18),(0,0,1.30),32),(2,(0,-2.45,1.18),(.0,0,1.28),32),(4,(0,-2.10,1.20),(0,0,1.27),32)],bump=.10)
    a=lambda q:SET(wave(groove(q,1),q,'r',1.),mo=.62+.2*pulse(q,[0,2],.9,.3),ms=1.,wide=.35,br=.5); c=lambda q:SET(wave(groove(q,1),q,'l',1.),mo=.62+.2*pulse(q,[2],.9,.3),ms=1.,wide=.35,br=.5)
    S.act('mimi',leap(a,-1.9,-.52,0,.42,.95,.50),blink=False); S.act('leo',leap(c,2.6,.52,0,2.,.95,.60),blink=False)
    confetti(S,-.1,(-.5,.5,.8),60,4.2,1,3.5); confetti(S,2,(.6,.5,.8),60,4.2,2,3.); stars(S,0,(-.5,.1,1.2),9,3.,3); stars(S,2,(.5,.1,1.2),9,3.,4)
    dust(S,.42,(-.52,-.05,0)); dust(S,2,(.52,-.05,0)); W(S,'HEY!',-.35,1.85,x=.46,y=.62,size=.40,cols=YEL,rot=-.10); W(S,'HEY!',1.95,4,x=.0,y=.74,size=.36,cols=PNK,rot=.06)
    bus_at(S,(-26,6.2,0),H)
def road_bus(b,x0,b0,v): return (x0+(b-b0)*v,6.2,0.)
def hopz(b,h=.9): u=b-math.floor(b); return 4*u*(1-u)*h
@shot(4,8)
def s02(S,b):
    S.camk([(4,(.2,-3.3,1.05),(-.1,0,1.12),32),(6.6,(.2,-3.1,1.05),(-.2,0,1.12),32),(7.4,(.45,-3.0,1.1),(-.75,1,1.2),30)])
    bx=-19.+(b-4)*2.9; far=ease(b,6.4,6.9)
    def ml(q):
        v=look(q,1); w=jump(point(P(HB,mo=.6,mr=.6,wide=.9,br=1.,nz=-.5,cz=-.3),q,'r',.25),q,6.75,.55,.18,arms=False); return v+(w-v)*ease(q,6.4,6.85)
    def ll(q):
        v=look(q+2,-1); w=jump(P(HB,lx=.7,ly=.45,lz=.45,rx=.7,ry=.45,rz=.45,mo=.85,wide=1.,br=1.,nz=-.5,cz=-.2,lean=-.05),q,6.9,.6,.2,arms=False); return v+(w-v)*ease(q,6.5,7.)
    tg='cam' if far<.5 else (bx,6.2,1.5)
    S.act('mimi',at(ml,-.48,0),look=None if far<.5 else tg); S.act('leo',at(ll,.50,-.02),look=None if far<.5 else tg)
    bus_at(S,(bx,6.2,0),H,hop=hopz(b,.55),roll_wheel=bx/.42,mo=.8); 
    for i in range(3): S.fx.burst('note',b,4.6+i,(-.9+.9*i,.2,1.7),n=2,spd=.8,g=.4,life=2.4,size=.10,seed=i)
@shot(8,12)
def s03(S,b):
    # two big hops, skid-turn on "bus"
    u=np.clip((b-8)/2,0,1); x=mix(-7.2,0.,u); turn=ease(b,9.72,10.25); z=hopz(b,1.35)*(b<10); yw=mix(H,.12,turn)+.10*math.sin((b-10)*pi)*(b>10); y=mix(6.2,5.2,ease(b,9,10.1))
    S.camk([(8,(2.9,.2,.45),(-2.6,6,2.0),24),(10,(1.5,.1,.42),(-.1,5,1.75),24),(12,(.6,-.6,.75),(0,5,1.7),26)],bump=.10,shake=.02)
    bus_at(S,(x,y,0),yw,hop=z,roll_wheel=x/.42,sq=(.10*math.cos(pi*2*(b-8.5)) if b<10 else -.16*math.exp(-(b-10)*3)*math.cos((b-10)*9)+.03*math.cos(2*pi*b)*-1),mo=.9 if b<10.8 else .6,wide=.5*(b<10.5),roll=.10*side(b)*(b>10.4))
    for q in(9,10): dust(S,q,(mix(-7.2,0,(q-8)/2)-.9,y-1.,0),12,2.0,q); dust(S,q,(mix(-7.2,0,(q-8)/2)+1.,y-1.2,0),12,2.0,q+9)
    confetti(S,10,(-1.6,3.6,1.),90,7.,3); confetti(S,10,(1.6,3.6,1.),90,7.,4); stars(S,10,(0,3,2.6),16,4.5,5,.11)
    S.act('mimi',leap(G(1),-4.5,-2.0,2.2,11.,.9,.5)); S.act('leo',leap(G(1),4.5,2.0,2.2,11.4,.9,.5))
@shot(12,16)
def s04(S,b):
    S.camk([(12,(-.7,-4.3,1.15),(0,1,1.55),28),(16,(.2,-3.5,1.2),(0,1,1.55),28)],bump=.05)
    bus_at(S,(0,3.9,0),0.,roll=.07*side(b),yaw=.08*side(b/2)); S.act('mimi',at(lambda q:jump(beckon(q),q,13.9,.9,.3),-1.25,-.35,.10)); S.act('leo',at(lambda q:jump(beckon(q+.5),q,14.9,.9,.3),1.25,-.35,-.10))
    for i in range(4): S.fx.burst('note',b,12+i,((-1)**i*2.,1,1.6),n=3,spd=1.4,g=.3,life=2.6,size=.13,seed=i+20)
@shot(16,18)
def s05(S,b):
    S.camk([(16,(.0,-2.25,1.35),(0,1.7,1.52),23),(18,(.0,-1.85,1.35),(0,1.7,1.52),23)],bump=.16)
    bus_at(S,(0,3.9,0)); beepfx(S,[16]); W(S,'BEEP!',16,18,x=.0,y=-.80,size=.34,cols=YEL,rot=.04)
    S.act('mimi',lambda q:(A(wave(groove(q,1),q,'r'),cx=.25),(-.0,0,0),0.),seat=1); S.act('leo',lambda q:(A(honk(q,[16,18]),cx=.1),(0,0,0),0.),seat=0)
@shot(18,20)
def s06(S,b):
    S.camk([(18,(-2.0,-2.1,2.2),(.05,1.9,1.58),28),(20,(-1.6,-1.7,2.1),(.05,1.9,1.58),29)],bump=.16,roll=.05)
    bus_at(S,(0,3.9,0)); beepfx(S,[18]); W(S,'BEEP!',18,20,x=.0,y=-.82,size=.34,cols=PNK,rot=-.04); [stars(S,18,ap(S.bus.Mb,[x,-1.9,3.05]),8,3.6,6+i,.09) for i,x in enumerate((-.95,.95))]
    S.act('mimi',lambda q:(A(hooray(q,18.),cx=.1),(0,0,0),-.2),seat=1); S.act('leo',lambda q:(A(honk(q,[18]),cx=.1),(0,0,0),-.1),seat=0)
def driveM(S,b,x,face=H): return T(x,6.2,0)@Rz(face)
@shot(20,24)
def s07(S,b):
    x=-16+(b-20)*2.3; M_=driveM(S,b,x); a=lambda p:ap(M_,p)
    S.camk([(20,a((-1.5,-4.7,2.15)),a((.05,-.9,1.88)),36),(21.7,a((-.9,-4.4,2.2)),a((.05,-.9,1.9)),36),(24,a((.9,-4.0,2.3)),a((.1,-.9,1.95)),36)],bump=.05,shake=.02)
    bus_at(S,(x,6.2,0),H,roll_wheel=x/.42,steer=.12*math.sin(b*pi/2)); S.act('leo',lambda q:(honk(q,[20,21,22]),(0,0,0),0.),seat=0); S.act('mimi',lambda q:(jump(clap(groove(q,0),q,[20,21]),q,21.8,.8,.12) if q<23.2 else hug(groove(q,1),0),(0,0,0),.1),seat=1)
    beepfx(S,[22]); W(S,'HONK!',21.95,23.9,x=-.02,y=-.80,size=.32,cols=BLU,rot=.04); S.fx.burst('bub',b,22,a((.7,-1.9,3.)),n=9,spd=2.2,dir=M_[:3,:3]@np.array([0,-1,.5]),cone=.8,g=.5,life=3.5,size=.13,seed=3)
@shot(24,28)
def s08(S,b):
    x=-8+(b-24)*2.6; S.camk([(24,(x+3.0,-1.2,1.0),(x-.2,6.2,1.62),28),(28,(x-.6,.2,2.1),(x-.1,6.2,1.75),29)],shake=.02)
    bus_at(S,(x,6.2,0),H,roll_wheel=x/.42,hop=abs(math.sin(pi*b))*.14); S.act('mimi',lambda q:(wave(groove(q,1),q,'l'),(0,0,0),-H),seat=2); S.act('leo',lambda q:(wave(groove(q,1),q,'r'),(0,0,0),-H),seat=0)
    for i,n in enumerate(('chick1','duck1','duck2')): S.act(n,lambda q,i=i:(A(run(q+i*.3,2.,.7),lz=.8+.3*math.sin(q*12),rz=.8-.3*math.sin(q*12),z=.10*abs(math.sin(2*pi*q+i))),(x-3.6-.95*i+(q-b)*2.6,5.4+.5*(i%2),0),H),sc=.8 if i==0 else 1.15,look=None)
    for i in range(6): dust(S,24+i*.66,(-8+(i*.66)*2.6-1.9,5.4,0),4,.9,i)
@shot(28,32)
def s09(S,b):
    x=3+(b-28)*1.6; M_=driveM(S,b,x); a=lambda p:ap(M_,p); an=ease(b,30.9,31.5)
    S.camk([(28,a((-2.6,-6.6,.75)),a((.1,-1,1.75)),27),(30,a((-1.6,-6.2,.7)),a((.1,-1,1.95)),27),(32,a((-.4,-5.5,.7)),a((0,-1,1.75)),27)],bump=.04,shake=.02)
    S.sunp=((-62,2.,mix(3,17.5,ease(b,27.6,29.8))),9,H); S.sune=(.55,0.)
    lg=float(ss(29.95,30.05,b)*(1-ss(30.95,31.1,b)))
    bus_at(S,(x,6.2,0),H,cues=[],roll_wheel=x/.42,horn=lg*(.8+.2*math.sin(b*60)),mo=max(.5,lg),sq=.16*lg-.20*an+.02*math.sin(b*50)*lg,z=.15*lg-.06*an,wide=.5*lg,hp=lg if False else 0,roll=.03*math.sin(b*45)*lg+.03*side(b)); 
    for q in(30,30.3,30.6): beepfx(S,[q],True,.36)
    crouch=lambda q:A(P(HB,lx=.6,ly=.4,lz=.1,rx=.6,ry=.4,rz=.1),hz=-.16*ease(q,30.9,31.5),cx=.2*ease(q,30.9,31.5),mo=.5)
    S.act('leo',lambda q:(honk(q,[30]) if q<30.9 else crouch(q),(0,0,0),0.),seat=0); S.act('mimi',lambda q:(groove(q,1) if q<30.9 else crouch(q),(0,0,0),0.),seat=1)
# =============================================================== CHORUS 1
@shot(32,36)
def s10(S,b):
    S.camk([(32,(0,-3.0,.42),(0,0,1.42),22),(36,(.0,-3.9,.60),(0,0,1.45),24)],bump=.10); S.sunp=((13,40,19),9,-.2)
    for i,x in enumerate((-1.9,1.9)): confetti(S,32,(x,.9,.3),150,8.5,10+i,4.)
    stars(S,32,(0,.3,1.2),16,5.,7,.10); dust(S,32,(-.62,0,0),10,1.3); dust(S,32,(.62,0,0),10,1.3,2)
    S.act('mimi',at(lambda q:jump(roll(q),q,31.1,.9,.6),-.64,0,.05)); S.act('leo',at(m(lambda q:jump(roll(q),q,31.1,.9,.6)),.64,0,-.05)); bus_at(S,(0,5.0,0),0.,cues=[],yaw=.16*side(b/2),roll=.06*side(b))
@shot(36,40)
def s11(S,b):
    x=-6+(b-36)*2.2+ease(b,37.7,39)*2.2; M_=driveM(S,b,x); a=lambda p:ap(M_,p); w=ease(b,37.6,38.05)*(1-ease(b,39.0,39.5)); 
    S.camk([(36,a((-4.2,-3.2,1.5)),a((0,-.3,1.75)),28),(38,a((-4.0,-4.0,.7)),a((0,-.5,1.8)),26),(40,a((-3.4,-5.0,.6)),a((0,-.6,2.0)),26)],bump=.06,shake=.02)
    bus_at(S,(x,6.2,0),H,cues=[38],roll_wheel=x/.42*1.4,pitch=-.17*w,hop=.34*w,mo=.85); S.act('mimi',lambda q:(roll(q) if q<37.6 else jump(groove(q,1),q,37.9,1.,.1),(0,0,0),-.75),seat=1); S.act('leo',lambda q:(roll(q+.5) if q<37.6 else jump(groove(q,1),q,37.9,1.,.1),(0,0,0),-.6),seat=0)
    stars(S,38,a((0,-1.8,2.2)),18,5.,9,.12); confetti(S,38,a((0,.2,3.0)),110,6.,12); W(S,'GO!',37.9,39.8,x=.55,y=.60,size=.46,cols=GRN,rot=-.10)
    for i in range(8): dust(S,36+i*.5,(-6+i*1.1+(1.6 if i>3 else 0)-1.7,5.2,0),4,1.,i)
@shot(40,44)
def s12(S,b):
    S.camk([(40,(1.5,-3.3,1.0),(.0,0,1.0),32),(44,(-1.3,-3.2,1.1),(0,0,1.02),32)],bump=.04)
    S.act('mimi',at(wiggle,-.72,0,.0)); S.act('leo',at(m(wiggle),.72,0,0.)); bus_at(S,(.0,5.2,0),0.,yaw=.20*math.sin(2*pi*b),roll=.09*math.sin(2*pi*b))
    for i in range(8): S.fx.burst('heart' if i%2 else 'note',b,40+i*.5,((-1)**i*1.1,.4,.9),n=2,spd=1.6,g=.6,life=2.2,size=.10,seed=i)
@shot(44,48)
def s13(S,b):
    S.camk([(44,(-1.5,-2.9,.65),(.0,0,1.02),28),(48,(-.9,-3.0,.60),(.0,0,1.02),28)],bump=.05,roll=.05*side(b/2) if False else .0)
    S.act('mimi',at(tofro,-.68,-.10,-.35)); S.act('leo',at(lambda q:tofro(q+1),.68,.10,-.35)); bus_at(S,(3.4,5.4,0),-.5,pitch=.07*side(b))
@shot(48,52)
def s14(S,b):
    i=int(np.clip(b-48,0,3)); S.camk([[(48,(1.9,-1.35,1.05),(0,1.75,1.55),25),(49,(1.7,-1.1,1.05),(0,1.75,1.55),25)],[(49,(-1.9,-1.35,1.05),(0,1.75,1.55),25),(50,(-1.7,-1.1,1.05),(0,1.75,1.55),25)]][i%2] if i<2 else [(50,(0,-1.4,.8),(0,1.75,1.75),23),(52,(0,-1.9,.8),(0,1.75,1.85),23)],bump=.12)
    bus_at(S,(0,3.9,0),yaw=[-.10,.10,0,0][i]); beepfx(S,[48,49,50]); k=[48,49,50]
    S.act('duck1',lambda q:(jump(groove(q,1),q,k[min(int(np.clip(q-48,0,2)),2)]-.02,.8,.32),(0,0,0),0.),seat=(0,-1.55,1.33),sing=1.2)
    W(S,'BEEP',48,49,x=-.50,y=.66,size=.36,cols=YEL,rot=.08); W(S,'BITTY',49,50,x=.50,y=.66,size=.34,cols=GRN,rot=-.08); W(S,'BEEP!',50,52,x=0,y=-.86,size=.32,cols=PNK); stars(S,50,ap(S.bus.Mb,[0,-2.2,1.5]),16,4.5,2,.10)
@shot(52,55.3)
def s15(S,b):
    S.camk([(52,(-1.7,-1.9,2.75),(.05,2.5,2.72),30),(55.3,(1.2,-1.6,2.6),(0,2.5,2.80),30)],bump=.10)
    bus_at(S,(0,3.9,0)); beepfx(S,[52,53,54])
    S.act('mimi',lambda q:(toot(q,[52,53,54]),(0,0,0),0.),seat=1); S.act('leo',lambda q:(mir(toot(q,[52,53,54])),(0,0,0),0.),seat=0)
    for n,q0,sd in(('chick1',52,1),('chick2',53,-1),('duck3',54,0)):
        if b>q0-.02:
            def f(q,q0=q0,sd=sd): u=np.clip(q-q0,0,3); z=2.9*u-1.25*u*u; return A(P(HB,lx=1.,lz=.5+.6*math.sin(q*13),rx=1.,rz=.5+.6*math.sin(q*13),mo=.9,wide=.8),spin=.5*math.sin(q*3+sd)),(sd*(.80+.40*u),-1.75-.75*u,2.95+z*.75-(.35 if sd==0 else 0)),sd*.2
            S.act(n,lambda q,f=f:f(q),seat=(0,0,0),sc=float(np.clip((b-q0)*4,.05,1))*(.8 if n[0]=='c' else 1.))
        S.fx.burst('bub',b,q0,ap(S.bus.Mb,[sd*.8,-1.8,3.05]),n=12,spd=2.4,dir=(sd*.3,-1,.7),cone=.9,g=.6,life=3.2,size=.14,seed=q0)
    W(S,'TOOT!',52,53,x=-.62,y=.70,size=.26,cols=BLU,rot=.12); W(S,'TOOT!',53,54,x=.62,y=.70,size=.26,cols=RED,rot=-.12); W(S,'TOOT!',54,55.3,x=0,y=-.72,size=.38,cols=PUR)
ROW5=[('cow',-2.2,.55),('mimi',-.75,-.1),('leo',.75,-.1),('horse',2.2,.55),('sheep',0,1.05)]
@shot(55.3,60)
def s16(S,b):
    S.camk([(55.3,(-.5,-4.9,.42),(0,0,1.25),25),(60,(.5,-4.3,.36),(0,0,1.35),25)],bump=.06); S.sunp=((15,40,19),9,-.2)
    for i,(n,x,y) in enumerate(ROW5):
        mv=lambda q,i=i:jump(jump(groove(q,[0,1,1,3,5][i]),q,57.,1.,.62) if q<58.5 else groove(q,1),q,58.9,1.1,.75)
        S.act(n,at(mv,x,y) if n in KIDS else leap(mv,x*2.6 if x else 0,x,y,56.6,.9,.6,y0=y+(2.5 if x==0 else 0)) if b<56.6 else at(mv,x,y)); 
        for q in(58,60): dust(S,q,(x,y-.1,0),7,1.,i)
    bus_at(S,(-.4,6.6,0),0.,hop=max(0,math.sin(pi*np.clip(b-57.1,0,1)))*.7+max(0,math.sin(pi*np.clip(b-59,0,1)))*.7); W(S,'JUMP!',57,59,x=0,y=.70,size=.40,cols=PNK); confetti(S,57,(0,1,.4),110,8,21)
@shot(60,64)
def s17(S,b):
    S.camk([(60,(-1.7,-3.0,.32),(-1.0,0,.86),25),(64,(1.7,-3.0,.32),(1.0,0,.86),25)],bump=.05,shake=.008)
    for i,(n,x) in enumerate((('cow',-1.95),('mimi',-.98),('sheep',0),('leo',.98),('horse',1.95))):
        S.act(n,at(lambda q,i=i:stomp(jump(groove(q,0,.4),q,58.9,1.1,.75),q,[61,62,63,64] if i%2 else [61,62,63,64]),x,0)); S.fx.prop(f'puddle#{i}',T(x,-.02,.012)@Sc(.46))
        for j,q in enumerate((60,61,62,63)): splash(S,q,(x+(.1 if (j%2) else -.1),-.05,.03),15,.62,i*7+j,.0)
@shot(64,72)
def s18(S,b):
    S.camk([(64,(-2.2,-2.9,1.15),(-1.75,0,1.0),29),(67.4,(1.9,-2.6,1.1),(2.2,0,1.0),30),(68.4,(1.2,-3.4,1.15),(1.2,0,1.0),28),(70.4,(0,-5.3,1.35),(0,0,1.05),28),(72,(0,-5.0,1.3),(0,0,1.05),28)],bump=.03)
    r=lambda k:lambda q:(roll(q+k*.5) if q<66.8 else hug(sway(groove(q,1,.6),q/2,1.1),ease(q,66.8,67.4)))
    for i,(n,x) in enumerate((('cow',-2.55),('mimi',-1.28),('sheep',0.),('leo',1.28),('horse',2.55))): S.act(n,at(r(i),x,.0 if i%2 else .15))
    for i,(n,x) in enumerate((('duck1',-1.9),('hen1',-.62),('chick1',.62),('duck2',1.92))): S.act(n,at(lambda q,i=i:hop(q+i*.5) if q<67 else waddle(q),x,-.75),sc=.85 if n[0]=='c' else 1.)
    bus_at(S,(0,5.6,0),0.); 
    for i in range(5): S.fx.burst('heart',b,67+i*.9,((i-2)*1.2,.2,1.5),n=4,spd=1.4,g=.5,life=2.6,size=.12,seed=i,cols=PNK+RED)
@shot(72,74)
def s19(S,b):
    S.camk([(72,(.6,-2.7,1.1),(0,0,1.04),30),(74,(-.4,-2.5,1.1),(0,0,1.04),30)],bump=.10); f=lambda q:clap(groove(q,0),q,[72,73],0.)
    S.act('mimi',at(f,-.55,0,.12)); S.act('leo',at(m(f),.55,0,-.12)); S.act('cow',at(f,-1.7,1.5,.1)); S.act('sheep',at(f,1.7,1.5,-.1)); S.act('horse',at(f,0,1.9))
    for q in(72,73):
        for x in(-.5,.5): stars(S,q,(x,-.45,.62),7,2.4,q+int(x*4),.05); 
        for x in(-.52,.52): S.fx.rays(b,q,(x,-.45,.62),n=9,r0=.14,L=.20,fan=(-pi*1.18,pi*.18))
    W(S,'CLAP!',72,73,x=-.0,y=.74,size=.30,cols=YEL,rot=.05); W(S,'CLAP!',73,74,x=0,y=.74,size=.34,cols=PNK,rot=-.05)
@shot(74,76)
def s20(S,b):
    S.camk([(74,(-.8,-2.75,.30),(0,0,.98),24),(76,(.6,-2.65,.28),(0,0,.98),24)],bump=.09); f=lambda q:stomp(groove(q,3,.3),q,[74,75,76])
    for i,(n,x,y) in enumerate((('leo',-.42,-.1),('mimi',.48,-.05),('cow',-1.5,.7),('horse',1.5,.7))): S.act(n,at(f if i%2==0 else m(f),x,y)); [dust(S,q,(x+(.1 if j==0 else -.1),y-.1,0),8,1.,i+j) for j,q in enumerate((74,75))]
    W(S,'STOMP!',74,76,x=.0,y=.72,size=.32,cols=GRN)
@shot(76,80)
def s21(S,b):
    S.camk([(76,(-3.4,-3.6,.65),(0,.3,1.05),26),(80,(-1.8,-4.4,1.6),(0,.3,1.0),26)],bump=.05); f=lambda q:stomp(clap(groove(q,0),q,[76],0.),q,[77,78,79,80])
    for i,(n,x,y) in enumerate(ROW5): S.act(n,at(f if i%2==0 else m(f),x,y,-.25)); [dust(S,q,(x,y-.1,0),5,.9,i) for q in(77,78,79)]
    bus_at(S,(2.6,5.4,0),-.35,hop=.25*max(0,math.sin(pi*b))**2); [stars(S,76,(x,y-.5,1.0),5,2.6,i,.06) for i,(n,x,y) in enumerate(ROW5)]
YARD=np.array([-9.6,10.9])
@shot(80,88)
def s22(S,b):
    y=YARD; sq=ease(b,86.2,86.7)
    S.camk([(80,(-9.9,7.0,.7),(-9.7,11,1.2),25),(83,(-8.6,5.4,1.6),(-9.7,11.3,1.4),24),(86.4,(-6.9,3.4,4.4),(-9.8,11.5,1.5),24),(88,(-7.1,3.5,4.2),(-9.8,11.5,1.6),24)],bump=.02)
    L=[('mimi',-.7,-.5,1),('leo',.7,-.5,4),('cow',-2.1,.3,5),('horse',2.1,.3,3),('sheep',0,1.0,1)]
    for i,(n,x,yy,k) in enumerate(L): S.act(n,at((lambda q,k=k:jump(jump(groove(q,k),q,81.9,1.,.5),q,84.9,1.,.5)),y[0]+x,y[1]+yy))
    for i,(n,x,yy) in enumerate((('hen1',-3.3,-.6),('hen2',3.3,-.7),('chick1',-1.4,-1.4),('chick2',1.4,-1.4),('duck2',0,-1.6))): S.act(n,at(lambda q,i=i:flap(q+i*.5) if i<2 else hop(q+i*.5),y[0]+x,y[1]+yy),sc=.8 if n[0]=='c' else 1.)
    bus_at(S,(y[0]+5.4,y[1]-.2,0),-.55); S.fx.rain('conf',b,(-9.6,10.5,.0),(9,5,5.5),n=260,v=1.0); [confetti(S,q,(y[0]+x,y[1]+1.4,.4),60,7,q+int(x)) for q in(82,85) for x in(-3.5,3.5)]
    if b>86.3: # squeaky surprise right in the lens
        v=P(HB,mo=.85,wide=1.,br=1.,lz=.7,rz=.7,sq=.12*math.sin((b-86.8)*22)*math.exp(-abs(b-86.9)*2),ny=.12*math.sin(b*9)); S.camchar('duck1',v,.17,-.66+.42*eb((b-86.4)/.5)-.45*ease(b,87.55,88),1.05,.62); W(S,'SQUEAK!',86.75,88,x=-.45,y=-.55,size=.24,cols=YEL,rot=.08)
def eb(x):
    x=float(np.clip(x,0,1)); return 1+2.9*(x-1)**3+1.9*(x-1)**2
# =============================================================== COW
CX=-17.
@shot(88,92)
def s23(S,b):
    i=int(np.clip(b-88,0,2)); K=[((.9,-3.4,1.0),(0,0,1.0),32),((-.8,-2.5,1.05),(0,0,1.1),34),((0,-1.75,1.12),(0,-.1,1.16),30)][i]; o=np.array([CX,0,0]); e=(b-88-i); S.camk([(0,o+K[0],o+K[1],K[2]),],bump=.12)
    up=eb((b-87.75)/.4)
    f=lambda q:(BL(A(P(HB,lx=.8,ly=.3,lz=.45,rx=.8,ry=.3,rz=.45,mo=.1,mw=.24,mr=.7),nx=-.18*pulse(q,[88,89,90],.8),sq=.10*pulse(q,[88,89,90],.7),br=.6*pulse(q,[88,89,90],.8),z=.10*pulse(q,[88,89,90],.8)),0),(CX,0,-1.15*(1-eb((q-87.75)/.4))),0.)
    S.act('cow',f); S.fx.prop('crate',T(CX,-.72,0)@Sc(1.05)); [W(S,'MOO!',88+j,89+j if j<2 else 92,x=[-.52,.50,0][j],y=[.60,.62,-.80][j],size=[.30,.36,.42][j],cols=[YEL,PNK,BLU][j],rot=[.1,-.1,0][j]) for j in range(3)]
    [stars(S,88+j,(CX,-.1,1.2),8,3.,j,.07) for j in range(3)]; dust(S,88,(CX-.5,-.7,.5),7); dust(S,88,(CX+.5,-.7,.5),7,1,2)
@shot(92,96)
def s24(S,b):
    S.camk([(92,(CX,-3.7,1.05),(CX,0,1.05),32),(96,(CX,-3.1,1.05),(CX,0,1.08),32)],bump=.03); d=1 if b<94 else -1
    cx=CX+(mix(3.4,-.2,ease(b,92,93.8)) if b<94 else mix(-.2,-3.4,ease(b,94.2,96)))
    f=lambda s:lambda q:(lambda e:SET(P(HB,mo=.2,mr=.6,wide=.7,br=.9),nz=e*.65,cz=e*.35,lean=e*.07,lx=.80,ly=.5,lz=.35+.1*s,rx=.80,ry=.5,rz=.35-.1*s,hz=-.03*(.5+.5*math.cos(2*pi*q)),ny=.12*s*e))(-math.cos(pi*np.clip(q-93.4,0,1)))
    S.act('mimi',at(f(1),CX-.62,-.9),look=None); S.act('leo',at(f(-1),CX+.62,-.9),look=None)
    S.act('cow',lambda q:(A(run(q,1.,.8),lx=.4,rx=.4,lz=.9,rz=.9,ly=.3,ry=.3,lean=0.,z=.05*abs(math.sin(2*pi*q)),hp=1. if 93.5<q<94.4 else 0),(CX+(mix(3.4,-.2,ease(q,92,93.8)) if q<94 else mix(-.2,-3.4,ease(q,94.2,96))),.75,0),mix(-H*.8,0,ease(q,93.3,93.8)) if q<94 else mix(0,-H*.8,ease(q,94,94.4))),look=None if not 93.5<b<94.4 else 'cam')
    [W(S,'?',92.2+i*.5,96,x=[-.62,.62,0][i],y=[.62,.62,.78][i],size=.30,cols=[PNK,BLU,YEL][i],rot=[.15,-.15,0][i]) for i in range(3)]
@shot(96,102)
def s25(S,b):
    S.camk([(96,(CX+.7,-2.9,.95),(CX,0,1.0),33),(98,(CX+.2,-2.1,1.15),(CX,0,1.18),33),(100,(CX-.3,-1.95,1.2),(CX,0,1.22),33),(102,(CX,-3.2,1.1),(CX,0,1.08),32)],bump=.05)
    def f(q): v=groove(q,[2,2][0],.9) if q>99.7 else P(HB,lx=.20,ly=.1,lz=-.5,rx=.72,ry=.35,rz=.55,mo=.2,hp=0.); t=pulse(q,[98,99],.9,.25); v=A(v,ny=.30*t*(1 if q<98.7 else -1),nz=.30*t*(1 if q<98.7 else -1),nx=-.15*t,hx=.05*side(q),z=.10*pulse(q,[98,99],.5)); return spin(v,q,95.6,97.,1,False),(CX,0,0),0.
    S.act('cow',f); [stars(S,q,(CX+x,-.1,1.55),10,2.6,int(q*2+x*3),.07,cols=YEL+['#ffffff']) for q in(97,98,99) for x in(-.2,.25)]
    if b>99.2: S.act('mimi',leap(G(1),CX-3.4,CX-1.02,-.15,100.2,.9,.45,y0=1.0)); S.act('leo',leap(G(1),CX+3.4,CX+1.02,-.15,100.7,.9,.45,y0=1.0))
@shot(102,108)
def s26(S,b):
    S.camk([(102,(CX,-2.7,.75),(CX,0,1.2),28),(104,(CX,-3.1,1.0),(CX,0,1.12),30),(108,(CX,-2.7,1.1),(CX,0,1.1),30)],bump=.06)
    g=lambda q:ease(q,101.8,102.6)*(1-ease(q,103.3,103.9)); S.act('cow',at(lambda q:A(horns(q,.7) if q>103.9 else P(HB,lx=.9,ly=.2,lz=.3+.5*g(q),rx=.9,ry=.2,rz=.3+.5*g(q)),sq=.20*g(q)+.10*pulse(q,[104,106],.7),nx=-.30*g(q)-.15*pulse(q,[104,106],.7),z=.12*pulse(q,[104,106],.6),lean=.03*math.sin(q*30)*g(q)),CX,.05))
    S.act('mimi',at(lambda q:A(horns(q),z=.16*pulse(q,[105],.6),nx=-.15*pulse(q,[105],.7)),CX-.98,-.1,.08)); S.act('leo',at(lambda q:A(mir(horns(q)),z=.16*pulse(q,[104,106],.6),nx=-.15*pulse(q,[104,106],.7)),CX+.98,-.1,-.08))
    W(S,'MOOOOO!',102,103.9,x=0,y=.78,size=.30,cols=BLU); [W(S,'MOO!',q,q+(1 if q<106 else 1.9),x=x,y=.74,size=.27,cols=c,rot=r) for q,x,c,r in((104,.56,GRN,-.1),(105,-.56,PNK,.1),(106,0,YEL,0))]; [S.fx.burst('note',b,102+i*.4,(CX+(-1)**i*.52,.75,1.45),n=3,spd=1.6,g=.3,life=2.4,size=.11,seed=i) for i in range(5)]
@shot(108,112)
def s27(S,b):
    S.camk([(108,(CX+1.1,-2.3,.62),(CX-.1,0,1.12),27),(112,(CX-.6,-2.4,.7),(CX,0,1.14),27)],bump=.05)
    S.act('cow',at(lambda q:SET(sway(groove(q,2,.8),q/2,1.),rx=.02,ry=.66,rz=.12,lx=.62,ly=.45,lz=-.12+.16*math.sin(pi*q/2),ny=.14*side(q/2),nx=-.05),CX,-.1)); S.fx.prop('mic',S.handM('cow',1)@T(.0,-.02,.05)@Rx(-.5))
    S.act('mimi',at(G(1),CX-1.15,.75)); S.act('leo',at(m(G(1)),CX+1.15,.75)); S.act('sheep',at(G(5),CX,1.05) if False else at(G(5),CX-2.3,1.0)); S.act('horse',at(G(3),CX+2.3,1.0)); [S.fx.burst('note',b,108+i*.6,(CX+(-1)**i*.5,-.1,1.3),n=3,spd=1.7,g=.5,life=2.6,size=.12,seed=i+5) for i in range(7)]
@shot(112,116)
def s28(S,b):
    x0=CX-4+(b-112)*1.35; S.camk([(112,(x0+1.8,-5.6,.9),(x0-.5,-1.2,.95),28),(116,(x0-.6,-5.2,1.0),(x0-1.0,-1.2,.95),28)],bump=.04)
    for i,n in enumerate(('cow','mimi','leo','sheep','horse','duck1','chick1')):
        S.act(n,lambda q,i=i:(A(groove(q,1 if i%2==0 else 0),fly=-.13*math.sin(pi*q+pi*0),fry=.13*math.sin(pi*q),flz=.10*max(math.cos(pi*q),0),frz=.10*max(-math.cos(pi*q),0),z=.05*abs(math.sin(pi*q))),(x0+.6-i*.98+(q-b)*1.35,-1.2,0),H*.62),look='cam',sc=1.2 if i==5 else 1.)
    [S.fx.burst('note',b,112+i*.5,(x0-1.5*(i%3),-1,1.6),n=2,spd=1.3,g=.5,life=2.4,size=.12,seed=i+30) for i in range(8)]
@shot(116,120)
def s29(S,b):
    S.camk([(116,(CX+2.6,-4.4,2.6),(CX,0,.9),28),(119.2,(CX-.6,-3.6,.6),(CX,0,1.15),26),(120,(CX-.6,-3.5,.6),(CX,0,1.15),26)],bump=.05)
    for i,(n,x,y) in enumerate((('cow',0,-.3),('mimi',-1.15,-.05),('leo',1.15,-.05),('sheep',-2.2,.6),('horse',2.2,.6))): S.act(n,at((lambda q,i=i:jump(groove(q,[5,4,2,1,3][i]),q,118.9,1.,.4)),CX+x,y))
@shot(120,122)
def s30(S,b):
    u=eb((b-120)/.7); S.camk([(0,(CX+.25,mix(-4.6,-1.75,u),mix(1.,1.18,u)),(CX,0,1.17),30)],bump=.05,roll=.06*(1-u))
    S.act('cow',at(lambda q:SET(sway(P(HB,mo=.6),q,.7),lx=.80,ly=.25,lz=.50,rx=.2,ry=.1,rz=-.52,nz=.12*side(q)),CX,0),look=None); S.onhead('cow','shades',(0,-.385-.0,mix(.65,.055,eb((b-119.9)/.45))),1.02); stars(S,120.2,(CX,-.4,1.3),16,3.6,4,.07); W(S,'GO!',120,122,x=.60,y=.55,size=.42,cols=GRN,rot=-.1)
@shot(122,124)
def s31(S,b):
    S.camk([(122,(CX,-3.7,.4),(CX,0,1.72),22),(124,(CX,-4.3,.4),(CX,0,1.62),22)],bump=.08)
    for i,(n,x,y) in enumerate((('cow',0,-.2),('mimi',-1.15,-.05),('leo',1.15,-.05),('sheep',-2.2,.6),('horse',2.2,.6))): S.act(n,at((lambda q,i=i:jump(groove(q,1),q,122.,1.3,.75)),CX+x,y))
    S.onhead('cow','shades',(0,-.385,.055),1.02); confetti(S,122,(CX-1.6,.6,.3),110,8,1); confetti(S,122,(CX+1.6,.6,.3),110,8,2); W(S,'GO!',122,124,x=0,y=.82,size=.38,cols=YEL)
# =============================================================== CHICKEN BREAK
@shot(124,128)
def s32(S,b):
    y=YARD; S.camk([(124,(y[0]-1.1,y[1]-2.2,.42),(y[0],y[1],.50),30),(128,(y[0]+1.0,y[1]-1.9,.46),(y[0],y[1],.50),30)],bump=.05)
    for i,(n,x,yy) in enumerate((('hen1',-.42,0),('hen2',.42,0),('chick1',-1.05,.25),('chick2',1.05,.25))): S.act(n,at((lambda q,i=i:spin(jump(flap(q,2. if q%4>2 else 1.),q,125.95,.9,.28),q,126.,126.9,1,False)),y[0]+x,y[1]+yy),sc=.85 if i>1 else 1.1)
    [S.fx.burst('puff',b,124+i,(y[0]+(-1)**i*.5,y[1],.5),n=5,spd=1.4,g=-.4,k=3,life=1.8,size=.04,seed=i) for i in range(4)]
@shot(128,132.1)
def s33(S,b):
    y=YARD; an=mix(-.75,.65,(b-128)/4.1); S.camk([(0,(y[0]+4.6*math.sin(an),y[1]-4.6*math.cos(an),1.0),(y[0],y[1],.88),27)],bump=.05)
    for i,(n,x,yy) in enumerate((('mimi',-.95,.35),('leo',.95,.35),('cow',-2.15,.8),('hen1',-.35,-.5),('hen2',.38,-.5),('chick1',-1.5,-.4),('chick2',1.5,-.4),('horse',2.15,.8))): S.act(n,at((lambda q,i=i:jump(flap(q,2. if (int(q)//2)%2 else 1.),q,129.95,.9,.3)),y[0]+x,y[1]+yy,an*.8),sc=.85 if n[:2]=='ch' else 1.1 if n[0]=='h' and n[1]=='e' else 1.)
    bus_at(S,(y[0]+5.4,y[1]+.8,0),-.5)
def count(S,b,q,n,col,x=.55,size=.95): W(S,str(n),q-.12,q+2,x=x,y=.10,size=size,cols=[col])
@shot(132.1,133.15)
def s34(S,b): S.camk([(0,(-.55,-2.2,1.1),(.42,0,1.1),32)],bump=.08); S.act('leo',at(lambda q:jump(point(groove(q,0,.6),q,'r',.75),q,132.3,.55,.15,arms=False),-.12,0)); count(S,b,132.5,1,'#ff4f93'); bus_at(S,(-5,6,0),.3)
@shot(133.15,134.0)
def s35(S,b):
    S.camk([(0,(.45,-2.0,.6),(.18,0,.56),30)],bump=.08); [S.act(n,at(lambda q:jump(flap(q),q,133.3,.55,.15),-.62+.70*i,0),sc=1.05) for i,n in enumerate(('hen1','hen2'))]; count(S,b,133.5,2,'#22b8cf',.74)
@shot(134.0,134.7)
def s36(S,b): S.camk([(0,(-.2,-2.5,.6),(.06,0,.54),28)],bump=.08); [S.act(n,at(lambda q:jump(groove(q,1),q,134.1,.5,.15),-1.05+.72*i,-.15*(i==1)),sc=1.0) for i,n in enumerate(('duck1','duck2','duck3'))]; count(S,b,134.3,3,'#ffb300',.78)
@shot(134.7,136)
def s37(S,b):
    S.camk([(134.7,(.6,-4.3,.9),(.42,0,1.05),27),(136,(.5,-3.8,.9),(.42,0,1.0),27)],bump=.08); an=lambda q:ease(q,135.4,135.85)
    for i,n in enumerate(('mimi','leo','cow','sheep')): S.act(n,at((lambda q:A(jump(P(HB,lx=.8,ly=.3,lz=.5,rx=.8,ry=.3,rz=.5),q,134.7,.6,.25),hz=-.15*an(q),cx=.2*an(q),sq=-.06*an(q),nx=-.15*an(q))),-1.62+.92*i,.1*(i%2)))
    count(S,b,135,4,'#7ed957',.74,.66); bus_at(S,(-3,6.4,0),.2)
from . import shots2
SH.sort(key=lambda q:q[0])
class _Mute:
    def __getattr__(s,k): return lambda *a,**q: None
def render_beat(S,b):
    f=SH[0][2]
    for a,c,g in SH:
        if a<=b+1e-6: f=g
    # look two frames either side (silently) so the bus gets the same symmetric 5-frame blend as the characters
    fx,S.fx=S.fx,_Mute(); S.dry=[]
    for k in(-2,-1,1,2): q=b+k/(FPS*B); S.begin(q); f(S,q)
    rec,S.dry,S.fx=S.dry,None,fx; S.busq=rec if len(rec)==4 else None
    S.begin(b); f(S,b); S.end(); return f.__name__
