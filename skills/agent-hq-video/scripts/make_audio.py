#!/usr/bin/env python3
"""Agent总部视频 BGM+音效合成（纯程序合成，无版权歌曲）：C-G-Am-F 琶音循环
+ 盖章/键盘/警报/庆祝音效，时长与 render.py 的 59.5s 对齐。
用法: python3 make_audio.py --out out/   # 生成 out/bgm.wav
"""
import argparse
from pathlib import Path
import numpy as np, wave, random
_ap=argparse.ArgumentParser(description='合成 BGM+音效 bgm.wav（59.5s）')
_ap.add_argument('--out',default='out',help='输出目录（默认 ./out）')
_args=_ap.parse_args()
_out=Path(_args.out); _out.mkdir(parents=True,exist_ok=True)
sr=44100; dur=59.5; n=int(sr*dur)
x=np.zeros((n,2))
def add(t0,sig,vol=1.0,pan=0.0):
    i=int(t0*sr); j=min(n,i+len(sig))
    if j<=i: return
    seg=sig[:j-i]*vol
    x[i:j,0]+=seg*(1-pan*0.4); x[i:j,1]+=seg*(1+pan*0.4)
def tone(f,d,vol=0.2,kind='pluck'):
    t=np.arange(int(sr*d))/sr
    env=np.exp(-t*6) if kind=='pluck' else np.minimum(1,t*30)*np.exp(-t*2.5)
    return (np.sin(2*np.pi*f*t)+0.35*np.sin(4*np.pi*f*t))*env*vol
# BGM chord loop C G Am F, 2s per chord
chords=[[261.6,329.6,392.0],[196.0,246.9,392.0],[220.0,261.6,329.6],[174.6,220.0,349.2]]
bass=[130.8,98.0,110.0,87.3]
beat=0.5
for bar in range(30):
    c=chords[bar%4]; t0=bar*2.0
    if t0>=dur: break
    add(t0,tone(bass[bar%4],1.8,0.16,'soft'))
    for k in range(8):
        f=c[k%3]*(2 if k>=6 else 1)
        add(t0+k*beat/2,tone(f,0.42,0.075),pan=(-0.3 if k%2 else 0.3))
    for k in range(4): # soft kick/hat
        tt=t0+k*beat
        add(tt,tone(72,0.16,0.20,'soft'))
        rng=np.random.default_rng(bar*10+k)
        hat=rng.normal(0,1,int(sr*0.05))*np.exp(-np.arange(int(sr*0.05))/sr*90)
        add(tt+beat/2,hat,0.028)
# SFX
add(0.15,tone(880,0.3,0.16)); add(0.32,tone(1318,0.35,0.14))
for i in range(10): # stamp thump + ding
    t0=9.5+i*3.1+2.0
    add(t0,tone(90,0.22,0.4,'soft')); add(t0+0.05,tone(1568,0.3,0.10))
rng=random.Random(5)
for _ in range(160): # keyboard clicks in dispatch/office
    t0=rng.uniform(10,45); d=int(sr*0.03)
    click=np.random.default_rng(rng.randrange(9999)).normal(0,1,d)*np.exp(-np.arange(d)/sr*160)
    add(t0,click,0.020,pan=rng.uniform(-0.6,0.6))
for k in range(3): add(45.2+k*0.55,tone(1046,0.32,0.14,'soft')) # alarm
for k,f in enumerate([523,659,784,1046,1318]): add(53.1+k*0.16,tone(f,0.7,0.15)) # cheer
for k,f in enumerate([784,1046,1318]): add(55.6+k*0.18,tone(f,0.6,0.10))
# fade out
fade=int(sr*1.2); x[-fade:]*=np.linspace(1,0,fade)[:,None]
x=np.clip(x,-0.92,0.92)
with wave.open(str(_out/'bgm.wav'),'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((x*32767).astype(np.int16).tobytes())
print('bgm done ->',_out/'bgm.wav')
