# csheet.py dir ext f0 f1 step cols width out : labelled contact sheet from rendered frames
import sys,os; sys.path.insert(0,'/home/user/beepbeep/scripts'); from bb.timing import f2b; from PIL import Image,ImageDraw
d,ext,a,z,st,c,w,out=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:8]),sys.argv[8]; h=w*9//16
F=[f for f in range(a,z,st) if os.path.exists(f'{d}/f{f:05d}.{ext}')]; R=(len(F)+c-1)//c; s=Image.new('RGB',(c*w,R*h)); D=ImageDraw.Draw(s)
for i,f in enumerate(F): s.paste(Image.open(f'{d}/f{f:05d}.{ext}').convert('RGB').resize((w,h),Image.LANCZOS),(i%c*w,i//c*h)); D.text((i%c*w+3,i//c*h+1),f'{f2b(f):.1f}',fill=(0,0,0))
s.save(out); print(len(F),s.size)
