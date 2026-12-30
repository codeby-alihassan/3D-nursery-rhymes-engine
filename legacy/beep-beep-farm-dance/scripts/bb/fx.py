"""Immediate-mode effects: every call describes what exists at beat b; flush() uploads it. Nothing is simulated, so frames can render in any order."""
from .core import *
from .timing import B
import os
PAL=['#ff4f93','#ffcf2e','#22b8cf','#7ed957','#8e4dff','#ff7a3c']
def _star(r=1.,q=.48,th=.34):
    a=np.arange(10)*pi/5+pi/2; rr=np.where(np.arange(10)%2==0,r,r*q); V=np.stack([rr*np.cos(a),np.zeros(10),rr*np.sin(a)],1); V=np.concatenate([V,[[0,-th,0],[0,th,0]]]); i=np.arange(10); return V,np.concatenate([np.stack([i,(i+1)%10,np.full(10,10)],1),np.stack([(i+1)%10,i,np.full(10,11)],1)])
def _heart():
    n=26; t=np.arange(n)*2*pi/n; x=16*np.sin(t)**3/17; z=(13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t))/17; R=[V_ for V_ in (np.stack([x*k,np.full(n,y),z*k+(1-k)*.05],1) for k,y in((.55,-.34),(.9,-.20),(1,0),(.9,.20),(.55,.34)))]; V=np.concatenate(R+[np.array([[0,-.38,.05],[0,.38,.05]])]); i=np.arange(n)
    F3=np.concatenate([np.stack([(i+1)%n,i,np.full(n,5*n)],1),np.stack([4*n+i,4*n+(i+1)%n,np.full(n,5*n+1)],1)]); g=grid_faces(5,n); return V,np.concatenate([F3,g[:,[0,1,2]],g[:,[0,2,3]]])
def _tri(F):
    out=[]
    for f in (F if isinstance(F,list) else [F]): out.append(f if f.shape[1]==3 else np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]))
    return np.concatenate(out)
def _note():
    v,f=uvs(12); a=ap(T(-.18,0,-.7)@Ry(-.35),v*np.array([.42,.24,.30])); s=tubeg(np.array([(.2,0,-.62),(.2,0,.0),(.2,0,.9)]),np.array([.085,.085,.085]),6); g=tubeg(bez((.2,0,.88),(.45,0,.55),(.75,0,.5),(.62,0,.05),n=8),np.array([.09,.13,.14,.13,.11,.08,.05,.02]),6)
    V,F,_=merge([(a,f,'#ffffff'),(*s,'#ffffff'),(*g,'#ffffff')]); return V,_tri(F)
def _ring(): 
    t=np.arange(28)*2*pi/28; P_=np.stack([np.cos(t),0*t,np.sin(t)],1); k=np.arange(6)*2*pi/6; V=(P_[:,None]*(1+.055*np.cos(k))[None,:,None]+np.array([0,.055,0])*np.sin(k)[None,:,None]).reshape(-1,3); i=np.arange(28)[:,None]; j=np.arange(6)[None]; q=lambda a,b:((a%28)*6+b%6); F=np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],-1).reshape(-1,4); return V,_tri(F)
def _ray(): 
    V,F=tubeg(np.array([(0,0,0),(0,0,.12),(0,0,.8),(0,0,1.)]),np.array([.03,.10,.075,.02]),8); return V,_tri(F)
def _sph(n): v,f=uvs(n); return v,_tri(f)
class Swarm:
    def __init__(s,name,V,F,cap,mt,shadow=True,smooth=True):
        s.V=V; s.nv=len(V); s.cap=cap; F=np.concatenate([F+i*s.nv for i in range(cap)]); s.o=mk('Sw_'+name,np.zeros((cap*s.nv,3))+[0,0,-60],F,np.ones((cap*s.nv,3)),mt,None,smooth=smooth); s.o.visible_shadow=shadow; s.q=[]; s.vis=None
    def flush(s,cam=None):
        on=len(s.q)>0
        if on!=s.vis: s.vis=on; s.o.hide_render=s.o.hide_viewport=not on
        if not on: return
        p,sc,R,c=[np.concatenate([x[i] for x in s.q])[:s.cap] for i in range(4)]; n=len(p); sc=sc if cam is None else sc*np.clip((np.linalg.norm(p-cam,axis=1)-.9)/.6,0,1)[:,None]; W=np.zeros((s.cap,s.nv,3)); W[:,:,2]=-60
        W[:n]=np.einsum('nij,vj,nj->nvi',R,s.V,sc)+p[:,None]; upd(s.o,W.reshape(-1,3)); cc=np.ones((s.cap,s.nv,4),np.float32); cc[:n,:,:3]=c[:,None]; s.o.data.color_attributes['Col'].data.foreach_set('color',cc.ravel()); s.q=[]
