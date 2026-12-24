#!/usr/bin/env python3
"""Agent总部竖屏视频渲染：1080x1920、59.5s、30fps，PIL 逐帧绘制 10 位 AI 员工办公室动画。

用法:
  python3 render.py --mode cover  --out out/
  python3 render.py --mode stills --out out/
  python3 render.py --mode video  --out out/ [--config config.json]

--config 为可选 JSON，可覆盖成员字段:
  {"members": {"deepseek": {"quota": "余额¥100.00 · 今日¥3.00", "pct": 90,
                            "task": "...", "gag": "...", "act": "算成本中"}}}
成员 id: muse/deepseek/gemini/grok/claude/chatgpt/workbuddy/doubao/codex/agy
额度数字请填真实值；演示值须在成片保留「模拟经营演示」标注（默认已带）。
"""
import argparse, glob, json, math, os, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H=1080,1920
FPS=30
DUR=59.5
CREAM=(250,246,238); CARD=(255,253,248); GREEN=(111,168,79); DGREEN=(62,110,52)
INK=(58,52,44); MUTED=(138,128,112); LINE=(236,228,212); AMBER=(240,166,60); RED=(224,84,74)

def _find_font(bold=True):
    env=os.environ.get("AGENT_HQ_FONT_BOLD" if bold else "AGENT_HQ_FONT_REGULAR")
    if env and os.path.exists(env): return env
    names=(["NotoSansCJK-Bold.ttc","NotoSansSC-Bold.otf","SourceHanSansSC-Bold.otf",
            "PingFang.ttc","msyhbd.ttc","simhei.ttf"] if bold else
           ["NotoSansCJK-Regular.ttc","NotoSansSC-Regular.otf","SourceHanSansSC-Regular.otf",
            "PingFang.ttc","msyh.ttc","simsun.ttc"])
    roots=["/usr/share/fonts","/usr/local/share/fonts",os.path.expanduser("~/.fonts"),
           "/System/Library/Fonts","/Library/Fonts","C:/Windows/Fonts"]
    for root in roots:
        for name in names:
            hit=glob.glob(os.path.join(root,"**",name),recursive=True)
            if hit: return hit[0]
    raise SystemExit("未找到 CJK 字体：请安装 Noto Sans CJK，或设置环境变量 "
                     "AGENT_HQ_FONT_BOLD / AGENT_HQ_FONT_REGULAR 指向字体文件")
FB=_find_font(True); FR=_find_font(False)
_fonts={}
def font(s,bold=True):
    k=(s,bold)
    if k not in _fonts: _fonts[k]=ImageFont.truetype(FB if bold else FR,s)
    return _fonts[k]

def clamp(v,a=0,b=1): return max(a,min(b,v))
def ease(v): v=clamp(v); return 1-(1-v)**3
def lerp(a,b,t): return a+(b-a)*t

def rr(d,box,r,fill=None,outline=None,width=1):
    d.rounded_rectangle(box,radius=r,fill=fill,outline=outline,width=width)
def tw(d,s,f): return d.textlength(s,font=f)
def ctext(d,cx,y,s,f,fill=INK):
    d.text((cx-tw(d,s,f)/2,y),s,font=f,fill=fill)
def wrap(d,s,f,maxw):
    lines=[]; cur=""
    for ch in s:
        if tw(d,cur+ch,f)>maxw and cur: lines.append(cur); cur=ch
        else: cur+=ch
    if cur: lines.append(cur)
    return lines
def card(img,box,r=36,fill=CARD):
    d=ImageDraw.Draw(img,'RGBA')
    x0,y0,x1,y1=box
    rr(d,(x0,y0+10,x1,y1+10),r,fill=(120,100,70,28))
    rr(d,box,r,fill=fill,outline=LINE,width=2)
    return d
