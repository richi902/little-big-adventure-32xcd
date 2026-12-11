#!/usr/bin/env python3
"""Exercise the unmodified ROM via libretro controller input, read-only telemetry."""
import argparse
import ctypes as C
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import zlib
ROOT=Path(__file__).resolve().parents[2]
class Info(C.Structure):_fields_=[('path',C.c_char_p),('data',C.c_void_p),('size',C.c_size_t),('meta',C.c_char_p)]
class Variable(C.Structure):_fields_=[('key',C.c_char_p),('value',C.c_char_p)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def png(path,w,h,data):
 def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
 rows=b''.join(b'\0'+data[y*w*3:(y+1)*w*3] for y in range(h))
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
def main(a):
 if a.soak_batches:a.tests += [8]*a.soak_batches
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);core=a.core.resolve();lib=core/'picodrive_libretro.dylib'
 observer=out/'observe.dylib'
 subprocess.run(['clang','-dynamiclib','-fPIC','-O2','-DEMU_F68K','-D_USE_CZ80','-I'+str(core),str(ROOT/'tools/phase1/pico_observe.c'),str(lib),'-o',str(observer)],check=True)
 retro=C.CDLL(str(lib),mode=C.RTLD_GLOBAL);obs=C.CDLL(str(observer))
 for n in ('diag_word','diag_pc','diag_flags','diag_reg','diag_vdp'):getattr(obs,n).restype=C.c_uint
 ENV=C.CFUNCTYPE(C.c_bool,C.c_uint,C.c_void_p);VIDEO=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_uint,C.c_size_t)
 AUDIO=C.CFUNCTYPE(None,C.c_short,C.c_short);BATCH=C.CFUNCTYPE(C.c_size_t,C.POINTER(C.c_short),C.c_size_t)
 POLL=C.CFUNCTYPE(None);INPUT=C.CFUNCTYPE(C.c_short,C.c_uint,C.c_uint,C.c_uint,C.c_uint)
 buttons=set();fmt=0;last_image=None;system=str(out).encode()
 @ENV
 def env(cmd,data):
  nonlocal fmt
  if cmd==27:C.cast(data,C.POINTER(C.c_void_p))[0]=C.cast(obs.diag_log,C.c_void_p).value;return True
  if cmd in (9,31):C.cast(data,C.POINTER(C.c_char_p))[0]=system;return True
  if cmd==10:fmt=C.cast(data,C.POINTER(C.c_uint))[0];return fmt in (0,2)
  if cmd==15:
   v=C.cast(data,C.POINTER(Variable)).contents
   values={b'picodrive_region':b'Europe' if a.region=='pal' else b'US',b'picodrive_32x_renderer':b'accurate',b'picodrive_drc':b'disabled'}
   if v.key in values:v.value=values[v.key];return True
   return False
  if cmd in (17,18):C.cast(data,C.POINTER(C.c_bool))[0]=False;return True
  if cmd==47:C.cast(data,C.POINTER(C.c_int))[0]=0;return True
  return False
 @VIDEO
 def video(data,w,h,pitch):
  nonlocal last_image
  if data:last_image=(w,h,pitch,C.string_at(data,pitch*h))
 @AUDIO
 def audio(l,r):pass
 @BATCH
 def batch(p,n):return n
 @POLL
 def poll():pass
 @INPUT
 def input_state(port,device,index,id):return int(port==0 and id in buttons)
 callbacks=[env,video,audio,batch,poll,input_state]
 for name,cb in zip(('environment','video_refresh','audio_sample','audio_sample_batch','input_poll','input_state'),callbacks):getattr(retro,'retro_set_'+name)(cb)
 retro.retro_init();retro.retro_load_game.argtypes=[C.POINTER(Info)];retro.retro_load_game.restype=C.c_bool
 source_rom_sha=sha(a.rom);path=out/'input.32x';shutil.copyfile(a.rom,path)
 if a.bios:
  for region in ('E','U','J'):shutil.copyfile(a.bios,out/('bios_CD_'+region+'.bin'))
  shutil.copyfile(path,out/'fixture.32x')
  source=a.rom.resolve().parent
  shutil.copyfile(source/'lba-phase1-data.bin',out/'lba-phase1-data.bin')
  if a.corrupt_sector:
   from disc import sector
   discpath=out/'lba-phase1-data.bin';data=bytearray(discpath.read_bytes());payload=bytearray(data[32*2352+16:32*2352+2064]);payload[17]^=1;data[32*2352:33*2352]=sector(32,payload);discpath.write_bytes(data)
  shutil.copyfile(source/'lba-phase1-data.cue',out/'fixture.cue')
  path=out/'fixture.cue'
 if not retro.retro_load_game(C.byref(Info(str(path).encode(),None,0,None))):raise RuntimeError('core rejected image')
 if a.no_disc and a.bios:retro.cdd_unload()
 def long(region,offset):return obs.diag_word(region,offset)*65536+obs.diag_word(region,offset+2)
 names='magic frames error stage menu runs crc ticks bytes main_beat master_beat slave_beat sub_beat cd_ready sh_ticks sub_ticks expected latency occupancy seq owner flags'.split()
 def snap():return dict(zip(names,(long(0,0x400+i*4) for i in range(len(names)))))
 history=[];test_results=[];queue=list(a.tests);phase='boot';held=0;button=None;release=0;started=0;before_runs=0;recovered=False
 frames=max(a.frames,600+len(queue)*(a.test_frames+180))
 for f in range(frames):
  buttons.clear()
  if held:
   buttons.add(button);held-=1
  elif release:release-=1
  else:
   t=snap()
   if t['stage']>=3 and queue:
    if phase in ('boot','select'):
     if t['menu']!=queue[0]:button=5;held=2;release=8;buttons.add(button);phase='select'
     else:button=1;held=2;release=8;buttons.add(button);before_runs=t['runs'];started=f;phase='run'
    elif phase=='run' and f-started>=a.test_frames:
     test_results.append(t);queue.pop(0);phase='select'
     if a.recover and t['error'] and not recovered:
      retro.cdd_unload();shutil.copyfile(a.rom.resolve().parent/'lba-phase1-data.bin',out/'lba-phase1-data.bin')
      retro.cdd_load.argtypes=[C.c_char_p,C.c_int];retro.cdd_load.restype=C.c_int
      if retro.cdd_load(str(path).encode(),2):raise RuntimeError('disc reload failed')
      recovered=True
  if f in a.reset_at:retro.retro_reset();phase='boot'
  retro.retro_run()
  if f%60==59:history.append(snap())
  if not queue and f>max(180,a.frames):break
 if last_image:
  w,h,pitch,raw=last_image;rgb=bytearray()
  for y in range(h):
   for x in range(w):
    v=struct.unpack_from('<H',raw,y*pitch+2*x)[0]
    if fmt==2:rgb.extend(((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31))
    else:rgb.extend(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31))
  png(out/'screen.png',w,h,rgb)
 result={'region':a.region,'frames':f+1,'bios_sha256':sha(a.bios) if a.bios else None,'final':snap(),'history':history,'test_results':test_results,'main_regs':[obs.diag_mainreg(i) for i in range(17)],'pcs':[obs.diag_pc(i) for i in range(4)],'sh_state':[[obs.diag_shstate(cpu,field) for field in range(4)] for cpu in range(2)],'comm':[obs.diag_reg(i) for i in range(16,24)],'vdp':[obs.diag_vdp(i) for i in range(6)],'core_sha256':sha(lib),'rom_sha256':source_rom_sha,'core_revision':subprocess.check_output(['git','-C',str(core),'rev-parse','HEAD'],text=True).strip(),'hardware_flags':obs.diag_flags(),'guest_bios':[obs.diag_bus(x) for x in (0x400100,0x400102,0x400180,0x41586d,0x41606d)],'cdregs':[obs.diag_cdreg(x) for x in (0,2,0x10,0x20,0x30,0x32)],'physical_hardware_validated':False,'disc_present':bool(a.bios and not a.no_disc),'recovered':recovered,'corrupt_sector':a.corrupt_sector,'resets':a.reset_at}
 rendered=long(1,0x28000+11*4)
 if rendered:
  # render_frames is field 11 in the explicit shared struct.
  bank=obs.diag_vdp(5)&1;f=rendered-1;mismatches=0
  for y in range(256):mismatches+=obs.diag_word(4+bank,2*y)!=(256+min(y,223)*160)
  for y in range(224):
   for x in range(0,320,2):
    value=0
    if x>=256 and 48<=y<176:
     c=1+(x//16+y//16)%6;value=c*257
    if 48<=y<80 and 256+(f*2)%32<=x<288+(f*2)%32:value=7*257
    if 112<=y<176 and ((288-(y-112)//2)&~1)<=x<288+(y-112)//2:value=8*257
    mismatches+=obs.diag_word(4+bank,2*(256+y*160+x//2))!=value
  result['framebuffer_oracle']={'rendered_frames':rendered,'pixel_word_mismatches':mismatches,'display_bank':bank}
 (out/'results.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('history','test_results')},indent=2))
 retro.retro_unload_game();retro.retro_deinit()
 if result['final']['runs'] < sum(t>=2 for t in a.tests):raise SystemExit('requested diagnostics did not complete')
 if a.expect_error is not None:
  if result['final']['error']!=a.expect_error:raise SystemExit('unexpected diagnostic error')
 elif (any(t['error'] for t in test_results) and not a.recover) or result['final']['error']:raise SystemExit('diagnostic failed')
 if result['final']['stage']<3:raise SystemExit('bootstrap failed')
 if result.get('framebuffer_oracle',{}).get('pixel_word_mismatches'):raise SystemExit('framebuffer mismatch')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--core',type=Path,required=True);p.add_argument('--rom',type=Path,default=ROOT/'build/phase1/lba-phase1-diagnostic.32x');p.add_argument('--out',type=Path,default=ROOT/'build/phase1/emulator');p.add_argument('--bios',type=Path);p.add_argument('--region',choices=['pal','ntsc'],default='pal');p.add_argument('--frames',type=int,default=300);p.add_argument('--tests',type=int,nargs='*',default=[]);p.add_argument('--test-frames',type=int,default=180);p.add_argument('--no-disc',action='store_true');p.add_argument('--recover',action='store_true');p.add_argument('--soak-batches',type=int,default=0);p.add_argument('--expect-error',type=lambda x:int(x,0));p.add_argument('--reset-at',type=int,nargs='*',default=[]);p.add_argument('--corrupt-sector',action='store_true');main(p.parse_args())
