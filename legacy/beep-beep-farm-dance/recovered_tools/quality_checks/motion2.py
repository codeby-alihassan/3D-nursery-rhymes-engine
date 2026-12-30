import pickle,numpy as np,collections
R=[]; [R.extend(pickle.load(open(f'mo_{k}.pkl','rb'))) for k in range(4)]; R.sort(key=lambda r:r[0]); print(len(R),'frames posed')
G=collections.defaultdict(list)
for A,B in zip(R,R[1:]):
    if A[2]!=B[2] or B[0]!=A[0]+1: continue
    for n,(p,ft,seat,r) in B[3].items():
        if n in A[3]:
            q=A[3][n][0]; d=np.linalg.norm(p-q,axis=1); mv=np.linalg.norm(r[:3,3]-A[3][n][3][:3,3])
            if d[0]>.24+mv: G[(B[2],n,'HEAD jump')].append((round(float(d[0]),2),round(B[1],2)))
            if len(d)>1 and max(d[1:])>.42+mv: G[(B[2],n,'hand jump')].append((round(float(max(d[1:])),2),round(B[1],2)))
            if mv>.45: G[(B[2],n,'ROOT jump')].append((round(float(mv),2),round(B[1],2)))
        elif True: G[(B[2],n,'appears mid-shot')].append((0,round(B[1],2)))
    for n in A[3]:
        if n not in B[3]: G[(B[2],n,'vanishes mid-shot')].append((0,round(B[1],2)))
    c=np.linalg.norm(A[4][:3,3]-B[4][:3,3]); 
    if c>.45: G[(B[2],'camera','jump')].append((round(float(c),2),round(B[1],2)))
for A,B in zip(R,R[1:]):
    if A[2]==B[2] and A[5] is not None and B[5] is not None:
        P0=np.array([[0,-2.2,1.2,1],[0,2,3,1],[0,0,0,1]]).T; x=float(np.linalg.norm((B[5]@P0-A[5]@P0)[:3],axis=0).max())
        if x>.42: G[(B[2],'bus','jump')].append((round(x,2),round(B[1],2)))
rad=dict(mimi=.34,leo=.34,cow=.34,sheep=.33,horse=.32)
for f,b,nm,d,cam,bus,lens in R:
    I=[n for n in d if n in rad]
    for i,n in enumerate(I):
        for m in I[i+1:]:
            x=np.linalg.norm(d[n][0][0]-d[m][0][0]); 
            if x<.60: G[(nm,n+'+'+m,'heads overlap')].append((round(float(x),2),round(b,2)))
    for n in d:
        x=np.linalg.norm(d[n][0][0]-cam[:3,3]); 
        if x<.75: G[(nm,n,'too close to lens')].append((round(float(x),2),round(b,2)))
        if bus is not None and not d[n][2]:
            q=np.linalg.inv(bus)@np.array([*d[n][0][0],1.]); q2=np.linalg.inv(bus)@np.array([*d[n][3][:3,3],1.])
            if abs(q2[0])<1.15 and -2.45<q2[1]<2.2 and q2[2]<1.0: G[(nm,n,'inside bus')].append((round(float(q2[1]),2),round(b,2)))
        lo=min(q[2] for q in d[n][1]); wet=nm in('t09','t10','t11','t12','t14'); 
        if n in rad and not wet and not d[n][2] and lo<-.05: G[(nm,n,'boots under ground')].append((round(float(lo),2),round(b,2)))
for k,v in sorted(G.items()): 
    w=min(v) if 'overlap' in k[2] or 'close' in k[2] or 'under' in k[2] else max(v); print(*k,'| n',len(v),'worst',w,'first',v[0][1],'last',v[-1][1])
