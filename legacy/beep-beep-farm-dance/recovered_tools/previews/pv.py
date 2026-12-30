# pv.py name w "beats" cols : render given beats at low res in 2 processes and build a labelled contact sheet
import sys,subprocess,os,glob; from PIL import Image,ImageDraw
S='/tmp/claude-0/s/374074741004/scratchpad'; sys.path.insert(0,'/home/user/beepbeep/scripts'); from bb.timing import b2t,FPS
name,w,beats,cols=sys.argv[1],int(sys.argv[2]),sys.argv[3].split(','),int(sys.argv[4]); spp=sys.argv[5] if len(sys.argv)>5 else '2'; o=f'{S}/pv_{name}'; subprocess.run(['rm','-rf',o]); h=w*9//16
L=[]
for b in beats:
    if '-' in b: a,r=b.split('-'); c,_,st=r.partition(':'); st=float(st or 1); x=float(a); 
    else: L.append(float(b)); continue
    while x<=float(c)+1e-6: L.append(round(x,3)); x+=st
P=[subprocess.Popen(f"{S}/vb/bin/python /home/user/beepbeep/scripts/render.py {o} {w} {h} {spp} 2 {','.join('b%g'%x for x in L)} {k}/2 1 2>&1 | grep -vE 'CUEW|Saved|Fra:|^$' | tail -25",shell=True) for k in(0,1)]; [p.wait() for p in P]
R=(len(L)+cols-1)//cols; sh=Image.new('RGB',(cols*w,R*h)); d=ImageDraw.Draw(sh)
for i,b in enumerate(L):
    f=f'{o}/f{int(round(b2t(b)*FPS)):05d}.png'
    if os.path.exists(f): sh.paste(Image.open(f).convert('RGB'),((i%cols)*w,(i//cols)*h)); d.text(((i%cols)*w+4,(i//cols)*h+2),f'{b:g}',fill=(0,0,0))
sh.save(f'{S}/prev/{name}.png'); print(sh.size)