def rotm(ax,an):
    ax=nrm(ax); c=np.cos(an)[:,None,None]; s=np.sin(an)[:,None,None]; K=np.zeros((len(an),3,3)); K[:,0,1]=-ax[:,2];K[:,0,2]=ax[:,1];K[:,1,0]=ax[:,2];K[:,1,2]=-ax[:,0];K[:,2,0]=-ax[:,1];K[:,2,1]=ax[:,0]; return np.eye(3)*c+s*K+(1-c)*ax[:,:,None]*ax[:,None,:]
def easeback(x,o=1.9):
    x=float(np.clip(x,0,1)); return 1+(o+1)*(x-1)**3+o*(x-1)**2
class FX:
    def __init__(s):
        m=mat('bubble'); nt=m.node_tree; lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35; mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.1; mr.inputs[2].default_value=.75; mr.inputs[3].default_value=.10; mr.inputs[4].default_value=.95; nt.links.new(lw.outputs['Facing'],mr.inputs[0]); nt.links.new(mr.outputs[0],nt.nodes['Principled BSDF'].inputs['Alpha']); a=[n for n in nt.nodes if n.type=='ATTRIBUTE'][0]; nt.links.new(a.outputs[0],nt.nodes['Principled BSDF'].inputs['Emission Color']); nt.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.35
        q=np.array([(-.5,0,-.34),(.5,0,-.34),(.5,.12,.34),(-.5,.12,.34)])
        K=dict(conf=(q,np.array([[0,1,2],[0,2,3]]),800,'pop',False),star=(*_star(),170,'pop',False),heart=(*_heart(),40,'pop',False),note=(*_note(),36,'pop',False),bub=(*_sph(16),60,'bubble',False),drop=(*_sph(10),460,'pop',False),puff=(*_sph(14),170,'cloud',False),ring=(*_ring(),24,'pop',False),ray=(*_ray(),64,'glow',False))
        s.K={k:Swarm(k,v[0],v[1],v[2],v[3],v[4],k not in('conf','star')) for k,v in K.items()}; s.words={}; s.wq=[]; s.pr={}; s.pu=set(); s.font=None
    def add(s,kind,p,sc,R=None,col='#ffffff'):
        p=np.atleast_2d(np.asarray(p,float)); n=len(p)
        if n==0: return
        sc=np.asarray(sc,float); sc=np.broadcast_to(sc[:,None] if sc.ndim==1 and len(sc)==n and n!=3 else sc,(n,3)) if sc.ndim<2 else sc
        R=np.tile(np.eye(3),(n,1,1)) if R is None else R; 
        if isinstance(col,str): c=np.tile(C(col),(n,1))
        else: c=np.asarray(col,float); c=np.tile(c,(n,1)) if c.ndim==1 else c
        s.K[kind].q.append((p,sc,R,c))
    def burst(s,kind,b,b0,pos,n=40,spd=3.,dir=(0,0,1),cone=1.,g=-4.,k=1.8,life=3.,size=.05,seed=0,cols=None,grow=.12,floor=None,box=(0,0,0),spin=1.):
        """n particles leaving pos at beat b0. cone 0=beam 1=hemisphere 2=sphere. life in beats"""
        u=(b-b0)/life
        if u<0 or u>=1: return
        rg=np.random.RandomState((int(seed)*7919+int(b0*64)*31+len(kind)*977)%2**31); t=(b-b0)*B; d=nrm(rg.normal(size=(n,3))); D=nrm(np.asarray(dir,float)); d=nrm(D*(1.0-min(cone,2)/2)*1.6+d*min(cone,2)*.6+ (D*.0)); 
        if cone<=1: d=np.where((d@D)[:,None]<0,d-2*(d@D)[:,None]*D,d)
        v=d*spd*rg.uniform(.45,1.,n)[:,None]; e=(1-math.exp(-k*t))/k; p=np.asarray(pos,float)+rg.uniform(-1,1,(n,3))*np.asarray(box)+v*e+np.array([0,0,1.])*(g/k)*(t-e); 
        if kind in('conf',): p[:,0]+=.06*np.sin(t*5+np.arange(n)); 
        if floor is not None: p[:,2]=np.maximum(p[:,2],floor)
        sc=size*rg.uniform(.65,1.25,n)*np.clip(t/ (grow*B+1e-4),0,1)*np.clip((1-u)/.22,0,1); s._go(kind,p,sc,rg,t*spin,cols)
    def _go(s,kind,p,sc,rg,t,cols):
        n=len(p); cl=np.array([C(c) for c in (cols or (PAL if kind in('conf','star','heart','note') else ['#ffffff']))])[rg.randint(0,len(cols or (PAL if kind in('conf','star','heart','note') else [1])),n)]
        if kind=='conf': R=rotm(rg.normal(size=(n,3)),rg.uniform(0,6,n)+t*rg.uniform(4,11,n))
        elif kind in('star','heart','note'): R=rotm(np.array([[0,1.,0]]).repeat(n,0),.45*np.sin(rg.uniform(0,6,n)+t*rg.uniform(2,5,n)))
        else: R=None
        s.add(kind,p,sc[:,None]*np.ones(3),R,cl)
    def rain(s,kind,b,c,size,n=150,v=1.1,sz=.055,seed=1,cols=None,freeze=None):
        """endless fall inside a box centred at c"""
        rg=np.random.RandomState(seed); t=(b if freeze is None else min(b,freeze))*B; w,d,h=size; p=np.stack([rg.uniform(-w/2,w/2,n),rg.uniform(-d/2,d/2,n),rg.uniform(0,h,n)],1); vv=v*rg.uniform(.7,1.3,n); z=(p[:,2]-vv*t)%h; p[:,2]=z; p[:,0]+=.12*np.sin(t*rg.uniform(1.5,3,n)+rg.uniform(0,6,n)); s._go(kind,p+np.asarray(c,float),sz*rg.uniform(.7,1.3,n)*np.clip(np.minimum(z,h-z)/.25,0,1),rg,t,cols)
    def rings(s,b,b0,pos,dir,n=3,r=.22,d=1.1,col='#ffe14d',life=1.1):
        for i in range(n):
            u=(b-b0-i*.16)/life
            if 0<u<1: 
                D=nrm(np.asarray(dir,float)); M=frame((0,0,0),D)[:3,:3]@Rx(pi/2)[:3,:3]; q=r*(.45+1.5*u); s.add('ring',np.asarray(pos,float)+D*(.05+d*(1-(1-u)**2)),np.array([[q,q*(1-u)*1.1,q]]),M[None],C(col))
    def rays(s,b,b0,pos,n=9,r0=.36,L=.42,ax=(0,-1,0),col='#fff3a0',life=.75,th=.55,sx=1.,sz=1.,fan=None,fr=None):
        """cartoon flash lines radiating around a point, in the plane facing ax"""
        u=(b-b0)/life
        if u<0 or u>=1: return
        M=frame((0,0,0),ax)[:3,:3] if fr is None else fr; a=np.arange(n)*2*pi/n+.2 if fan is None else np.linspace(*fan,n); d=(np.stack([np.cos(a)*sx,np.sin(a)*sz,0*a],1))@M.T; e=1-(1-u)**3; p=np.asarray(pos,float)+d*(r0+L*.9*e); l=L*math.sin(pi*min(1,u*1.02+.06))+1e-3; R=np.stack([frame((0,0,0),q)[:3,:3] for q in d]); s.add('ray',p,np.tile([th*L*.8,th*L*.8,l],(n,1)),R,C(col))
    # ---- 3D pop words
    def _letter(s,ch,col,edge):
        if s.font is None: s.font=bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'fredoka-latin-700-normal.ttf'))
        out=[]
        for off,ext,bev,c,y in((0,.05,.018,col,0),(.052,.035,.012,edge,.05)):
            cu=bpy.data.curves.new('txt','FONT'); cu.font=s.font; cu.body=ch; cu.size=1; cu.extrude=ext; cu.bevel_depth=bev; cu.bevel_resolution=2; cu.resolution_u=6; cu.offset=off; cu.align_x='CENTER'; o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); dg.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
            V=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); at=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); cc=np.tile(np.r_[C(c),1],(len(V),1)); at.data.foreach_set('color',cc.astype(np.float32).ravel()); me.materials.clear(); me.materials.append(mat('pop')); q=bpy.data.objects.new('L_'+ch,me); link(q); q.visible_shadow=False; out.append((q,V,y))
        w=out[1][1]; w=(w[:,0].max()-w[:,0].min()) if len(w) else .25; return out,w
    def word(s,text,b,b0,b1,x=0.,y=.6,size=.3,cols=None,rot=0.,edge='#ffffff',wob=1.,d=1.):
        if b<b0-.02 or b>=b1: return
        s.wq.append((text,b,b0,b1,x,y,size,tuple(cols or PAL),rot,edge,wob,d))
    def _flushw(s,camM,lens):
        used=set(); cnt={}
        for text,b,b0,b1,x,y,size,cols,rot,edge,wob,d in s.wq:
            k=(text,cols,edge); i=cnt.get(k,0); cnt[k]=i+1; k=(*k,i)
            if k not in s.words:
                r=empty('Word'); L=[]; cx=0
                for j,ch in enumerate(text):
                    if ch==' ': cx+=.34; continue
                    o,w=s._letter(ch,cols[j%len(cols)],edge); 
                    for q,_,_ in o: q.parent=r
                    L.append((o,cx+w/2,j)); cx+=w*.90
                s.words[k]=(r,L,cx)
            r,L,cx=s.words[k]; used.add(k); hw=18/lens*d; hh=hw*9/16; w2=cx*size*.5*(abs(math.cos(rot))+.02); size=min(size,.90/(cx*.5)); w2=min(w2,.90); x=float(np.clip(x,-.95+w2,.95-w2)); h2=.44*size*16/9+abs(math.sin(rot))*w2; y=float(np.clip(y,-.95+h2,.95-h2)); setm(r,camM@T(x*hw,y*hh,-d)@Rz(rot)@S(size*hw)); out=np.clip((b1-b)/.22,0,1)
            for o,lx,j in L:
                a=(b-b0+.12)-j*.05; sc=max(easeback(a/.34,2.6)*out,1e-3); hop=.10*wob*abs(math.sin((b-j*.12)*pi)); tw=.10*wob*math.sin(b*pi+j*1.3)
                for q,_,_ in o:
                    if q.hide_viewport: q.hide_render=q.hide_viewport=False   # unhide BEFORE posing, or the first frame keeps a stale transform
                for q,V,yb in o: setm(q,T(lx-cx/2,-.33+hop,-yb)@Rz(tw)@S(sc))
        for k,(r,L,_) in s.words.items():
            if k not in used:
                for o,_,_ in L:
                    for q,_,_ in o: q.hide_render=q.hide_viewport=True
        s.wq=[]
    # ---- props
    def prop(s,name,M):
        if name not in s.pr: s.pr[name]=PROPS[name.split('#')[0]]()
        o=s.pr[name]; s.pu.add(name)
        if o.hide_viewport: o.hide_render=o.hide_viewport=False
        setm(o,M)
    def flush(s,camM,lens):
        for k,q in s.K.items(): q.flush(None if k in('ring','ray','bub') else np.asarray(camM)[:3,3])
        s._flushw(camM,lens)
        for k,o in s.pr.items(): o.hide_render=o.hide_viewport=k not in s.pu
        s.pu=set()
