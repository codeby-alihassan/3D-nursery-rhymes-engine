"""Choreography. Every move is a pure function of the beat, so accents always land on the drum grid."""
from .core import *
from .rig import P,REST,IX,FIELDS
from .timing import *
def A(v,**k):
    v=v.copy()
    for n,x in k.items(): v[IX[n]]+=x
    return v
def SET(v,**k):
    v=v.copy()
    for n,x in k.items(): v[IX[n]]=x
    return v
def BL(v,w,**k):
    """blend fields toward targets by w"""
    v=v.copy()
    for n,x in k.items(): i=IX[n]; v[i]+=(x-v[i])*w
    return v
_L=[IX[k] for k in 'lx ly lz lt flx fly flz flp'.split()]; _R=[IX[k] for k in 'rx ry rz rt frx fry frz frp'.split()]; _N=[IX[k] for k in 'spin lean hx hrz cy cz ny nz gx'.split()]
def mir(v): q=v.copy(); q[_L]=v[_R]; q[_R]=v[_L]; q[_N]*=-1; return q
def hit(x,tr=.42,ov=.15):
    if x<=-tr: return 0.
    if x<0: u=(x+tr)/tr; return u*u*(2.2-1.2*u)
    return 1+ov*math.sin(pi*min(x/.36,3))*math.exp(-x*4.2)
def seq(K,b,b0=0.,step=1.,loop=True,tr=.42):
    """key poses that arrive exactly on the beat with a small overshoot"""
    x=(b-b0)/step; i=math.floor(x); n=len(K); g=(lambda j:K[j%n]) if loop else (lambda j:K[max(0,min(n-1,j))]); h1=hit((x-i)*step,tr); h2=hit((x-i-1)*step,tr); return g(i-1)+(g(i)-g(i-1))*h1+(g(i+1)-g(i))*h2
def ease(b,a,c): return float(ss(a,c,b))
def pulse(b,bs,dur=.5,pre=.0):
    """1 at each cue, decaying over dur beats"""
    r=0.
    for q in np.atleast_1d(bs):
        x=b-q
        if -pre<x<0 and pre>0: r=max(r,1+x/pre)
        elif 0<=x<dur: r=max(r,(1-x/dur)**1.6)
    return r
def side(b,p=.6): s=math.cos(pi*b); return math.copysign(abs(s)**p,s)
def bob(v,b,a=1.):
    c=.5+.5*math.cos(2*pi*b); c=c**1.3; return A(v,hz=-.060*a*c,nx=.08*a*c,sq=-.025*a*c+.012*a,cx=.03*a*c)
def sway(v,b,a=1.):
    s=side(b); return A(v,hx=.060*a*s,hrz=.13*a*s,cy=-.10*a*s,ny=.13*a*s,cz=-.10*a*s,frp=.55*a*max(s,0),frz=.012*a*max(s,0),flp=.55*a*max(-s,0),flz=.012*a*max(-s,0),lean=.03*a*s)
HAPPY=dict(ms=1.,br=.35)
# --------- dances
def groove(b,k=0,a=1.):
    s=side(b); v=P(**HAPPY)
    if k==0: v=SET(v,lx=.48,ly=.50,lz=-.18+.30*s,rx=.48,ry=.50,rz=-.18-.30*s)
    elif k==1: v=SET(v,lx=.92+.10*s,ly=.22,lz=.62+.12*s,rx=.92-.10*s,ry=.22,rz=.62-.12*s,lt=.4*s,rt=-.4*s)
    elif k==2: v=seq([P(HB,rx=1.0,ry=.25,rz=.72,lx=.18,ly=.12,lz=-.52,nz=-.35,cz=-.2),P(HB,rx=-.25,ry=.75,rz=-.62,lx=.18,ly=.12,lz=-.52,nz=.25,cz=.25)],b)
    elif k==3: q=math.sin(4*pi*b); v=SET(v,lx=.80,ly=.35,lz=-.05+.10*q,rx=.80,ry=.35,rz=-.05-.10*q,cz=.16*q)
    elif k==4: v=seq([P(HB,lx=.95,ly=.2,lz=.45,rx=.2,ry=.75,rz=.05,cz=.3),P(HB,lx=.2,ly=.75,lz=.05,rx=.95,ry=.2,rz=.45,cz=-.3)],b)
    elif k==5: v=seq([P(HB,lx=.75,ly=.35,lz=.75,rx=.75,ry=.35,rz=.75),P(HB,lx=.5,ly=.55,lz=-.3,rx=.5,ry=.55,rz=-.3)],b)
    return bob(sway(v,b,a),b,a)
