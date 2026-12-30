import sys; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; from PIL import Image
S=Stage(1920,1080,2,2); im=[]
for b in (141.5,142.2,142.6,143.4): shots.render_beat(S,b); S.sc.render.filepath='/tmp/claude-0/s/374074741004/scratchpad/prev/_z.png'; bpy.ops.render.render(write_still=True); im.append(Image.open(S.sc.render.filepath).convert('RGB'))
sh=Image.new('RGB',(1920,1080)); [sh.paste(q.crop((500,100,1460,640)),((i%2)*960,(i//2)*540)) for i,q in enumerate(im)]; sh.save('/tmp/claude-0/s/374074741004/scratchpad/prev/zoom.png')