# ------------------------------------------------------------------ props (one mesh each)
def p_mic():
    pr=[(*tubeg(np.array([(0,0,-.16),(0,0,-.15),(0,0,.10),(0,0,.14)]),np.array([.012,.020,.036,.030]),12),'#4fbd35')]
    for i in range(14): a=i*2*pi/14; v,f=uvs(10); pr.append((ap(T(0,0,.17)@Rz(a)@T(.075,0,.0)@Ry(-.55),v*np.array([.050,.026,.012])),f,['#ffcf2e','#ffb300'][i%2]))
    v,f=uvs(18); pr.append((v*np.array([.060,.060,.050])+np.array([0,0,.185]),f,'#7a4320')); return mkm('Mic',pr,'fur')
def p_shades():
    V,F=_star(1,.55,.10); pr=[]
    for x in(.128,-.128): pr.append((V*np.array([.150,.12,.150])+np.array([x,0,0]),F,'#ff4f93')); pr.append((V*np.array([.108,.22,.108])+np.array([x,-.006,0]),F,'#2b1a52'))
    pr.append((*boxg((0,.0,.02),(.09,.02,.022),.008,1),'#ff4f93'))
    for x in(.255,-.255): pr.append((*boxg((x,.13,.03),(.018,.28,.020),.006,1),'#ff4f93'))
    return mkm('Shades',pr,'gloss',smooth=False)
