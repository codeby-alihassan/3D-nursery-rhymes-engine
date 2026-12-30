from .core import *
# ------------------------------------------------------------------ pose vector
FIELDS=('z spin lean pitch sq hx hy hz hrz cx cy cz nx ny nz lx ly lz lt rx ry rz rt cl flx fly flz flp frx fry frz frp '
        'mo mw ms mr bl hp gx gz br ba fist wide').split()
IX={k:i for i,k in enumerate(FIELDS)}
REST=np.zeros(len(FIELDS))
def P(base=None,**kw):
    v=(REST if base is None else base).copy()
    for k,a in kw.items(): v[IX[k]]=a
    return v
REST[:]=P(lx=.42,ly=.12,lz=-.84,rx=.42,ry=.12,rz=-.84,mw=.30,ms=.8,mo=.0)
class PV:   # attribute access
    def __init__(s,v): s.v=v
    def __getattr__(s,k): return float(s.v[IX[k]])
# ------------------------------------------------------------------ generic star-shaped head
def sph(az,el): az=np.asarray(az,float);el=np.asarray(el,float); return np.stack([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)*np.ones_like(az)],-1)
class HeadShape:
    def __init__(s,r=(.37,.345,.35),bumps=()): s.r=np.array(r); s.b=[(nrm(np.array(d,float)),w,a) for d,w,a in bumps]
    def rad(s,d):
        q=1/np.sqrt(((d/s.r)**2).sum(-1))
        for b,w,a in s.b: q=q+a*np.exp(-(np.arccos(np.clip(d@b,-1,1))/w)**2)
        return q
    def pt(s,d,off=0): d=nrm(d); return d*(s.rad(d)+off)[...,None]
    def normal(s,d):
        d=nrm(d); e=.02; t1=nrm(np.cross(d,[0.01,.02,1.])); t2=np.cross(d,t1)
        return nrm(np.cross(s.pt(d+e*t1)-s.pt(d-e*t1),s.pt(d+e*t2)-s.pt(d-e*t2)))*1.
    def frame(s,az,el,off=0):
        d=sph(az,el); n=s.normal(d); n=n if n@d>0 else -n; o=s.pt(d,off)
        # local -y = normal, z ~ up
        z=nrm(np.array([0,0,1.])-n*n[2]); x=np.cross(-n,z)*1.; m=np.eye(4); m[:3,0]=x; m[:3,1]=-n; m[:3,2]=z; m[:3,3]=o; return m