HB=P(**HAPPY)
def roll(b,a=1.,f=1.,dirn=1):
    ph=2*pi*b*f*dirn; v=P(HB,lx=-.20,ly=.72+.17*math.cos(ph),lz=.02+.22*math.sin(ph),rx=-.20,ry=.72-.17*math.cos(ph),rz=.02-.22*math.sin(ph),lt=.0,rt=.0); v=bob(sway(v,b/2,.9*a),b,a); return A(v,cx=.06,pitch=.03)
def wiggle(b,a=1.):
    q=math.sin(2*pi*b); q=math.copysign(abs(q)**.8,q); s=side(b/2); v=P(HB,lx=.92,ly=.20,lz=.55+.18*q,rx=.92,ry=.20,rz=.55-.18*q,lt=.4*q,rt=-.4*q); v=A(v,hx=.085*a*q,hrz=.26*a*q,cy=-.13*a*q,cz=-.12*a*q,ny=.10*a*q,lean=.05*s,spin=.10*s); v=A(v,hz=-.045); return bob(v,b*2,.45*a)
def tofro(b,a=1.):
    c=side(b,.8); v=P(HB,lx=.40,ly=.55*c+.15,lz=-.45+.2*abs(c),rx=.40,ry=.55*c+.15,rz=-.45+.2*abs(c)); v=A(v,pitch=.17*a*c,hy=.07*c*a,cx=.18*a*c,nx=-.12*c,flp=.45*max(c,0)*a,frp=.45*max(c,0)*a); return bob(v,b,.8*a)
def clap(v,b,cues,hi=0.):
    """overlay a clap whose palms meet exactly on each cue"""
    cues=np.atleast_1d(cues).astype(float); d=np.min(np.abs(cues-b)); lo,hi_=cues.min(),cues.max(); w=ease(b,lo-.55,lo-.25)*(1-ease(b,hi_+.35,hi_+.75)); s=1-math.exp(-(d/.17)**2); z=-.20+hi; return BL(v,w,lx=mix(-.15,.42,s),ly=.72-.06*s,lz=z+.05*s,rx=mix(-.15,.42,s),ry=.72-.06*s,rz=z+.05*s,cl=1.,lt=0,rt=0,hz=-.06*(1-s),ms=1.)
def stomp(v,b,cues,h=.20):
    for i,q in enumerate(np.atleast_1d(cues)):
        x=b-q; up=math.sin(pi*np.clip((x+.62)/.62,0,1))**.8 if -.62<x<0 else 0.; imp=math.exp(-x*5) if x>=0 else 0.; L='l' if i%2==0 else 'r'; sg=-1 if i%2==0 else 1
        v=A(v,**{f'f{L}z':h*up,f'f{L}y':.05*up,f'f{L}p':.35*up},lean=sg*.10*up,hx=sg*.05*up,ny=-sg*.10*up,hz=-.075*imp,sq=-.045*imp,nx=.12*imp)
        w=max(up,imp*.8); v=BL(v,.9*w,lx=.62,ly=.35,lz=.05-.45*imp+.2*up,rx=.62,ry=.35,rz=.05-.45*imp+.2*up)
    return v
