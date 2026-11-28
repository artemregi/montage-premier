import json,subprocess,numpy as np
from scipy.signal import butter,sosfilt
SR=48000; E=json.load(open('work/events.json')); tot=E['total']/25; N=int(tot*SR)
def rd(p):
    b=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(b,np.float32).reshape(-1,2)
voice=np.zeros((N,2),np.float32)
for k,s in E['seg'].items():
    a=rd(f'work/{k}.wav'); n=int(s['n']/25*SR); a=a[:n].copy()
    if len(a)<n: a=np.vstack([a,np.zeros((n-len(a),2),np.float32)])
    f=int(0.012*SR); r=np.linspace(0,1,f)[:,None]; a[:f]*=r; a[-f:]*=r[::-1]
    o=int(s['o']/25*SR); voice[o:o+n]=a[:N-o]
rng=np.random.default_rng(7); t=np.arange(N)/SR
# music bed: 96bpm soft kick, hat, warm pad (minor), lowpassed
bpm=96; beat=60/bpm; mus=np.zeros(N,np.float32)
for i in range(int(tot/beat)+1):
    st=int(i*beat*SR); L=int(0.35*SR); tt=np.arange(L)/SR
    if st+L>N: L=N-st; tt=tt[:L]
    if L<=0: break
    kick=np.sin(2*np.pi*(48+70*np.exp(-tt*30))*tt)*np.exp(-tt*9)*0.9
    mus[st:st+L]+=kick[:L]
    hs=int((i*beat+beat/2)*SR); HL=int(0.05*SR)
    if hs+HL<N: mus[hs:hs+HL]+=rng.standard_normal(HL)*np.exp(-np.arange(HL)/SR*90)*0.12
hp=butter(4,6000,'hp',fs=SR,output='sos'); 
chords=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]]
pad=np.zeros(N,np.float32); bar=beat*4
for i in range(int(tot/bar)+1):
    st=int(i*bar*SR); en=min(N,int((i+1)*bar*SR)); tt=np.arange(en-st)/SR
    for m in chords[i%4]:
        fq=440*2**((m-69)/12); pad[st:en]+=(np.sin(2*np.pi*fq*tt)+0.3*np.sin(2*np.pi*fq*2*tt))*0.18
    env=np.minimum(1,np.minimum(tt/0.4,(tt[-1]-tt+1e-3)/0.4)); pad[st:en]*=env
pad=sosfilt(butter(2,1200,'lp',fs=SR,output='sos'),pad)
mus=mus+pad; mus/=np.abs(mus).max()
music=np.repeat(mus[:,None],2,1)*0.085
fade=int(0.6*SR); music[-fade:]*=np.linspace(1,0,fade)[:,None]
# sfx
def whoosh():
    L=int(0.38*SR); x=rng.standard_normal(L)
    X=np.fft.rfft(x); f=np.fft.rfftfreq(L,1/SR); X*=np.exp(-((f-900)/700)**2); x=np.fft.irfft(X,L)
    x*=np.sin(np.pi*np.arange(L)/L)**1.5; return x/np.abs(x).max()*0.10
def tick():
    L=int(0.02*SR); x=rng.standard_normal(L)*np.exp(-np.arange(L)/SR*400); x=sosfilt(butter(2,2500,'hp',fs=SR,output='sos'),x)
    return x/np.abs(x).max()*0.07
def pop():
    L=int(0.12*SR); tt=np.arange(L)/SR; x=np.sin(2*np.pi*(900-500*tt/0.12)*tt)*np.exp(-tt*35); return x*0.12
G={'whoosh':whoosh,'tick':tick,'pop':pop}
sfx=np.zeros(N,np.float32)
for tm,k in E['ev']:
    x=G[k](); s=max(0,int(tm*SR)); e=min(N,s+len(x)); sfx[s:e]+=x[:e-s]
mix=voice+music+np.repeat(sfx[:,None],2,1)
pk=np.abs(mix).max(); mix*=min(1,0.94/pk)
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s16le','work/mix.wav'],input=mix.astype(np.float32).tobytes(),check=True)
print('peak',pk,'events',len(E['ev']))