def _hat(c1,c2):
    def f():
        n=24; pr=[]; k=9; a=np.arange(n)*2*pi/n; V=[];Fc=[]
        z=np.linspace(0,.36,k+1); r=.145*(1-z/.36)+.004; V=np.concatenate([np.stack([q*np.cos(a),q*np.sin(a),np.full(n,h)],1) for q,h in zip(r,z)]); ff=grid_faces(k+1,n); j=np.arange(n)[None].repeat(k,0); i=np.arange(k)[:,None].repeat(n,1); w=(((j+i*1.5)//4)%2==0).ravel(); vc=np.tile(C(c1),(len(V),1)); jj=np.tile(np.arange(n),k+1); ii=np.repeat(np.arange(k+1),n); vc[((jj+ii*2)//4)%2==0]=C(c2)
        pr.append((V,ff,vc)); v,g=uvs(12); pr.append((v*.050+np.array([0,0,.37]),g,'#ffffff'))
        for q in range(12): b=q*2*pi/12; pr.append((v*.026+np.array([.146*math.cos(b),.146*math.sin(b),.005]),g,'#ffffff'))
        return mkm('Hat',pr,'fur')
    return f
def p_wool():
    rg=np.random.RandomState(4); pr=[]
    for i in range(16): a=rg.uniform(0,2*pi); e=rg.uniform(.1,1.4); v,f=uvs(12); pr.append((v*rg.uniform(.085,.125)+np.array([math.cos(a)*math.cos(e)*.19,math.sin(a)*math.cos(e)*.17,math.sin(e)*.13]),f,'#ffffff'))
    return mkm('WoolHat',pr,'cloud')
def p_beard():
    pr=[]
    for x,z,r in((-.20,.03,.070),(-.15,-.05,.082),(-.07,-.10,.090),(.02,-.12,.095),(.10,-.09,.088),(.17,-.04,.078),(.21,.04,.066),(-.03,-.18,.07),(.05,-.19,.06)): v,f=uvs(12); pr.append((v*r+np.array([x,.02-.0*abs(x)+.35*x*x*3,z]),f,'#ffffff'))
    return mkm('Beard',pr,'cloud')
def p_puddle():
    v,f=uvs(40); a=np.arctan2(v[:,1],v[:,0]); w=v*np.array([1,1,.018]); w[:,:2]*=(1+.09*np.sin(a*3+.5)+.05*np.sin(a*5))[:,None]; return mk('Puddle',w,f,mix(C('#2fa8ee'),C('#9be8f5'),ss(.7,1.05,np.hypot(w[:,0],w[:,1]))[:,None]),'water')
def p_box():
    pr=[(*boxg((0,0,.28),(.9,.7,.56),.05,2),'#b8743a')]
    for z in(.08,.28,.48): pr.append((*boxg((0,-.352,z),(.86,.02,.13),.01,1),'#d9954f'))
    for x in(-.40,.40): pr.append((*boxg((x,-.36,.28),(.09,.03,.54),.01,1),'#8a4f22'))
    return mkm('Crate',pr,'cloth')
PROPS=dict(mic=p_mic,shades=p_shades,hat0=_hat('#ff4f93','#ffcf2e'),hat1=_hat('#22b8cf','#ffffff'),hat2=_hat('#8e4dff','#7ed957'),hat3=_hat('#ff7a3c','#22b8cf'),wool=p_wool,beard=p_beard,puddle=p_puddle,crate=p_box)
