from faster_whisper import WhisperModel
import json,sys,librosa
y,_=librosa.load('/home/user/beepbeep/audio/Beep Beep Farmbeat.mp3',sr=16000,mono=True)
name,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
m=WhisperModel(name,device='cpu',compute_type='int8',cpu_threads=2)
seg,info=m.transcribe(y[int(a*16000):int(b*16000)],word_timestamps=True,beam_size=3,condition_on_previous_text=False,language='en')
out=[]
for s in seg:
    print(f"[{s.start+a:.2f}-{s.end+a:.2f}] "+' '.join(f"{w.word.strip()}@{w.start+a:.2f}" for w in s.words)+f"  (p{s.avg_logprob:.2f} ns{s.no_speech_prob:.2f})",flush=True)
    out.append(dict(s=s.start+a,e=s.end+a,t=s.text,w=[(round(w.start+a,2),round(w.end+a,2),w.word,round(w.probability,2)) for w in s.words]))
json.dump(out,open(f'tr_{name}_{int(a)}.json','w'))
