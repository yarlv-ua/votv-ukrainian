import struct
MAGIC=bytes.fromhex('0E147475674A03FC4A15909DC3377F1B')
class R:
    def __init__(s,b): s.b=b; s.p=0
    def u8(s): v=s.b[s.p]; s.p+=1; return v
    def i32(s): v=struct.unpack_from('<i',s.b,s.p)[0]; s.p+=4; return v
    def u32(s): v=struct.unpack_from('<I',s.b,s.p)[0]; s.p+=4; return v
    def i64(s): v=struct.unpack_from('<q',s.b,s.p)[0]; s.p+=8; return v
    def fs(s):
        n=s.i32()
        if n==0: return ''
        if n<0:
            v=s.b[s.p:s.p-2*n].decode('utf-16-le')[:-1]; s.p+=-2*n
        else:
            v=s.b[s.p:s.p+n].decode('latin-1')[:-1]; s.p+=n
        return v
def load(path):
    b=open(path,'rb').read(); r=R(b)
    assert b[:16]==MAGIC; r.p=16; ver=r.u8()
    stoff=r.i64()
    if ver>=2: ec=r.u32()
    nns=r.u32()
    entries=[]
    for _ in range(nns):
        if ver>=2: r.u32()
        ns=r.fs(); nk=r.u32()
        for _ in range(nk):
            if ver>=2: r.u32()
            k=r.fs(); h=r.u32(); si=r.i32()
            entries.append((ns,k,h,si))
    r.p=stoff; n=r.u32(); strs=[]
    for _ in range(n):
        s=r.fs()
        if ver>=2: r.i32()
        strs.append(s)
    return ver,[(ns,k,h,strs[si]) for ns,k,h,si in entries]
def crc_str(s):
    # UE FCrc::StrCrc32 (as used for locres v2+ CityHash? no) -> placeholder
    raise NotImplementedError
