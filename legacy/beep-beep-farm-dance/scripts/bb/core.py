import bpy, numpy as np, math
from mathutils import Matrix, Vector
pi=math.pi
def srgb(h):
    h=h.lstrip('#'); c=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def C(h): return srgb(h) if isinstance(h,str) else np.asarray(h,float)
def ss(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t): return a+(b-a)*t
def nrm(v): v=np.asarray(v,float); return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def T(x,y=None,z=None):
    if y is None: x,y,z=x
    m=np.eye(4); m[:3,3]=(x,y,z); return m
def S(x,y=None,z=None):
    if y is None: y=z=x
    return np.diag([x,y,z,1.])
def Rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1.]])
def Ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s,0],[0,1,0,0],[-s,0,c,0],[0,0,0,1.]])
def Rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1.]])
def ap(M,p): p=np.asarray(p,float); return p@M[:3,:3].T+M[:3,3]
def frame(o,z,x=(1,0,0)):
    """matrix with local z axis along z and local x near x"""
    z=nrm(z); x=np.asarray(x,float); y=np.cross(z,x)
    if np.linalg.norm(y)<1e-4: y=np.cross(z,(0,1,0.))
    y=nrm(y); x=np.cross(y,z); m=np.eye(4); m[:3,0]=x;m[:3,1]=y;m[:3,2]=z;m[:3,3]=o; return m
# ---------- materials
MATS={}
def mat(kind='cloth'):
    if kind in MATS: return MATS[kind]
    m=bpy.data.materials.new('M_'+kind); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; o=b.inputs
    a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='Col'
    def base(): nt.links.new(a.outputs['Color'],o['Base Color'])
    P={'cloth':(.8,.25,0,0),'skin':(.48,.35,0,0),'hair':(.46,.35,0,0),'gloss':(.16,.5,.6,0),'fur':(.9,.15,0,0),'plastic':(.3,.5,.25,0),'matte':(.95,.05,0,0),'metal':(.22,.5,0,1)}
    base()
    if kind in P:
        r,sp,coat,met=P[kind]; o['Roughness'].default_value=r; o['Specular IOR Level'].default_value=sp; o['Coat Weight'].default_value=coat; o['Metallic'].default_value=met
        if kind=='gloss': o['Coat Roughness'].default_value=.05
        if kind in('skin','fur'):   # cheap warm translucency: soft emission of its own hue
            nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=.13 if kind=='skin' else .08
    elif kind=='teeth':
        nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=.45; o['Roughness'].default_value=.3
    elif kind=='emit':
        nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=1.0
    elif kind=='glow':
        nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=2.6
    elif kind=='pop':
        nt.links.new(a.outputs['Color'],o['Emission Color']); o['Emission Strength'].default_value=.45; o['Roughness'].default_value=.3
    elif kind=='water':
        o['Roughness'].default_value=.06; o['Specular IOR Level'].default_value=.6
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.2; n.inputs['Detail'].default_value=2; n.name='wn'; n.noise_dimensions='4D'
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.18; nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],o['Normal'])
        tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
    elif kind=='bubble':
        o['Roughness'].default_value=.05; o['Alpha'].default_value=.35
    elif kind=='cow':
        o['Roughness'].default_value=.85
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=3.4; n.inputs['Detail'].default_value=0
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.545; r.color_ramp.elements[1].position=.56
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs[0],r.inputs[0])
        nt.links.new(r.outputs[0],mx.inputs['Factor']); nt.links.new(a.outputs['Color'],mx.inputs[6]); mx.inputs[7].default_value=(*C('#6b3a22'),1)
        # alpha channel of Col masks patches off
        mm=nt.nodes.new('ShaderNodeMath'); mm.operation='MULTIPLY'; nt.links.new(r.outputs[0],mm.inputs[0]); nt.links.new(a.outputs['Alpha'],mm.inputs[1]); nt.links.new(mm.outputs[0],mx.inputs['Factor'])
        nt.links.new(mx.outputs[2],o['Base Color']); nt.links.new(mx.outputs[2],o['Emission Color']); o['Emission Strength'].default_value=.07
    elif kind=='grass':
        o['Roughness'].default_value=.95; o['Specular IOR Level'].default_value=.05
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.35; n.inputs['Detail'].default_value=3
        n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=9; n2.inputs['Detail'].default_value=2
        ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.35
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.45; r.color_ramp.elements[0].color=(.62,.72,.5,1); r.color_ramp.elements[1].position=.95; r.color_ramp.elements[1].color=(1.18,1.12,.9,1)
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1
        for q in (n,n2): nt.links.new(tc.outputs['Object'],q.inputs['Vector'])
        nt.links.new(n2.outputs[0],ad.inputs[0]); nt.links.new(n.outputs[0],ad.inputs[2]); nt.links.new(ad.outputs[0],r.inputs[0])
        nt.links.new(a.outputs['Color'],mx.inputs[6]); nt.links.new(r.outputs[0],mx.inputs[7]); nt.links.new(mx.outputs[2],o['Base Color'])
    MATS[kind]=m; return m