class Face:
    """skin mesh whose pole sits in the mouth: opens into a real cavity with teeth and tongue"""
    NT=72
    def __init__(s,shape,parent,colfn,mel=-.42,scale=1.0,lip='#e0566a',mt='skin',teeth=True,ak=.12):
        s.sh=shape; s.sc=scale; m=sph(0.,mel); e1=np.array([1.,0,0]); e2=nrm(np.cross(m,e1)); e2=e2 if e2[2]>0 else -e2
        s.m,s.e1,s.e2=m,e1,e2; NT=s.NT; s.th=np.arange(NT)*2*pi/NT; s.ak=ak
        al=np.concatenate([np.linspace(ak,ak+.09,4),ak+.09+(pi-ak-.09-.02)*np.linspace(0,1,40)[1:]**1.25]); s.al=al; s.nk=4
        s.w=1-ss(.02,.75,al-ak); 
        n=s.nk+len(al); F=grid_faces(n,NT); j=np.arange(NT); c0=n*NT; 
        F2=np.concatenate([np.stack([(j+1)%NT,j,np.full(NT,c0)],1)[:, ::-1],np.stack([(n-1)*NT+j,(n-1)*NT+(j+1)%NT,np.full(NT,c0+1)],1)[:, ::-1]])
        u=al[:,None]*np.cos(s.th); v=al[:,None]*np.sin(s.th); d=s.dirs(u,v)
        col=colfn(d.reshape(-1,3)).reshape(len(al),NT,3).copy(); lp=C(lip)
        for i,k in enumerate((.62,.50,.20,.05)): col[i]=mix(col[i],lp,k)
        dark=C('#5a0f1c'); cc=np.zeros((n*NT+2,3)); cc[:s.nk*NT]=dark; cc[(s.nk-1)*NT:s.nk*NT]=C('#8a2433'); cc[s.nk*NT:n*NT]=col.reshape(-1,3); cc[c0]=C('#2c050b'); cc[c0+1]=col[-1,0]
        s.o=mk('Face',s.verts(0,.3,.8,0),[F[:,::-1],F2],cc,mt,parent)
        # teeth + tongue patches
        s.nu=22; g=grid_faces(4,s.nu,False); s.teeth=mk('Teeth',np.zeros((4*s.nu,3)),g[:, ::-1],'#ffffff','teeth',parent) if teeth else None
        s.ton=mk('Tongue',np.zeros((9*s.nu,3)),grid_faces(9,s.nu,False)[:, ::-1],'#ff6f86','skin',parent)
    def dirs(s,u,v):
        a=np.hypot(u,v); sa=np.where(a>1e-6,np.sin(a)/np.maximum(a,1e-6),1.); return np.cos(a)[...,None]*s.m+(sa*u)[...,None]*s.e1+(sa*v)[...,None]*s.e2
    def contour(s,th,o,w,sm,r):
        c,q=np.cos(th),np.sin(th); W=w*(1-.42*r)*(1+.12*o)*s.sc; base=sm*(.30*c*c-.10)*W*1.25
        up=(o*(.13+.12*r)*(1-.45*max(sm,0)*(1-r))+.008)*s.sc; dn=(o*(.50-.10*r)+.010)*s.sc
        return W*np.sign(c)*np.abs(c)**(1-.15*r), base*(1-.7*r)+np.where(q>0,up,dn)*q
    def verts(s,o,w,sm,r):
        s.pr=(o,w,sm,r); cu,cv=s.contour(s.th,o,w,sm,r); ak=s.ak
        u=s.al[:,None]*np.cos(s.th)+s.w[:,None]*(cu-ak*np.cos(s.th)); v=s.al[:,None]*np.sin(s.th)+s.w[:,None]*(cv-ak*np.sin(s.th))
        d=s.dirs(u,v); R=s.sh.rad(d); 
        lip=np.zeros(len(s.al)); lip[0]=-.002; lip[1]=.007; lip[2]=.006; lip[3]=.002; R=R+lip[:,None]
        # smiling cheeks + jaw
        for sg in(-1,1): R=R+.018*max(sm,0)*(.5+.5*min(1,o*2))*np.exp(-(np.arccos(np.clip(d@sph(sg*.62,-.22),-1,1))/.30)**2)
        p=d*R[...,None]; jaw=np.exp(-(np.arccos(np.clip(d@sph(0,-1.0),-1,1))/.55)**2); p[...,2]-=.05*o*jaw
        # cavity rings
        Q=[]
        for f,dep in((.75,.17),(1.02,.13),(1.06,.05),(1.0,.012)):
            dd=s.dirs(cu*f,cv*f); Q.append(dd*(s.sh.rad(dd)-dep*(.35+.65*min(1,o*2.2)))[...,None]-np.array([0,0,.04*o])*(np.exp(-(np.arccos(np.clip(dd@sph(0,-1.0),-1,1))/.55)**2))[...,None])
        c=s.dirs(np.array(0.),np.array(cv.mean())); c=c*(s.sh.rad(c)-.19*(.35+.65*min(1,o*2.2)))
        return np.concatenate([np.array(Q).reshape(-1,3),p.reshape(-1,3),[c],s.sh.pt(-s.m)[None]])
    def update(s,o,w,sm,r):
        o=float(np.clip(o,0,1.15)); k=(round(o,3),round(w,3),round(sm,3),round(r,3))
        if getattr(s,'last',None)==k: return
        s.last=k; upd(s.o,s.verts(o,w,sm,r))
        q=np.linspace(.12*pi,.88*pi,s.nu); jz=np.array([0,0,.03*o])
        uu,vu=s.contour(q,o,w,sm,r); ul,vl=s.contour(-q,o,w,sm,r); H=vu-vl
        if s.teeth:
            on=ss(.10,.3,o)*(1-.6*r); h=np.minimum(H*.46,.165*s.sc)*on+1e-4; G=[]
            for f,dep in((-.15,.030),(.15,.020),(.90,.022),(1.,.034)):
                d=s.dirs(uu*.97,vu-h*f); G.append(d*(s.sh.rad(d)-dep-(0 if on>.02 else .12))[...,None]-jz*.2)
            upd(s.teeth,np.concatenate(G))
        q=np.linspace(.17*pi,.83*pi,s.nu); ul,vl=s.contour(-q,o,w*.86,sm,r); on=ss(.08,.3,o); G=[]
        edge=np.sin(np.linspace(0,pi,s.nu))**.5
        for i in range(9):
            t=i/8; d=s.dirs(ul,vl-.03*s.sc+t*H*.55*edge); G.append(d*(s.sh.rad(d)-(.032+.05*t*t+.03*(1-edge))-(1-on)*.12)[...,None]-jz)
        upd(s.ton,np.concatenate(G))
