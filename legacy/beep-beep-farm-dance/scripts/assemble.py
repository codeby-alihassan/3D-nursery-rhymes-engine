"""assemble.py frames_dir ext out.mp4 [start end] : join frames with the ORIGINAL mp3 (stream copied, never re-encoded)"""
import sys,subprocess,os
d,ext,out=sys.argv[1:4]; a=int(sys.argv[4]) if len(sys.argv)>4 else 0; z=int(sys.argv[5]) if len(sys.argv)>5 else 4502
miss=[f for f in range(a,z) if not os.path.exists(f'{d}/f{f:05d}.{ext}')]
if miss: sys.exit(f'{len(miss)} frames missing, first {miss[:5]}')
mp3=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','audio','Beep Beep Farmbeat.mp3'); full=(a==0 and z==4502)
vf='fade=t=out:st=149.35:d=0.62' if full else 'null'
cmd=['ffmpeg','-y','-v','error','-stats','-framerate','30','-start_number',str(a),'-i',f'{d}/f%05d.{ext}']
cmd+=(['-i',mp3] if a==0 else ['-ss',str(a/30),'-i',mp3])
cmd+=['-map','0:v','-map','1:a:0','-frames:v',str(z-a),'-vf',vf+',scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf',os.environ.get('CRF','16'),'-tune','animation','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-c:a','copy','-movflags','+faststart']+([] if full else ['-t',str((z-a)/30)])+[out]
subprocess.check_call(cmd)