def jump(v,b,b0,dur=1.,h=.42,star=1.,arms=True):
    """leave the ground at b0, land at b0+dur"""
    x=(b-b0)/dur
    if x<-.6 or b-b0-dur>1.: return v
    if x<0: a=ss(-.55,-.12,x)*(1-ss(-.12,0,x)*.6); v=A(v,hz=-.13*a,sq=-.09*a,cx=.22*a,nx=-.15*a); return BL(v,a if arms else 0,lx=.45,ly=-.35,lz=-.65,rx=.45,ry=-.35,rz=-.65)
    if x<=1:
        z=4*x*(1-x)*h; w=math.sin(pi*x)**.6; e=float(ss(0,.18,x)); v=A(v,z=z,sq=.10*math.cos(pi*x)*(.6 if x<.5 else -.2),flx=.13*w*star,frx=.13*w*star,flz=.07*w,frz=.07*w,flp=.5*w,frp=.5*w,nx=-.10*w,br=.3*w)
        if arms: v=BL(v,e,lx=.95,ly=.20,lz=.72,rx=.95,ry=.20,rz=.72)
        return SET(v,mo=max(v[IX['mo']],.9*w),wide=.5*w)
    y=b-b0-dur; i=math.exp(-y*4.5)*math.cos(y*5); v=A(v,hz=-.12*i,sq=-.10*i,nx=.10*i)
    if arms: v=BL(v,1-float(ss(0,.8,y)),lx=.92,ly=.25,lz=.25,rx=.92,ry=.25,rz=.25)
    return v
def spin(v,b,a,c,n=1,arms=True):
    w=ease(b,a,c); v=A(v,spin=2*pi*n*(w-round(w)) if False else 2*pi*n*w); m=math.sin(pi*np.clip((b-a)/(c-a),0,1))**.5
    st=b*pi*2; v=A(v,flz=.05*m*max(math.sin(st),0),frz=.05*m*max(-math.sin(st),0),hz=-.02*m)
    return BL(v,m,lx=.98,ly=.1,lz=.12,rx=.98,ry=.1,rz=.12) if arms else v
def wave(v,b,s='l',f=1.,w=1.): q=math.sin(2*pi*b*f); return BL(v,w,**{s+'x':.92+.18*q,s+'y':.28,s+'z':.68-.05*abs(q),s+'t':.6*q})
def beckon(b): 
    q=.5+.5*math.cos(2*pi*b); v=P(HB,lx=.35,ly=.80-.30*q,lz=.10+.30*q,rx=.35,ry=.80-.30*q,rz=.10+.30*q,cx=.10-.12*q); return bob(sway(v,b,.7),b,1.)
def look(b,k=1): # hand shading the eyes, searching left and right
    s=math.sin(pi*b*.5+.6); v=P(HB,**{'lx':.86,'ly':.62,'lz':.60,'rx':.26,'ry':.05,'rz':-.55},cx=.10,cz=.30*s,nz=.30*s,ny=.08*s,hx=.04*s,wide=.45,br=.8,mo=.2,mr=.5); v=bob(v,b,.6); return v if k>0 else mir(v)
def point(v,b,s='l',up=.35,w=1.): return BL(v,w,**{s+'x':.35,s+'y':.95,s+'z':up})
def hug(v,w=1.): return BL(v,w,lx=1.02,ly=.10,lz=.06,rx=1.02,ry=.10,rz=.06)
def honk(b,cues,base=None):
    p=pulse(b,cues,.55,.10); v=P(HB,lx=.02,ly=.62+.06*math.sin(pi*b),lz=-.02,rx=.02,ry=.62-.06*math.sin(pi*b),rz=-.02,cy=.07*math.sin(pi*b),ny=.10*math.sin(pi*b)) if base is None else base; v=bob(v,b,.8); return A(v,rx=-.10*p,ry=.30*p,rz=.12*p,cx=.16*p,nx=-.10*p,br=.4*p,wide=.4*p)
def toot(b,cues):
    p=pulse(b,cues,.6,.12); v=P(HB,rx=.86,ry=.30,rz=.80-.55*p,lx=.30,ly=.1,lz=-.5); v=A(v,hz=-.07*p,sq=-.05*p,nx=.12*p,ny=-.10+.2*p,frz=.12*p,frp=.4*p,lean=.05*p); return sway(v,b,.6)
