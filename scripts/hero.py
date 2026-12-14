import json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,CX,CY,R = 1000,660,500,335,236
FPS,SEC = 12,18; N=FPS*SEC
INK=np.array([255,255,255],float); AMB=(255,255,255)
import os; os.chdir(os.path.dirname(os.path.abspath(__file__)))
F="fonts/"
font=lambda n,s: ImageFont.truetype(F+n+".woff",s)
def unit(lon,lat):
    l,p=np.radians(lon),np.radians(lat)
    return np.stack([np.cos(p)*np.sin(l), np.sin(p), np.cos(p)*np.cos(l)],-1)
def rot_y(a): return np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
def rot_x(a): return np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
def rot_z(a): return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
TILT=rot_x(math.radians(14))@rot_z(math.radians(-23.4))
d=np.array(json.load(open("dots-dense.json"))); land=unit(d[:,0],d[:,1])
k=np.arange(2600); ocean=unit((k*137.508)%360-180, np.degrees(np.arcsin(1-2*(k+.5)/2600)))
home=unit(np.array(73.05),np.array(33.68))
# network shell that surrounds the globe
rng=np.random.default_rng(8); M=30
k=np.arange(M); sh=unit((k*137.508)%360-180, np.degrees(np.arcsin(1-2*(k+.5)/M)))*rng.uniform(1.18,1.42,M)[:,None]
# each node wanders on its own loop-safe path
DPH=rng.uniform(0,2*np.pi,(M,3)); DCY=rng.integers(1,5,(M,3)); DAM=rng.uniform(.08,.2,(M,3))
WM=rng.integers(1,4,(M,3)); WA=DCY/WM*rng.uniform(.5,1.0,(M,3)); WPH=rng.uniform(0,2*np.pi,(M,3))
# links: each node has 2 slots; a link lives 1-3s, fades out, then the slot reconnects to a different neighbour
LI=[];LJ=[];LS=[];LE=[]
for i in range(M):
    nb=np.argsort(np.linalg.norm(sh-sh[i],axis=1))[1:7]
    for _ in range(3):
        t=rng.uniform(0,6)
        while t<SEC:
            d_=rng.uniform(1.2,3.4); LI.append(i); LJ.append(int(rng.choice(nb))); LS.append(t); LE.append(t+d_); t+=d_+rng.uniform(.3,1.2)
LI,LJ,LS,LE=map(np.array,(LI,LJ,LS,LE))
def splat(buf,x,y,a):
    x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=x-x0; fy=y-y0
    for dx,dy,w in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
        np.add.at(buf,(np.clip(y0+dy,0,H-1),np.clip(x0+dx,0,W-1)),a*w)
# static background: stars + atmosphere
yy,xx=np.mgrid[0:H,0:W]; rr=np.hypot(xx-CX,yy-CY)
bg=np.zeros((H,W,3)); glow=np.clip(1-np.abs(rr-R)/90,0,1)**2.2
bg+=glow[...,None]*np.array([46,42,36])
bg[rr<R]=np.array([4,4,5])+ (np.clip((rr[rr<R]/R),0,1)**6)[:,None]*np.array([30,28,25])
for _ in range(130):
    x,y=rng.integers(0,W),rng.integers(0,H); bg[y,x]=INK*rng.uniform(.15,.55)
def text_layer():
    im=Image.new("RGBA",(W,H),(0,0,0,0)); g=ImageDraw.Draw(im)
    name,f="SAMIR HUSAYN",font("inter-tight-latin-900-normal",118)
    sh_=Image.new("RGBA",(W,H),(0,0,0,0))
    ImageDraw.Draw(sh_).text((CX,362),name,font=f,fill=(0,0,0,255),anchor="ms",stroke_width=14,stroke_fill=(0,0,0,255))
    sh_=sh_.filter(ImageFilter.GaussianBlur(9)); sh_.putalpha(sh_.getchannel("A").point(lambda v:int(v*.82))); im.alpha_composite(sh_)
    g.text((CX,362),name,font=f,fill=tuple(int(v) for v in INK),anchor="ms")
    sub,fm="SOFTWARE ENGINEERING STUDENT",font("jetbrains-mono-latin-500-normal",19)
    tr=6; w=sum(g.textlength(c,font=fm)+tr for c in sub)-tr; x=CX-w/2
    for c in sub: g.text((x,410),c,font=fm,fill=AMB,anchor="ls"); x+=g.textlength(c,font=fm)+tr
    note="# if it doesn't exist yet: sudo build it."
    g.text((W-34,H-30),note,font=font("jetbrains-mono-latin-500-normal",14),fill=(225,225,225),anchor="rs")
    return im
