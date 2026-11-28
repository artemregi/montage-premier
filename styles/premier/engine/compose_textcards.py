import json, subprocess, re, numpy as np, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import uniform_filter1d
FPS=25; W,H=1080,1920
from fonts import HN, MAN, hn
CREAM=(239,233,221); BLUE=(11,21,168); RED=(226,38,43)
def man(sz,wt):
    f=ImageFont.truetype(MAN,sz); f.set_variation_by_name(wt); return f

SEGS=json.load(open('work/segs.json'))
words=[dict(start=a,end=b,text=t) for a,b,t in json.load(open('../edit_20261112_verif_en/words.json'))]
seg={}; off=0
for k,a,b,_ in SEGS:
    n=int(round((b-a)*FPS)); seg[k]=dict(a=a,b=b,o=off,n=n); off+=n
TOTAL=off
def T(k,src): return seg[k]['o']/FPS+(src-seg[k]['a'])   # src time -> out time
def F(t): return int(round(t*FPS))

# ---------- assets ----------
def rgba(im): return np.asarray(im.convert('RGBA'))
def paste(dst,src,x,y,a=1.0):
    h,w=src.shape[:2]; x=int(round(x)); y=int(round(y))
    x0,y0=max(x,0),max(y,0); x1,y1=min(x+w,W),min(y+h,H)
    if x1<=x0 or y1<=y0: return
    s=src[y0-y:y1-y,x0-x:x1-x]
    if s.shape[2]==4:
        al=s[...,3:4].astype(np.float32)/255*a; c=s[...,:3]
    else: al=np.float32(a); c=s
    d=dst[y0:y1,x0:x1].astype(np.float32)
    dst[y0:y1,x0:x1]=(d*(1-al)+c*al).astype(np.uint8)

def text_img(txt,font,fill,pad=0):
    b=font.getbbox(txt); im=Image.new('RGBA',(b[2]-b[0]+2*pad,b[3]-b[1]+2*pad),(0,0,0,0))
    ImageDraw.Draw(im).text((pad-b[0],pad-b[1]),txt,font=font,fill=fill); return im

