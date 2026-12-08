import struct,hashlib,json,re,sys,os
sys.path.insert(0,os.path.dirname(__file__))
from locres import R,MAGIC

def fstr(s):
    if s=='' : return struct.pack('<i',1)+b'\0'
    try:
        b=s.encode('ascii')+b'\0'; return struct.pack('<i',len(b))+b
    except UnicodeEncodeError:
        b=s.encode('utf-16-le')+b'\0\0'; return struct.pack('<i',-(len(b)//2))+b

def load_full(path):
    b=open(path,'rb').read(); r=R(b)
    assert b[:16]==MAGIC; r.p=16; ver=r.u8(); assert ver==3
    stoff=r.i64(); ec=r.u32(); nns=r.u32(); nss=[]
    for _ in range(nns):
        nh=r.u32(); ns=r.fs(); nk=r.u32(); keys=[]
        for _ in range(nk):
            kh=r.u32(); k=r.fs(); sh=r.u32(); si=r.i32(); keys.append([kh,k,sh,si])
        nss.append([nh,ns,keys])
    r.p=stoff; n=r.u32(); strs=[]
    for _ in range(n): s=r.fs(); r.i32(); strs.append(s)
    for ns in nss:
        for k in ns[2]: k[3]=strs[k[3]]
    return nss

def write_locres(nss,path):
    strs=[]; idx={}; refs=[]
    body=b''; cnt=0
    for nh,ns,keys in nss:
        body+=struct.pack('<I',nh)+fstr(ns)+struct.pack('<I',len(keys))
        for kh,k,sh,s in keys:
            if s not in idx: idx[s]=len(strs); strs.append(s); refs.append(0)
            refs[idx[s]]+=1; cnt+=1
            body+=struct.pack('<I',kh)+fstr(k)+struct.pack('<Ii',sh,idx[s])
    head_len=16+1+8+4+4
    stoff=head_len+len(body)
    st=struct.pack('<I',len(strs))+b''.join(fstr(s)+struct.pack('<i',refs[i]) for i,s in enumerate(strs))
    data=MAGIC+bytes([3])+struct.pack('<qII',stoff,cnt,len(nss))+body+st
    open(path,'wb').write(data)

def write_pak(files,path,mount='../../../'):
    # files: list of (relpath_from_mount, bytes)
    out=bytearray(); enc=bytearray(); dirs={}
    for rel,data in files:
        off=len(out); sha=hashlib.sha1(data).digest()
        hdr=struct.pack('<qqqI',0,len(data),len(data),0)+sha+b'\0'+struct.pack('<I',0)
        out+=hdr+data
        eo=len(enc)
        assert off<2**32 and len(data)<2**32
        flags=(1<<31)|(1<<30)|(1<<29)
        enc+=struct.pack('<III',flags,off,len(data))
        dn,fn=rel.rsplit('/',1); dn+='/'
        dirs.setdefault(dn,[]).append((fn,eo))
        # parent dirs
        p=dn
        while p.count('/')>1:
            p=p[:p[:-1].rfind('/')+1]; dirs.setdefault(p,[])
        dirs.setdefault('/',[])
    fdi=struct.pack('<i',len(dirs))
    for dn,fl in dirs.items():
        fdi+=fstr(dn)+struct.pack('<i',len(fl))
        for fn,eo in fl: fdi+=fstr(fn)+struct.pack('<i',eo)
    idx_off=len(out)
    seed=0x5A17
    def fnv(path):
        v=(0xcbf29ce484222325+seed)&0xFFFFFFFFFFFFFFFF
        for b in path.lower().encode('utf-16-le'):
            v^=b; v=(v*0x100000001b3)&0xFFFFFFFFFFFFFFFF
        return v
    phm=b''
    for dn,fl in dirs.items():
        for fn,eo in fl: phm+=struct.pack('<Qi',fnv((dn if dn!='/' else '')+fn),eo)
    ph=struct.pack('<i',len(phm)//12)+phm+fdi
    def prim(ph_off,fdi_off):
        return (fstr(mount)+struct.pack('<iQ',len(files),seed)
                +struct.pack('<I',1)+struct.pack('<qq',ph_off,len(ph))+hashlib.sha1(ph).digest()
                +struct.pack('<I',1)+struct.pack('<qq',fdi_off,len(fdi))+hashlib.sha1(fdi).digest()
                +struct.pack('<i',len(enc))+bytes(enc)+struct.pack('<i',0))
    L=len(prim(0,0)); ph_off=idx_off+L; fdi_off=ph_off+len(ph); pi=prim(ph_off,fdi_off)
    assert len(pi)==L
    out+=pi+ph+fdi
    footer=b'\0'*16+b'\0'+struct.pack('<IIqq',0x5A6F12E1,11,idx_off,len(pi))+hashlib.sha1(pi).digest()+b'\0'*160
    assert len(footer)==221
    out+=footer
    open(path,'wb').write(out)