TEXT=text_layer()
ROLES=["WEB DEVELOPER","APP DEVELOPER","DESKTOP APP BUILDER","LINUX POWER USER"]
mono=font("jetbrains-mono-latin-500-normal",22); slot=SEC/len(ROLES)
def typing(g,t):
    i=int(t/slot)%len(ROLES); u=t%slot; r=ROLES[i]
    typed=min(u/1.1,1); 
    if u>slot-.6: typed=max(0,(slot-.08-u)/.52)
    s=r[:int(round(typed*len(r)))]
    g.text((34,52),">",font=mono,fill=AMB,anchor="ls"); g.text((58,52),s,font=mono,fill=tuple(int(v) for v in INK),anchor="ls")
    cx=58+g.textlength(s,font=mono)+4
    if int(t*2.5)%2==0 or typed<1: g.rectangle([cx,33,cx+11,57],fill=AMB)
def frame(n):
    u_=n/N; SH=sh+DAM*np.sin(2*math.pi*DCY*u_+WA*np.sin(2*math.pi*WM*u_+WPH)+DPH)
    t=n/FPS; turn=2*math.pi*n/N
    Rg=TILT@rot_y(turn-math.radians(73.05))
    buf=np.zeros((H,W))
    for pts,base in ((ocean,.13),(land,.95)):
        p=pts@Rg.T; v=p[:,2]>0; p=p[v]
        splat(buf,CX+R*p[:,0],CY-R*p[:,1],base*(.28+.72*p[:,2]**.6))
    a=np.clip(buf,0,1)[...,None]; img=bg*(1-a)+INK*a
    # surrounding network, drawn 2x for smooth lines
    Rn=rot_z(.35)@rot_x(.3)@rot_y(-turn)
    p=SH@Rn.T; px=CX+R*p[:,0]; py=CY-R*p[:,1]
    hidden=(p[:,2]<0)&(np.hypot(px-CX,py-CY)<R)
    net=Image.new("L",(W*2,H*2),0); g=ImageDraw.Draw(net)
    dep=(p[:,2]+1.4)/2.8
    tt=n/FPS
    la=np.maximum(np.clip(np.minimum(tt-LS,LE-tt)/.4,0,1),np.clip(np.minimum(tt+SEC-LS,LE-tt-SEC)/.4,0,1))
    for i,j,al_ in zip(LI,LJ,la):
        if al_<=0.01 or hidden[i] or hidden[j] or (p[i,2]+p[j,2]<0 and math.hypot((px[i]+px[j])/2-CX,(py[i]+py[j])/2-CY)<R): continue
        g.line([px[i]*2,py[i]*2,px[j]*2,py[j]*2],fill=int((25+130*(dep[i]+dep[j])/2)*al_),width=2)
    for i in range(M):
        if hidden[i]: continue
        r=2.5+3.5*dep[i]; g.ellipse([px[i]*2-r,py[i]*2-r,px[i]*2+r,py[i]*2+r],fill=int(60+195*dep[i]))
    a=(np.asarray(net.resize((W,H),Image.LANCZOS),float)/255*np.clip((rr-R-3)/14,0,1))[...,None]; img=img*(1-a)+INK*a
    im=Image.fromarray(img.clip(0,255).astype(np.uint8))
    # Islamabad
    q=home@Rg.T
    hx,hy=CX+R*q[0],CY-R*q[1]
    if q[2]>.12:
        o=Image.new("RGBA",(W*2,H*2),(0,0,0,0)); g=ImageDraw.Draw(o); X,Y=hx*2,hy*2
        al=int(255*min(1,(q[2]-.12)/.25))
        for ph in (0,.5):
            u=(t/1.5+ph)%1; rad=(7+28*u)*2
            g.ellipse([X-rad,Y-rad,X+rad,Y+rad],outline=AMB+(int(al*(1-u)),),width=3)
        g.ellipse([X-11,Y-11,X+11,Y+11],fill=AMB+(al,))
        g.line([X,Y,X+60,Y-84,X+300,Y-84],fill=AMB+(al,),width=3)
        g.text((X+70,Y-94),"ISLAMABAD, PK",font=font("jetbrains-mono-latin-500-normal",30),fill=AMB+(al,),anchor="ls")
        o=o.resize((W,H),Image.LANCZOS); im.paste(o,(0,0),o)
    im.paste(TEXT,(0,0),TEXT)
    typing(ImageDraw.Draw(im),t)
    return im
frames=[frame(n) for n in range(N)]
frames[20].save("still_v5.png")
frames[0].save("hero_v5.webp",save_all=True,append_images=frames[1:],duration=round(1000/FPS),loop=0,quality=48,method=6)