# header
def avatar():
    r=subprocess.run(['ffmpeg','-v','error','-i','work/A.mp4','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    fr=Image.frombytes('RGB',(W,H),r); c=fr.crop((532-190,860-230,532+190,860+150)).resize((52,52),Image.LANCZOS)
    m=Image.new('L',(52,52),0); ImageDraw.Draw(m).ellipse((0,0,51,51),fill=255); c.putalpha(m); return c
AV=avatar()
def header(theme):
    im=Image.new('RGBA',(W,140),(0,0,0,0)); d=ImageDraw.Draw(im)
    fg=(255,255,255) if theme=='dark' else (17,17,17); f=man(24,'Medium')
    d.text((68,42),'©2026',font=f,fill=fg); d.text((68,70),'reels',font=f,fill=fg)
    for i,s in enumerate(['tyoma','studio']):
        w=d.textlength(s,font=f); d.text((1012-w,42+28*i),s,font=f,fill=fg)
    pw,ph=290,66; px=(W-pw)//2; py=37
    d.rounded_rectangle((px,py,px+pw,py+ph),radius=33,fill=(28,26,24,235) if theme=='dark' else (222,222,222,255))
    im.alpha_composite(AV,(px+8,py+7))
    f1=man(21,'Bold'); f2=man(17,'Regular'); tc=(255,255,255) if theme=='dark' else (17,17,17)
    d.text((px+72,py+12),'tyomavtemu',font=f1,fill=tc)
    tw=d.textlength('tyomavtemu',font=f1); cx=px+72+tw+14; cy=py+24
    d.ellipse((cx-9,cy-9,cx+9,cy+9),fill=tc); bg=(28,26,24) if theme=='dark' else (222,222,222)
    d.line([(cx-4,cy),(cx-1,cy+4),(cx+5,cy-4)],fill=bg,width=3)
    d.text((px+72,py+38),'Тёма в тему',font=f2,fill=(170,166,160) if theme=='dark' else (90,90,90))
    return rgba(im)
HD={'dark':header('dark'),'light':header('light')}
HY=160

# blue pills: chunk words per segment
def chunks(k,skip=()):
    s=seg[k]; ws=[w for w in words if s['a']-0.02<=w['start']<s['b']-0.05]
    out=[]; i=0
    while i<len(ws):
        g=[ws[i]]
        if i+1<len(ws) and len(ws[i]['text'])+len(ws[i+1]['text'])<=13 and not re.search(r'[.,?!]$',ws[i]['text']): g.append(ws[i+1])
        i+=len(g)
        txt=' '.join(re.sub(r'[,—]','',w['text']).strip() for w in g).strip()
        if txt: out.append([T(k,g[0]['start']),T(k,g[-1]['end']),txt])
    for j in range(len(out)):
        nxt=out[j+1][0] if j+1<len(out) else seg[k]['o']/FPS+s['n']/FPS
        out[j][1]=min(max(out[j][1]+0.25,out[j][0]+0.3),nxt)
    return out
PF=man(50,'ExtraBold')
_pc={}
def pill(txt):
    if txt not in _pc:
        t=text_img(txt,PF,(255,255,255)); w,h=t.size
        im=Image.new('RGBA',(w+30,h+22),BLUE+(255,)); im.alpha_composite(t,(15,9)); _pc[txt]=rgba(im)
    return _pc[txt]
CAPS={k:chunks(k) for k in 'BCD'}

# editorial cloud
SMALL=man(54,'SemiBold')
def cloud_assets(tl,tr,big,bl,br):
    b=text_img(big,hn(260),CREAM); bw,bh=b.size
    if bw>860: b=b.resize((860,int(bh*860/bw)),Image.LANCZOS); bw,bh=b.size
    bx=(W-bw)//2; by=1360
    A={'big':(rgba(b),bx,by)}
    for key,txt,al,row in [('tl',tl,'l',0),('tr',tr,'r',0),('bl',bl,'l',1),('br',br,'r',1)]:
        if not txt: continue
        t=text_img(txt,SMALL,CREAM); x=bx if al=='l' else bx+bw-t.size[0]
        y=by-t.size[1]-22 if row==0 else by+bh+20
        A[key]=(rgba(t),x,y)
    return A
def blur_rgba(a,r):
    return rgba(Image.fromarray(a).filter(ImageFilter.GaussianBlur(r)))
CLOUD_A=cloud_assets('verify','your','IDENTITY',"don't do it",'until')
TA={'tl':1.18,'tr':1.46,'big':1.70,'bl':3.64,'br':4.18}
CLOUD_E=cloud_assets('create','a new','ACCOUNT',None,None)
TE={'tl':26.30,'tr':26.56,'big':26.80}
CLOUD_E2=cloud_assets('more AI tips','free','LESSON',None,'link in bio')
TE2={'tl':27.76,'tr':28.84,'big':29.40,'br':29.96}
def draw_cloud(fr,A,TM,k,t,until=1e9):
    if t>=T(k,until): return
    for key,(a,x,y) in A.items():
        ts=T(k,TM[key]); dt=t-ts
        if dt<0: continue
        if key=='big':
            fi=int(dt*FPS)
            if fi<6:
                if fi in (1,3): continue  # flicker
                paste(fr,blur_rgba(a,max(0,10-fi*2)),x,y,0.55 if fi<2 else 1.0)
            else: paste(fr,a,x,y)
        else:
            fi=int(dt*FPS)
            paste(fr,blur_rgba(a,4) if fi<2 else a,x,y)

# black cards with text
def card_text(lines,w,h,size):
    im=Image.new('RGB',(w,h),(12,12,12)); d=ImageDraw.Draw(im); f=hn(size)
    while max(f.getbbox(l)[2]-f.getbbox(l)[0] for l in lines)>w-50: size-=4; f=hn(size)
    hs=[f.getbbox(l) for l in lines]; tot=sum(b[3]-b[1] for b in hs)+14*(len(lines)-1); y=(h-tot)//2
    for l,b in zip(lines,hs):
        lw=b[2]-b[0]; d.text(((w-lw)//2-b[0],y-b[1]),l,font=f,fill=CREAM); y+=b[3]-b[1]+14
    return np.asarray(im)
CARD_B1=card_text(['ACCOUNT','SETTINGS'],430,420,118)
def card_btn(pressed):
    im=Image.new('RGB',(430,520),(12,12,12)); d=ImageDraw.Draw(im)
    t=text_img('PAID PLAN',hn(96),CREAM); im.paste(t,((430-t.size[0])//2,60),t)
    f=man(34,'ExtraBold'); bx0,by0,bx1,by1=40,300,390,390
    if pressed: d.rounded_rectangle((bx0,by0,bx1,by1),radius=45,fill=RED)
    else: d.rounded_rectangle((bx0,by0,bx1,by1),radius=45,outline=CREAM,width=4)
    s='Cancel subscription'; w=d.textlength(s,font=f); d.text(((430-w)//2,by0+24),s,font=f,fill=(255,255,255) if pressed else CREAM)
    return np.asarray(im)
CARD_D1=card_text(['CONFIRM','IDENTITY?'],430,420,118)
CARD_D2=card_text(['WITH A','REFUND'],430,420,118)
def card_days(n,hl):
    im=Image.new('RGB',(430,600),(12,12,12)); d=ImageDraw.Draw(im)
    t=text_img('UNUSED DAYS',hn(84),CREAM); t=t.resize((380,int(t.size[1]*380/t.size[0])),Image.LANCZOS) if t.size[0]>380 else t; im.paste(t,((430-t.size[0])//2,46),t)
    for i in range(min(n,30)):
        r,c=divmod(i,5); x=61+c*64; y=190+r*64
        if i<9:
            d.rounded_rectangle((x,y,x+52,y+52),radius=10,fill=(60,58,55)); d.line([(x+16,y+16),(x+36,y+36)],fill=(120,117,112),width=4); d.line([(x+36,y+16),(x+16,y+36)],fill=(120,117,112),width=4)
        elif hl:
            d.rounded_rectangle((x,y,x+52,y+52),radius=10,fill=BLUE); d.line([(x+14,y+27),(x+23,y+36),(x+39,y+17)],fill=(255,255,255),width=5)
        else: d.rounded_rectangle((x,y,x+52,y+52),radius=10,outline=CREAM,width=3)
    return np.asarray(im)

# warp card in
def warp(img,p,amp,frm):
    # p 0..1 ; returns rgba with row-shift bend
    h,w=img.shape[:2]; e=1-(1-p)**3; bend=amp*(1-e)
    if bend<0.5: return img,e
    pad=int(abs(bend))+2; out=np.zeros((h,w+pad,4),np.uint8)
    ys=np.arange(h); sh=(bend*np.sin(np.pi*ys/h)).astype(int)
    for y in range(h):
        out[y,sh[y]:sh[y]+w,:3]=img[y]; out[y,sh[y]:sh[y]+w,3]=255
    return out,e
def place_card(fr,img,x,y,t0,t,dur=0.32,frm=(0,-1300),amp=140,drift=0):
    dt=t-t0
    if dt<0: return
    p=min(1,dt/dur); im,e=warp(img,p,amp,frm)
    if im.shape[2]==3: im=np.dstack([im,np.full(im.shape[:2],255,np.uint8)])
    dx=frm[0]*(1-e); dy=frm[1]*(1-e)+drift*math.sin(t*1.3)
    paste(fr,im,x+dx,y+dy)

# typing title on black
TF=hn(170)
_tt={}
def title_img(s,box):
    key=(s,box)
    if key not in _tt:
        t=text_img(s,TF,(255,255,255),pad=14); w,h=t.size
        if w>960: t=t.resize((960,int(h*960/w)),Image.LANCZOS); w,h=t.size
        if box: ImageDraw.Draw(t).rectangle((2,2,w-3,h-3),outline=RED,width=4)
        _tt[key]=rgba(t)
    return _tt[key]
TITLES=[(9.40,'CANCEL'),(10.60,'THEN VERIFY'),(12.10,'MAX / PRO'),(14.06,'BANNED'),(14.76,'NO MONEY BACK')]
SPLIT_IN,SPLIT_OUT=9.30,99
TICKS=[]
def draw_title(fr,t):
    cur=None
    for ts,s in TITLES:
        if T('C',ts)<=t: cur=(T('C',ts),s)
    if not cur: return
    ts,s=cur; fi=int((t-ts)*FPS); nch=min(len(s),1+fi//2)
    typing=nch<len(s)
    shown=s[:nch]
    if not typing and fi-(len(s)*2)<6 and (fi%2==1): return
    a=title_img(shown,typing)
    paste(fr,a,(W-a.shape[1])//2,560-a.shape[0]//2)

# motion blur whip
def whip(fr,s,direction):
    if s<=0: return fr
    k=int(8+s*260); f=uniform_filter1d(fr,size=k,axis=1,mode='nearest')
    sh=int(direction*s*220); return np.roll(f,sh,axis=1)

# ---------- render ----------
readers={k:subprocess.Popen(['ffmpeg','-v','error','-i',f'work/{k}.mp4','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE) for k in seg}
last={}
def nextframe(k):
    b=readers[k].stdout.read(W*H*3)
    if len(b)==W*H*3: last[k]=np.frombuffer(b,np.uint8).reshape(H,W,3).copy()
    return last[k].copy()
out=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
     '-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','work/video.mp4'],stdin=subprocess.PIPE)
EV=[]  # sfx events (time, kind)
def ev(t,k):
    if (round(t,2),k) not in EV: EV.append((round(t,2),k))
WHITE=np.full((H,W,3),255,np.uint8)
for i in range(TOTAL):
    t=i/FPS
    k=[kk for kk in seg if seg[kk]['o']<=i<seg[kk]['o']+seg[kk]['n']][0]
    s=seg[k]; li=i-s['o']; lt=li/FPS; src=s['a']+lt
    v=nextframe(k); theme='dark'; cap_pos=None
    if k=='A':
        fr=v
        if li<12:
            p=li/12; sc=1.10-0.10*(1-(1-p)**2); r=36*(1-p)**1.5
            im=Image.fromarray(fr)
            if sc>1.001:
                cw,ch=int(W/sc),int(H/sc); im=im.crop(((W-cw)//2,(H-ch)//2,(W-cw)//2+cw,(H-ch)//2+ch)).resize((W,H))
            if r>0.3: im=im.resize((270,480)).filter(ImageFilter.GaussianBlur(r/4)).resize((W,H),Image.BILINEAR)
            fr=np.asarray(im).copy()
        draw_cloud(fr,CLOUD_A,TA,'A',t)
        if li==0: ev(0,'whoosh')
        if li>=s['n']-2: fr=whip(fr,(li-(s['n']-3))/3,-1)
    elif k in 'BD':
        fr=WHITE.copy(); theme='light'
        card=np.asarray(Image.fromarray(v).resize((600,1067),Image.LANCZOS))
        place_card(fr,card,70,330,t-li/FPS,t,drift=6)
        if li==0: ev(t,'whoosh')
        cap_pos=('card',70+600,330+1067)
        if k=='B':
            t1=T('B',5.60); t2=T('B',6.48); tp=T('B',7.52)
            place_card(fr,CARD_B1,590,420,t1,t,frm=(0,900),amp=-90,drift=5); ev(t1-0.1,'whoosh')
            place_card(fr,card_btn(t>=tp),590,900,t2,t,frm=(0,900),amp=-90,drift=4); ev(t2-0.1,'whoosh'); ev(tp,'pop')
        else:
            t1=T('D',16.92); t2=T('D',20.66); t3=T('D',22.58); thl=T('D',23.88)
            if t<t3+0.2:
                place_card(fr,CARD_D1,590,420,t1,t,frm=(0,900),amp=-90,drift=5)
                place_card(fr,CARD_D2,590,900,t2,t,frm=(0,900),amp=-90,drift=4)
            ev(t1-0.1,'whoosh'); ev(t2-0.1,'whoosh')
            if t>=t3:
                n=1+int((t-t3)*FPS*1.5)
                place_card(fr,card_days(n,t>=thl),590,560,t3,t,frm=(0,900),amp=-90,drift=5)
            ev(t3-0.1,'whoosh'); ev(thl,'pop')
    elif k=='C':
        if T('C',SPLIT_IN)<=t<T('C',SPLIT_OUT):
            fr=np.zeros((H,W,3),np.uint8)
            fr[960:]=v[330:1290]
            draw_title(fr,t); cap_pos=('seam',)
            for ts,sx in TITLES:
                if abs(t-T('C',ts))<0.5/FPS:
                    ev(T('C',ts)-0.08,'whoosh')
                    for j in range(len(sx)): ev(T('C',ts)+j*2/FPS,'tick')
        else:
            fr=v; cap_pos=('center',)
        if li<3: fr=whip(fr,(3-li)/3,1); ev(t-0.1,'whoosh') if li==0 else None
        tso=T('C',SPLIT_OUT)
        if 0<=t-tso<3/FPS: fr=whip(fr,1-(t-tso)*FPS/3,1)
        if abs(t-tso)<0.5/FPS: ev(t-0.1,'whoosh')
        if li>=s['n']-2: fr=whip(fr,(li-(s['n']-3))/3,-1)
    elif k=='E':
        fr=v
        if li<3: fr=whip(fr,(3-li)/3,1)
        if li==0: ev(t-0.1,'whoosh')
        draw_cloud(fr,CLOUD_E,TE,'E',t,until=27.44)
        draw_cloud(fr,CLOUD_E2,TE2,'E',t)
        # icon pop (as Pr icon in ref) on "verify"
        tp=T('E',25.66)
        if tp<=t<T('E',27.44):
            fi=int((t-tp)*FPS); sc=min(1.0,0.6+fi*0.12)
            sz=int(170*sc); ic=Image.new('RGBA',(sz,sz),(0,0,0,0)); d=ImageDraw.Draw(ic)
            d.rounded_rectangle((0,0,sz-1,sz-1),radius=int(38*sc),fill=(20,20,22,255))
            c=sz/2; d.line([(c-34*sc,c+2*sc),(c-10*sc,c+28*sc),(c+38*sc,c-26*sc)],fill=CREAM,width=max(2,int(16*sc)))
            if fi<3: ic=ic.filter(ImageFilter.GaussianBlur(6-fi*2))
            paste(fr,rgba(ic),150-sz//2,1120-sz//2)
            if fi==0: ev(t-0.05,'pop')
    # captions
    if cap_pos:
        for a,b,txt in CAPS[k]:
            if a<=t<b:
                p=pill(txt); ph,pw=p.shape[:2]
                if cap_pos[0]=='card':
                    if li<8: break
                    x,y=70+300-pw//2,cap_pos[2]-ph//2
                elif cap_pos[0]=='seam': x,y=(W-pw)//2,960-ph//2
                else: x,y=(W-pw)//2,1150
                paste(fr,p,x,y); break
    paste(fr,HD[theme],0,HY)
    out.stdin.write(fr.tobytes())
    if i%50==0: print(i,'/',TOTAL,flush=True)
out.stdin.close(); out.wait()
json.dump(dict(ev=sorted(EV),total=TOTAL,seg=seg),open('work/events.json','w'),ensure_ascii=False)
print('done')
