import struct
def vlq(d,i):
    v=0
    while True:
        b=d[i];i+=1;v=(v<<7)|(b&0x7f)
        if b<0x80:return v,i
def parse(path):
    d=open(path,'rb').read();hl=struct.unpack('>I',d[4:8])[0]
    fmt,ntr,div=struct.unpack('>HHH',d[8:14]);i=8+hl;tracks=[]
    while i<len(d):
        cid=d[i:i+4];ln=struct.unpack('>I',d[i+4:i+8])[0];body=d[i+8:i+8+ln];i+=8+ln
        if cid!=b'MTrk':continue
        ev=[];j=0;t=0;rs=None
        while j<len(body):
            dt,j=vlq(body,j);t+=dt;s=body[j]
            if s==0xFF:
                ty=body[j+1];l,j2=vlq(body,j+2);ev.append((t,'meta',ty,body[j2:j2+l]));j=j2+l
            elif s in(0xF0,0xF7):
                l,j2=vlq(body,j+1);ev.append((t,'sysex',s,body[j2:j2+l]));j=j2+l
            else:
                if s&0x80:rs=s;j+=1
                n=1 if (rs&0xF0) in(0xC0,0xD0) else 2
                ev.append((t,'ch',rs,bytes(body[j:j+n])));j+=n
        tracks.append(ev)
    return fmt,div,tracks
def notes(tr):
    on={};out=[]
    for t,k,s,d in tr:
        if k!='ch':continue
        ty=s&0xF0
        if ty==0x90 and d[1]>0: on.setdefault(d[0],[]).append((t,d[1]))
        elif ty in(0x80,0x90) and on.get(d[0]):
            st,v=on[d[0]].pop(0);out.append([st,t,d[0],v])
    return sorted(out)
