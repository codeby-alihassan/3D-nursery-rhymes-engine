from .core import *
from .rig import *
from scipy.interpolate import PchipInterpolator as PC
def prof(q,rx,ry,fy=None):
    a=PC(q,rx);b=PC(q,ry);c=PC(q,fy if fy is not None else np.zeros(len(q))); return lambda x:(a(x),b(x),c(x))
FR=1.5*pi   # front angle
def dfr(a): return np.abs((a-FR+pi)%(2*pi)-pi)
def adist(d,c): return np.arccos(np.clip(d@nrm(np.array(c,float)),-1,1))
# ------------------------------------------------------------------ shared parts
def boot(main,sole='#ffffff',rim='#ffffff',sc=1.0,star=None):
    def f(root,sd):
        cut=lambda p,d:np.maximum(d,-p[:,2])
        parts=[(cap((0,.005,.10),(0,.01,.215),.070,.078),main),(ell((0,-.055,.062),(.080,.135,.068)),main),(ell((0,-.052,.012),(.092,.150,.026)),sole,.008),(lambda p:np.hypot(np.hypot(p[:,0],p[:,1]-.01)-.078,p[:,2]-.215)-.017,rim,.006)]
        ex=lambda p,d:np.maximum(np.maximum(d,-p[:,2]),-(np.maximum(np.hypot(p[:,0],p[:,1]-.01)-.062,.17-p[:,2])))
        o=mksdf('Boot',parts,'plastic',root,k=.05,res=.0085,lo=(-.12,-.23,-.02),hi=(.12,.13,.26),extra=ex)
        o.data.transform(Matrix.Scale(sc,4)); return o
    return f
def hand(skin,sc=1.12,spread=1.):
    def f(root,sd):
        pr=[(ell((0,0,.040),(.041,.025,.046)),skin),(cap((0,0,-.01),(0,0,.02),.034,.036),skin)]
        for i,x in enumerate((-.0295,-.0095,.0115,.0310)): l=(.056,.068,.064,.050)[i] if sd>0 else (.050,.064,.068,.056)[i]; pr.append((cap((x,0,.066),(x*1.55*spread,-.008,.072+l),.0155,.0145),skin,.012))
        pr.append((cap((-sd*.028,0,.026),(-sd*.080,-.014,.070),.0175,.0155),skin,.022))
        o=mksdf('Hand',pr,'skin',root,k=.03,res=.0055,lo=(-.11,-.05,-.055),hi=(.11,.05,.17)); o.data.transform(Matrix.Scale(sc,4)); return o
    return f
def hoof(fur,dark,sc=1.0,mt='fur'):
    def f(root,sd):
        ex=lambda p,d:np.maximum(d,-(np.hypot(p[:,0]*1.0,np.maximum(.115-p[:,2],0)*.9)-.010))
        o=mksdf('Hoof',[(cap((0,0,-.02),(0,0,.045),.054,.060),fur),(ell((0,0,.085),(.066,.058,.050)),dark,.006)],mt,root,k=.03,res=.008,lo=(-.1,-.09,-.09),hi=(.1,.09,.16),extra=ex); o.data.transform(Matrix.Scale(sc,4)); return o
    return f
def ears_kid(rig,head,skin,z=-.10):
    for sd in(1,-1): M=rig.sh.frame(sd*1.52,z,-.012); sphere('Ear',(.030,.052,.066),skin,'skin',head,20,M@Rz(sd*.35)); sphere('EarIn',(.012,.032,.044),C(skin)*np.array([.92,.68,.62]),'skin',head,16,M@T(0,-.030,0)@Rz(sd*.35))
def nose(rig,head,col,r=(.028,.026,.022),el=-.175): sphere('Nose',r,col,'skin',head,20,rig.sh.frame(0,el,.004))
def haircap(rig,head,front,side,back,col,col2,thick=.05,groove=.006,pole=(0,.35,1),nstr=26,seed=1):
    p=nrm(pole); e1=np.array([1.,0,0]); e2=nrm(np.cross(p,e1)); n=120; m=22; a=np.arange(n)*2*pi/n
    dirh=np.cos(a)[:,None]*e1+np.sin(a)[:,None]*e2; fy=-dirh[:,1]; fy=fy/np.abs(fy).max()
    lim=np.where(fy>0,mix(side,front,ss(0,1,fy)),mix(side,back,ss(0,1,-fy))); t=np.linspace(0,1,m)
    al=t[:,None]*lim[None]; d=np.cos(al)[...,None]*p+np.sin(al)[...,None]*dirh[None]
    rg=np.random.RandomState(seed); ph=rg.rand(3)*6
    gr=np.sin(a*nstr+np.sin(a*3+ph[0])*1.5)[None]*ss(.12,.5,t)[:,None]
    off=thick*(1-np.clip(t,0,1)**7)[:,None]+groove*gr*(1-t[:,None]**8)-.012*(t[:,None]>.99)
    V=rig.sh.pt(d,off); V[-1]=rig.sh.pt(d[-1],np.full(n,-.02)); cc=mix(C(col2),C(col),np.clip(.55+.5*gr,0,1)[...,None])
    F=grid_faces(m,n); return mk('HairCap',V.reshape(-1,3),F,cc.reshape(-1,3),'hair',head)
def clump(P_,r,col,col2=None,flat=.55,m=12,n=16,up=(1,0,0),tip=.12,root=.75,pw=2.0):
    P_=np.asarray(P_,float); P_=bez(*P_,n=n) if len(P_) in(3,4) else P_; t=np.linspace(0,1,len(P_)); R=r*np.minimum(root+t*1.6,1)*np.maximum(1-t**pw,tip*.35)
    V,F=tubeg(P_,R,m,up,flat); g=np.tile(.5+.5*np.cos(np.arange(m)*2*pi/m*3),len(P_)); g=np.concatenate([g,[.5,.5]]); return V,F,mix(C(col2 or col),C(col),g[:,None])
