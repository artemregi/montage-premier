# Claude-like UI screens drawn in PIL (returns RGBA PIL images with soft shadow margin SH)
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fonts import MAN, SERIF
BG=(250,249,245); SIDE=(243,241,235); LINE=(229,227,218); INK=(20,20,19); MUTED=(115,114,108)
ORANGE=(217,119,87); RED=(226,38,43); GREEN=(46,125,70)
SH=34
def man(sz,wt='Medium'):
    f=ImageFont.truetype(MAN,sz); f.set_variation_by_name(wt); return f
def serif(sz): return ImageFont.truetype(SERIF,sz)

def spark(sz,col=ORANGE):
    im=Image.new('RGBA',(sz*4,sz*4),(0,0,0,0)); d=ImageDraw.Draw(im); c=sz*2
    for i in range(12):
        a=i*math.pi/6+0.13*(i%3); L=sz*2*(0.92 if i%2 else 0.78); w=sz*0.11*4
        x=c+L*math.cos(a); y=c+L*math.sin(a)
        nx,ny=-math.sin(a)*w/2,math.cos(a)*w/2
        d.polygon([(c+nx*1.1,c+ny*1.1),(x+nx*0.45,y+ny*0.45),(x-nx*0.45,y-ny*0.45),(c-nx*1.1,c-ny*1.1)],fill=col)
    return im.resize((sz,sz),Image.LANCZOS)

def window(w,h,title='Claude',chrome=True):
    im=Image.new('RGBA',(w+2*SH,h+2*SH),(0,0,0,0))
    sh=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((SH,SH+10,SH+w,SH+h+10),radius=26,fill=(0,0,0,60))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    d=ImageDraw.Draw(im); d.rounded_rectangle((SH,SH,SH+w,SH+h),radius=26,fill=BG+(255,),outline=LINE,width=2)
    top=SH
    if chrome:
        for i,c in enumerate([(255,95,87),(254,188,46),(40,200,64)]):
            d.ellipse((SH+24+i*30,SH+22,SH+40+i*30,SH+38),fill=c)
        f=man(24,'SemiBold'); tw=d.textlength(title,font=f); im.alpha_composite(spark(26),(int(SH+w/2-tw/2-36),SH+16))
        d.text((SH+w/2-tw/2,SH+15),title,font=f,fill=INK); d.line((SH,SH+60,SH+w,SH+60),fill=LINE,width=2); top=SH+60
    return im,d,SH,top

def button(d,box,txt,dark=True,f=None,col=None):
    f=f or man(30,'SemiBold'); x0,y0,x1,y1=box
    if dark: d.rounded_rectangle(box,radius=16,fill=col or INK)
    else: d.rounded_rectangle(box,radius=16,fill=(255,255,255),outline=(200,198,190),width=2)
    tw=d.textlength(txt,font=f); b=f.getbbox(txt)
    d.text(((x0+x1-tw)/2,(y0+y1)/2-(b[1]+b[3])/2),txt,font=f,fill=(255,255,255) if dark else INK)

def red_box(d,box,pad=10):
    x0,y0,x1,y1=box; d.rectangle((x0-pad,y0-pad,x1+pad,y1+pad),outline=RED,width=5)

def check(d,cx,cy,r,col=GREEN):
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=col); d.line([(cx-r*0.45,cy),(cx-r*0.1,cy+r*0.38),(cx+r*0.5,cy-r*0.35)],fill=(255,255,255),width=max(3,int(r/4)))

def cursor(im,x,y,sc=1.0):
    s=int(44*sc); c=Image.new('RGBA',(s,s),(0,0,0,0)); d=ImageDraw.Draw(c); k=s/44
    pts=[(2,2),(2,36),(11,28),(18,42),(24,39),(17,26),(30,26)]
    d.polygon([(px*k,py*k) for px,py in pts],fill=(0,0,0),outline=(255,255,255),width=max(2,int(3*k)))
    im.alpha_composite(c,(int(x),int(y)))

