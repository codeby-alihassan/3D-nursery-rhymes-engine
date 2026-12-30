import sys; sys.path.insert(0,'/home/user/beepbeep/scripts')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb.moves import *; from bb.core import *
from PIL import Image
S=Stage(300,300,3,4); im=[]
o='/tmp/claude-0/s/374074741004/scratchpad/prev/'
def shot(nm,v,sc=1.,z=1.1,d=1.75):
    S.begin(40.); S.camk([(0,(.25,-d,z+.05),(0,0,z),30)]); S.act(nm,lambda q:(v,(0,0,0),0.),sc=sc,sing=0,joy=0,blink=False); S.end(); S.sc.render.filepath=o+'_c.png'; bpy.ops.render.render(write_still=True); im.append(Image.open(o+'_c.png').convert('RGB'))
HB=P(ms=.8)
which=sys.argv[1]
if which=='faces':
    for nm in('mimi','leo','cow','sheep','horse'):
        for kw in(dict(mo=0.),dict(mo=.35),dict(mo=.9),dict(mo=.35,mw=.24,mr=.9)): shot(nm,A(P(HB),ms=0) if False else P(HB,**kw))
    c=4
sh=Image.new('RGB',(300*10,300*2)); [sh.paste(q,((i%10)*300,(i//10)*300)) for i,q in enumerate(im)]; sh.save(o+f'close_{which}.png')
