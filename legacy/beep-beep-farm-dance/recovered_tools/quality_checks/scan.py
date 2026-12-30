# finds damaged, black, frozen or odd frames in the finished 1080p renders
import sys,os,numpy as np; from PIL import Image; from multiprocessing import Pool
D='/home/user/beepbeep/out/frames'; a,b=int(sys.argv[1]),int(sys.argv[2])
def g(f):
    p=f'{D}/f{f:05d}.jpg'
    if not os.path.exists(p): return f,None
    try: im=Image.open(p); sz=im.size; im.draft('RGB',(480,270)); x=np.asarray(im.convert('RGB').resize((240,135)),float); return f,(sz,x)
    except Exception as e: return f,str(e)
if __name__=='__main__':
    with Pool(2) as P: R=dict(P.map(g,range(a,b),chunksize=16))
    miss=[f for f in R if R[f] is None]; bad=[(f,R[f]) for f in R if isinstance(R[f],str)]; ok={f:v for f,v in R.items() if isinstance(v,tuple)}
    print('frames',len(ok),'missing',len(miss),'unreadable',bad,'wrong size',[f for f,v in ok.items() if v[0]!=(1920,1080)])
    print('too dark',[f for f,v in ok.items() if v[1].mean()<60],'identical to previous',[f for f in ok if f-1 in ok and abs(ok[f][1]-ok[f-1][1]).mean()<.05])
    # one-frame glitches: far from both neighbours while the neighbours agree with each other
    G=[]
    for f in ok:
        if f-1 in ok and f+1 in ok:
            p,q,r=(abs(ok[f][1]-ok[f-1][1]).mean(),abs(ok[f][1]-ok[f+1][1]).mean(),abs(ok[f+1][1]-ok[f-1][1]).mean())
            if min(p,q)>1.6*r and min(p,q)>6: G.append((f,round(p,1),round(q,1),round(r,1)))
    print('single-frame glitches',G)