# ------------------------------------------------------------------ MIMI
MIMI=dict(skin='#e9a679',hair='#3b1d16',hair2='#6a3826',pink='#ff4f93',yel='#ffcf2e')
def make_mimi():
    c=MIMI; sk=C(c['skin'])
    def hc(d):
        v=np.tile(sk,(len(d),1)); 
        for sg in(1,-1): v=mix(v,C('#f0685f'),(.55*np.exp(-(adist(d,sph(sg*.80,-.36))/.19)**2))[:,None])
        return v
    tq=[0,.12,.35,.62,.80,.90,1]; tp=prof(tq,[.105,.150,.148,.142,.128,.088,.050],[.095,.130,.128,.118,.100,.070,.048],[0,.012,.016,.008,0,0,0])
    def tcol(q,a):
        f=dfr(a); o=np.tile(C(c['yel']),(len(q),1)); pk=(q<.50)|((q<.74)&(f<.85))|((q>=.5)&(np.abs(f-.70)<.17)&(f<1.3)&(q<.9))|((q>=.5)&(np.abs(f-2.45)<.17)&(q<.9)); o[pk]=C(c['pink']); o[(q>.40)&(q<.47)]=C('#ffffff'); o[q>.94]=sk; return o
    def flower(root):
        e=empty('Flower',root); pr=[]
        for i in range(5): a=i*2*pi/5+pi/2; v,f=uvs(14); pr.append((v*np.array([.021,.009,.021])+np.array([math.cos(a)*.026,0,math.sin(a)*.026]),f,'#ffffff'))
        v,f=uvs(14); pr.append((v*np.array([.018,.013,.018])+np.array([0,-.004,0]),f,'#ffb300')); return mkm('Flower',pr,'plastic',root)
    def button(col): return lambda root: sphere('Btn',(.013,.007,.013),col,'plastic',root,14)
    def collar(root):
        o=mk('Collar',np.zeros((3,3)),np.array([[0,1,2]]),'#ffffff'); return o
    # skirt
    nr,nt=16,96; a=np.arange(nt)*2*pi/nt; t=np.linspace(0,1,nr)
    def skmake(rig):
        F=grid_faces(2*nr,nt); q=np.repeat(np.r_[np.arange(nr),np.arange(nr)[::-1]][:-1],nt)/(nr-1); col=np.tile(C(c['pink']),(len(q),1)); col[(q>.80)&(q<.93)]=C('#ffffff'); col[q>=.93]=C(c['yel']); col[nr*nt:]=C('#d93377')
        return mk('Skirt',np.zeros((2*nr*nt,3)),F,col,'cloth',rig.root)
    def skupd(rig,o,H,Rh,q):
        fl=.155+.175*t**1.05+.10*np.clip(abs(q[3])*2.2,0,.6)*t; zz=.085-.235*t**1.1+np.clip(-q[2]*1.5,-.05,.10)*t**2+np.clip(abs(q[3]),0,.5)*.10*t**2
        rip=1+.075*t[:,None]**1.5*np.cos(a*9)[None]; r=fl[:,None]*rip; V=np.stack([r*np.cos(a),r*np.sin(a)*.90,np.repeat(zz[:,None],nt,1)],-1)@Rh.T+H; V=V+np.array([np.clip(q[0]*1.6,-.09,.09),np.clip(q[1]*1.6,-.09,.09),0])*(t**1.6)[:,None,None]
        if getattr(rig,'lp',None):   # drape over the legs: push each cloth point outward past the nearest thigh/knee
            n=np.stack([np.cos(a),np.sin(a),0*a],-1)@Rh.T; push=np.zeros((nr,nt))
            for path,rad in rig.lp:
                Rr=rad[::2]+.045; d=V[:,:,None]-path[None,None,::2]; sr=(d*n[None,:,None]).sum(-1); lat=np.maximum((d**2).sum(-1)-sr**2,0); push=np.maximum(push,np.where(lat<Rr**2,np.sqrt(np.maximum(Rr**2-lat,0))-sr,0).max(-1))
            for i in range(1,nr): push[i]=np.maximum(push[i],push[i-1]*.93)
            for _ in range(3): push=np.maximum(push,.25*np.roll(push,2,1)+.5*push+.25*np.roll(push,-2,1))
            for _ in range(2): push=.25*np.roll(push,1,1)+.5*push+.25*np.roll(push,-1,1)+.004*(push>0)
            V=V+n[None]*np.clip(push,0,.30)[...,None]
        cn=V.mean(1,keepdims=True); I=(V-cn)*.94+cn; I[...,2]+=.004; upd(o,np.concatenate([V,I[::-1]]).reshape(-1,3))
    def extra(rig,head):
        ears_kid(rig,head,c['skin']); nose(rig,head,sk*np.array([.98,.80,.72]))
        haircap(rig,head,1.02,1.45,2.15,c['hair'],c['hair2'],thick=.045,nstr=22)
        pr=[]; pt=lambda az,el,off: rig.sh.pt(sph(az,el),off)
        for az0,az1,e1,r in((.05,-.62,.50,.060),(.10,-.36,.44,.062),(.12,.02,.50,.056),(.16,.34,.46,.060),(.2,.64,.50,.058),(-.05,-.95,.36,.05),(.25,.98,.36,.05)):
            P_=[pt(az0,1.12,.035),pt(mix(az0,az1,.45),.92,.060),pt(mix(az0,az1,.85),.72,.050),pt(az1,e1,.012)]; pr.append(clump(P_,r,c['hair'],c['hair2'],flat=.42,up=(1,0,0),tip=.18))
        mkm('Bangs',pr,'hair',head); out=[]
        for sd in(1,-1):
            base=rig.sh.pt(sph(sd*1.95,.52),.03); e=empty('Pig',head); pr=[]
            for k,(dx,dy,r) in enumerate(((.0,0,.085),(.05,.03,.062),(-.03,.045,.062),(.02,-.045,.060))):
                pr.append(clump([np.zeros(3),np.array([sd*(.14+dx),dy,.03]),np.array([sd*(.20+dx*1.4),dy*1.6,-.16]),np.array([sd*(.13+dx),dy*1.2-.01,-.30-.02*k])],r,c['hair'],c['hair2'],flat=.85,up=(0,1,0),tip=.10,root=.42))
            mkm('Pigtail',pr,'hair',e); b=[]
            for q in(1,-1): v,f=uvs(16); w=v*np.array([.072,.034,.052]); w[:,2]*=.45+.75*np.abs(w[:,0]/.072); b.append((ap(Ry(q*.25),w+np.array([q*.066,0,0])),f,c['yel']))
            v,f=uvs(14); b.append((v*np.array([.027,.036,.030]),f,'#ff9f1c')); bw=mkm('Bow',b,'plastic',head); setm(bw,T(*base)@Rz(sd*.9)@Ry(-sd*.45)@T(0,-.02,.015))
            out.append((e,base,sd))
        def dyn(q,p):
            for e,b,sd in out: setm(e,T(*b)@Rz(np.clip(q[3]*1.2,-.8,.8))@Ry(np.clip(-q[0]*4.0-sd*q[2]*4.5,-1.1,1.1))@Rx(np.clip(q[1]*3,-.6,.6)))
        return [dyn]
    sp=dict(torso=tp,torsocol=tcol,attach=[(.60,FR,.004,flower),(.72,FR-.62,.003,button(c['yel'])),(.72,FR+.62,.003,button(c['yel']))],
        armcol=lambda t:np.where((t<.34)[:,None],C(c['yel']),np.where((t<.40)[:,None],C('#ffffff'),sk)),armrad=lambda t:np.where(t<.36,.062+.030*np.sin(np.clip(t/.36,0,1)*pi)**.7,mix(.047,.037,ss(.35,1,t))),
        legcol=lambda t:np.where((t<.45)[:,None],sk,C('#ffffff')),legrad=lambda t:mix(.070,.050,t),armmt='skin',legmt='skin',
        hand=hand(c['skin']),boot=boot('#8e4dff','#ffffff','#ffe14d'),skirt=dict(make=skmake,upd=skupd),
        head=dict(shape=((.370,.335,.345),[((.62,-.66,-.42),.42,.030),((-.62,-.66,-.42),.42,.030),((0,-.6,-.8),.35,.016)]),col=hc,mel=-.57,
            eye=dict(az=.405,el=-.01,r=(.096,.068,.126),sink=.044,iris='#7a4216',lid=mix(sk,C('#c86a6a'),.22),lash='#2a120d',lashes=True,isz=1.06),brow=dict(el=.50,col=c['hair'],w=.075,th=.0125),extra=extra))
    return Biped('Mimi',sp)