def capmesh(rings,n=28):
    """rings: list of (ang,r) from the -Y pole"""
    a=np.arange(n)*2*pi/n; return np.concatenate([np.stack([np.sin(t)*np.cos(a)*r,-np.cos(t)*np.ones(n)*r,np.sin(t)*np.sin(a)*r],-1) for t,r in rings])
class Eye:
    def __init__(s,parent,M,r,iris='#6b3f1d',lid='#f2b48c',lash='#3a1d14',side=1,lashes=False,isz=1.0):
        s.e=empty('Eye',parent); setm(s.e,M@S(*r)); s.side=side
        sphere('EyeWhite',1,'#ffffff','gloss',s.e,28)
        a=np.array([.0,.2,.36,.375,.40,.52,.66,.70,.76])*1.12*isz; rr=1.012+.012*(1-(a/a[-1])**2); n=28; i=C(iris)
        cs=[C('#0a0608')]*4+[i*.45,i*1.0,np.minimum(i*1.9,1),i*.35,i*.25]; V=capmesh(list(zip(a+1e-4,rr)),n)
        s.ir=mk('Iris',V,grid_faces(len(a),n),np.repeat(np.array(cs),n,0),'gloss',s.e)
        def hl(dx,dz,a0):
            d=nrm([dx,-1,dz]); g=capmesh([(1e-4,1.045),(a0*.6,1.045),(a0,1.03)],20); o=mk('EyeHL',g,grid_faces(3,20),'#ffffff','glow',s.e); 
            m=np.eye(4); y=-d; x=nrm(np.cross(y,[0,0,1.])); m[:3,0]=x;m[:3,1]=y;m[:3,2]=np.cross(x,y); setm(o,m); return o
        s.h=[hl(-.34,.42,.235),hl(.30,-.36,.115)]
        def lidm(sgn,name):
            ph=np.concatenate([[0,.0,.05,.10],np.linspace(.16,pi*.95,12)]); x=np.linspace(-1,1,25)*(pi/2-.02); R=np.concatenate([[1.045,1.105,1.115,1.08],np.full(12,1.075)])
            ph=np.concatenate([[-.01,-.03,.04,.12],np.linspace(.16,pi*.95,12)])
            V=np.stack([np.sin(x)[None]*R[:,None],-np.cos(ph)[:,None]*np.cos(x)[None]*R[:,None],sgn*np.sin(ph)[:,None]*np.cos(x)[None]*R[:,None]],-1).reshape(-1,3)
            F=grid_faces(16,25,False); F=F if sgn<0 else F[:,::-1]; fc=np.repeat(np.array([C(lash) if (i<3 if sgn>0 else i<0) else C(lid) for i in range(15)]),24,0)
            parts=[(V,F)]; o=mk(name,V,F,fc,'skin',s.e); return o
        s.lu=lidm(1,'LidU'); s.ll=lidm(-1,'LidL')
        if lashes:
            pr=[]
            for k,(x,l) in enumerate(((.50,.40),(.74,.46),(.96,.42))):
                b=np.array([np.sin(x)*side,-np.cos(x),0.03])*1.09; o_=nrm([side*(.55+.3*k),-.55,.75-.18*k]); pr.append((*tubeg(bez(b,b+o_*l*.6,b+o_*l+np.array([0,0,.12]),n=7),np.array([.06,.06,.055,.046,.034,.022,.006]),8),lash))
            mkm('Lashes',pr,'hair',s.lu)
        x=np.linspace(-1.15,1.15,15); s.hap=mk('HappyLine',*tubeg(np.stack([np.sin(x)*1.12,-np.cos(x)*1.14,.42*np.cos(x*1.2)-.18],1),.085*np.cos(x*.95)**.6+.01,8),lash,'hair',s.e)
        s.last=None
    def update(s,bl,hp,gx,gz,wide):
        bl,hp=float(bl),float(hp)
        k=(round(bl,3),round(hp,3),round(gx,3),round(gz,3),round(wide,3))
        if k==s.last: return
        s.last=k; setm(s.ir,Rz(gx*.42)@Rx(-gz*.38))
        op=1-bl; up=mix(-.12,min(1.20+.22*wide+.30*gz,1.5),op); up=mix(up,-.02,ss(.3,1,hp)); lo=mix(-.35,-1.62,op); lo=mix(lo,-.02,ss(.3,1,hp))
        setm(s.lu,Rx(-up)); setm(s.ll,Rx(-lo)); s.hap.hide_render=s.hap.hide_viewport=hp<.55
        for h in s.h: h.hide_render=h.hide_viewport=(hp>.45 or bl>.6)
