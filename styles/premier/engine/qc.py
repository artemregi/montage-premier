import subprocess,sys
from PIL import Image
S,vid=sys.argv[1],sys.argv[2]; ts=[float(x) for x in sys.argv[3].split(',')]
o=Image.new('RGB',(270*10,480*((len(ts)+9)//10)))
for i,t in enumerate(ts):
    r=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',vid,'-frames:v','1','-vf','scale=270:480','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    o.paste(Image.frombytes('RGB',(270,480),r),((i%10)*270,(i//10)*480))
o.save(S+'/qc.jpg')