# ------------------------------------------------------------------ LEO
LEO=dict(skin='#ffcfa6',hair='#e8641b',hair2='#b8430f',den='#1f8fe0',red='#ff3b30')
def make_leo():
    c=LEO; sk=C(c['skin'])
    def hc(d):
        v=np.tile(sk,(len(d),1))
        for sg in(1,-1):
            v=mix(v,C('#ff8a75'),(.55*np.exp(-(adist(d,sph(sg*.80,-.36))/.19)**2))[:,None])
        return v
    tp=prof([0,.12,.35,.62,.80,.90,1],[.112,.160,.158,.150,.136,.092,.052],[.100,.138,.136,.124,.104,.072,.050],[0,.014,.022,.010,0,0,0])
    def tcol(q,a):
        f=dfr(a); o=np.where((((q*13.5).astype(int))%2==0)[:,None],C('#ffffff'),C(c['red'])); dn=(q<.47)|((q<.74)&(f<.80))|((np.abs(f-.66)<.16)&(q<.92)&(q>.7))|((np.abs(f-2.45)<.17)&(q<.92)); o=np.where(dn[:,None],C(c['den']),o); o[(q<.74)&(q>.705)&(f<.80)]=C('#bfe6ff'); o[q>.945]=sk; return o
    btn=lambda root: sphere('Btn',(.017,.009,.017),'#ffd21f','plastic',root,16)
    def pocket(root):
        V,F=boxg((0,0,0),(.105,.014,.075),.006); V2,F2=boxg((0,-.002,.034),(.112,.016,.016),.006); return mkm('Pocket',[(V,F,C(c['den'])*1.25),(V2,F2,'#bfe6ff')],'cloth',root)
    def extra(rig,head):
        ears_kid(rig,head,c['skin']); nose(rig,head,sk*np.array([1,.78,.72])); rg=np.random.RandomState(4)
        for sg in(1,-1):
            for x,y in((.66,-.30),(.78,-.28),(.72,-.38),(.86,-.37)): sphere('Freckle',(.0075,.003,.0075),'#d98952','skin',head,8,rig.sh.frame(sg*x,y,.001))
        haircap(rig,head,.86,1.36,2.05,c['hair'],c['hair2'],thick=.05,nstr=20,seed=5); pt=lambda az,el,off: rig.sh.pt(sph(az,el),off); pr=[]
        # swept quiff + tousled spikes
        for k,az in enumerate(np.linspace(-.80,.72,7)):   # swept quiff
            h=.10+.080*math.sin((k+.6)/7*pi)+.02*(k%2); pr.append(clump([pt(az,.68,.0),pt(az-.10,.95,.05+h*.8),pt(az+.30,1.02,.09+h*1.35),pt(az+.72+.1*(k%2),.86,.10+h*1.15)],.092,['#f0741f','#e8641b','#f58432'][k%3],c['hair2'],flat=.62,tip=.04,root=.8,pw=2.0))
        pr.append(clump([pt(-.25,.86,.05),pt(-.32,.74,.10),pt(-.20,.60,.075),pt(-.02,.58,.045)],.042,'#f58432',c['hair2'],flat=.6,tip=.04,root=.8,pw=1.8))
        for az,el,az2,el2,out,r in((-1.05,.66,-1.50,.52,.09,.075),(-1.35,.95,-1.95,.92,.15,.09),(1.05,.72,1.60,.62,.12,.08),(1.3,1.0,1.9,.95,.16,.09),(.3,1.35,1.4,1.3,.20,.10),(-.6,1.32,-2.0,1.28,.19,.10),
            (2.3,1.05,2.5,.72,.15,.10),(-2.3,1.05,-2.5,.72,.15,.10),(3.1,1.0,3.1,.62,.15,.105),(1.8,.72,2.0,.36,.08,.08),(-1.8,.72,-2.0,.36,.08,.08),(2.7,.5,2.8,.10,.07,.085),(-2.7,.5,-2.8,.10,.07,.085)):
            pr.append(clump([pt(az,el,.0),pt(mix(az,az2,.25),el+.06,.085),pt(mix(az,az2,.75),el2+.08,out*.9),pt(az2,el2,out)],r,c['hair'],c['hair2'],flat=.55,tip=.05,root=.85,pw=2.4))
        for sd in(1,-1): pr.append(clump([pt(sd*1.18,.45,.02),pt(sd*1.22,.25,.035),pt(sd*1.24,.08,.022)],.035,c['hair'],c['hair2'],flat=.5,tip=.2))
        h=empty('HairTop',head); mkm('Quiff',pr,'hair',h)
        def dyn(q,p): m=np.eye(4); m[0,2]=np.clip(-q[0]*.5,-.12,.12); m[1,2]=np.clip(-q[1]*.5,-.1,.1); setm(h,Ry(m[0,2])@Rx(-m[1,2])@S(1,1,1+np.clip(-q[2]*.6,-.06,.08)))
        return [dyn]
    dn=C(c['den'])
    sp=dict(torso=tp,torsocol=tcol,attach=[(.70,FR-.62,.004,btn),(.70,FR+.62,.004,btn),(.585,FR,.003,pocket)],
        armcol=lambda t:np.where((t<.36)[:,None],np.where((((t*18).astype(int))%2==0)[:,None],C(c['red']),C('#ffffff')),sk),armrad=lambda t:np.where(t<.38,mix(.062,.068,t/.38),mix(.047,.038,ss(.37,1,t))),
        legcol=lambda t:np.where((t<.90)[:,None],dn,C('#bfe6ff')),legrad=lambda t:mix(.092,.058,ss(.2,.9,t)),armmt='skin',legmt='cloth',
        hand=hand(c['skin']),boot=boot('#ffc41f','#ffffff','#ff3b30'),
        head=dict(shape=((.370,.335,.340),[((.62,-.62,-.45),.42,.032),((-.62,-.62,-.45),.42,.032),((0,-.6,-.8),.35,.020)]),col=hc,mel=-.57,
            eye=dict(az=.405,el=-.01,r=(.094,.068,.122),sink=.044,iris='#1c8a5a',lid=mix(sk,C('#d87a6a'),.20),lash='#5a2a12',isz=1.06),brow=dict(el=.50,col=c['hair2'],w=.080,th=.0165),extra=extra))
    return Biped('Leo',sp)
# ------------------------------------------------------------------ PLUSH ANIMALS
def ear(rig,head,M,V,F,cols,mt='fur'):
    e=empty('EarP',head); setm(e,M); mk('EarA',V,F,cols,mt,e); return e
def earshape(L,W,out,inn,th=.028):
    v,F=uvs(26); t=(v[:,2]+1)/2; V=np.stack([v[:,0]*W*(np.sin(np.clip(t,0,1)*pi)**.0)*(1-.35*t),v[:,1]*th+.35*W*(v[:,0]**2)*-1,t*L],1); f=(v[:,1]<-.15)&(np.abs(v[:,0])<.62); c=np.where(f[:,None],C(inn),C(out)); return V,F,c
