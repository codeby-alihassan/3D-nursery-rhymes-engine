import sys; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import bb.rig as rig, inspect
from bb.stage import *; from bb import shots
from PIL import Image
S=Stage(960,540,4,2); im=[]; o='/tmp/claude-0/s/374074741004/scratchpad/prev/'
src=inspect.getsource(rig.Eye.update)
for lo in ('-1.25','-1.62'):
    ns=dict(vars(rig)); import textwrap; exec(textwrap.dedent(src).replace('-1.25',lo),ns); rig.Eye.update=ns['update']
    for e in [x for c in S.c.values() if hasattr(c,'eyes') for x in c.eyes]: e.last=None
    for b in (1.5,232.5):
        shots.render_beat(S,b); S.sc.render.filepath=o+'_cr.png'; bpy.ops.render.render(write_still=True); q=Image.open(o+'_cr.png').convert('RGB'); im.append(q)
sh=Image.new('RGB',(1920,1080)); [sh.paste(q,((i//2)*960,(i%2)*540)) for i,q in enumerate(im)]; sh.save(o+'crease.png')