# ---------- screens ----------
def verify_modal(w=860,crossed=False):
    h=470; im,d,ox,oy=window(w,h,chrome=False)
    im.alpha_composite(spark(84),(ox+w//2-42,oy+44))
    f=serif(52); s='Verify your identity'; d.text((ox+(w-d.textlength(s,font=f))/2,oy+150),s,font=f,fill=INK)
    f2=man(28); s2='Confirm your identity to keep using Claude.'; d.text((ox+(w-d.textlength(s2,font=f2))/2,oy+232),s2,font=f2,fill=MUTED)
    bx=(ox+w//2-230,oy+320,ox+w//2+230,oy+410); button(d,bx,'Start verification')
    if crossed:
        red_box(d,bx); d.line((bx[0]-6,(bx[1]+bx[3])//2,bx[2]+6,(bx[1]+bx[3])//2),fill=RED,width=6)
    return im

def billing(w=900,h=600,hover=False,canceled=False,cur=None,press=False):
    im,d,ox,oy=window(w,h,'Settings')
    d.rectangle((ox+1,oy+1,ox+230,oy+h-SH*0-60-2),fill=SIDE)
    f=man(26,'Medium')
    for i,s in enumerate(['General','Account','Privacy','Billing','Connectors']):
        y=oy+28+i*58
        if s=='Billing': d.rounded_rectangle((ox+14,y-10,ox+216,y+38),radius=12,fill=LINE)
        d.text((ox+30,y),s,font=man(26,'SemiBold' if s=='Billing' else 'Medium'),fill=INK if s=='Billing' else MUTED)
    mx=ox+266; d.text((mx,oy+26),'Billing',font=serif(46),fill=INK)
    d.rounded_rectangle((mx,oy+110,ox+w-34,oy+250),radius=18,fill=(255,255,255),outline=LINE,width=2)
    im.alpha_composite(spark(54),(mx+26,oy+152))
    d.text((mx+100,oy+138),'Max plan',font=man(34,'Bold'),fill=INK)
    st,col=('Canceled',RED) if canceled else ('Active',GREEN)
    d.text((mx+100,oy+186),st,font=man(26,'SemiBold'),fill=col)
    d.text((mx,oy+290),'Cancellation',font=man(26,'SemiBold'),fill=MUTED)
    bx=(mx,oy+340,mx+390,oy+420)
    if canceled:
        check(d,mx+24,oy+380,22); d.text((mx+60,oy+362),'Subscription canceled',font=man(30,'SemiBold'),fill=INK)
    else:
        if press: d.rounded_rectangle(bx,radius=16,fill=RED); tc=(255,255,255)
        else: d.rounded_rectangle(bx,radius=16,fill=(255,255,255),outline=(200,198,190),width=2); tc=RED
        f=man(30,'SemiBold'); s='Cancel subscription'; d.text((bx[0]+(390-d.textlength(s,font=f))/2,bx[1]+20),s,font=f,fill=tc)
        if hover: red_box(d,bx,8)
    if cur: cursor(im,mx+cur[0],oy+cur[1],0.92 if press else 1.0)
    return im,(mx+300-ox+SH,340+60+SH)  # button target (local) unused

def steps(w=900,n=1,done=0):
    h=330; im,d,ox,oy=window(w,h,chrome=False)
    d.text((ox+40,oy+30),'Order',font=man(28,'SemiBold'),fill=MUTED)
    for i,s in enumerate(['Cancel subscription','Verify identity']):
        if i>=n: break
        y=oy+90+i*110; d.rounded_rectangle((ox+30,y,ox+w-30,y+90),radius=18,fill=(255,255,255),outline=LINE,width=2)
        d.ellipse((ox+56,y+22,ox+102,y+68),fill=INK); f=man(28,'Bold'); d.text((ox+72,y+26),str(i+1),font=f,fill=(255,255,255))
        d.text((ox+130,y+24),s,font=man(36,'SemiBold'),fill=INK)
        if i<done: check(d,ox+w-80,y+45,22)
    return im

def plans(w=900,sel=()):
    h=330; im,d,ox,oy=window(w,h,chrome=False)
    for i,s in enumerate(['Pro','Max']):
        x0=ox+30+i*(w-60)//2+ (10 if i else 0); x1=x0+(w-60)//2-10; y0,y1=oy+30,oy+h-30
        d.rounded_rectangle((x0,y0,x1,y1),radius=20,fill=(255,255,255),outline=LINE,width=2)
        im.alpha_composite(spark(50),(x0+30,y0+30))
        d.text((x0+30,y0+100),s,font=serif(80),fill=INK); d.text((x0+30,y0+205),'Paid plan',font=man(26,'Medium'),fill=MUTED)
        if s in sel: red_box(d,(x0,y0,x1,y1),6)
    return im

def banned(w=900,norefund=False):
    h=360 if norefund else 250; im,d,ox,oy=window(w,h,chrome=False)
    d.rounded_rectangle((ox+30,oy+30,ox+w-30,oy+220),radius=18,fill=(253,236,234),outline=(240,190,185),width=2)
    lx,ly=ox+70,oy+80  # lock
    d.rounded_rectangle((lx,ly+34,lx+60,ly+90),radius=8,fill=RED); d.arc((lx+8,ly,lx+52,ly+60),180,360,fill=RED,width=8)
    d.text((ox+160,oy+70),'Your account has been disabled',font=man(34,'Bold'),fill=INK)
    d.text((ox+160,oy+124),'You no longer have access to Claude.',font=man(27,'Medium'),fill=MUTED)
    if norefund:
        y=oy+250; d.text((ox+50,y),'Refund',font=man(32,'SemiBold'),fill=INK)
        s='Not available'; f=man(32,'Bold'); tw=d.textlength(s,font=f); d.text((ox+w-50-tw,y),s,font=f,fill=RED)
        red_box(d,(ox+w-50-tw,y+4,ox+w-50,y+42),8)
    return im

def chat_locked(w=900,h=600):
    im,d,ox,oy=window(w,h,'Claude')
    s='Good evening'; f=serif(56); d.text((ox+(w-d.textlength(s,font=f))/2+30,oy+70),s,font=f,fill=(190,188,180))
    im.alpha_composite(spark(56,(235,200,185)),(int(ox+(w-d.textlength(s,font=f))/2-50),oy+78))
    d.rounded_rectangle((ox+40,oy+170,ox+w-40,oy+290),radius=22,fill=(255,255,255),outline=LINE,width=2)
    d.text((ox+70,oy+200),'How can I help you today?',font=man(28),fill=(190,188,180))
    by=oy+330; d.rounded_rectangle((ox+40,by,ox+w-40,by+190),radius=20,fill=(255,255,255),outline=ORANGE,width=3)
    d.text((ox+74,by+30),'Verify your identity to continue',font=man(32,'Bold'),fill=INK)
    d.text((ox+74,by+78),'Confirm who you are before using Claude.',font=man(26),fill=MUTED)
    button(d,(ox+w-290,by+116,ox+w-70,by+170),'Verify',f=man(26,'SemiBold'))
    return im

def cancel_dialog(w=900,h=740,refund=False,days=0,hl=False):
    im,d,ox,oy=window(w,h,'Settings')
    d.text((ox+40,oy+28),'Cancel subscription',font=serif(46),fill=INK)
    y=oy+120; d.rounded_rectangle((ox+40,y,ox+w-40,y+96),radius=18,fill=(255,255,255),outline=LINE,width=2)
    d.text((ox+70,y+28),'Request a refund',font=man(32,'SemiBold'),fill=INK)
    tx=ox+w-150; d.rounded_rectangle((tx,y+26,tx+80,y+70),radius=22,fill=ORANGE if refund else (205,203,195))
    kx=tx+58 if refund else tx+22; d.ellipse((kx-18,y+30,kx+18,y+66),fill=(255,255,255))
    if refund: red_box(d,(ox+40,y,ox+w-40,y+96),8)
    if days:
        d.text((ox+40,oy+262),'Subscription days',font=man(26,'SemiBold'),fill=MUTED)
        for i in range(min(days,30)):
            r,c=divmod(i,15); cs=46; x=ox+40+c*(cs+8); yy=oy+310+r*(cs+8)
            if i<9:
                d.rounded_rectangle((x,yy,x+cs,yy+cs),radius=9,fill=(222,220,212))
                d.line((x+14,yy+14,x+cs-14,yy+cs-14),fill=(160,158,150),width=3); d.line((x+cs-14,yy+14,x+14,yy+cs-14),fill=(160,158,150),width=3)
            elif hl: d.rounded_rectangle((x,yy,x+cs,yy+cs),radius=9,fill=ORANGE)
            else: d.rounded_rectangle((x,yy,x+cs,yy+cs),radius=9,outline=(200,198,190),width=2)
        if hl:
            d.text((ox+40,oy+440),'Unused days refunded',font=man(32,'Bold'),fill=INK); check(d,ox+w-80,oy+460,22,ORANGE)
    button(d,(ox+40,oy+h-60-100,ox+w-40,oy+h-60-24),'Cancel subscription')
    return im

def toast(w=760,txt='Identity verified'):
    h=120; im,d,ox,oy=window(w,h,chrome=False)
    check(d,ox+66,oy+60,28); d.text((ox+116,oy+38),txt,font=man(36,'Bold'),fill=INK)
    return im

def signup(w=860,h=560,typed=''):
    im,d,ox,oy=window(w,h,chrome=False)
    im.alpha_composite(spark(70),(ox+w//2-35,oy+40))
    s='Create your account'; f=serif(50); d.text((ox+(w-d.textlength(s,font=f))/2,oy+130),s,font=f,fill=INK)
    button(d,(ox+60,oy+230,ox+w-60,oy+310),'Continue with Google',dark=False)
    d.rounded_rectangle((ox+60,oy+340,ox+w-60,oy+420),radius=16,fill=(255,255,255),outline=(200,198,190),width=2)
    d.text((ox+86,oy+362),typed or 'Enter your email',font=man(30),fill=INK if typed else (170,168,160))
    button(d,(ox+60,oy+450,ox+w-60,oy+530),'Continue with email')
    return im
