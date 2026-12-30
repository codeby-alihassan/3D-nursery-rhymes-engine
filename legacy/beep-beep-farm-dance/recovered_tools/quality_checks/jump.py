# after every asset exists, jump between unrelated shots: first render after the jump must equal a repeat render
import sys; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; import numpy as np
from PIL import Image
if len(sys.argv)>2:   # control: put the old order back
    import bb.stage as st
    from bb.rig import Biped; o_=Biped.show; Stage.act_=Stage.act
    def act(s,name,*a,**k):
        c=s.c[name]; real=c.show; c.show=lambda on:None; r=s.act_(name,*a,**k); del c.show; return r
    Stage.act=act
S=Stage(320,180,2,2); o='/tmp/claude-0/s/374074741004/scratchpad/prev/'; B=list(map(float,sys.argv[1].split(',')))
for b in B: shots.render_beat(S,b)
for b in B:
    im=[]
    for i in range(2): shots.render_beat(S,b); S.sc.render.filepath=o+f'_j{b:g}_{i}{len(sys.argv)}.png'; S.sc.cycles.seed=1; bpy.ops.render.render(write_still=True); im.append(np.asarray(Image.open(S.sc.render.filepath).convert('RGB'),float))
    d=abs(im[0]-im[1]).max(-1); print('CONTROL' if len(sys.argv)>2 else 'fixed',b,'max',int(d.max()),'px>25',int((d>25).sum()),flush=True)
