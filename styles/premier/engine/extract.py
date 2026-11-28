import subprocess, json
SRC='../edit_20261112_verif_en/source.mp4'
GR="eq=brightness=-0.09:contrast=1.15:saturation=0.8:gamma=0.88,colorbalance=rs=0.06:gs=0.01:bs=-0.07:rm=0.05:bm=-0.05:rh=0.04:bh=-0.06,vignette=PI/4"
DESK="crop=900:1600:20:200"
SEGS=[('A',0.00,4.95,"crop=840:1493:40:180"),
      ('B',4.95,9.30,DESK),
      ('C',9.30,15.62,DESK),
      ('D',15.62,24.70,DESK),
      ('E',24.70,30.70,"crop=720:1280:100:300")]
json.dump(SEGS,open('work/segs.json','w'))
subprocess.run(['ffmpeg','-v','error','-y','-i',SRC,'-vn','-af','loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000','-ac','2','work/voice.wav'],check=True)
for k,a,b,cr in SEGS:
    d=b-a
    subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{a}','-i',SRC,'-t',f'{d}','-vf',f'{cr},scale=1080:1920:flags=lanczos,{GR},fps=25',
      '-an','-c:v','libx264','-crf','12','-preset','fast','-pix_fmt','yuv420p',f'work/{k}.mp4'],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-ss',f'{a}','-i','work/voice.wav','-t',f'{d}','work/'+k+'.wav'],check=True)
    print(k,'ok')