def waddle(b,a=1.):
    s=side(b,.8); u=abs(math.sin(pi*b)); v=P(HB,lx=.78,ly=.05,lz=-.52+.12*u,rx=.78,ry=.05,rz=-.52+.12*u,lt=.8,rt=.8); return A(v,lean=.17*a*s,ny=-.10*a*s,hx=.03*s,flz=.10*max(-s,0)*a,frz=.10*max(s,0)*a,flp=.35*max(-s,0),frp=.35*max(s,0),hz=-.05,mr=.3,cx=.10,hy=-.03)
def flap(b,f=1.,a=1.):
    q=math.sin(2*pi*b*f); s=side(b); v=P(HB,lx=.42,ly=-.02,lz=-.18+.26*q,rx=.42,ry=-.02,rz=-.18+.26*q); v=A(v,hx=.05*s*a,hrz=.15*s*a,nx=.14*math.cos(2*pi*b),hy=.02,cx=.12); return bob(v,b,1.1*a)
def horns(b,a=1.): # hands become cow horns
    s=side(b); v=P(HB,lx=.52,ly=.30,lz=.78,rx=.52,ry=.30,rz=.78,lt=-.4,rt=.4); return bob(sway(v,b,.9*a),b,a)
def buzz(b,a=1.):
    q=math.sin(b*2*pi*5.2); r=math.cos(b*2*pi*4.6); s=side(b); v=P(HB,lx=.72+.10*q*a,ly=.42,lz=.40+.14*r*a+.12*s,rx=.72+.10*r*a,ry=.42,rz=.40+.14*q*a-.12*s,lt=.9*q,rt=.9*r,mw=.28); v=A(v,ny=.05*q*.4,cz=.05*r*.5); return bob(sway(v,b,.8),b,.8)
def ground(v,b,b0,b1):
    w=ease(b,b0-.7,b0)*(1-ease(b,b1,b1+.8)); return BL(v,w,cx=1.02,hz=-.17,pitch=.18,nx=-.55,lx=.12,ly=.42,lz=-1.02,rx=.12,ry=.42,rz=-1.02,hy=-.05)
def run(b,spd=1.,a=1.):
    ph=2*pi*b*spd; s,c=math.sin(ph),math.cos(ph); v=P(HB,ly=.45*s,lz=-.42,lx=.42,ry=-.45*s,rz=-.42,rx=.42,cx=.18,pitch=.06); return A(v,fly=-.16*s*a,flz=.09*max(c,0)*a,flp=-.4*s,fry=.16*s*a,frz=.09*max(-c,0)*a,frp=.4*s,z=.05*abs(c)*a,hrz=-.12*s,cz=.12*s)
def tap(b,a=1.): # horse boots tapping twice per beat
    s=side(b*2,1); v=P(HB,lx=.45,ly=.40,lz=-.30,rx=.45,ry=.40,rz=-.30); v=A(v,flz=.12*max(s,0)*a,flp=.5*max(s,0),fly=.06*max(s,0),frz=.12*max(-s,0)*a,frp=.5*max(-s,0),fry=.06*max(-s,0),z=.03*abs(math.sin(2*pi*b)),lz=.2*s,rz=-.2*s,cz=.12*side(b/2),nz=.18*side(b/2)); return bob(v,b,.8)
def hop(b,a=1.,h=.14): # springy little hops, feet touch down on the beat
    u=b-math.floor(b); v=P(HB,lx=.80,ly=.25,lz=-.05+.35*math.sin(pi*u),rx=.80,ry=.25,rz=-.05+.35*math.sin(pi*u)); i=math.exp(-u*7); return A(v,z=4*u*(1-u)*h*a,sq=(-.08*i+.05*math.sin(pi*u))*a,hz=-.05*i,flp=.4*math.sin(pi*u),frp=.4*math.sin(pi*u),ny=.10*side(b/2+.25),spin=.12*side(b/2+.25))
def hooray(b,b0):
    return jump(P(HB,lx=.9,ly=.2,lz=.7,rx=.9,ry=.2,rz=.7),b,b0,1.2,.5)
