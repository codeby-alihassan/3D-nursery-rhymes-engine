import librosa, numpy as np, json
y,sr=librosa.load('/home/user/beepbeep/audio/Beep Beep Farmbeat.mp3',sr=22050,mono=True)
print('dur',len(y)/sr)
H,P=librosa.effects.hpss(y)
oe=librosa.onset.onset_strength(y=P,sr=sr,hop_length=256)
tempo,beats=librosa.beat.beat_track(onset_envelope=oe,sr=sr,hop_length=256,units='time')
print('tempo',tempo,len(beats)); print(np.round(beats,2).tolist())
rms=librosa.feature.rms(y=y,frame_length=2048,hop_length=512)[0]
n=int(sr/512)
S=np.abs(librosa.stft(y,n_fft=2048,hop_length=512)); f=librosa.fft_frequencies(sr=sr)
low=S[(f<120)].mean(0); mid=S[(f>300)&(f<3000)].mean(0); hi=S[f>5000].mean(0)
print('sec rms low mid hi')
for s in range(0,151):
    a=int(s*sr/512);b=int((s+1)*sr/512)
    if a>=len(rms):break
    print(s,round(float(rms[a:b].mean()),3),round(float(low[a:b].mean()),1),round(float(mid[a:b].mean()),2),round(float(hi[a:b].mean()),3), end=' | ' if s%3<2 else '\n')