class Brow:
    def __init__(s,parent,shape,az,el,side,col,w=.075,th=.015):
        s.sh,s.az,s.el,s.side,s.w,s.th=shape,az,el,side,w/ .36,th; s.o=tube('Brow',s.path(0,0),s.rad(),col,'hair',parent,8)
    def rad(s): t=np.linspace(-1,1,11); return s.th*(1-t*t*.75)**.7
    def path(s,br,ba): t=np.linspace(-1,1,11); return s.sh.pt(sph(s.side*s.az+t*s.w*.9*s.side,s.el+br*.17+(1-t*t)*.05-t*ba*.12),.012)
    def update(s,br,ba):
        P_=s.path(br,ba); upd(s.o,np.concatenate([tube_rings(P_,s.rad(),8),P_[:1],P_[-1:]]))
# ------------------------------------------------------------------ secondary motion (stateless spring)
def spring(sig,k=170.,c=9.,dt=1/30):
    """sig: (n,d) history oldest..newest of a driver position; returns lagging offset of a spring-attached mass"""
    q=np.zeros(sig.shape[1]); v=np.zeros(sig.shape[1])
    for i in range(2,len(sig)):
        a=(sig[i]-2*sig[i-1]+sig[i-2])/dt/dt
        for _ in range(2): v=v+(-k*q-c*v-a)*dt/2; q=q+v*dt/2
    return q
def ik(a,b,l1,l2,hint):
    d=b-a; L=np.linalg.norm(d); mx=(l1+l2)*.995
    if L<1e-6: d=np.array([0,0,-1e-3]); L=1e-3
    n=d/L; 
    if L>mx: return a+n*L*l1/(l1+l2)
    x=(l1*l1-l2*l2+L*L)/(2*L); h=math.sqrt(max(l1*l1-x*x,0)); p=hint-n*(hint@n); p=p/max(np.linalg.norm(p),1e-6); return a+n*x+p*h
def limb(a,k,b,n=16):
    """rounded two-bone path"""
    t=np.linspace(0,1,n)[:,None]; q=np.where(t<.5,a+(k-a)*t*2,k+(b-k)*(t*2-1)); s=a*(1-t)**2+2*t*(1-t)*(2*k-.5*(a+b))*1.0+b*t*t
    return q*.35+s*.65