def make_cow():
    w='#fff6ea'; br='#7a4324'; pk='#ffa3a8'
    def hc(d):
        v=np.tile(C(w),(len(d),1)); v=mix(v,C(br),(1-ss(.47,.56,adist(d,sph(.62,.36))))[:,None]); v=mix(v,C(br),(1-ss(.31,.40,adist(d,sph(-1.7,.1))))[:,None]); mz=adist(d*np.array([.80,1,1.18]),nrm(sph(0,-.44)*np.array([.8,1,1.18]))); v=mix(v,C(pk),(1-ss(.57,.66,mz))[:,None])
        return v
    tp=prof([0,.12,.35,.62,.82,.92,1],[.12,.205,.215,.190,.150,.10,.06],[.11,.180,.190,.165,.130,.09,.055],[0,.02,.035,.02,0,0,0])
    def tcol(q,a):
        f=dfr(a); o=np.tile(C(w),(len(q),1)); s=((a-FR+pi)%(2*pi)-pi)
        for qc,ac,r in((.68,-1.15,.17),(.22,1.35,.19),(.62,2.35,.16),(.25,-2.3,.18),(.85,.95,.10)): o=mix(o,C(br),(1-ss(.84,1.12,np.hypot((q-qc),np.abs((s-ac+pi)%(2*pi)-pi)*.21)/r))[:,None])
        e=np.hypot((q-.36)/.30,f/.80); return mix(o,C(pk)*np.array([1,1.05,1.05]),(1-ss(.90,1.08,e))[:,None])
    def extra(rig,head):
        for sd in(1,-1):
            M=rig.sh.frame(sd*.23,-.245,.0); sphere('Nostril',(.026,.012,.034),'#b8505e','skin',head,16,M@Ry(sd*.35))
            H=rig.sh.pt(sph(sd*.95,.98),-.02); mkm('Horn',[(*tubeg(bez(H,H+np.array([sd*.05,-.01,.05]),H+np.array([sd*.075,-.02,.125]),n=9),np.array([.040,.040,.038,.034,.030,.025,.020,.014,.006]),14),'#f3d9a4')],'plastic',head)
        es=[]
        for sd in(1,-1):
            b=rig.sh.pt(sph(sd*1.42,.42),-.03); V,F,cc=earshape(.23,.085,br if sd>0 else w,pk); es.append((ear(rig,head,T(*b),V,F,cc),b,sd))
        # curly mop
        rg=np.random.RandomState(3); cur=empty('Curls',head); pr=[]
        for i in range(17):
            az=rg.uniform(-1.05,1.05) if i<11 else rg.uniform(1.6,4.6); el=rg.uniform(.92,1.35) if i<11 else rg.uniform(.95,1.3)
            c0=rig.sh.pt(sph(az,el),.015); n=nrm(c0+np.array([0,-.12 if i<11 else .05,.0])); t=np.linspace(0,1,34); fr=frame((0,0,0),n,(1,0,.1)); R=.046*(1-.35*t); ph=t*2*pi*2.2+rg.rand()*6
            P_=np.stack([R*np.cos(ph),R*np.sin(ph),t*rg.uniform(.12,.17)],1)@fr[:3,:3].T+c0; pr.append((*tubeg(P_,.024*(1-.45*t**3),8),['#ff8a3c','#f27322','#ffa04f'][i%3]))
        mkm('CurlMesh',pr,'hair',cur)
        def dyn(q,p):
            for e,b,sd in es: setm(e,T(*b)@Ry(sd*(1.62+np.clip(-q[2]*3.2,-.6,.7))+np.clip(-q[0]*2,-.4,.4))@Rz(-sd*.25))
            z=1+np.clip(-q[2]*2.2,-.25,.45); setm(cur,T(0,0,.28)@Ry(np.clip(-q[0]*1.6,-.35,.35))@S(1,1,z)@T(0,0,-.28))
        return [dyn]
    def bell(root):
        e=empty('Bell',root); v,f=uvs(20); pr=[(v*np.array([.043,.043,.040]),f,'#ffc21a')]; pr.append((*tubeg(np.stack([.045*np.cos(np.linspace(0,2*pi,24)),.045*np.sin(np.linspace(0,2*pi,24)),np.full(24,-.012)],1),np.full(24,.007),8),'#e79a00')); pr.append((v*.014+np.array([0,-.01,-.043]),f,'#7a4a00')); return mkm('BellM',pr,'gloss',root)
    def tail(root):
        o=mk('CowTail',np.zeros((14*8,3)),grid_faces(14,8),w,'fur',root); tf=sphere('Tuft',(.042,.042,.062),'#ff8a3c','hair',root,14)
        def f(r,H,q,p):
            a=H+np.array([0,.17,.05]); sw=np.clip(-q[0]*3,-.25,.25)+.10*math.sin(p.hx*9); P_=bez(a,a+np.array([0,.17,.0]),a+np.array([sw*.6,.21,-.10]),a+np.array([sw,.20,.06+np.clip(-q[2]*1.2,-.1,.15)]),14); upd(o,tube_rings(P_,np.linspace(.022,.014,14),8)); setm(tf,T(*(P_[-1]+np.array([0,.01,.03]))))
        return f
    red=C('#ff3b30')
    tc=lambda q,a: np.where(((q>.935))[:,None],red,tcol(q,a))
    sp=dict(geo=dict(tl=.42,shx=.175,legx=.10,ftx=.125,hc=.315,la=.235,lb=.225),torso=tp,torsocol=tc,torsomt='fur',vtx=True,attach=[(.90,FR,.030,bell)],armcol=lambda t:np.where((t<.30)[:,None],C(br),C(w)),armrad=lambda t:mix(.070,.055,t),legcol=lambda t:np.tile(C(w),(len(t),1)),legrad=lambda t:mix(.098,.060,ss(.2,.9,t)),armmt='fur',legmt='fur',
        hand=hoof(w,'#8a5a3c'),boot=boot('#ff3b30','#ffffff','#ffe14d',1.06),tail=tail,
        head=dict(shape=((.340,.320,.325),[((.30,-.84,-.42),.44,.075),((-.30,-.84,-.42),.44,.075),((0,-.84,-.5),.35,.03)]),col=hc,mel=-.53,msc=1.0,mt='fur',eye=dict(az=.44,el=.13,r=(.076,.060,.100),sink=.034,iris='#7a4216',lid='#e8b79a',lash='#3a1d14',lashes=True),brow=dict(el=.58,col='#5a2d16',w=.06,th=.013),extra=extra))
    return Biped('Cow',sp)
def lumps(n,seed,r):
    rg=np.random.RandomState(seed); p=nrm(rg.randn(n*30,3)); s=[p[0]]
    for _ in range(n-1): d=np.min(np.stack([np.arccos(np.clip(p@q,-1,1)) for q in s]),0); s.append(p[np.argmax(d)])
    s=np.array(s); return s
