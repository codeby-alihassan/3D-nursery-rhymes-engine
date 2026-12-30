import sys,time; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; from bb.timing import *
S=Stage(1920,1080,2,4); sc=S.sc; c=sc.cycles; sc.render.image_settings.file_format='PNG'
def go(f,tag,seed=None):
    shots.render_beat(S,f2b(f)); c.seed=f if seed is None else seed; sc.render.filepath=f'be/{tag}.png'; t=time.time(); bpy.ops.render.render(write_still=True); return time.time()-t
def fast(on):
    c.use_fast_gi=on
    if on: c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces=3,1,1,1
    else: c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces=8,4,4,8
cam=sc.camera.data
def dof(on): cam.dof.use_dof=on; cam.dof.focus_distance=6; cam.dof.aperture_fstop=2.0
sss=[]
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED' and not n.inputs['Subsurface Weight'].is_linked: sss.append((n,n.inputs['Subsurface Weight'].default_value,n.inputs['Subsurface Scale'].default_value))
def skin(on):
    for n,w,s in sss: n.inputs['Subsurface Weight'].default_value=.3 if on else w; n.inputs['Subsurface Scale'].default_value=.03 if on else s
go(249,'warmB')
# shimmer: same frame, two seeds
for n in (2,16):
    c.samples=n
    for k in (1,2): print('SEED',n,k,round(go(250,f'seed{n}_{k}',1000+k),2),flush=True)
c.samples=4; c.use_denoising=False
for f in (250,4400):
    go(f-1,'warmB'); fast(True); print('Q',f,'fastGI',round(go(f,'q0'),2),flush=True)
    fast(False); go(f,'q'); print('Q',f,'fullGI',round(go(f,f'q{f}_gi'),2),flush=True)
    dof(True); go(f,'q'); print('Q',f,'fullGI+DOF',round(go(f,f'q{f}_dof'),2),flush=True)
    skin(True); go(f,'q'); print('Q',f,'fullGI+DOF+SSS',round(go(f,f'q{f}_sss'),2),flush=True); skin(False); dof(False); fast(True)
fast(False); c.use_denoising=True; c.denoising_quality='HIGH'; c.denoising_prefilter='ACCURATE'; c.samples=32; print('LOOK 250 fullGI 32',round(go(250,'look_full32'),2),flush=True)
c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.samples=64; print('LOOK 250 fullGI 64 adaptive .02',round(go(250,'look_ad64'),2),flush=True)
print('DONE',flush=True)
