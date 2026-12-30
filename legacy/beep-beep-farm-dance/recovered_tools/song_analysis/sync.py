import numpy as np, librosa, sys; sys.path.insert(0,'/home/user/beepbeep/scripts'); from bb.timing import b2t,t2b
y,sr=librosa.load('/home/user/beepbeep/audio/Beep Beep Farmbeat.mp3',sr=22050,mono=True)
o=librosa.onset.onset_strength(y=y,sr=sr,hop_length=128); t=librosa.times_like(o,sr=sr,hop_length=128); on=librosa.onset.onset_detect(onset_envelope=o,sr=sr,hop_length=128,units='time',backtrack=False)
for a,z in((0,32),(32,88),(88,136),(136,196),(196,248),(248,280),(296,337)):
    d=[]
    for b in range(a,z):
        T=b2t(b); k=on[np.argmin(abs(on-T))]
        if abs(k-T)<.10: d.append(k-T)
    d=np.array(d)*1000; print(f'beats {a}-{z}: {len(d)}/{z-a} beats have an onset, median offset {np.median(d):+.0f} ms, spread {np.percentile(abs(d-np.median(d)),80):.0f} ms')
for n,b in(('drop chorus 1',32),('clap',72),('clap',73),('GO drop',296),('final hit',336),('last beep',338)):
    T=b2t(b); w=(t>T-.12)&(t<T+.12); print(f'{n:14s} grid {T:7.3f}s  strongest onset {t[w][np.argmax(o[w])]:7.3f}s')