# ---------- mesh helpers
COLL=None
def set_coll(c):
    global COLL; COLL=c
def link(o,parent=None):
    (COLL or bpy.context.scene.collection).objects.link(o)
    if parent is not None: o.parent=parent
    o.rotation_mode='QUATERNION'
    return o
def empty(name,parent=None):
    o=bpy.data.objects.new(name,None); return link(o,parent)
def setm(o,M): o.matrix_basis=Matrix(M.tolist())
def grid_faces(n,m,wrap=True,off=0):
    i=np.arange(n-1)[:,None]; mm=m if wrap else m-1; j=np.arange(mm)[None,:]
    a=i*m+j; b=i*m+(j+1)%m; c=(i+1)*m+(j+1)%m; d=(i+1)*m+j
    return np.stack([a,b,c,d],-1).reshape(-1,4)+off
def mk(name,V,F,col='#ffffff',mt='cloth',parent=None,normals=None,smooth=True,alpha=None):
    """col: hex | (nv,3) vertex colours | (nf,3) face colours"""
    V=np.asarray(V,np.float32); me=bpy.data.meshes.new(name)
    F=[np.asarray(F)] if not isinstance(F,list) else F
    nf=sum(len(f) for f in F); lt=np.concatenate([np.full(len(f),f.shape[1]) for f in F]).astype(np.int32); lv=np.concatenate([f.ravel() for f in F]).astype(np.int32)
    ls=np.concatenate([[0],np.cumsum(lt)[:-1]]).astype(np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(len(lv)); me.loops.foreach_set('vertex_index',lv)
    me.polygons.add(nf); me.polygons.foreach_set('loop_start',ls)
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.full(nf,smooth))
    cc=C(col) if isinstance(col,str) or np.ndim(col)==1 else np.asarray(col)
    if cc.ndim==1: cc=np.tile(cc,(len(V),1))
    al=np.ones(len(cc)) if alpha is None else np.broadcast_to(alpha,len(cc))
    cc=np.concatenate([cc,al[:,None]],1).astype(np.float32)
    if len(cc)==len(V): at=me.color_attributes.new('Col','FLOAT_COLOR','POINT')
    else:
        assert len(cc)==nf,(name,len(cc),nf,len(V)); at=me.color_attributes.new('Col','FLOAT_COLOR','CORNER'); cc=np.repeat(cc,lt,0)
    at.data.foreach_set('color',cc.ravel())
    if normals is not None: me.normals_split_custom_set_from_vertices(np.asarray(normals,float).tolist())
    me.materials.append(mat(mt)); me.validate()
    o=bpy.data.objects.new(name,me); return link(o,parent)
def upd(o,V):
    me=o.data; me.attributes['position'].data.foreach_set('vector',np.asarray(V,np.float32).ravel()); me.update()
def sphere(name,r=(1,1,1),col='#ffffff',mt='gloss',parent=None,n=24,M=None):
    V,F=uvs(n); r=np.broadcast_to(r,3); o=mk(name,V*r,F,col,mt,parent)
    if M is not None: setm(o,M)
    return o
