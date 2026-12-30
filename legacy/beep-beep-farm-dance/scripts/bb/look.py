from .core import *
def setup(w=1920,h=1080,spp=8,threads=4):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'; 
    try: c.denoising_quality='BALANCED'
    except Exception: pass
    c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=1; c.transmission_bounces=1; c.transparent_max_bounces=6; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=2.5; c.sample_clamp_direct=8; c.blur_glossy=1.0
    c.use_fast_gi=True; c.fast_gi_method='ADD' if False else 'REPLACE'; c.ao_bounces_render=1; sc.world and None
    sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.resolution_percentage=100; sc.render.fps=30; sc.render.use_persistent_data=True; sc.render.threads_mode='FIXED'; sc.render.threads=threads
    sc.view_settings.view_transform='Khronos PBR Neutral'; sc.view_settings.exposure=0.0; sc.view_settings.look='None'
    sc.render.image_settings.file_format='PNG'; sc.render.image_settings.compression=15
    return sc
def sky(top='#2f8cf5',hor='#c9ecff',strength=.9):
    w=bpy.data.worlds.new('Sky'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position=0.0; r.color_ramp.elements[0].color=(*C(hor),1); r.color_ramp.elements[1].position=.55; r.color_ramp.elements[1].color=(*C(top),1); e=r.color_ramp.elements.new(.16); e.color=(*C('#86ccff'),1)
    nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=strength
    w.light_settings.distance=6; w.light_settings.ao_factor=1.0; return w
def sun(rot=(.75,-.35,.35),e=3.9,ang=.07,col='#fff1d6',shadow=True,name='Sun'):
    l=bpy.data.lights.new(name,'SUN'); l.energy=e; l.angle=ang; l.color=C(col); l.use_shadow=shadow; o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.rotation_euler=rot; return o
def camera():
    c=bpy.data.cameras.new('Cam'); o=bpy.data.objects.new('Cam',c); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera=o; c.clip_end=600; o.rotation_mode='QUATERNION'; return o
def aim(o,pos,tgt,roll=0,lens=40):
    p=np.asarray(pos,float); t=np.asarray(tgt,float); z=nrm(p-t); x=nrm(np.cross([0,0,1.],z)); y=np.cross(z,x); m=np.eye(4); m[:3,0]=x;m[:3,1]=y;m[:3,2]=z;m[:3,3]=p; m=m@Rz(roll); o.matrix_world=Matrix(m.tolist()); o.data.lens=lens; return m
