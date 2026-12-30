# same pose, two different noise seeds: the difference is what would shimmer on screen
import sys; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; import numpy as np
from PIL import Image
w,h,spp=map(int,sys.argv[1:4]); S=Stage(w,h,spp,2); o='/tmp/claude-0/s/374074741004/scratchpad/prev/'
for b in (40.4,220.6):
    shots.render_beat(S,b); im=[]
    for sd in(1,2): S.sc.cycles.seed=sd; S.sc.render.filepath=o+f'_f{w}_{b:g}_{sd}.png'; bpy.ops.render.render(write_still=True); im.append(np.asarray(Image.open(S.sc.render.filepath).convert('RGB').resize((1920,1080),Image.LANCZOS),float))
    d=abs(im[0]-im[1]).max(-1); print(w,spp,'beat',b,'mean',round(d.mean(),2),'p99',round(np.percentile(d,99),1),'px>30: %.2f%%'%(100*(d>30).mean()),flush=True)
