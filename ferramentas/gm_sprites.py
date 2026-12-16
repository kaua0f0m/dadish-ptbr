import struct,sys,re
import numpy as np
sys.path.insert(0,__import__('os').path.dirname(__file__))
from gm_strings import chunks,strings
from gm_fonts import cstr
import gm_tex
class Sprites:
    def __init__(s,path):
        s.d,s.c,_,s.res=strings(path); d=s.d
        s.sp,_=s.c['SPRT']; s.n=struct.unpack_from('<I',d,s.sp)[0]
        tp,_=s.c['TXTR']; nt=struct.unpack_from('<I',d,tp)[0]; s.to=[struct.unpack_from('<I',d,tp+4+4*i)[0] for i in range(nt)]
        s.pg={}; s.names={}
        for i in range(s.n):
            so=struct.unpack_from('<I',d,s.sp+4+4*i)[0]; s.names[cstr(d,struct.unpack_from('<I',d,so)[0])]=i
    def page(s,t):
        if t not in s.pg:
            st=(s.to[1]-s.to[0]) if len(s.to)>1 else 16; po=12 if st==16 else 24
            size=struct.unpack_from('<I',s.d,s.to[t]+8)[0]; ptr=struct.unpack_from('<I',s.d,s.to[t]+po)[0]; w,h,px=gm_tex.decode(s.d[ptr:ptr+size]); s.pg[t]=np.frombuffer(bytes(px),dtype=np.uint8).reshape(h,w,4)
        return s.pg[t]
    def frames(s,idx):
        d=s.d; so=struct.unpack_from('<I',d,s.sp+4+4*idx)[0]; nf=struct.unpack_from('<I',d,so+84)[0]
        W,H=struct.unpack_from('<II',d,so+4); out=[]
        for k in range(nf):
            fp=struct.unpack_from('<I',d,so+88+4*k)[0]
            x,y,w,h,rx,ry,rw,rh,bw,bh,tid=struct.unpack_from('<8H2HH',d,fp)
            canvas=np.zeros((bh,bw,4),dtype=np.uint8); canvas[ry:ry+h,rx:rx+w]=s.page(tid)[y:y+h,x:x+w]
            out.append(canvas)
        return out