def chip(d,x,y,s,fill,fg=(255,255,255),fs=30):
    f=font(fs); w=tw(d,s,f)+36
    rr(d,(x,y,x+w,y+fs+22), (fs+22)//2, fill=fill)
    d.text((x+18,y+8),s,font=f,fill=fg)
    return w

# ---------------- characters ----------------
# sprite 400x440, ground at y=410
def ell(d,box,fill,outline=None,w=4): d.ellipse(box,fill=fill,outline=outline,width=w)
def circ(d,cx,cy,r,fill,outline=None,w=4): ell(d,(cx-r,cy-r,cx+r,cy+r),fill,outline,w)
def star(d,cx,cy,r,fill):
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rad=r if i%2==0 else r*0.45
        pts.append((cx+rad*math.cos(a),cy+rad*math.sin(a)))
    d.polygon(pts,fill=fill)

def draw_char(kind,pose='idle',ph=0.0):
    img=Image.new('RGBA',(400,440),(0,0,0,0)); d=ImageDraw.Draw(img)
    bob=0; arm=0; leg=0
    if pose=='walk': bob=-abs(math.sin(ph*math.pi*2))*10; leg=math.sin(ph*math.pi*2)*22; arm=math.sin(ph*math.pi*2)*26
    elif pose=='type': bob=math.sin(ph*math.pi*4)*3; arm=18+math.sin(ph*math.pi*8)*14
    elif pose=='cheer': bob=-abs(math.sin(ph*math.pi*2))*26; arm=-70
    else: bob=math.sin(ph*math.pi*2)*5; arm=math.sin(ph*math.pi*2)*8
    ell(d,(105,398,295,428),(90,70,40,55))
    cx=200; top=bob
    def feet(c1,c2=(240,140,50)):
        ell(d,(cx-78+leg,382+bob*0.2,cx-18+leg,410+bob*0.2),c2)
        ell(d,(cx+18-leg,382+bob*0.2,cx+78-leg,410+bob*0.2),c2)
    def arms(color,skin=None,spread=118,y=285):
        for s in (-1,1):
            a=arm*s if pose!='cheer' else -abs(arm)
            hx=cx+s*spread; hy=y+(a if pose=='cheer' else abs(a)*0.4)
            if pose=='type': hx=cx+s*72; hy=330+ (a if s>0 else -a)*0.5
            d.line([(cx+s*72,y-28),(hx,hy)],fill=color,width=30)
            circ(d,hx,hy,17,skin or color)
    if kind=='muse': # yellow chick captain
        feet(0)
        ell(d,(92,120+top,308,400+top),(255,205,64),(222,160,30),5)  # body
        ell(d,(138,268+top,262,392+top),(255,238,180)) # belly
        for s in (-1,1): # wings
            ell(d,(cx+s*118-34,238+top+(arm if s>0 else -arm)*0.4,cx+s*118+34,330+top+(arm if s>0 else -arm)*0.4),(245,180,44),(222,160,30),4)
        for i,dx in enumerate((-26,0,26)): # tuft
            d.line([(cx+dx,128+top),(cx+dx*1.7,82+top-abs(dx)*0.2)],fill=(222,160,30),width=13)
            circ(d,cx+dx*1.7,80+top-abs(dx)*0.2,13,(255,205,64))
        # captain cap
        d.pieslice((118,96+top,282,196+top),180,360,fill=GREEN)
        rr(d,(108,140+top,292,166+top),13,fill=DGREEN)
        star(d,cx,122+top,17,(255,240,170))
        circ(d,158,212+top,13,INK); circ(d,242,212+top,13,INK)
        circ(d,163,207+top,4,(255,255,255)); circ(d,247,207+top,4,(255,255,255))
        d.polygon([(176,232+top),(224,232+top),(200,262+top)],fill=(245,130,40),outline=(205,95,25))
        circ(d,128,244+top,17,(255,160,140)); circ(d,272,244+top,17,(255,160,140))
        circ(d,cx,322+top,20,GREEN); star(d,cx,322+top,11,(255,255,255))
    elif kind=='deepseek': # blue whale
        # tail
        d.polygon([(292,250+top),(362,196+top),(350,262+top),(366,322+top),(292,300+top)],fill=(58,124,214),outline=(38,92,170))
        ell(d,(48,150+top,330,392+top),(84,158,235),(48,110,195),5)
        ell(d,(76,282+top,300,390+top),(225,242,255))
        for i in range(3): d.arc((96,292+top+i*26,284,352+top+i*26),15,165,fill=(160,205,245),width=5)
        ell(d,(196,322+top+(arm*0.4),272,364+top+(arm*0.4)),(58,124,214),(38,92,170),4) # fin
        circ(d,132,238+top,15,INK); circ(d,137,232+top,5,(255,255,255))
        d.arc((78,246+top,168,306+top),10,95,fill=(38,92,170),width=7)
        circ(d,96,278+top,15,(150,200,250))
        for dx,dy,r in ((-34,-52,11),(0,-72,14),(34,-52,11),(-16,-34,8),(18,-36,8)): # spout
            circ(d,178+dx,150+top+dy+math.sin(ph*6+dx)*4,r,(140,205,250))
        ell(d,(120,388,190,412),(58,124,214)); ell(d,(212,388,282,412),(58,124,214))
    elif kind=='gemini': # twin bun star girl
        feet(0,(120,90,200))
        d.polygon([(cx-78,398+top),(cx+78,398+top),(cx+46,268+top),(cx-46,268+top)],fill=(128,96,216),outline=(98,70,180))
        star(d,cx,330+top,20,(255,224,120))
        arms((128,96,216),(255,214,186),112,300)
        circ(d,112,118+top,44,(150,104,226),(112,76,190),4); circ(d,288,118+top,44,(150,104,226),(112,76,190),4)
        star(d,112,118+top,17,(255,224,120)); star(d,288,118+top,17,(255,224,120))
        rr(d,(112,150+top,150,320+top),18,fill=(150,104,226)); rr(d,(250,150+top,288,320+top),18,fill=(150,104,226))
        ell(d,(118,104+top,282,300+top),(255,222,196),(230,180,150),4)
        d.pieslice((112,92+top,288,226+top),180,360,fill=(150,104,226))
        rr(d,(112,150+top,288,178+top),14,fill=(150,104,226))
        star(d,162,216+top,17,(240,166,60)); star(d,238,216+top,17,(240,166,60))
        d.arc((178,232+top,222,266+top),15,165,fill=(190,90,90),width=6)
        circ(d,140,244+top,14,(255,170,160)); circ(d,260,244+top,14,(255,170,160))
    elif kind=='grok': # black alien
        feet(0,(40,44,58))
        ell(d,(140,272+top,260,402+top),(44,48,64),(20,22,32),4)
        circ(d,cx,338+top,17,(140,230,170))
        arms((44,48,64),(90,220,160),112,316)
        d.line([(cx,86+top),(cx+34,40+top)],fill=(44,48,64),width=9); circ(d,cx+38,36+top,15,(140,230,170))
        ell(d,(96,78+top,304,310+top),(38,42,56),(16,18,28),5)
        ell(d,(122,158+top,188,240+top),(235,255,240)); ell(d,(212,158+top,278,240+top),(235,255,240))
        circ(d,158,202+top,17,(30,60,44)); circ(d,242,202+top,17,(30,60,44))
        circ(d,164,194+top,6,(255,255,255)); circ(d,248,194+top,6,(255,255,255))
        d.arc((176,240+top,224,278+top),15,165,fill=(140,230,170),width=6)
        circ(d,128,252+top,12,(90,140,120)); circ(d,272,252+top,12,(90,140,120))
    elif kind=='claude': # orange crab
        for s in (-1,1):
            for i in range(3):
                yy=330+top+i*26; sway=leg*(1 if i%2 else -1)*0.5
                d.line([(cx+s*96,yy-18),(cx+s*158,yy+sway),(cx+s*172,yy+26+sway)],fill=(214,102,42),width=15)
            # claw
            hy=212+top+(arm if s>0 else -arm)*0.6
            circ(d,cx+s*140,hy,46,(244,128,56),(200,88,34),5)
            d.polygon([(cx+s*140,hy-6),(cx+s*196,hy-52),(cx+s*188,hy+18)],fill=(244,128,56),outline=(200,88,34))
            d.polygon([(cx+s*140,hy+8),(cx+s*192,hy+44),(cx+s*158,hy+52)],fill=(250,150,76),outline=(200,88,34))
        ell(d,(92,196+top,308,396+top),(248,140,66),(205,95,36),5)
        ell(d,(140,300+top,260,388+top),(255,214,170))
        for s in (-1,1):
            d.line([(cx+s*42,206+top),(cx+s*52,140+top)],fill=(214,102,42),width=13)
            circ(d,cx+s*54,128+top,27,(255,255,255),(205,95,36),4)
            circ(d,cx+s*54,132+top,12,INK); circ(d,cx+s*58,126+top,4,(255,255,255))
        d.arc((172,262+top,228,300+top),15,165,fill=(160,70,30),width=7)
        circ(d,136,282+top,15,(255,170,130)); circ(d,264,282+top,15,(255,170,130))
    elif kind=='chatgpt': # green robot
        feet(0,(70,120,96))
        rr(d,(132,272+top,268,402+top),30,fill=(96,180,130),outline=(62,140,96),width=5)
        circ(d,cx,330+top,24,(225,250,235)); d.arc((186,316+top,214,344+top),0,180,fill=GREEN,width=6)
        arms((96,180,130),(225,250,235),124,316)
        d.line([(cx,104+top),(cx,62+top)],fill=(62,140,96),width=9); circ(d,cx,54+top,16,(255,205,64))
        for s in (-1,1): circ(d,cx+s*104,196+top,20,(96,180,130),(62,140,96),4)
        rr(d,(100,100+top,300,288+top),52,fill=(214,244,226),outline=(62,140,96),width=6)
        rr(d,(126,132+top,274,258+top),36,fill=(38,64,54))
        circ(d,168,188+top,13,(140,240,180)); circ(d,232,188+top,13,(140,240,180))
        d.arc((172,196+top,228,240+top),15,165,fill=(140,240,180),width=7)
        circ(d,146,224+top,11,(90,180,130)); circ(d,254,224+top,11,(90,180,130))
    elif kind=='workbuddy': # panda
        feet(0,(52,52,58))
        ell(d,(110,252+top,290,404+top),(255,255,255),(190,190,195),5)
        ell(d,(150,300+top,250,396+top),(245,245,248))
        arms((52,52,58),(52,52,58),122,312)
        circ(d,118,112+top,40,(52,52,58)); circ(d,282,112+top,40,(52,52,58))
        ell(d,(104,92+top,296,300+top),(255,255,255),(190,190,195),5)
        ell(d,(128,168+top,188,238+top),(52,52,58)); ell(d,(212,168+top,272,238+top),(52,52,58))
        circ(d,160,202+top,11,(255,255,255)); circ(d,240,202+top,11,(255,255,255))
        circ(d,162,204+top,6,INK); circ(d,242,204+top,6,INK)
        ell(d,(186,232+top,214,252+top),(52,52,58))
        d.arc((178,246+top,222,278+top),15,165,fill=(90,90,96),width=6)
        circ(d,136,248+top,14,(255,190,180)); circ(d,264,248+top,14,(255,190,180))
        rr(d,(168,318+top,232,356+top),10,fill=GREEN); ctext(d,cx,324+top,"排班",font(24),(255,255,255))
    elif kind=='doubao': # brown long hair girl
        rr(d,(104,96+top,296,392+top),70,fill=(128,84,54),outline=(100,62,38),width=4)
        feet(0,(210,110,110))
        d.polygon([(cx-72,400+top),(cx+72,400+top),(cx+42,272+top),(cx-42,272+top)],fill=(246,150,150),outline=(214,110,116))
        circ(d,cx,336+top,15,(255,240,220))
        arms((246,150,150),(255,218,192),108,306)
        ell(d,(122,104+top,278,298+top),(255,224,198),(232,186,154),4)
        d.pieslice((116,90+top,284,228+top),180,360,fill=(146,96,62))
        rr(d,(116,152+top,284,182+top),15,fill=(146,96,62))
        for s in (-1,1): rr(d,(cx+s*84-16,168+top,cx+s*84+16,330+top),16,fill=(146,96,62))
        circ(d,164,218+top,11,INK); circ(d,236,218+top,11,INK)
        circ(d,168,213+top,4,(255,255,255)); circ(d,240,213+top,4,(255,255,255))
        d.arc((180,232+top,220,264+top),15,165,fill=(196,96,96),width=6)
        circ(d,142,246+top,14,(255,172,162)); circ(d,258,246+top,14,(255,172,162))
        # bow
        d.polygon([(252,118+top),(292,96+top),(290,140+top)],fill=(246,120,140))
        d.polygon([(252,118+top),(216,94+top),(216,142+top)],fill=(246,120,140))
        circ(d,252,118+top,12,(224,84,110))
    elif kind=='codex': # square terminal robot
        feet(0,(70,78,92))
        rr(d,(136,284+top,264,404+top),22,fill=(92,102,120),outline=(60,68,84),width=5)
        rr(d,(160,316+top,240,362+top),10,fill=(40,48,62))
        for i in range(3):
            for j in range(4): rr(d,(170+j*17,326+top+i*13,182+j*17,334+top+i*13),3,fill=(140,230,170))
        arms((92,102,120),(200,214,230),122,322)
        for s in (-1,1): rr(d,(cx+s*108-14,178+top,cx+s*108+14,232+top),8,fill=(92,102,120))
        rr(d,(96,84+top,304,292+top),26,fill=(52,60,76),outline=(32,38,52),width=6)
        rr(d,(118,106+top,282,270+top),16,fill=(24,34,30))
        f=font(64); d.text((140,138+top),">_",font=f,fill=(120,240,160))
        if int(ph*2)%2==0: rr(d,(228,196+top,252,208+top),3,fill=(120,240,160))
        circ(d,152,240+top,7,(120,240,160)); circ(d,182,240+top,7,(255,205,64)); circ(d,212,240+top,7,(246,130,120))
    elif kind=='agy': # purple winged fairy
        for s in (-1,1): # wings
            flap=math.sin(ph*math.pi*4)*14
            ell(d,(cx+s*96-78,150+top-flap,cx+s*96+78,300+top-flap),(216,196,255,190),(170,140,235),4)
            ell(d,(cx+s*84-56,250+top+flap*0.4,cx+s*84+56,360+top+flap*0.4),(232,220,255,170),(170,140,235),3)
        feet(0,(150,110,220))
        d.polygon([(cx-80,402+top),(cx+80,402+top),(cx+40,266+top),(cx-40,266+top)],fill=(168,124,240),outline=(132,92,205))
        star(d,cx,334+top,19,(255,232,150))
        arms((168,124,240),(255,220,200),110,302)
        # wand in right hand
        hx,hy=cx+110,302+(arm*0.4 if pose!='cheer' else -70)
        d.line([(hx,hy),(hx+44,hy-72)],fill=(150,110,70),width=8); star(d,hx+50,hy-84,24,(255,214,80))
        ell(d,(120,100+top,280,300+top),(255,226,204),(232,190,160),4)
        d.pieslice((114,86+top,286,230+top),180,360,fill=(168,124,240))
        rr(d,(114,150+top,286,180+top),15,fill=(168,124,240))
        for s in (-1,1): circ(d,cx+s*80,196+top,22,(168,124,240))
        circ(d,164,218+top,11,(90,60,150)); circ(d,236,218+top,11,(90,60,150))
        circ(d,168,213+top,4,(255,255,255)); circ(d,240,213+top,4,(255,255,255))
        d.arc((180,232+top,220,264+top),15,165,fill=(170,90,160),width=6)
        circ(d,142,246+top,14,(255,180,210)); circ(d,258,246+top,14,(255,180,210))
        star(d,cx,128+top,16,(255,232,150))
    return img

_cache={}
def sprite(kind,pose,ph):
    q=round((ph%1.0)*8)/8
    k=(kind,pose,q)
    if k not in _cache: _cache[k]=draw_char(kind,pose,q)
    return _cache[k]
def paste_char(img,kind,cx,ground_y,h,pose='idle',ph=0.0):
    sp=sprite(kind,pose,ph); h=int(h)
    w=int(h*400/440)
    img.alpha_composite(sp.resize((w,h),Image.LANCZOS),(int(cx-w/2),int(ground_y-h)))

MEMBERS=[
 dict(id='muse',name='Muse队长',model='Muse Spark 1.3',quota='周68% · 5h 82%',pct=82,task='统筹拆解、排期、验收',gag='谁摸鱼，谁的额度先亮红灯',act='拆任务中',col=(240,180,50)),
 dict(id='deepseek',name='DeepSeek',model='DeepSeek V4 Pro',quota='余额¥86.50 · 今日¥4.20',pct=86,task='算成本、定价、守预算',gag='预算只够喝奶茶，还得是大杯',act='算成本中',col=(84,158,235)),
 dict(id='gemini',name='Gemini',model='Gemini 4 Neon',quota='周74% · 5h 91%',pct=91,task='看竞品截图视频，拆爆款构图',gag='星星眼一眨，构图全拆完',act='拆构图中',col=(150,104,226)),
 dict(id='grok',name='Grok',model='Grok 4.7',quota='周57% · 5h 76%',pct=76,task='刷实时热点，找梗写宣传帖',gag='梗比代码先上线',act='刷热点中',col=(70,80,96)),
 dict(id='claude',name='Claude Code',model='Claude Fable 5.2',quota='周43% · 5h 64%',pct=64,task='写核心代码：关卡、存档、排行榜',gag='螃蟹横着走，bug横着改',act='改代码中',col=(248,140,66)),
 dict(id='chatgpt',name='ChatGPT',model='GPT-6.3 Astra',quota='周81% · 5h 93%',pct=93,task='写商店页文案与新手教程',gag='三分钟学会，十分钟上头',act='写文案中',col=(96,180,130)),
 dict(id='workbuddy',name='WorkBuddy',model='混元 Hy4',quota='∞ 无限续杯',pct=100,task='排班表、周报、会议纪要',gag='熊猫不慌，排班不乱',act='整排班中',col=(90,90,96)),
 dict(id='doubao',name='豆包',model='Seed 2.2 Turbo',quota='∞ 无限续杯',pct=100,task='写30秒口播稿',gag='开口第一句就抓人',act='写口播中',col=(246,150,150)),
 dict(id='codex',name='Codex',model='GPT-6.2 Sol',quota='周62% · 5h 85%',pct=85,task='代码审查、跑测试、部署',gag='专揪螃蟹藏起来的bug',act='跑测试中',col=(92,102,120)),
 dict(id='agy',name='AGY',model='Gemini 4 Carbon',quota='周77% · 5h 88%',pct=88,task='自动化巡检、上架检查',gag='小翅膀一扇，全站巡一遍',act='巡检中',col=(168,124,240)),
]

def apply_config(path):
    if not path: return
    cfg=json.loads(Path(path).read_text(encoding="utf-8"))
    for mid,fields in (cfg.get("members") or {}).items():
        for m in MEMBERS:
            if m["id"]==mid: m.update({k:v for k,v in fields.items() if k!="id"})

# ---------------- office ----------------
def sunset(d,box):
    x0,y0,x1,y1=box
    for i in range(int(y1-y0)):
        t=i/max(1,(y1-y0))
        c=(int(lerp(150,255,t)),int(lerp(120,170,t)),int(lerp(210,150,t))) if t<0.6 else (int(lerp(255,255,(t-0.6)/0.4)),int(lerp(170,205,(t-0.6)/0.4)),int(lerp(150,140,(t-0.6)/0.4)))
        d.line([(x0,y0+i),(x1,y0+i)],fill=c)
    circ(d,(x0+x1)//2,y1-46,34,(255,236,170))
    d.polygon([(x0,y1),(x0+70,y1-58),(x0+140,y1)],fill=(120,90,150))
    d.polygon([(x1-150,y1),(x1-70,y1-70),(x1,y1)],fill=(104,78,138))

def office_card(w=980,h=1180):
    img=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(img,'RGBA')
    wall_h=int(h*0.42)
    rr(d,(0,0,w,h),40,fill=(255,250,240))
    d.rectangle((0,0,w,wall_h),fill=(252,243,228))
    # floor
    d.polygon([(0,wall_h),(w,wall_h),(w,h),(0,h)],fill=(238,220,192))
    for i in range(9):
        y=wall_h+ (h-wall_h)*(i/8)**1.4
        d.line([(0,y),(w,y)],fill=(222,200,168),width=3)
    for i in range(-4,9):
        d.line([(w/2+i*90,wall_h),(w/2+i*190,h)],fill=(226,206,176),width=3)
    # side walls hint
    d.polygon([(0,0),(90,60),(90,wall_h),(0,wall_h+80)],fill=(246,232,212))
    d.polygon([(w,0),(w-90,60),(w-90,wall_h),(w,wall_h+80)],fill=(246,232,212))
    # windows
    for wx in (150,560):
        rr(d,(wx,54,wx+270,300),26,fill=(255,255,255),outline=(214,196,168),width=6)
        sunset(d,(wx+14,68,wx+256,286))
        d.line([(wx+135,68),(wx+135,286)],fill=(255,255,255),width=8)
    # performance board center
    rr(d,(442,66,538,286),14,fill=CARD,outline=LINE,width=3)
    ctext(d,490,80,"绩效表",font(24),DGREEN)
    for i in range(6):
        y=126+i*26; d.line([(458,y),(492,y)],fill=MUTED,width=5)
        rr(d,(500,y-6,500+26-((i*7)%14),y+4),5,fill=GREEN)
    # clock + schedule left, progress right
    circ(d,86,120,40,(255,255,255),(200,180,150),5)
    d.line([(86,120),(86,94)],fill=INK,width=6); d.line([(86,120),(104,130)],fill=INK,width=6)
    rr(d,(36,196,128,320),12,fill=CARD,outline=LINE,width=3); ctext(d,82,206,"排班表",font(22),DGREEN)
    for i in range(4): d.line([(50,246+i*18),(114,246+i*18)],fill=(200,190,170),width=5)
    rr(d,(852,70,948,210),12,fill=CARD,outline=LINE,width=3); ctext(d,900,80,"进度板",font(22),DGREEN)
    for i in range(4): rr(d,(866,122+i*20,866+62-i*10,132+i*20),5,fill=GREEN if i<3 else AMBER)
    rr(d,(852,228,948,330),12,fill=(255,244,214),outline=LINE,width=3); ctext(d,900,238,"公告栏",font(22),(180,120,40))
    for i in range(3): d.line([(866,278+i*18),(934,278+i*18)],fill=(210,180,130),width=5)
    # bookshelf left / cabinet right at wall base
    rr(d,(28,340,150,520),10,fill=(196,158,112))
    for r in range(3):
        for i,c in enumerate([(224,120,110),(110,170,220),(120,190,120),(240,190,90)]):
            rr(d,(42+i*26,362+r*54,62+i*26,404+r*54),4,fill=c)
    rr(d,(838,360,952,540),10,fill=(210,216,222),outline=(170,178,188),width=3)
    for i in range(3):
        d.line([(838,420+i*60),(952,420+i*60)],fill=(170,178,188),width=4)
        rr(d,(880,392+i*60,910,402+i*60),5,fill=(140,150,162))
    # water dispenser
    rr(d,(760,430,824,560),14,fill=(240,246,250),outline=(190,205,218),width=3)
    rr(d,(772,386,812,448),12,fill=(140,200,245))
    circ(d,792,486,9,(90,170,235)); circ(d,792,516,9,RED)
    # plant
    rr(d,(168,486,222,548),8,fill=(214,130,90))
    for a in range(7):
        ang=-math.pi/2+(a-3)*0.42
        d.line([(195,492),(195+58*math.cos(ang),492+58*math.sin(ang))],fill=GREEN,width=10)
        circ(d,int(195+62*math.cos(ang)),int(492+62*math.sin(ang)),15,(120,190,100))
    # desks: two rows
    def desk(x,y,s=1.0):
        d.polygon([(x,y),(x+210*s,y),(x+232*s,y+52*s),(x-22*s,y+52*s)],fill=(232,196,152),outline=(200,164,118))
        d.rectangle((x-8*s,y+52*s,x+8*s,y+104*s),fill=(190,152,106))
        d.rectangle((x+196*s,y+52*s,x+212*s,y+104*s),fill=(190,152,106))
        rr(d,(x+52*s,y-78*s,x+158*s,y-8*s),8,fill=(52,60,76))
        rr(d,(x+60*s,y-70*s,x+150*s,y-16*s),5,fill=(190,232,205))
        for i in range(3): d.line([(x+68*s,y-(58-i*14)*s),(x+(128-i*16)*s,y-(58-i*14)*s)],fill=(90,150,110),width=max(2,int(5*s)))
        rr(d,(x+62*s,y+14*s,x+148*s,y+34*s),6,fill=(255,255,255),outline=(200,200,200),width=2)
        # chair
        rr(d,(x+72*s,y+66*s,x+140*s,y+118*s),16,fill=(150,190,140))
    desk(190,600); desk(470,600); desk(190,830,1.08); desk(480,830,1.08)
    # meeting table bottom-left, sofa bottom-right
    ell(d,(60,1010,380,1110),(232,196,152),(200,164,118),4)
    rr(d,(196,1052,244,1136),8,fill=(190,152,106))
    rr(d,(620,1000,940,1106),34,fill=(168,206,160),outline=(130,175,124),width=4)
    rr(d,(640,962,920,1036),30,fill=(188,220,180),outline=(130,175,124),width=4)
    rr(d,(700,1018,780,1072),18,fill=(255,224,160)); rr(d,(800,1018,880,1072),18,fill=(255,200,190))
    # rug
    ell(d,(330,1040,660,1150),(250,236,210),(232,214,182),3)
    # rounded mask
    mask=Image.new('L',(w,h),0); ImageDraw.Draw(mask).rounded_rectangle((0,0,w,h),radius=40,fill=255)
    img.putalpha(mask)
    return img
OFFICE=office_card()

def nameplate(img,cx,y,text,accent=GREEN):
    d=ImageDraw.Draw(img,'RGBA'); f=font(24)
    w=tw(d,text,f)+30; cx=max(w/2+8,min(W-w/2-8,cx))
    rr(d,(cx-w/2,y,cx+w/2,y+40),20,fill=(255,253,248,242),outline=LINE,width=2)
    circ(d,cx-w/2+19,y+20,6,accent)
    d.text((cx-w/2+32,y+5),text,font=f,fill=INK)

def base(t):
    img=Image.new('RGBA',(W,H),CREAM+(255,)); d=ImageDraw.Draw(img,'RGBA')
    # soft dots
    for i in range(26):
        x=(i*173)%W; y=(i*311)%H
        circ(d,x,y,5,(238,230,212))
    f=font(26,False); s="模拟经营演示"
    d.text((W-tw(d,s,f)-34,30),s,font=f,fill=(180,168,146))
    return img

SUBS=[(0,5,"今晚8点，像素游戏必须上线！"),(5,9.5,"先亮额度：有人只剩7%，两位无限续杯"),
(40.5,45,"开会的、接水的、串门请教的，比真公司还热闹"),
(45,49.7,"19:40 测试报错！3个bug，还藏了一个！"),
(49.7,53,"Codex揪出bug，DeepSeek定好价，全员冲刺！"),
(53,55.4,"3、2、1 —— 20:00 上线啦！"),(55.4,59.5,"你想让哪个AI当你同事？评论区点名！")]
DISP_SUB=["Muse队长：拆任务、排期、验收","DeepSeek算成本：预算只够喝奶茶","Gemini看竞品，拆爆款构图","Grok刷热点，梗比代码先上线","Claude Code写代码，横着改bug","ChatGPT写文案和新手教程","WorkBuddy排班做周报，稳如泰山","豆包写口播，开口就抓人","Codex跑测试，专揪隐藏bug","AGY自动化巡检，守最后一关"]
def subtitle(img,t):
    s=None
    if 9.5<=t<40.5: s=DISP_SUB[min(9,int((t-9.5)//3.1))]
    else:
        for a,b,x in SUBS:
            if a<=t<b: s=x
    if not s: return
    d=ImageDraw.Draw(img,'RGBA'); f=font(47)
    lines=wrap(d,s,f,880); lh=62; bh=lh*len(lines)+36
    y=H-150-bh
    rr(d,(54,y,W-54,y+bh),30,fill=(52,66,48,242))
    for i,ln in enumerate(lines): ctext(d,W/2,y+18+i*lh,ln,f,(255,255,246))

def header(img,title,sub=None):
    d=ImageDraw.Draw(img,'RGBA')
    ctext(d,W/2,64,title,font(62),INK)
    if sub: ctext(d,W/2,142,sub,font(34,False),MUTED)

# office actors: (member idx, path waypoints in office-card coords, activities)
SHORT={'muse':'Muse队长','claude':'Claude Code'}
def sname(m): return SHORT.get(m['id'],m['name'].split()[0])
def office_scene(img,t,exclude=()):
    # card shadow + office
    d=ImageDraw.Draw(img,'RGBA'); rr(d,(50,238,W-50,238+1180+12),42,fill=(120,100,70,30))
    img.alpha_composite(OFFICE,(50,238))
    ox,oy=50,238
    # seated at desks (behind desk line approx) + walkers
    actors=[]  # (idx,x,y,pose,activity,plate_dy)
    seated=[(0,275,768,-196),(4,585,768,-248),(5,275,998,-248),(8,585,998,-196)]
    for idx,x,y,pdy in seated:
        if idx not in exclude: actors.append((idx,x,y,'type',MEMBERS[idx]['act'],pdy))
    walkers=[
      (1,[(612,628),(756,628)],'接水去'),
      (2,[(205,1124),(372,1092)],'去开会'),
      (3,[(872,806),(768,892)],'串门请教'),
      (6,[(700,1096),(812,1064)],'沙发放空'),
      (7,[(138,712),(138,908)],'去开会'),
      (9,[(884,612),(884,742)],'巡检中'),
    ]
    for k,(idx,path,act) in enumerate(walkers):
        if idx in exclude: continue
        cyc=(t*0.16+k*0.27)%2.0
        fr=ease(cyc if cyc<1 else 2-cyc)
        x=lerp(path[0][0],path[1][0],fr); y=lerp(path[0][1],path[1][1],fr)
        moving=0.06<fr<0.94
        actors.append((idx,x,y,'walk' if moving else 'idle',act if moving else MEMBERS[idx]['act'],-196-(k%2)*46))
    for idx,x,y,pose,act,pdy in sorted(actors,key=lambda a:a[2]):
        m=MEMBERS[idx]
        paste_char(img,m['id'],ox+x,oy+y,152,pose,t*1.3+idx*0.19)
        nameplate(img,ox+x,oy+y+pdy,f"{sname(m)} · {act}",m['col'])

def confetti(img,t,n=90):
    d=ImageDraw.Draw(img,'RGBA'); rnd=random.Random(7)
    cols=[GREEN,AMBER,(246,150,150),(120,190,240),(190,150,240)]
    for i in range(n):
        x=rnd.random()*W; speed=140+rnd.random()*220; y=((rnd.random()*H + t*speed)%(H+60))-30
        s=8+rnd.random()*12; a=t*3+i
        d.polygon([(x,y),(x+s,y+s*0.4),(x+s*0.5,y+s)],fill=cols[i%5]+(230,))

def frame(t):
    img=base(t); d=ImageDraw.Draw(img,'RGBA')
    if t<5: # hook
        header(img,"Agent 总部","10个AI员工 · 今晚联手上线像素小游戏")
        office_scene(img,t)
        # boss order bubble pop
        p=ease(t/0.5); bw=820*p
        if bw>60:
            rr(d,(W/2-bw/2,1458,W/2+bw/2,1612),36,fill=(255,253,248),outline=GREEN,width=4)
            if p>0.7:
                ctext(d,W/2,1482,"老板下令：今晚8点必须上线！",font(46),DGREEN)
                ctext(d,W/2,1550,"主任务：像素小游戏 · 全员派活",font(32,False),MUTED)
        # clock chip
        chip(d,54,64,"19:00",AMBER,fs=34)
    elif t<9.5: # roster
        header(img,"全员额度亮起","谁在燃烧，谁在无限续杯")
        card(img,(54,220,W-54,1620),40); d=ImageDraw.Draw(img,'RGBA')
        for i,m in enumerate(MEMBERS):
            p=ease((t-5-i*0.13)/0.4)
            if p<=0: continue
            xoff=(1-p)*160; y=252+i*134
            if i: d.line([(110,y-14),(W-110,y-14)],fill=LINE,width=2)
            circ(d,int(150-xoff),y+52,52,(246,242,230),LINE,2)
            paste_char(img,m['id'],150-xoff,y+104,104,'idle',t*0.5+i*0.2)
            d.text((228-xoff,y+8),m['name'],font=font(40),fill=INK)
            d.text((228-xoff,y+60),m['act'],font=font(29,False),fill=MUTED)
            q=m['quota']; f=font(33)
            col=RED if m['pct']>=91 and m['pct']<100 else (DGREEN if m['pct']==100 else INK)
            d.text((W-84-tw(d,q,f)-xoff,y+16),q,font=f,fill=col)
            # bar
            bx=W-384-xoff; rr(d,(bx,y+70,bx+300,y+88),9,fill=(240,234,220))
            rr(d,(bx,y+70,bx+300*m['pct']/100,y+88),9,fill=RED if (91<=m['pct']<100) else GREEN)
    elif t<40.5: # dispatch
        i=min(9,int((t-9.5)//3.1)); lt=(t-9.5)-i*3.1; m=MEMBERS[i]
        header(img,f"派活 {i+1}/10","主任务：今晚8点上线像素小游戏")
        # progress dots
        for j in range(10):
            circ(d,W/2-180+j*40,206,11,GREEN if j<=i else (226,218,198))
        card(img,(54,248,W-54,1408),44); d=ImageDraw.Draw(img,'RGBA')
        # accent band
        rr(d,(54,248,W-54,330),44,fill=m['col']); d.rectangle((54,300,W-54,330),fill=m['col'])
        ctext(d,W/2,262,m['name'],font(52),(255,255,255))
        pop=0.7+0.3*ease(lt/0.45)
        paste_char(img,m['id'],300,1010,560*pop,'type' if lt>1.2 else 'cheer',t*1.1)
        # mini desk + monitor in front
        d.polygon([(120,1010),(480,1010),(520,1080),(80,1080)],fill=(232,196,152),outline=(200,164,118))
        rr(d,(392,880,540,1006),14,fill=(52,60,76)); rr(d,(404,892,528,994),8,fill=(190,232,205))
        for k in range(4): d.line([(420,916+k*20),(420+76-k*12,916+k*20)],fill=(90,150,110),width=7)
        # right info
        x=560
        chip(d,x,392,m['model'],DGREEN,fs=31)
        y=486
        for ln in wrap(d,m['task'],font(46),420):
            d.text((x,y),ln,font=font(46),fill=INK); y+=64
        y+=16; d.text((x,y),"额度",font=font(30,False),fill=MUTED); y+=48
        for ln in wrap(d,m['quota'],font(36),420):
            d.text((x,y),ln,font=font(36),fill=RED if 91<=m['pct']<100 else DGREEN); y+=50
        rr(d,(x,y+8,x+400,y+30),11,fill=(240,234,220))
        rr(d,(x,y+8,x+400*m['pct']/100*ease(lt/0.8),y+30),11,fill=GREEN)
        # gag bubble
        if lt>0.7:
            rr(d,(110,1160,W-110,1300),34,fill=(255,246,222),outline=(240,214,160),width=3)
            lines=wrap(d,"“"+m['gag']+"”",font(42),780)
            for k,ln in enumerate(lines): ctext(d,W/2,1188+k*56,ln,font(42),(150,104,40))
        # stamp
        if lt>1.9:
            sp=ease((lt-1.9)/0.3); sw=250*sp
            if sw>40:
                stamp=Image.new('RGBA',(280,110),(0,0,0,0)); sd=ImageDraw.Draw(stamp)
                rr(sd,(6,6,274,104),20,outline=GREEN,width=7)
                ctext(sd,140,26,"已派活 ✓",font(48),GREEN)
                stamp=stamp.rotate(-10,expand=True).resize((int(320*sp),int(130*sp)),Image.LANCZOS)
                img.alpha_composite(stamp,(W-390,1064))
        # status row
        d=ImageDraw.Draw(img,'RGBA')
        chip(d,110,1332,"状态：进行中",GREEN,fs=30)
        chip(d,400,1332,"推理：高",DGREEN,fs=30)
        chip(d,640,1332,"快速：开",AMBER,fs=30)
        # next preview strip
        if i<9:
            nm=MEMBERS[i+1]
            ctext(d,W/2,1470,f"下一位：{nm['name']} · {nm['act']}",font(34,False),MUTED)
            paste_char(img,nm['id'],W/2+330,1560,120,'walk',t*1.6)
    elif t<45: # office theater
        header(img,"办公室小剧场","打字的、开会的、接水的、串门的")
        office_scene(img,t)
        rr(d,(150,1470,W-150,1586),34,fill=CARD,outline=LINE,width=3)
        ctext(d,W/2,1494,"保底3人走动 · 谁也不许只写「走动中」",font(38),DGREEN)
    elif t<49.7: # crisis
        header(img,"19:40 危机！","测试报错 · 额度告急")
        office_scene(img,t,exclude=(4,8))
        d=ImageDraw.Draw(img,'RGBA')
        if int(t*2)%2==0:
            rr(d,(170,300,W-170,412),30,fill=RED)
            ctext(d,W/2,326,"⚠ 测试失败：3个bug",font(50),(255,255,255))
        # error card
        card(img,(190,1064,W-190,1336),32); d=ImageDraw.Draw(img,'RGBA')
        d.text((240,1096),"ERROR 排行榜存档失败",font=font(40),fill=RED)
        d.text((240,1162),"ChatGPT 5h额度 93% 告急",font=font(38),fill=INK)
        d.text((240,1228),"还有一个bug，藏起来了…",font=font(38),fill=MUTED)
        paste_char(img,'claude',240,1670,280,'walk',t*2.2)
        nameplate(img,240,1362,"Claude Code · 横着找bug",(248,140,66))
        paste_char(img,'codex',820,1670,280,'idle',t)
        nameplate(img,820,1362,"Codex · 审查中",(92,102,120))
        # magnifier
        circ(d,676,1480,62,(255,255,255,70),DGREEN,10)
        d.line([(720,1524),(776,1588)],fill=DGREEN,width=15)
    elif t<53: # solve + countdown
        header(img,"全员冲刺","揪bug · 定价 · 部署")
        card(img,(54,250,W-54,760),40); d=ImageDraw.Draw(img,'RGBA')
        paste_char(img,'codex',250,720,380,'cheer',t*1.3)
        d.text((470,330),"bug 揪出来了！",font=font(54),fill=DGREEN)
        for k,ln in enumerate(wrap(d,"螃蟹藏在排行榜里的那只，找到了。测试全绿 ✓",font(38),500)):
            d.text((470,420+k*54),ln,font=font(38),fill=INK)
        chip(d,470,600,"测试通过 ✓",GREEN,fs=34)
        card(img,(54,800,W-54,1290),40); d=ImageDraw.Draw(img,'RGBA')
        paste_char(img,'deepseek',250,1250,380,'cheer',t*1.3+0.4)
        d.text((470,860),"定价算好了！",font=font(54),fill=DGREEN)
        d.text((470,950),"首发价 ¥9.9",font=font(58),fill=INK)
        d.text((470,1040),"成本守住，奶茶也有了",font=font(36,False),fill=MUTED)
        chip(d,470,1120,"余额 ¥86.50",GREEN,fs=34)
        # countdown last 1.5s
        if t>51.5:
            n=3-int((t-51.5)//0.5); n=max(1,n)
            d=ImageDraw.Draw(img,'RGBA')
            circ(d,W/2,1450,110,GREEN)
            ctext(d,W/2,1392,str(n),font(110),(255,255,255))
        else:
            ctext(d,W/2,1400,"部署中… 排行榜 ✓ 存档 ✓ 商店页 ✓",font(40),DGREEN)
    elif t<55.4: # launch
        confetti(img,t)
        header(img,"20:00 上线啦！","像素小游戏 · 正式发布")
        card(img,(90,300,W-90,1080),48); d=ImageDraw.Draw(img,'RGBA')
        # game screen mock
        rr(d,(170,380,W-170,880),28,fill=(70,110,90))
        # pixel scene
        rnd=random.Random(3)
        for gx in range(10):
            for gy in range(6):
                if rnd.random()<0.24:
                    c=[(255,220,120),(150,220,150),(240,170,190),(160,210,250)][rnd.randrange(4)]
                    d.rectangle((200+gx*68,410+gy*68,200+gx*68+54,410+gy*68+54),fill=c)
        for gx in range(11): d.rectangle((186+gx*66,806,186+gx*66+56,862),fill=(110,180,110) if gx%2 else (96,164,100))
        d.rectangle((238,600,386,806),fill=(250,236,200)); d.polygon([(218,606),(312,512),(406,606)],fill=(220,120,100))
        d.rectangle((288,690,340,806),fill=(150,100,70)); circ(d,700,560,44,(255,224,120))
        paste_char(img,'muse',W/2,860,330,'cheer',t*1.5)
        ctext(d,W/2,916,"《像素茶馆大冒险》",font(54),INK)
        chip(d,W/2-150,992,"¥9.9 首发",GREEN,fs=36)
        for i,m in enumerate(MEMBERS[:5]):
            paste_char(img,m['id'],150+i*195,1330,210,'cheer',t*1.6+i*0.2)
        for i,m in enumerate(MEMBERS[5:]):
            paste_char(img,m['id'],150+i*195,1560,210,'cheer',t*1.6+i*0.23+0.5)
    else: # ending
        confetti(img,t*0.6,50)
        ctext(d,W/2,110,"Agent 总部",font(72),INK)
        ctext(d,W/2,206,"10个AI员工 · 一晚联手上线一款游戏",font(38,False),MUTED)
        card(img,(54,300,W-54,1230),44); d=ImageDraw.Draw(img,'RGBA')
        for i,m in enumerate(MEMBERS):
            cx=170+(i%5)*185; gy=640+(i//5)*430
            paste_char(img,m['id'],cx,gy,300,'cheer' if i%2 else 'idle',t*1.2+i*0.19)
            ctext(d,cx,gy+16,sname(m),font(27),INK)
        rr(d,(90,1300,W-90,1500),40,fill=GREEN)
        ctext(d,W/2,1332,"你想让哪个AI当你同事？",font(56),(255,255,255))
        ctext(d,W/2,1416,"评论区点名 · 下集让他加班",font(38),(235,250,225))
    subtitle(img,t)
    return img.convert('RGB')

def cover(out):
    img=base(0); d=ImageDraw.Draw(img,'RGBA')
    ctext(d,W/2,90,"Agent 总部",font(96),INK)
    rr(d,(110,230,W-110,470),44,fill=GREEN)
    ctext(d,W/2,262,"10个AI员工",font(84),(255,255,255))
    ctext(d,W/2,366,"今晚8点联手上线一款游戏！",font(52),(235,250,225))
    img.alpha_composite(OFFICE.resize((980,1180)),(50,510))
    # lineup over office bottom
    for i,m in enumerate(MEMBERS[:5]):
        paste_char(img,m['id'],142+i*182,1420,246,'cheer',i*0.2)
    for i,m in enumerate(MEMBERS[5:]):
        paste_char(img,m['id'],142+i*182,1660,246,'idle',i*0.23)
    d=ImageDraw.Draw(img,'RGBA')
    rr(d,(140,1720,W-140,1840),36,fill=(52,66,48))
    ctext(d,W/2,1752,"额度告急 · 螃蟹藏bug · 全员冲刺",font(44),(255,255,246))
    img.convert('RGB').save(Path(out)/'cover.jpg',quality=92)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description="Agent总部竖屏视频渲染（1080x1920/59.5s/30fps）")
    ap.add_argument("--mode",choices=["video","cover","stills"],default="video",
                    help="video=渲染无声视频 video_only.mp4；cover=封面 cover.jpg；stills=抽帧检查图")
    ap.add_argument("--out",default="out",help="输出目录（默认 ./out）")
    ap.add_argument("--config",default=None,help="可选 JSON，覆盖成员 quota/task/gag/act 等字段")
    a=ap.parse_args()
    apply_config(a.config)
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    if a.mode=="cover":
        cover(out); print("cover done ->",out/"cover.jpg")
    elif a.mode=="stills":
        for t in [2,7,11,20,42,47,51,54,57]:
            frame(t).save(out/f"still_{t:04.1f}.jpg",quality=90)
        print("stills done ->",out)
    else:
        proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24",
            "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264",
            "-pix_fmt","yuv420p","-crf","19","-preset","medium",
            str(out/"video_only.mp4")],stdin=subprocess.PIPE)
        n=int(DUR*FPS)
        for i in range(n):
            proc.stdin.write(frame(i/FPS).tobytes())
            if i%300==0: print(i,"/",n,flush=True)
        proc.stdin.close(); proc.wait(); print("video done",proc.returncode,"->",out/"video_only.mp4")
