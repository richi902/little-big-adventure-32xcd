#!/usr/bin/env python3
"""Build synthetic diagnostics; external platform boot block is a private input."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import zlib
from disc import pattern,write as write_disc
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'src/diagnostic'

def sha(data):return hashlib.sha256(data).hexdigest()
def run(*args):
    p=subprocess.run([str(x) for x in args],cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if p.returncode:raise RuntimeError(' '.join(map(str,args))+'\n'+p.stdout+p.stderr)
    return p.stdout

def symbols(prefix,path):
    return {s[2]:int(s[0],16) for line in run(prefix+'nm','-n',path).splitlines() if len(s:=line.split())==3 and s[1].lower()!='u'}

def font(path):
    # Compact geometric 5x7 alphabet, synthetic diagnostic UI only.
    glyph={
    '0':'0e11111511110e','1':'040c040404040e','2':'0e11010204081f','3':'1e01010e01011e',
    '4':'02060a121f0202','5':'1f10101e01011e','6':'0e10101e11110e','7':'1f010204080808',
    '8':'0e11110e11110e','9':'0e11110f01010e','A':'0e11111f111111','B':'1e11111e11111e',
    'C':'0f10101010100f','D':'1e11111111111e','E':'1f10101e10101f','F':'1f10101e101010',
    'G':'0f10101711110f','H':'1111111f111111','I':'0e04040404040e','J':'0702020212120c',
    'K':'11121418141211','L':'1010101010101f','M':'111b1515111111','N':'11191513111111',
    'O':'0e11111111110e','P':'1e11111e101010','Q':'0e11111115120d','R':'1e11111e141211',
    'S':'0f10100e01011e','T':'1f040404040404','U':'1111111111110e','V':'11111111110a04',
    'W':'11111115151b11','X':'11110a040a1111','Y':'11110a04040404','Z':'1f01020408101f',
    '/':'01010204081010','-':'0000001f000000',':':'000c0c000c0c00','.':'00000000000c0c'}
    rows=[list(bytes.fromhex(glyph.get(chr(i),'00'*7)))+[0] for i in range(128)]
    path.write_text('static const unsigned char font[128][8]='+str(rows).replace('[','{').replace(']','}')+';\n')

def boot_block(path):
    data=path.read_bytes()
    if len(data)==0x410: blob=data
    else:
        text=data.decode('utf-8').split('| At this point')[0]
        words=[]
        for line in text.splitlines():
            if line.strip().startswith('.word'):
                words.extend(int(n,16) for n in re.findall(r'0x[0-9a-fA-F]+',line))
        blob=struct.pack('>'+str(len(words))+'H',*words)
    if len(blob)!=0x410:raise ValueError('external 32X boot block must have exactly 0x410 bytes')
    # This audited local mirror is the only supported private boot input.
    expected=json.loads((ROOT/'tools/phase1/inputs.lock.json').read_text())['boot_block_sha256']
    if sha(blob)!=expected:raise ValueError('unqualified boot block hash')
    return blob

def identity(prefix):
    result={}
    for name in ('gcc','as','ld','objcopy'):
        path=shutil.which(prefix+name)
        if not path:raise FileNotFoundError(prefix+name)
        result[name]={'version':run(prefix+name,'--version').splitlines()[0],'sha256':sha(Path(path).read_bytes())}
    lib=Path(run(prefix+'gcc','-m68000' if prefix.endswith('m68k-elf-') else '-m2','-print-libgcc-file-name').strip())
    result['libgcc']={'sha256':sha(lib.read_bytes()),'abi':'68000 soft-float' if prefix.endswith('m68k-elf-') else 'SH-2 big-endian'}
    result['configure']=subprocess.run([prefix+'gcc','-v'],capture_output=True,text=True).stderr
    return result

def build(args):
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    m=args.m68k_prefix;s=args.sh_prefix
    sources={str(p.relative_to(ROOT)):sha(p.read_bytes()) for base in (SRC,ROOT/'src/common',ROOT/'tools/phase1') for p in base.glob('*') if p.is_file() and p.name!='toolchain.lock.json'}
    os.environ.setdefault('SOURCE_DATE_EPOCH','1796947200')
    boot=boot_block(args.boot_block)
    font(out/'font.h')
    (out/'pattern.h').write_text('#define PATTERN_CRC '+hex(zlib.crc32(pattern()))+'u\n#define MEMORY_CRC '+hex(zlib.crc32(pattern(32768)))+'u\n#define SH_TIMER_HZ '+str((23011360 if args.region=='pal' else 23011360)//8)+'u\n')
    flags=['-Os','-g0','-ffreestanding','-fno-builtin','-fno-auto-inc-dec','-fno-omit-frame-pointer','-fno-pic','-fno-common','-fno-asynchronous-unwind-tables','-fno-tree-loop-distribute-patterns','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-I'+str(SRC),'-I'+str(ROOT/'src/common'),'-I'+str(out),'-include',str(out/'pattern.h')]
    def compile_program(name,prefix,cpu,files,linker):
        folder=out/name;folder.mkdir(exist_ok=True);objects=[]
        for file in files:
            obj=folder/(file.replace('/','_')+'.o');run(prefix+'gcc',*cpu,*flags,'-c',SRC/file,'-o',obj);objects.append(obj)
        elf=folder/'program.elf'
        run(prefix+'gcc',*cpu,'-nostdlib','-T',SRC/linker,'-Wl,-Map='+str(folder/'program.map'),*objects,'-lgcc','-o',elf)
        run(prefix+'objcopy','-O','binary',elf,folder/'program.bin')
        (folder/'size.txt').write_text(run(prefix+'size','-A',elf))
        (folder/'disassembly.txt').write_text(run(prefix+'objdump','-dr',elf))
        if cpu==['-m68000']:
            for helper in ('__udivsi3','__umodsi3','__udivdi3','__muldi3'):
                code=run(prefix+'objdump','-d','--disassemble='+helper,elf)
                if '.short' in code:raise ValueError('non-68000 runtime instruction in '+helper)

        sy=symbols(prefix,elf);(folder/'symbols.json').write_text(json.dumps(sy,indent=2,sort_keys=True)+'\n')
        return (folder/'program.bin').read_bytes(),sy
    sub,_=compile_program('sub68k',m,['-m68000'],['substart.S','sub.c'],'sub.ld')
    (out/'sub-image.h').write_text('#define SUB_BYTES '+str(len(sub))+'u\n#define SUB_CRC '+hex(zlib.crc32(sub))+'u\nstatic const unsigned char sub_image[]={'+','.join(str(v) for v in sub)+'};\n')
    sh,ss=compile_program('sh2',s,['-m2','-mb'],['startsh.S','sh.c'],'sh.ld')
    md,_=compile_program('main68k',m,['-m68000'],['start68k.S','main.c','mode1.c','memory.c','../common/resource.c','../common/resource_memory.c'],'main.ld')
    hot=out/'handoff.o';run(m+'gcc','-m68000','-DMAIN_BYTES='+str(len(md)),'-c',SRC/'handoff.S','-o',hot)
    run(m+'ld','-Ttext=0x880800','-e','handoff','--oformat=binary',hot,'-o',out/'handoff.bin')
    handoff=(out/'handoff.bin').read_bytes()
    if len(md)>0xf000 or len(sh)>0x20000 or len(handoff)>0x800:raise ValueError('ROM regions overlap')
    rom=bytearray(b'\xff'*0x40000)
    struct.pack_into('>64I',rom,0,0x1000000,*([0x3f0]*63))
    rom[0x100:0x200]=b' '*256
    def field(off,n,text):
        b=text.encode();assert len(b)<=n;rom[off:off+n]=b.ljust(n,b' ')
    field(0x100,16,'SEGA 32X');field(0x110,16,'(C)2026 LBA DIAG')
    field(0x120,48,'LBA PHASE 1 SYNTHETIC HARDWARE DIAGNOSTIC');field(0x150,48,'LBA PHASE 1 SYNTHETIC HARDWARE DIAGNOSTIC')
    field(0x180,14,'GM LBA001-00');field(0x190,16,'J');field(0x1f0,16,'JUE')
    struct.pack_into('>4I',rom,0x1a0,0,len(rom)-1,0xff0000,0xffffff)
    # Mandatory 32X routed exception trampoline table.
    for i in range(64):struct.pack_into('>HI',rom,0x200+6*i,0x4ef9,0x880800 if i==0 else 0x88080c if i in (27,29) else 0x880806)
    field(0x3c0,16,'LBA PHASE1')
    struct.pack_into('>8I',rom,0x3d0,0,0x10000,0,len(sh),ss['master_start'],ss['slave_start'],0x6000000,0x6000120)
    rom[0x3f0:0x800]=boot;rom[0x800:0x800+len(handoff)]=handoff
    rom[0x1000:0x1000+len(md)]=md;rom[0x10000:0x10000+len(sh)]=sh;rom[0x30000:0x30800]=pattern()
    struct.pack_into('>H',rom,0x18e,sum(struct.unpack('>'+str((len(rom)-512)//2)+'H',rom[512:]))&65535)
    if len(rom)>3584*1024:raise ValueError('EverDrive used-ROM limit')
    (out/'lba-phase1-diagnostic.32x').write_bytes(rom);write_disc(out)
    manifest={'schema':'lba-phase1-build-v1','hardware_validated':False,'external_ram_enabled':False,'region_timing':'runtime PAL/NTSC',
      'sources':sources,'source_date_epoch':1796947200,
      'host':{'system':platform.system(),'machine':platform.machine(),'python':platform.python_version()},
      'toolchains':{'m68k':identity(m),'sh2':identity(s)},'boot_block':{'sha256':sha(boot),'bytes':len(boot),'redistribution_cleared':False},
      'executables':{'main68k':len(md),'sub68k':len(sub),'master_and_slave_sh2':len(sh),'handoff':len(handoff)},
      'outputs':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in (out/'lba-phase1-diagnostic.32x',out/'lba-phase1-data.bin',out/'lba-phase1-data.cue')}}
    if any(sha((ROOT/p).read_bytes())!=digest for p,digest in sources.items()):raise RuntimeError('source changed during build')
    (out/'build.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:manifest[k] for k in ('executables','outputs')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'build/phase1')
    p.add_argument('--boot-block',type=Path,required=True,help='private 0x410-byte block or audited local reference assembly')
    p.add_argument('--m68k-prefix',default=os.environ.get('M68K_PREFIX',str(ROOT/'build/phase1-toolchain/m68k-elf/bin/m68k-elf-') if (ROOT/'build/phase1-toolchain/m68k-elf/bin/m68k-elf-gcc').exists() else 'm68k-elf-'))
    p.add_argument('--sh-prefix',default=os.environ.get('SH_PREFIX',str(ROOT/'build/phase1-toolchain/sh-elf/bin/sh-elf-') if (ROOT/'build/phase1-toolchain/sh-elf/bin/sh-elf-gcc').exists() else str(Path.home()/'.local/opt/sh-elf/bin/sh-elf-')))
    p.add_argument('--region',choices=['pal','ntsc'],default='pal')
    build(p.parse_args())