FREEZE=dict(
 disco=P(lx=1.0,ly=.25,lz=.72,rx=.18,ry=.12,rz=-.52,hx=-.06,hrz=-.2,cy=.12,nz=.35,ny=.10,frz=.0,mo=.55,ms=1.,br=.7,wide=.5,flx=.06),
 flamingo=P(lx=.95,ly=.1,lz=.42,rx=.95,ry=.1,rz=.42,frz=.22,fry=-.02,frx=-.03,frp=.7,hx=.075,lean=.04,ny=-.12,mo=.12,mr=.9,mw=.22,br=.9,wide=.8,gx=.4),
 star=P(lx=.98,ly=.15,lz=.62,rx=.98,ry=.15,rz=.62,flx=.12,frx=.12,mo=.8,ms=1.,wide=.7,br=.7),
 muscle=P(lx=.72,ly=.15,lz=.42,rx=.72,ry=.15,rz=.42,cz=.2,ny=.12,mo=.05,ms=1.,br=.6,ba=.5,hx=.03),
 robot=P(lx=.55,ly=.45,lz=.55,rx=.55,ry=.45,rz=-.55,ny=.16,nz=-.2,mo=.3,mr=.8,wide=.8,br=.8),
 egypt=P(lx=.95,ly=.05,lz=.35,rx=.95,ry=.05,rz=-.35,nz=.5,hrz=.2,mo=.1,mr=.8,wide=.6,br=.8,gx=-.3),
 tilt=P(lx=1.0,ly=.1,lz=.15,rx=1.0,ry=.1,rz=.15,lean=.17,ny=-.2,frz=.13,frx=.12,frp=.3,mo=.7,mr=.6,wide=.9,br=1.,hx=.03),
 ballet=P(lx=.35,ly=.25,lz=.95,rx=.35,ry=.25,rz=.95,frz=.18,frx=-.02,frp=.8,hx=.07,ny=.1,mo=0.,ms=1.,hp=1.,br=.5))
# --------- faces
_V={'a':(.80,.33,.05),'e':(.50,.34,0.),'i':(.55,.33,0.),'o':(.66,.25,.75),'u':(.42,.21,.95),'y':(.42,.36,0.),'E':(.38,.40,0.)}
def _vis(w):
    w=w.lower().replace('come','cum').replace('some','sum').replace("we're",'wEr').replace('to the','tu thu').replace('do you','du yu').replace('moo','mu').replace('toot','tut').replace('hoo','hu').replace('boots','buts').replace('boot','but').replace('baa','ba').replace('ee','E').replace('ea','E').replace('ou','a').replace('ay','a').replace('oa','o').replace('uack','ack').replace('ei','E').replace('ie','E').replace('go','goo'); out=[]; pr=False
    for i,c in enumerate(w):
        if c in _V:
            if not pr: out.append((_V[c],(i>0 and w[i-1] in 'bmp') or i==0))
            pr=True
        else: pr=False
    return out or [(_V['e'],False)]
SONG=[]
for _i,(_b,_w) in enumerate(LYRICS):
    if _w=='*': continue
    _n=LYRICS[_i+1][0] if _i+1<len(LYRICS) else 339.2; SONG.append((_b,min(_n-_b,1.05 if _w not in('moo','baa') else 1.0)*.93,_vis(_w)))
SONG+= [(30.,1.05,[(_V['u'],True)]),(102.,1.9,[(_V['u'],True)]),(110,1.6,[(_V['o'],True)])]
def sing(b):
    """(open,width,round) of the sung syllable at beat b"""
    for b0,d,vs in SONG:
        if b0-.10<=b<b0+d:
            n=len(vs); x=(b-b0+.10)/(d+.10)*n; i=min(int(x),n-1); u=x-i; (o,w,r),_=vs[i]; e=min(1,u/.22)*min(1,(1-u)/.38); return o*(e**.7),w,r
    return 0.,.30,0.
def blink(b,seed):
    t=b2t(b); k=math.floor(t/2.3+seed*.37); r=np.random.RandomState((seed*131+k*17)%99991).rand(2); t0=(k-seed*.37+.15+.6*r[0])*2.3; x=t-t0; w=lambda y:max(0.,1-abs(y)/.075); return max(w(x),w(x-.22) if r[1]>.75 else 0.)