def make_sheep():
    wl='#fffaf2'; fc='#ffd9b8'; dk='#e8b48c'
    def hc(d):
        v=np.tile(C(fc),(len(d),1))
        for sg in(1,-1): v=mix(v,C('#ff8d8d'),(.6*np.exp(-(adist(d,sph(sg*.78,-.22))/.18)**2))[:,None])
        return v
    tp=prof([0,.10,.35,.62,.82,.93,1],[.14,.225,.245,.225,.175,.11,.06],[.13,.205,.225,.205,.155,.10,.055],[0,.01,.02,.01,0,0,0])
    ctr=[]; 
    for i,q in enumerate(np.linspace(.06,.90,7)):
        k=[9,11,12,12,11,9,7][i]
        for j in range(k): ctr.append((q,(j+.5*(i%2))*2*pi/k))
    ctr=np.array(ctr)
    def bump(Q,A):
        x=(Q[...,None]-ctr[:,0])*.44; y=((A[...,None]-ctr[:,1]+pi)%(2*pi)-pi)*.20; d=np.sqrt((x*x+y*y)).min(-1); return .060*np.sqrt(np.clip(1-(d/.082)**2,0.0,1))
    def extra(rig,head):
        s=lumps(60,2,.1); pr=[(ell((0,.03,.03),(.34,.31,.33)),wl)]
        for d in s:
            az=math.atan2(d[0],-d[1]); el=math.asin(d[2]); front=abs(az)<1.15 and el<.62 or (abs(az)<1.5 and el<.15) 
            if front or el<-.85: continue
            p=rig.sh.pt(d,.020); pr.append((ell(p,.092),wl))
        ex=lambda p,d:np.maximum(d,-(np.sqrt((p[:,0]/.31)**2+((p[:,1]+.42)/.36)**2+((p[:,2]+.06)/.30)**2)-1)*.3)
        mksdf('WoolCap',pr,'fur',head,k=.022,res=.0125,lo=(-.5,-.42,-.42),hi=(.5,.5,.52),extra=ex)
        for i,(x,z,r) in enumerate(((0,.345,.085),(-.085,.325,.07),(.085,.325,.07),(0,.40,.06))): sphere('Fluff',r,wl,'fur',head,18,T(x,-.20+.02*abs(i-1),z-.02))
        nose(rig,head,'#f0808a',(.034,.024,.024),-.14); es=[]
        for sd in(1,-1): b=rig.sh.pt(sph(sd*1.30,.16),-.01); V,F,cc=earshape(.20,.066,fc,'#ff9f9f'); es.append((ear(rig,head,T(*b),V,F,cc),b,sd))
        pr=[]
        for i in range(5): a=i*2*pi/5; v,f=uvs(14); pr.append((v*np.array([.034,.014,.034])+np.array([math.cos(a)*.040,0,math.sin(a)*.040]),f,'#ff6fae'))
        v,f=uvs(14); pr.append((v*np.array([.026,.02,.026])+np.array([0,-.006,0]),f,'#ffd21f')); fl=mkm('HairFlower',pr,'plastic',head); setm(fl,T(.22,-.235,.30)@Rz(.65)@Rx(-.45))
        def dyn(q,p):
            for e,b,sd in es: setm(e,T(*b)@Ry(sd*(1.95+np.clip(-q[2]*4,-.9,.6))+np.clip(-q[0]*2,-.4,.4))@Rz(-sd*.3))
        return [dyn]
    def tail(root):
        o=sphere('SheepTail',(.09,.08,.09),wl,'fur',root,18); return lambda r,H,q,p: setm(o,T(*(H+np.array([np.clip(-q[0],-.05,.05),.23,.10+np.clip(-q[2]*.6,-.04,.05)]))))
    sp=dict(geo=dict(tl=.40,shx=.185,legx=.10,ftx=.12,hc=.30,la=.215,lb=.205),torso=tp,bump=bump,res=(64,110),torsocol=lambda q,a:np.tile(C(wl),(len(q),1)),torsomt='fur',vtx=True,armcol=lambda t:np.where((t<.40)[:,None],C(wl),C(fc)),armrad=lambda t:np.where(t<.42,.078+.008*np.sin(t*60),mix(.05,.045,t)),legcol=lambda t:np.tile(C(fc),(len(t),1)),legrad=lambda t:mix(.088,.056,ss(.2,.9,t)),armmt='fur',legmt='fur',
        hand=hoof(fc,'#a8694a',.88),boot=boot('#22b8cf','#ffffff','#ff6fae'),tail=tail,
        head=dict(shape=((.315,.300,.315),[((0,-.86,-.42),.55,.045)]),col=hc,mel=-.52,mt='fur',msc=.95,eye=dict(az=.40,el=.045,r=(.072,.058,.094),sink=.032,iris='#3f7fd6',lid='#f7c7a4',lash='#5a3a2a',lashes=True),extra=extra))
    return Biped('Sheep',sp)
def make_horse():
    b='#d98a3d'; cr='#fff0d2'; mn='#fff3c4'; mn2='#f5c86a'
    def hc(d):
        v=np.tile(C(b),(len(d),1)); az=np.arctan2(d[:,0],-d[:,1]); el=np.arcsin(np.clip(d[:,2],-1,1)); v=mix(v,C(cr),((1-ss(.13,.22,np.abs(az)))*ss(-.45,-.35,el))[:,None]); mz=adist(d*np.array([.92,1,1.1]),nrm(sph(0,-.56)*np.array([.92,1,1.1]))); v=mix(v,C(cr),(1-ss(.42,.54,mz))[:,None])
        for sg in(1,-1): v=mix(v,C('#ff8a6a'),(.45*np.exp(-(adist(d,sph(sg*.95,-.14))/.15)**2))[:,None])
        return v
    tp=prof([0,.12,.35,.62,.82,.92,1],[.115,.180,.185,.170,.145,.10,.07],[.105,.160,.168,.150,.120,.09,.065],[0,.012,.022,.012,0,0,0])
    def tcol(q,a): f=dfr(a); e=np.hypot((q-.38)/.32,f/.75); return mix(C(b)[None],C(cr)[None],(1-ss(.90,1.08,e))[:,None])
    def bandana(root):
        a=np.linspace(-1,1,9); V=[];F=[]; pr=[(*tubeg(np.stack([.115*np.sin(np.linspace(0,2*pi,30)),.03+.105*-np.cos(np.linspace(0,2*pi,30)),np.zeros(30)],1),np.full(30,.026),10),'#1f8fe0')]
        T3=np.array([[-.115,-.085,.0],[.115,-.085,.0],[0,-.145,-.17],[-.115,-.065,.0],[.115,-.065,.0],[0,-.12,-.165]]); pr.append((T3,[np.array([[0,2,1],[3,4,5]]),np.array([[0,3,5,2],[1,2,5,4],[0,1,4,3]])],'#1f8fe0'))
        for x,z in((0,-.05),(-.04,-.03),(.04,-.03),(0,-.105)): v,f=uvs(10); pr.append((v*np.array([.012,.006,.012])+np.array([x,-.100+z*.36-.006,z]),f,'#ffffff'))
        return mkm('Bandana',pr,'cloth',root)
    def extra(rig,head):
        for sd in(1,-1): sphere('Nostril',(.024,.012,.034),'#a8623c','skin',head,14,rig.sh.frame(sd*.20,-.33,.0)@Ry(sd*.35))
        es=[]
        for sd in(1,-1): bb=rig.sh.pt(sph(sd*.85,1.05),-.02); V,F,cc=earshape(.20,.062,b,'#ffb58a',.03); es.append((ear(rig,head,T(*bb),V,F,cc),bb,sd))
        m=empty('Mane',head); pr=[]; pt=lambda az,el,o: rig.sh.pt(sph(az,el),o)
        for az,e1,r in((-.42,.52,.055),(-.15,.42,.062),(.14,.46,.062),(.42,.56,.052)): pr.append(clump([pt(0,1.40,.03),pt(az*.5,1.12,.09),pt(az*.9,.85,.075),pt(az,e1,.02)],r,mn,mn2,flat=.5,tip=.12))
        for i,el in enumerate(np.linspace(1.45,-.55,8)):
            for sd in(1,-1): b0=rig.sh.pt(nrm([0,math.cos(el),math.sin(el)]),-.01); pr.append(clump([b0,b0*1.0+np.array([sd*.02,.09,.05]),b0+np.array([sd*.11,.10,-.02]),b0+np.array([sd*.15,.05,-.13])],.062,mn,mn2,flat=.6,tip=.1))
        mkm('ManeMesh',pr,'hair',m)
        def dyn(q,p):
            for e,bb,sd in es: setm(e,T(*bb)@Ry(sd*(.28+np.clip(-q[2]*2.6,-.35,.5))+np.clip(-q[0]*1.5,-.3,.3))@Rx(np.clip(q[1]*2,-.3,.3)))
            setm(m,Ry(np.clip(-q[0]*.5,-.1,.1))@S(1,1,1+np.clip(-q[2]*.5,-.05,.08)))
        return [dyn]
    def tail(root):
        e=empty('HTail',root); mkm('HTailM',[clump([(0,0,0),(dx,.14,.08),(dx*2,.24,-.08),(dx*2.4,.20,-.30)],.062,mn,mn2,flat=.8,tip=.08,root=.6) for dx in(-.03,0,.03)],'hair',e)
        return lambda r,H,q,p: setm(e,T(*(H+np.array([0,.15,.06])))@Ry(np.clip(-q[0]*4,-.7,.7))@Rx(np.clip(-q[2]*3,-.5,.6)))
    sp=dict(geo=dict(tl=.43,shx=.165,legx=.092,ftx=.112,hc=.345,la=.245,lb=.235),torso=tp,torsocol=tcol,torsomt='fur',vtx=True,attach=[(.965,FR,-.03,lambda r:empty('x',r))],armcol=lambda t:np.tile(C(b),(len(t),1)),armrad=lambda t:mix(.066,.052,t),legcol=lambda t:np.tile(C(b),(len(t),1)),legrad=lambda t:mix(.095,.059,ss(.2,.9,t)),armmt='fur',legmt='fur',
        hand=hoof(cr,'#8a5a3c',.95),boot=boot('#36c46f','#ffffff','#ffe14d',1.04),tail=tail,neckdeco=bandana,
        head=dict(shape=((.285,.290,.345),[((0,-.84,-.52),.48,.200),((0,.2,1),.6,.02)]),col=hc,mel=-.60,mt='fur',msc=.86,eye=dict(az=.56,el=.17,r=(.072,.056,.100),sink=.032,iris='#4a2a12',lid='#e09a55',lash='#3a1d14'),brow=dict(el=.60,col='#a85f22',w=.055,th=.012),extra=extra))
    return Biped('Horse',sp)