class Biped:
    """shared rig for the kids and the plush animals"""
    def __init__(s,name,spec,parent=None):
        s.name=name; s.sp=sp=spec; s.root=empty(name,parent); s.lagk=sp.get('lag',(170,9))
        g=dict(hipz=.40,tl=.40,shx=.155,shs=.82,la=.25,lb=.24,legx=.085,ftx=.105,ank=.20,ll=.102,neck=.03,hc=.31,armr=(.058,.050),legr=(.085,.07)); g.update(sp.get('geo',{})); s.g=g
        # torso
        s.nr,s.nt=sp.get('res',(40,64)); s.bmp=None; s.tp=sp['torso']; 
        if 'bump' in sp: A0,Q0=np.meshgrid(np.arange(s.nt)*2*pi/s.nt,np.linspace(0,1,s.nr)); s.bmp=sp['bump'](Q0,A0)
        V,_=s.torso(np.array([0,0,g['hipz']]),np.eye(3),0.); a=(np.arange(s.nt)+.5)*2*pi/s.nt; q=(np.arange(s.nr-1)+.5)/(s.nr-1)
        F=grid_faces(s.nr,s.nt); tcol=sp['torsocol']; A,Q=np.meshgrid(a,q); fc=tcol(Q.ravel(),A.ravel())
        if sp.get('vtx'):
            vq=np.repeat(np.linspace(0,1,s.nr),s.nt); va=np.tile(np.arange(s.nt)*2*pi/s.nt,s.nr); s.to=mk(name+'_Torso',V,F,tcol(vq,va),sp['torsomt'],s.root)
        elif fc.shape[1]==4: # alpha=patch mask
            vq=np.repeat(np.linspace(0,1,s.nr),s.nt); va=np.tile(np.arange(s.nt)*2*pi/s.nt,s.nr); vc=tcol(vq,va); s.to=mk(name+'_Torso',V,F,vc[:,:3],sp.get('torsomt','cloth'),s.root,alpha=vc[:,3])
        else: s.to=mk(name+'_Torso',V,F,fc,sp.get('torsomt','cloth'),s.root)
        s.att=[]
        for (q,a,off,fn) in sp.get('attach',[]): s.att.append((q,a,off,fn(s.root)))
        # arms, legs
        s.na=18; s.ma=16; s.arm=[];s.leg=[];s.hand=[];s.boot=[]
        for sd in(1,-1):
            ac=sp['armcol'](np.arange(s.na-1)/(s.na-2)); s.arm.append(mk(name+'_Arm',np.zeros((s.na*s.ma,3)),grid_faces(s.na,s.ma),np.repeat(ac,s.ma,0),sp.get('armmt','cloth'),s.root))
            lc=sp['legcol'](np.arange(s.na-1)/(s.na-2)); s.leg.append(mk(name+'_Leg',np.zeros((s.na*s.ma,3)),grid_faces(s.na,s.ma),np.repeat(lc,s.ma,0),sp.get('legmt','cloth'),s.root))
            s.hand.append(sp['hand'](s.root,sd)); s.boot.append(sp['boot'](s.root,sd))
        if 'skirt' in sp: s.sk=sp['skirt']; s.sko=s.sk['make'](s)
        # head
        s.head=empty(name+'_Head',s.root); h=sp['head']; s.sh=HeadShape(*h['shape']); s.face=Face(s.sh,s.head,h['col'],h.get('mel',-.42),h.get('msc',1.),mt=h.get('mt','skin'),teeth=h.get('teeth',True))
        e=h['eye']; s.eyes=[]; s.brows=[]
        for sd in(1,-1):
            M=s.sh.frame(sd*e['az'],e['el'],-e.get('sink',.045)); s.eyes.append(Eye(s.head,M,e['r'],e['iris'],e['lid'],e.get('lash','#3a1d14'),sd,e.get('lashes',False),e.get('isz',1.)))
            if 'brow' in h: b=h['brow']; s.brows.append(Brow(s.head,s.sh,e['az'],b['el'],sd,b['col'],b.get('w',.075),b.get('th',.015)))
        s.dyn=h['extra'](s,s.head) if 'extra' in h else []
        s.tail=sp['tail'](s.root) if 'tail' in sp else None; s.nd=sp['neckdeco'](s.root) if 'neckdeco' in sp else None
    def torso(s,H,Rc,hrz,lag=None):
        g=s.g; q=np.linspace(0,1,s.nr); N=H+Rc@np.array([0,0,g['tl']]); up=Rc[:,2]; c=bez(H,H+np.array([0,0,g['tl']*.4]),N-up*g['tl']*.4,N,s.nr)
        Rh=Rz(hrz)[:3,:3]; w=ss(0.05,.8,q)[:,None,None]; R=Rh*(1-w)+Rc*w; X=nrm(R[...,0]);Y=nrm(R[...,1]); a=np.arange(s.nt)*2*pi/s.nt; rx,ry,fy=s.tp(q)
        ca,sa=np.cos(a),np.sin(a); V=c[:,None]+rx[:,None,None]*ca[None,:,None]*X[:,None]+(ry[:,None]*sa+np.where(sa<0,fy[:,None]*sa,0))[...,None]*Y[:,None]
        if s.bmp is not None: V=V+(s.bmp[...,None]*(ca[None,:,None]*X[:,None]+sa[None,:,None]*Y[:,None]))
        s._t=(c,X,Y,R); return V.reshape(-1,3),N
    def tpt(s,q,a,off=0):
        c,X,Y,R=s._t; i=min(int(q*(s.nr-1)),s.nr-2); f=q*(s.nr-1)-i; rx,ry,fy=s.tp(np.array([q])); L=lambda A:A[i]*(1-f)+A[i+1]*f
        x,y=L(X),L(Y); n=nrm(x*math.cos(a)/rx[0]+y*math.sin(a)/(ry[0]+(fy[0] if math.sin(a)<0 else 0))); p=L(c)+x*rx[0]*math.cos(a)+y*math.sin(a)*(ry[0]+(fy[0] if math.sin(a)<0 else 0))
        z=nrm(np.array([0,0,1.])-n*n[2]); m=np.eye(4); m[:3,0]=np.cross(-n,z); m[:3,1]=-n; m[:3,2]=z; m[:3,3]=p+n*off; return m
    def set(s,v,world=(0,0,0),face=0.,scale=1.,hist=None):
        """v pose vector; world position; face yaw; hist (n,3) lateral/forward/vertical+yaw driver history"""
        p=PV(v); g=s.g; sq=1+p.sq; 
        Mr=T(world[0],world[1],world[2])@Rz(face)@S(scale)@T(0,0,p.z)@Rz(p.spin)@Ry(p.lean)@Rx(p.pitch)@S(1/math.sqrt(sq),1/math.sqrt(sq),sq); setm(s.root,Mr)
        q=np.zeros(4) if hist is None else spring(hist,*s.lagk); s.q=q
        Rc=(Rz(p.cz)@Rx(p.cx)@Ry(p.cy))[:3,:3]; H=np.array([p.hx,-p.hy,g['hipz']+p.hz]); V,N=s.torso(H,Rc,p.hrz); upd(s.to,V)
        for (qq,a,off,o) in s.att: setm(o,s.tpt(qq,a,off))
        c,X,Y,R=s._t; i=int(g['shs']*(s.nr-1)); sc=c[i]; t=np.linspace(0,1,s.na)
        s.lp=[]
        for k,sd in enumerate((1,-1)):
            hx,hy,hz,tw=(p.lx,p.ly,p.lz,p.lt) if k==0 else (p.rx,p.ry,p.rz,p.rt); L=g['la']+g['lb']
            a=sc+Rc@np.array([sd*g['shx']*.62,0,0]); b=a+Rc@(np.array([sd*hx,-hy,hz])*L); d=b-a; l=np.linalg.norm(d); mxl=L*1.22
            if l>mxl: b=a+d/l*mxl
            hint=Rc@np.array([sd*.75,.35,-.55 if hz<.55 else .1]); e=ik(a,b,g['la'],g['lb'],hint); path=limb(a,e,b,s.na); rad=s.sp['armrad'](t)*np.sqrt(np.clip(1-(1-np.clip(t/.10,0,1))**2,.0,1)+1e-4); 
            upd(s.arm[k],tube_rings(path,rad,s.ma,up=Rc[:,1]+1e-3)); dr=nrm(path[-1]-path[-4]); M=frame(b,dr,Rc[:,0])@Rz(sd*tw)
            if p.cl>.01:
                M2=np.eye(4); z=nrm(Rc@np.array([-sd*.12,-.55,.83])); y=nrm(Rc@np.array([sd*1.,0,0])); y=nrm(y-z*(y@z)); M2[:3,2]=z;M2[:3,1]=y;M2[:3,0]=np.cross(y,z); A=M[:3,:3]*(1-p.cl)+M2[:3,:3]*p.cl
                z=nrm(A[:,2]);y=nrm(A[:,1]-z*(A[:,1]@z)); M[:3,2]=z;M[:3,1]=y;M[:3,0]=np.cross(y,z)
            setm(s.hand[k],M)
            # leg
            fx,fy,fz,fp=(p.flx,p.fly,p.flz,p.flp) if k==0 else (p.frx,p.fry,p.frz,p.frp); Rh=Rz(p.hrz)[:3,:3]; tq=fp+p.pitch; fz=max(fz,(.135 if tq>0 else .085)*abs(math.sin(tq))+p.lean*sd*(g['ftx']+fx)*.9-p.z)   # keep soles above the grass
            a=H+Rh@np.array([sd*g['legx'],0,-.02]); foot=np.array([sd*(g['ftx']+fx),-fy,fz]); Mb=T(*foot)@Rz(sd*.22+p.hrz*.3)@Rx(fp); b=ap(Mb,[0,0,g['ank']]); 
            kn=ik(a,b,g['ll'],g['ll'],np.array([sd*.35,-1.,0])); path=limb(a,kn,b,s.na); path=np.concatenate([path[:-2],[path[-2]],[b-(ap(Mb,[0,0,1])-ap(Mb,[0,0,0]))*.05]]); upd(s.leg[k],tube_rings(path,s.sp['legrad'](t),s.ma)); s.lp.append((path,s.sp['legrad'](t))); setm(s.boot[k],Mb)
        if hasattr(s,'sk'): s.sk['upd'](s,s.sko,H,Rz(p.hrz)[:3,:3],q)
        up=Rc[:,2]; Rn=(Rz(p.cz*.5)@Rx(p.cx*.4)@Ry(p.cy*.4)@Rz(p.nz)@Rx(p.nx+.10*np.clip(q[2]*6,-1,1))@Ry(p.ny)); hh=np.clip(-q[2]*.35,-.06,.06)
        Mh=T(*(N+up*g['neck']))@Rn@T(0,-.015,0)@S(1-hh*.6,1-hh*.6,1+hh)@T(0,0,g['hc']); setm(s.head,Mh)
        if s.nd: m=np.eye(4); m[:3,:3]=Rc; m[:3,3]=N-up*.035; setm(s.nd,m)
        s.face.update(p.mo,p.mw,p.ms,p.mr)
        for e in s.eyes: e.update(np.clip(p.bl,0,1),np.clip(p.hp,0,1),p.gx,p.gz,p.wide)
        for b in s.brows: b.update(p.br,p.ba)
        for f in s.dyn: f(q,p)
        if s.tail: s.tail(s,H,q,p)
    def show(s,on):
        if getattr(s,'vis',None)==on: return
        s.vis=on
        def rec(o):
            o.hide_render=o.hide_viewport=not on
            for c in o.children: rec(c)
        rec(s.root)
        for e in (s.eyes if hasattr(s,'eyes') else []): e.last=None
