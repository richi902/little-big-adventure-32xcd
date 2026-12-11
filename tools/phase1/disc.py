"""Deterministic synthetic Mode 1 sectors, EDC and P/Q parity. No boot program."""
import struct
import zlib

def pattern(n=2048):
    return b''.join(struct.pack('>I',0x6d2b79f5 ^ ((i*0x10201)&0xffffffff)) for i in range(n//4))

def edc(data):
    value=0
    for b in data:
        value^=b
        for _ in range(8):
            value=(value>>1)^(0xd8018001 if value&1 else 0)
    return value

F=[]
for i in range(256):
    v=i<<1
    F.append((v^(0x11d if i&128 else 0))&255)
BACK=[0]*256
for i in range(256): BACK[i^F[i]]=i

def ecc(data,major,minor,mult,inc):
    size=major*minor
    assert len(data)==size
    result=bytearray(major*2)
    for m in range(major):
        index=(m>>1)*mult+(m&1);a=b=0
        for _ in range(minor):
            v=data[index];index=(index+inc)%size
            a=F[a^v];b^=v
        a=BACK[F[a]^b]
        result[m]=a;result[m+major]=a^b
    return result

def bcd(n): return (n//10)*16+n%10

def sector(lba,payload):
    if len(payload)!=2048: raise ValueError('sector payload must be 2048 bytes')
    absolute=lba+150
    s=bytearray(b'\0'+b'\xff'*10+b'\0'+bytes((bcd(absolute//4500),bcd(absolute//75%60),bcd(absolute%75),1))+payload)
    s+=struct.pack('<I',edc(s))+bytes(8)
    s+=ecc(s[12:2076],86,24,2,86)
    s+=ecc(s[12:2248],52,43,86,88)
    assert len(s)==2352
    return bytes(s)

def both(n,size):return n.to_bytes(size,'little')+n.to_bytes(size,'big')
def directory_record(lba,length,name,flags=0):
    n=33+len(name)+(len(name)%2==0)
    return bytes((n,0))+both(lba,4)+both(length,4)+bytes((126,12,11,0,0,0,0,flags,0,0))+both(1,2)+bytes((len(name),))+name+bytes(n-33-len(name))

def cooked():
    data=bytearray(300*2048)
    data[:16]=b'SEGADISCSYSTEM  '
    data[0x100:0x110]=b'LBA SYNTHETIC   '
    data[0x20b]=0x64  # PAL disc-region marker; no CD boot program
    p=bytearray(2048);p[:7]=b'\1CD001\1';p[8:40]=b'LBA DIAGNOSTIC'.ljust(32);p[40:72]=b'LBA_PHASE1'.ljust(32)
    p[80:88]=both(300,4);p[132:140]=both(10,4);p[140:144]=(18).to_bytes(4,'little');p[148:152]=(19).to_bytes(4,'big');p[120:124]=both(1,2);p[124:128]=both(1,2);p[128:132]=both(2048,2)
    root=directory_record(20,2048,b'\0',2);p[156:156+len(root)]=root;p[881]=1
    data[16*2048:17*2048]=p;data[17*2048:17*2048+7]=b'\xffCD001\1'
    data[18*2048:18*2048+10]=bytes((1,0))+(20).to_bytes(4,'little')+bytes((1,0,0,0))
    data[19*2048:19*2048+10]=bytes((1,0))+(20).to_bytes(4,'big')+bytes((0,1,0,0))
    records=root+directory_record(20,2048,b'\1',2)+directory_record(32,2048,b'DIAG.DAT;1')
    data[20*2048:20*2048+len(records)]=records
    data[32*2048:33*2048]=pattern()
    return bytes(data)

def write(out):
    data=cooked()
    (out/'lba-phase1-data.bin').write_bytes(b''.join(sector(i,data[i*2048:(i+1)*2048]) for i in range(300)))
    (out/'lba-phase1-data.cue').write_text('FILE "lba-phase1-data.bin" BINARY\n  TRACK 01 MODE1/2352\n    INDEX 01 00:00:00\n')