def uvs(n=24):
    th=np.linspace(0,pi,n//2+1); ph=np.arange(n)*2*pi/n
    V=np.stack([np.sin(th)[:,None]*np.cos(ph),np.sin(th)[:,None]*np.sin(ph),np.cos(th)[:,None]*np.ones(n)],-1).reshape(-1,3)
    return V,grid_faces(n//2+1,n)[:,::-1]
def tube_rings(P,R,m=14,up=(1,0,0),flat=1.0):
    """swept tube. P (n,3), R (n,) or (n,2); returns (n*m,3)"""
    P=np.asarray(P,float); n=len(P); R=np.asarray(R,float)
    if R.ndim==1: R=np.stack([R,R*flat],1)
    t=nrm(np.gradient(P,axis=0)); N=np.zeros((n,3)); u=np.asarray(up,float); u=u-t[0]*(u@t[0]); 
    if np.linalg.norm(u)<1e-3: u=np.cross(t[0],(0,1,.3))
    N[0]=u/np.linalg.norm(u)
    for i in range(1,n):
        v=N[i-1]-t[i]*(N[i-1]@t[i]); N[i]=v/max(np.linalg.norm(v),1e-9)
    Bn=np.cross(t,N); a=np.arange(m)*2*pi/m
    return (P[:,None]+R[:,0,None,None]*np.cos(a)[None,:,None]*N[:,None]+R[:,1,None,None]*np.sin(a)[None,:,None]*Bn[:,None]).reshape(-1,3)
def bez(p0,p1,p2,p3=None,n=10):
    t=np.linspace(0,1,n)[:,None]; p0,p1,p2=map(lambda q:np.asarray(q,float),(p0,p1,p2))
    if p3 is None: return (1-t)**2*p0+2*t*(1-t)*p1+t*t*p2
    p3=np.asarray(p3,float); return (1-t)**3*p0+3*t*(1-t)**2*p1+3*t*t*(1-t)*p2+t**3*p3
def tube(name,P,R,col='#ffffff',mt='cloth',parent=None,m=14,up=(1,0,0),flat=1.0):
    P=np.asarray(P,float);R=np.asarray(R,float)
    # round caps
    V=tube_rings(P,R,m,up,flat); n=len(P); V=np.concatenate([V,P[:1],P[-1:]]); F=grid_faces(n,m)
    j=np.arange(m); c0=np.stack([(j+1)%m,j,np.full(m,n*m)],1); c1=np.stack([(n-1)*m+j,(n-1)*m+(j+1)%m,np.full(m,n*m+1)],1)
    return mk(name,V,[F,np.concatenate([c0,c1])],col,mt,parent)
def merge(parts):
    """parts: list of (V,F,col hex|array) -> V,F(list by size),C"""
    Vs,Cs,F3,F4=[],[],[],[]; o=0
    for V,F,c in parts:
        V=np.asarray(V,float); Vs.append(V); cc=C(c) if isinstance(c,str) else np.asarray(c); Cs.append(np.tile(cc,(len(V),1)) if cc.ndim==1 else cc)
        for f in (F if isinstance(F,list) else [F]): (F3 if f.shape[1]==3 else F4).append(f+o)
        o+=len(V)
    Fs=[np.concatenate(q) for q in (F4,F3) if q]
    return np.concatenate(Vs),Fs,np.concatenate(Cs)
def mkm(name,parts,mt='cloth',parent=None,smooth=True):
    V,F,c=merge(parts); return mk(name,V,F,c,mt,parent,smooth=smooth)
def tubeg(P,R,m=10,up=(1,0,0),flat=1.0):
    P=np.asarray(P,float);n=len(P);V=np.concatenate([tube_rings(P,R,m,up,flat),P[:1],P[-1:]]);j=np.arange(m)
    return V,[grid_faces(n,m),np.concatenate([np.stack([(j+1)%m,j,np.full(m,n*m)],1),np.stack([(n-1)*m+j,(n-1)*m+(j+1)%m,np.full(m,n*m+1)],1)])]
def cylg(p0,p1,r0,r1=None,m=14,bev=.02):
    p0=np.asarray(p0,float);p1=np.asarray(p1,float);r1=r0 if r1 is None else r1;L=np.linalg.norm(p1-p0);d=(p1-p0)/L;b=min(bev,L/3,r0/2,max(r1/2,1e-3))
    P=[p0,p0+d*b*.3,p0+d*b,p1-d*b,p1-d*b*.3,p1]; return tubeg(np.array(P),np.array([r0-b,r0-b*.3,r0,r1,r1-b*.3,r1-b]),m,up=(1,.01,.02))
def boxg(c,s,r=.03,seg=3,M=None):
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=tuple(s),verts=bm.verts)
    if r>0: bmesh.ops.bevel(bm,geom=bm.edges[:]+bm.verts[:],offset=min(r,min(s)*.49),segments=seg,profile=.5,affect='EDGES')
    V=np.array([v.co[:] for v in bm.verts]); bm.verts.index_update(); F={}
    for f in bm.faces: F.setdefault(len(f.verts),[]).append([v.index for v in f.verts])
    bm.free(); Fs=[]
    for k,v in F.items():
        a=np.array(v)
        if k in(3,4): Fs.append(a)
        else:
            for i in range(1,k-1): Fs.append(a[:,[0,i,i+1]])
    if M is not None: V=ap(M,V)
    return V+np.asarray(c,float),Fs
# ---------- SDF modelling
def ell(c,r,M=None):
    c=np.asarray(c,float); r=np.broadcast_to(np.asarray(r,float),3)
    def f(p):
        q=p-c
        if M is not None: q=q@M[:3,:3]
        k0=np.linalg.norm(q/r,axis=-1); k1=np.linalg.norm(q/(r*r),axis=-1); return np.where(k1<1e-9,-r.min(),k0*(k0-1)/np.maximum(k1,1e-9))
    return f
def cap(a,b,ra,rb=None):
    a=np.asarray(a,float);b=np.asarray(b,float);rb=ra if rb is None else rb
    def f(p):
        h=np.clip(((p-a)@(b-a))/((b-a)@(b-a)),0,1); return np.linalg.norm(p-a-h[...,None]*(b-a),axis=-1)-(ra+(rb-ra)*h)
    return f
def sdf(parts,k=.04,res=.015,lo=None,hi=None,extra=None):
    """parts: [(f,color[,k])]; returns V,F,colors,normals"""
    from skimage.measure import marching_cubes
    lo=np.asarray(lo,float);hi=np.asarray(hi,float); ax=[np.arange(lo[i],hi[i]+res,res) for i in range(3)]
    G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3); sh=[len(a) for a in ax]
    def ev(p):
        d=None
        for q in parts:
            e=q[0](p); kk=q[2] if len(q)>2 else k
            if d is None: d=e
            else: h=np.maximum(kk-np.abs(d-e),0)/kk; d=np.minimum(d,e)-h*h*kk*.25
        if extra: d=extra(p,d)
        return d
    D=ev(G).reshape(sh); V,F,_,_=marching_cubes(D,0,spacing=(res,)*3); V=V+lo
    cd=np.stack([q[0](V) for q in parts],1); cols=np.stack([C(q[1]) for q in parts])
    w=np.exp(-(cd-cd.min(1,keepdims=True))/(res*.35)); w/=w.sum(1,keepdims=True); col=w@cols
    e=res*.7; N=np.stack([ev(V+np.eye(3)[i]*e)-ev(V-np.eye(3)[i]*e) for i in range(3)],-1); N=nrm(N)
    V=V-N*ev(V)[:,None]*.8
    return V,F[:,::-1],col,N
def mksdf(name,parts,mt='cloth',parent=None,**kw):
    V,F,c,N=sdf(parts,**kw); 
    # orient faces outward
    a=V[F[:200]]; fn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); 
    if (fn*N[F[:200,0]]).sum()<0: F=F[:,::-1]
    return mk(name,V,F,c,mt,parent,normals=N)
