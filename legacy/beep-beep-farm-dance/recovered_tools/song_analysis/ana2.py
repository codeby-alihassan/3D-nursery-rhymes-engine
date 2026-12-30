import librosa,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
y,sr=librosa.load('/home/user/beepbeep/audio/Beep Beep Farmbeat.mp3',sr=22050,mono=True)
H,P=librosa.effects.hpss(y,margin=2)
D=librosa.feature.melspectrogram(y=y,sr=sr,n_mels=96,hop_length=256,fmax=8000);D=librosa.power_to_db(D,ref=np.max)
T0=0.0255;B=0.434783
def fig(rs,fn):
    f,ax=plt.subplots(len(rs),1,figsize=(20,3.1*len(rs)))
    for a,(s,e) in zip(ax,rs):
        i,j=int(s*sr/256),int(e*sr/256)
        a.imshow(D[:,i:j],origin='lower',aspect='auto',extent=[s,e,0,96],cmap='magma',vmin=-60,vmax=0)
        k=np.arange(400);tb=T0+k*B
        for kk,tt in zip(k,tb):
            if s<=tt<e: a.axvline(tt,color='c',lw=1.0 if kk%4==0 else .3); 
            if s<=tt<e and kk%4==0: a.text(tt,90,str(kk),color='w',fontsize=8)
        a.set_xticks(np.arange(np.ceil(s),e,1))
    plt.tight_layout();plt.savefig(fn,dpi=60)
fig([(0,14),(13,28),(27,41),(40,60)],'sp1.png');fig([(84,95),(92,108),(105,122),(119,131),(139,150)],'sp2.png')
# drum energy per beat subdivision: kick(<120) snare/clap
low=librosa.onset.onset_strength(S=librosa.power_to_db(librosa.feature.melspectrogram(y=y,sr=sr,n_mels=8,fmax=140,hop_length=256)),sr=sr)
hi=librosa.onset.onset_strength(S=librosa.power_to_db(librosa.feature.melspectrogram(y=P,sr=sr,n_mels=20,fmin=1500,fmax=9000,hop_length=256)),sr=sr)
def at(o,t): i=int(t*sr/256); return o[max(0,i-3):i+4].max()
print('bar | kick on 1 2 3 4 | hi 1 2 3 4')
for b in range(0,86):
    if T0+(b*4+3)*B>149: break
    print(b*4,round(T0+b*4*B,2),[round(float(at(low,T0+(b*4+q)*B)),1) for q in range(4)],[round(float(at(hi,T0+(b*4+q)*B)),1) for q in range(4)],end='  ' if b%2==0 else '\n')