# ------------------------------------------------------------------ BIRDS (same pose vector: arms -> wings, mouth -> beak)
class Bird:
    def __init__(s,name,kind='duck',body='#ffd21f',wing='#ffbe0b',acc='#1f8fe0',iris='#2a1a10'):
        s.name=name; s.kind=kind; s.root=empty(name); s.body=empty('B',s.root); s.head=empty('H',s.body); duck=kind=='duck'; hen=kind=='hen'; org='#ff8a14'
        if duck: pr=[(ell((0,.03,.02),(.185,.225,.170)),body),(ell((0,-.09,.06),(.145,.135,.150)),body),(cap((0,.20,.06),(0,.33,.18),.075,.022),body),(cap((0,-.09,.12),(0,-.09,.22),.10,.088),body)]
        elif hen: pr=[(ell((0,.0,.02),(.200,.215,.185)),body),(ell((0,-.08,.08),(.155,.150,.165)),body),(cap((0,.13,.08),(0,.22,.20),.11,.06),body),(cap((0,-.08,.12),(0,-.09,.24),.11,.082),body)]
        else: pr=[(ell((0,.0,.02),(.180,.180,.165)),body),(cap((0,.15,.06),(0,.21,.10),.05,.02),body)]
        mksdf(name+'_Body',pr,'fur',s.body,k=.09,res=.0125,lo=(-.26,-.30,-.22),hi=(.26,.42,.36))
        r=(.172,.160,.165); s.hc=np.array([0,-.10,.36 if kind!='chick' else .25]); s.sh=HeadShape(r); hd=empty('HC',s.head); s.hd=hd
        def hcol(d):
            v=np.tile(C(body),(len(d),1))
            for sg in(1,-1): v=mix(v,C('#ff7a5a'),(.55*np.exp(-(adist(d,sph(sg*.88,-.22))/.19)**2))[:,None])
            return v
        V,F=uvs(40); d=nrm(V); mk('BHead',s.sh.pt(d),F,hcol(d),'fur',hd)
        # beak halves
        w,l,h=(.078,.105,.026) if duck else (.040,.070,.030); s.bk=[]
        for sg in(1,-1):
            v,f=uvs(24); q=v*np.array([w,l,h]); fr=np.clip(-v[:,1],0,1); 
            if duck: q[:,2]+=sg*.012+ (.022*fr**2 if sg>0 else -.004); q[:,0]*=1+.12*fr
            else: q[:,2]=q[:,2]*(1-.6*fr)+(-.012*fr*sg); q[:,0]*=(1-.75*fr**1.5)
            q[:,1]-=.028; q[:,2]=np.maximum(q[:,2],-.004) if sg>0 else np.minimum(q[:,2],.004); q[:,2]+=(.036 if duck else .008)*np.abs(v[:,0])**2.2; col=np.where((sg*v[:,2]<-.12)[:,None],C('#c2362b'),C(org if duck else '#ffab1a')); e=empty('Beak',hd); mk('BeakM',q*(1 if sg>0 else .92),f,col,'plastic',e); s.bk.append(e)
        s.eyes=[Eye(hd,s.sh.frame(sd*(.56 if duck else .60),.26 if duck else .16,-.020),(.050,.038,.066),iris,C(body)*.92,'#3a2410',sd,hen or name.endswith('2'),1.08) for sd in(1,-1)]
        if duck or kind=='chick':
            t=empty('Tuft',hd); s.tuft=t; mkm('TuftM',[clump([(x*.3,.0,.150),(x,.02,.225),(x*2.2,-.03,.265+z)],.024,body,wing,flat=.7,tip=.15) for x,z in((-.02,0),(.0,.03),(.025,0))],'fur',t)
        else:
            t=empty('Comb',hd); s.tuft=t; mkm('CombM',[(ap(T(0,y,z),uvs(16)[0]*np.array([.022,.046,h])),uvs(16)[1],'#ff2d3d') for y,z,h in((-.075,.165,.05),(-.01,.190,.066),(.06,.175,.055))],'skin',t); s.wat=mkm('Wattle',[(ap(T(x,-.150,-.105),uvs(14)[0]*np.array([.024,.018,.042])),uvs(14)[1],'#ff2d3d') for x in(-.022,.022)],'skin',hd)
        if hen:
            s.tf=empty('TF',s.body); cc=[acc,wing,'#ffffff',acc,wing]; mkm('TailF',[clump([(0,.18,.14),(x*.6,.28,.26),(x*1.3,.32,.40-abs(x)*.6)],.055,cc[i],None,flat=.4,tip=.45,up=(1,0,0)) for i,x in enumerate((-.13,-.065,0,.065,.13))],'fur',s.tf)
        if duck: s.sc=mkm('Scarf',[(*tubeg(np.stack([.118*np.sin(np.linspace(0,2*pi,30)),-.09-.118*np.cos(np.linspace(0,2*pi,30)),np.full(30,.205)],1),np.full(30,.028),10),acc),clump([(.02,-.20,.20),(.05,-.25,.13),(.07,-.235,.06)],.034,acc,None,flat=.4,tip=.8)],'cloth',s.body)
        s.wing=[]
        for sd in(1,-1):
            e=empty('W',s.body); pr=[(ell((sd*.012,.02,-.07),(.030,.095,.105)),wing)]+[(cap((sd*.012,.04+.035*i,-.09),(sd*.020,.07+.045*i,-.185+.028*i),.030,.020),wing) for i in range(3)]
            mksdf('Wing',pr,'fur',e,k=.03,res=.010,lo=(-.07,-.12,-.25),hi=(.07,.24,.07)); s.wing.append(e)
        s.foot=[];s.leg=[]
        for sd in(1,-1):
            pr=[(cap((0,.02,.018),(x,-.095,.012),.018,.016),org) for x in(-.050,0,.050)]
            if duck: pr.append((ell((0,-.045,.010),(.058,.062,.010)),org))
            s.foot.append(mksdf('Foot',pr,'plastic',s.root,k=.02,res=.008,lo=(-.09,-.13,-.02),hi=(.09,.07,.05))); s.leg.append(mk('BLeg',np.zeros((6*8,3)),grid_faces(6,8),org,'plastic',s.root))
        s.bh=.215
    def set(s,v,world=(0,0,0),face=0.,scale=1.,hist=None):
        p=PV(v); sq=1+p.sq; setm(s.root,T(*world)@Rz(face)@S(scale)@T(0,0,p.z)@Rz(p.spin)@Ry(p.lean)@Rx(p.pitch)@S(1/math.sqrt(sq),1/math.sqrt(sq),sq))
        q=np.zeros(4) if hist is None else spring(hist,150,8); Bm=T(p.hx,-p.hy,s.bh+p.hz*.8)@Rz(p.hrz*.6+p.cz*.5)@Rx(p.cx*.8)@Ry(p.cy); setm(s.body,Bm)
        setm(s.head,T(*s.hc*np.array([1,1,.72]))); setm(s.hd,Rz(p.nz+p.cz*.3)@Rx(p.nx+np.clip(q[2]*2,-.2,.2))@Ry(p.ny)@T(0,-.01,s.hc[2]*.28))
        o=np.clip(p.mo,0,1); M=s.sh.frame(0,-.22 if s.kind=='duck' else -.14,-.022); setm(s.bk[0],M@Rx(-.30*o)); setm(s.bk[1],M@T(0,0,-.004)@Rx(.62*o))
        for e in s.eyes: e.update(np.clip(p.bl,0,1),np.clip(p.hp,0,1),p.gx,p.gz,p.wide)
        setm(s.tuft,T(0,0,.14)@Ry(np.clip(-q[0]*2,-.4,.4))@S(1,1,1+np.clip(-q[2]*2.5,-.25,.5))@T(0,0,-.14))
        if s.kind=='hen': setm(s.tf,Rx(np.clip(-q[2]*2,-.25,.3))@Ry(np.clip(-q[0],-.2,.2)))
        for k,sd in enumerate((1,-1)):
            z=p.lz if k==0 else p.rz; yy=p.ly if k==0 else p.ry; a=np.clip((z+.84)*1.35,-.05,2.6)+np.clip(-q[2]*3,-.3,.5); setm(s.wing[k],T(sd*(.150 if s.kind!='chick' else .145),-.03,.135)@Rz(-sd*np.clip(yy,-.3,.9)*.7)@Ry(-sd*a))
            fx,fy,fz,fp=(p.flx,p.fly,p.flz,p.flp) if k==0 else (p.frx,p.fry,p.frz,p.frp); fz=max(fz,.10*abs(math.sin(fp+p.pitch))-p.z); Mf=T(sd*(.085+fx*.7),-fy*.8-.02,fz)@Rz(sd*.25)@Rx(fp); setm(s.foot[k],Mf); a0=ap(Bm,[sd*.075,.0,-.10]); b=Mf[:3,3]+np.array([0,.01,.015]); upd(s.leg[k],tube_rings(np.linspace(a0,b,6),np.full(6,.017),8))
    show=Biped.show
