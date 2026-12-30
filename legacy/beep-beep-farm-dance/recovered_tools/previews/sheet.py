import sys
from PIL import Image
a,b,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; st=max(1,-(-(b-a)//42)); fs=list(range(a,b,st))[:42]; W,H=320,180
im=Image.new('RGB',(7*W,6*H))
for i,f in enumerate(fs):
    try: x=Image.open(f'/home/user/beepbeep/out/frames/f{f:05d}.jpg'); x.draft('RGB',(640,360)); im.paste(x.convert('RGB').resize((W,H),Image.LANCZOS),(i%7*W,i//7*H))
    except Exception as e: print(f,e)
im.save(out,quality=88); print(a,'step',st,'last',fs[-1])
