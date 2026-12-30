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
D=librosa.feature.melspectrogram(y=librosa.effects.preemphasis(y),sr=sr,n_mels=96,hop_length=256,fmin=250,fmax=8000);D=librosa.power_to_db(D,ref=np.max)
import re
def fig(rs,fn):
    f,ax=plt.subplots(len(rs),1,figsize=(20,3.1*len(rs)))
    for a,(s,e) in zip(ax,rs):
        i,j=int(s*sr/256),int(e*sr/256)
        a.imshow(D[:,i:j],origin='lower',aspect='auto',extent=[s,e,0,96],cmap='magma',vmin=-55,vmax=-3)
        for kk in range(400):
            tt=T0+kk*B
            if s<=tt<e: a.axvline(tt,color='c',lw=1.2 if kk%4==0 else .5); a.text(tt,88,str(kk),color='w',fontsize=8)
    plt.tight_layout();plt.savefig(fn,dpi=60)
fig([(59,66),(66,73),(72,79),(78,86)],'sp3.png');fig([(126,132),(131,137),(135,142),(141,148)],'sp4.png')