# ------------------------------------------------------------------ BUS
class Bus:
    def __init__(s):
        s.name='Bus'; s.root=empty('Bus'); s.body=empty('BusBody',s.root); Y='#ffc814'; R='#ff3f3f'; TL='#12b5c9'; W='#ffffff'; b=s.body; pr=[]
        A=lambda c,sz,r,col,M=None: pr.append((*boxg(c,sz,r,5,M),col))
        A((0,.28,.98),(2.02,3.50,1.02),.26,Y); A((0,-1.62,.90),(1.86,1.15,.86),.34,Y); A((0,.28,.60),(2.06,3.54,.22),.10,'#ff7a1a'); A((0,-1.62,.56),(1.92,1.18,.20),.10,'#ff7a1a')
        for z,h,cl in((1.02,.085,R),(1.105,.085,W),(1.19,.085,TL)): A((0,.30,z),(2.05,3.40,h),.03,cl)
        A((0,.28,1.49),(2.10,3.56,.10),.05,W)   # rim
        for x in(.93,-.93): pr.append((*cylg((x,-1.30,1.45),(x*.96,-1.22,2.60),.050,m=12),R)); pr.append((*cylg((x,1.88,1.45),(x*.96,1.82,2.60),.050,m=12),R)); pr.append((*cylg((x,.35,1.45),(x*.97,.35,2.60),.042,m=12),R))
        n=11; L=3.62; y0=-1.52
        for i in range(n):
            cl=TL if i%2==0 else W; yc=y0+L*(i+.5)/n; A((0,yc,2.70),(2.16,L/n+.002,.20),.04,cl)
            for x in(1.075,-1.075): v,f=uvs(18); pr.append((v*np.array([.035,L/n/2,.13])+np.array([x,yc,2.61]),f,cl))
        for i in range(7):
            cl=TL if i%2==0 else W; v,f=uvs(18); 
            for yy in(y0-.005,y0+L+.005): pr.append((v*np.array([.155,.035,.13])+np.array([-.93+.31*i,yy,2.61]),f,cl))
        A((0,.29,2.82),(1.9,3.3,.12),.06,'#ff8fc0')
        pr.append((*cylg((-.98,-2.24,.47),(.98,-2.24,.47),.115,m=20,bev=.09),W)); pr.append((*cylg((-1.0,2.10,.47),(1.0,2.10,.47),.11,m=20,bev=.09),W))
        for x in(.99,-.99):
            for yy in(-1.35,1.32): t=np.linspace(0,pi,20); pr.append((*tubeg(np.stack([np.full(20,x),yy+np.cos(t)*.53,.42+np.sin(t)*.53],1),np.full(20,.075),10,up=(1,0,0)),'#ff7a1a'))
        A((0,.28,1.50),(1.80,3.26,.10),.02,'#a8571f'); 
        # side flowers
        for x in(1.02,-1.02):
            for yy,cl in((-.45,'#ff6fae'),(.35,'#ffffff'),(.95-.12,'#8e4dff')):
                for i in range(5): a=i*2*pi/5+pi/2; v,f=uvs(14); pr.append((v*np.array([.022,.075,.075])+np.array([x,yy+math.cos(a)*.09,.80+math.sin(a)*.09]),f,cl))
                v,f=uvs(14); pr.append((v*np.array([.035,.06,.06])+np.array([x,yy,.80]),f,'#ffb300'))
        mkm('BusShell',pr,'gloss',b)
        # roof luggage
        q=[(*boxg((.35,.9,3.02),(.8,.62,.42),.06,3),'#f6c445'),(*boxg((.35,.75,3.02),(.82,.05,.44),.02,2),'#c9822b'),(*boxg((.35,1.05,3.02),(.82,.05,.44),.02,2),'#c9822b'),(*boxg((-.42,.95,3.0),(.55,.75,.36),.08,3),'#ff5a5a'),(*boxg((-.42,.95,3.0),(.57,.12,.38),.03,2),'#ffe14d')]
        mkm('Luggage',q,'cloth',b); s.lug=b
        # face
        s.eyes=[]
        for sd in(1,-1): s.eyes.append(Eye(b,T(sd*.47,-2.10,1.16)@Rz(sd*.10),(.285,.20,.315),'#14a0e8','#ffb300','#c25a00',sd,False,1.0))
        for sd in(1,-1): sphere('Cheek',(.15,.05,.11),'#ff8f8f','plastic',b,20,T(sd*.74,-2.155,.78))
        s.mn=30; s.mouth=mk('BMouth',np.zeros((s.mn*2+1,3)),np.stack([np.arange(s.mn*2),(np.arange(s.mn*2)+1)%(s.mn*2),np.full(s.mn*2,s.mn*2)],1)[:, ::-1],'#5a0f1c','plastic',b); s.lip=mk('BLip',np.zeros((s.mn*2*8,3)),np.concatenate([grid_faces(s.mn*2,8),np.stack([np.r_[(s.mn*2-1)*8+np.arange(8)],(s.mn*2-1)*8+(np.arange(8)+1)%8,(np.arange(8)+1)%8,np.arange(8)],1)]),'#ff7a1a','gloss',b)
        s.ton=sphere('BTongue',(1,1,1),'#ff6f86','skin',b,20); s.tee=mk('BTeeth',np.zeros((4*14,3)),grid_faces(4,14,False)[:, ::-1],'#ffffff','gloss',b)
        # horns
        s.horn=[]; pf=np.array([(.0,.02),(.02,.05),(.10,.055),(.30,.060),(.42,.085),(.50,.14),(.545,.20),(.555,.205),(.548,.185),(.45,.07),(.40,.0)])
        for sd in(1,-1):
            e=empty('Horn',b); m=24; a=np.arange(m)*2*pi/m; V=np.stack([pf[:,1][:,None]*np.cos(a),-pf[:,0][:,None]*np.ones(m),pf[:,1][:,None]*np.sin(a)],-1).reshape(-1,3); mk('HornM',V,grid_faces(len(pf),m),np.repeat(np.array([C('#ffc21a')]*8+[C('#a85a00')]*2),m,0),'metal' if False else 'gloss',e); sphere('Bulb',(.10,.13,.10),R,'plastic',e,18,T(0,.10,0)); setm(e,T(sd*.72,-1.18,3.00)); s.horn.append((e,sd))
        s.steer=empty('Steer',b); t=np.arange(33)*2*pi/32; sp=[(*tubeg(np.stack([.17*np.cos(t),.17*np.sin(t),0*t],1),np.full(33,.024),10,up=(0,0,1)),'#ff4f93')]+[(*cylg((0,0,0),(.16*math.cos(q),.16*math.sin(q),0),.016,m=8,bev=.003),W) for q in(pi/2,pi*7/6,-pi/6)]+[(*cylg((0,0,-.45),(0,0,.02),.022,m=10,bev=.004),W)]
        v,f=uvs(16); sp.append((v*np.array([.05,.05,.03])+np.array([0,0,.015]),f,'#ffd21f')); mkm('SteerM',sp,'plastic',s.steer)
        # wheels
        s.wh=[]; V,F=uvs(10)
        for x in(.95,-.95):
            for yy in(-1.35,1.32):
                e=empty('Wheel',s.root); sg=1 if x>0 else -1; pr=[(*cylg((-.14,0,0),(.14,0,0),.42,m=36,bev=.09),'#2f3447'),(*cylg((sg*.10,0,0),(sg*.165,0,0),.27,m=30,bev=.03),W)]
                for i in range(6): a=i*pi/3; v,f=uvs(14); pr.append((v*np.array([.025,.075,.075])+np.array([sg*.17,math.cos(a)*.135,math.sin(a)*.135]),f,['#ff6fae','#ffd21f','#12b5c9'][i%3]))
                v,f=uvs(16); pr.append((v*np.array([.05,.08,.08])+np.array([sg*.17,0,0]),f,R)); 
                for i in range(18): a=i*2*pi/18; pr.append((*boxg((0,0,0),(.27,.07,.03),.01,1,T(0,math.cos(a)*.42,math.sin(a)*.42)@Rx(a+pi/2)),'#2f3447'))
                mkm('WheelM',pr,'plastic',e); s.wh.append((e,x,yy))
    def seat(s,i,w):
        """world matrix of standing spot i inside the tub (moves with the body)"""
        
        if not isinstance(i,int): return s.Mb@T(*i)
        x,y=[(.46,-.68),(-.46,-.68),(.46,-.05),(-.46,-.05),(.46,.85),(-.46,.85),(0,-.72),(0,.4)][i]; return s.Mb@T(x,y,.97)
    def set(s,world=(0,0,0),face=0.,z=0.,sq=0.,pitch=0.,roll=0.,roll_wheel=0.,steer=0.,mo=.2,sm=1.,bl=0.,hp=0.,gx=0.,gz=0.,wide=0.,horn=0.,yaw=0.,hop=0.):
        M=T(*world)@Rz(face); setm(s.root,M); q=1+sq; L=T(0,0,.35+z+hop)@Rz(yaw)@Rx(pitch)@Ry(roll)@S(1/math.sqrt(q),1/math.sqrt(q),q)@T(0,0,-.35); setm(s.body,L); s.Mb=M@L
        for e,x,y in s.wh: setm(e,T(x,y,.42+hop)@Rz(steer if y<0 else 0)@Rx(roll_wheel))
        setm(s.steer,T(.46,-1.14,1.63)@Rx(.75)@Rz(steer*2.2)@S(.88))
        for e in s.eyes: e.update(np.clip(bl,0,1),np.clip(hp,0,1),gx,gz,wide)
        for e,sd in s.horn: setm(e,T(sd*.72,-1.18,3.00)@Rz(sd*.22)@S(1+.35*horn,1+.8*horn,1+.35*horn))
        n=s.mn*2; a=np.arange(n)*2*pi/n; W=.44*(1-.15*mo); c,sn=np.cos(a),np.sin(a); vv=sm*(.13*c*c-.05)+np.where(sn>0,.035+.03*mo,.05+.26*mo)*sn; yy=lambda x,zz: -2.196+.10*np.abs(x/.9)**3-.0+.15*np.clip(.72-zz-.12,0,1)**2
        X=W*c; Z=.72+vv-.03; V=np.stack([X,np.full(n,-2.203)+.06*(X/.9)**2,Z],1); upd(s.mouth,np.concatenate([V,[[0,-2.200,.68+sm*-.03-.05*mo]]])); Pc=np.concatenate([V[-1:],V,V[:1]]); t=nrm(Pc[2:]-Pc[:-2]); N=np.array([0,-1.,0]); Bn=np.cross(t,N); k=np.arange(8)*2*pi/8
        upd(s.lip,(V[:,None]+.026*(np.cos(k)[None,:,None]*N+np.sin(k)[None,:,None]*Bn[:,None])).reshape(-1,3)); zl=.72-.08*sm*.6-.03-.05-.26*mo; setm(s.ton,T(0,-2.195,zl+.05*mo+.01)@S(.20*W/.44,.03,max(.10*mo,.001)))
        th=np.linspace(.14*pi,.86*pi,14); x=W*np.cos(th)*.98; zt=.72+sm*(.13*np.cos(th)**2-.05)+(.035+.03*mo)*np.sin(th)-.03-.004; h=np.minimum((.05+.26*mo)*np.sin(th)*.5,.065)*ss(.05,.3,mo)+1e-4; upd(s.tee,np.stack([np.stack([x,np.full(14,-2.212+(.0 if h.max()>.01 else .05)),zt-h*f],1) for f in(0,.33,.66,1)]).reshape(-1,3))
    show=Biped.show
