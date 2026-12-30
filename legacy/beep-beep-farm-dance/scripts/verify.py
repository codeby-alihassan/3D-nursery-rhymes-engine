"""verify.py final.mp4 frames_dir original.mp3 : proves the delivered film is complete, correct and in sync. Exit code 1 if any test fails."""
import sys,os,subprocess as sp,json,hashlib
import numpy as np
mp4,fr,mp3=sys.argv[1:4]; N=4502; bad=0
def t(name,ok,info=''):
    global bad; bad+=not ok; print(('PASS ' if ok else 'FAIL ')+name,info)
def run(*a): return sp.run(a,capture_output=True).stdout
miss=[f for f in range(N) if not os.path.exists(f'{fr}/f{f:05d}.jpg') or os.path.getsize(f'{fr}/f{f:05d}.jpg')<50000]
t('all 4502 frames rendered',not miss,f'missing {miss[:10]}' if miss else '4502 / 4502')
j=json.loads(run('ffprobe','-v','error','-count_packets','-show_streams','-show_format','-of','json',mp4)); v=[s for s in j['streams'] if s['codec_type']=='video'][0]; a=[s for s in j['streams'] if s['codec_type']=='audio'][0]
t('frames inside the MP4',int(v['nb_read_packets'])==N,v['nb_read_packets']); t('1920x1080',(v['width'],v['height'])==(1920,1080),f"{v['width']}x{v['height']}"); t('30 fps',v['r_frame_rate']=='30/1' and v['avg_frame_rate']=='30/1',v['avg_frame_rate'])
t('plays everywhere (h264, yuv420p)',v['codec_name']=='h264' and v['pix_fmt']=='yuv420p',v['codec_name']+' '+v['pix_fmt'])
d=float(j['format']['duration']); dv,da=float(v['duration']),float(a['duration']); t('length about 2:30',149.9<d<150.3,f'film {d:.3f}s picture {dv:.3f}s sound {da:.3f}s'); t('picture lasts as long as the song',dv>=150.047-.034,f'{dv:.3f}')
t('sound starts with the picture',abs(float(a['start_time'])-float(v['start_time']))<.03,f"audio starts {a['start_time']}s, video {v['start_time']}s")
h=lambda p:hashlib.md5(run('ffmpeg','-v','error','-i',p,'-map','0:a:0','-c','copy','-f','data','-')).hexdigest()
x,y=h(mp4),h(mp3); t('audio data identical to the original MP3',x==y,x)
err=sp.run(['ffmpeg','-v','error','-i',mp4,'-f','null','-'],capture_output=True).stderr.decode().strip(); t('whole file decodes without a single error',not err,err[:200])
print('ALL TESTS PASSED' if not bad else f'{bad} TEST(S) FAILED'); sys.exit(bool(bad))
