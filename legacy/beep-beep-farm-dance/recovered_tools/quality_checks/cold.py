# cold vs warm: render a beat first thing in the process, then again after a different shot; both must match
import sys; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; import numpy as np
from PIL import Image
S=Stage(320,180,2,2); o='/tmp/claude-0/s/374074741004/scratchpad/prev/'
bad=0
for b in map(float,sys.argv[1].split(',')):
    im=[]
    for i in range(3):
        if i==2: shots.render_beat(S,b+.02)      # same shot, already visible
        shots.render_beat(S,b); S.sc.render.filepath=o+f'_k{b:g}_{i}.png'; S.sc.cycles.seed=1; bpy.ops.render.render(write_still=True); im.append(np.asarray(Image.open(S.sc.render.filepath).convert('RGB'),float))
    d=[abs(im[0]-im[k]).max(-1) for k in(1,2)]; print(b,'max diff',[int(q.max()) for q in d],'pixels>25:',[int((q>25).sum()) for q in d],flush=True)
