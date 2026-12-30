import sys,time; sys.path.insert(0,'/home/user/beepbeep/scripts'); t0=time.time()
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; from bb.timing import *
S=Stage(1920,1080,2,4); print('BUILD',round(time.time()-t0,1),flush=True)
sc=S.sc; sc.render.image_settings.file_format='PNG'; dg=bpy.context.evaluated_depsgraph_get()
def go(f,tag,save=True):
    t=time.time(); shots.render_beat(S,f2b(f)); a=time.time()-t; sc.cycles.seed=f; sc.render.filepath=f'be/{tag}.png'; t=time.time(); bpy.ops.render.render(write_still=save); return a,time.time()-t
F=[250,2263,4400]
go(F[0]-1,'warm')
for f in F:
    sc.render.resolution_percentage=10; sc.cycles.samples=1; sc.cycles.use_denoising=False; go(f-1,'x'); a,b=go(f,'x'); print('FIXED',f,'pose',round(a,3),'sync+bvh+tiny',round(b,2),flush=True)
    sc.render.resolution_percentage=100
    a,b=go(f,'x'); print('T',f,'spp1 nodenoise',round(b,2),flush=True)
    sc.cycles.samples=2; a,b=go(f,'x'); print('T',f,'spp2 nodenoise',round(b,2),flush=True)
    sc.cycles.use_denoising=True
    for n in (2,4,8,16,32,128):
        sc.cycles.samples=n; a,b=go(f,f'f{f}_s{n}'); print('T',f,'spp',n,'denoise',round(b,2),flush=True)
    vis=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]; print('OBJ',f,len(vis),'polys',sum(len(o.data.polygons) for o in vis),flush=True)
