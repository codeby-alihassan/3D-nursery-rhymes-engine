"""render.py out_dir w h spp threads 'spec' ; spec = a-b[:step] frame ranges or b@beat list, comma separated. Existing frames are skipped (resumable). part k/n picks interleaved chunks."""
import sys,time,os,traceback; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
from bb.stage import *; from bb import shots; from bb.timing import *
out,w,h,spp,th,spec=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),sys.argv[6]; k,n=map(int,(sys.argv[7] if len(sys.argv)>7 else '0/1').split('/')); chunk=int(sys.argv[8]) if len(sys.argv)>8 else 30; ext=sys.argv[9] if len(sys.argv)>9 else 'png'; limit=float(sys.argv[10]) if len(sys.argv)>10 else 1e9
os.makedirs(out,exist_ok=True); F=[]
for q in spec.split(','):
    if q[0]=='b': F.append(int(round(b2t(float(q[1:]))*FPS)))
    else:
        a,_,st=q.partition(':'); a,_,c=a.partition('-'); F+=list(range(int(a),int(c or a)+1,int(st or 1)))
F=[f for i,f in enumerate(F) if (i//chunk)%n==k]; T0_=time.time(); S=Stage(w,h,spp,th); print('built',round(time.time()-T0_,1),flush=True)
if ext=='jpg': S.sc.render.image_settings.file_format='JPEG'; S.sc.render.image_settings.quality=96
t=time.time(); d=0; tp=0
for f in F:
    p=f'{out}/f{f:05d}.{ext}'
    if os.path.exists(p) and os.path.getsize(p)>2000: continue
    if time.time()-T0_>limit: print('time limit',flush=True); break
    q=time.time()
    try: nm=shots.render_beat(S,f2b(f))
    except Exception: print('FAIL',f,round(f2b(f),2)); traceback.print_exc(); continue
    tp+=time.time()-q; tmp=f'{out}/_tmp{k}.{ext}'; S.sc.render.filepath=tmp; S.sc.cycles.seed=f; bpy.ops.render.render(write_still=True); os.replace(tmp,p); d+=1
    if d%50==0: print(f,nm,round((time.time()-t)/d,2),'s/frame',flush=True)
print('done',d,'frames',round((time.time()-t)/max(d,1),2),'s/frame, pose',round(tp/max(d,1),3),flush=True)
