import copy
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/phase1'))
sys.path.insert(0,str(ROOT/'tools'))
import disc
import memory_profiles
from scene_memory import simulate

class DiscTests(unittest.TestCase):
 def test_sector_edc_parity_and_payload(self):
  raw=disc.sector(32,disc.pattern())
  self.assertEqual(len(raw),2352)
  self.assertEqual(raw[:16],b'\0'+b'\xff'*10+b'\0'+bytes((0,2,0x32,1)))
  self.assertEqual(raw[16:2064],disc.pattern())
  self.assertEqual(struct.unpack_from('<I',raw,2064)[0],disc.edc(raw[:2064]))
  self.assertEqual(raw[2076:2248],disc.ecc(raw[12:2076],86,24,2,86))
  self.assertEqual(raw[2248:],disc.ecc(raw[12:2248],52,43,86,88))
  damaged=bytearray(raw);damaged[55]^=1
  self.assertNotEqual(disc.edc(damaged[:2064]),struct.unpack_from('<I',damaged,2064)[0])
 def test_edc_known_check_and_iso(self):
  self.assertEqual(disc.edc(b'123456789'),0x6ec2edc4)
  cooked=disc.cooked()
  self.assertEqual(len(cooked),300*2048)
  self.assertEqual(cooked[16*2048:16*2048+7],b'\1CD001\1')
  self.assertEqual(cooked[32*2048:33*2048],disc.pattern())
  self.assertEqual(cooked,disc.cooked())
 def test_reject_short_sector(self):
  with self.assertRaises(ValueError):disc.sector(0,b'x')

class ExternalProfiles(unittest.TestCase):
 def inventory(self):
  return {'resources':[{'id':'m','category':'models','decoded_bytes':100,'stored_bytes':50,'sha256':'a'}], 'scenes':[{'id':0,'resource_ids':['m']}]}
 def test_capacities_and_boot_partition(self):
  profiles=dict(memory_profiles.profiles())
  self.assertEqual(list(profiles),[0,512,1024,2048,4096,7168])
  p=profiles[7168]['external_cartridge_ram']
  self.assertEqual(p['boot_storage_bytes'],1024*1024)
  self.assertEqual(p['writable_bytes'],7*1024*1024)
  self.assertFalse(p['runtime_enabled'])
  self.assertFalse(p['qualified'])
 def test_invalid_coexisting_4m_rom_7m_ram(self):
  p=dict(memory_profiles.profiles())[7168]
  p['external_cartridge_ram']['boot_storage_bytes']=4*1024*1024
  p['external_cartridge_ram']['total_cartridge_backing_bytes']=11*1024*1024
  with self.assertRaisesRegex(ValueError,'7 MiB'):simulate(self.inventory(),p)
 def test_disabled_default_and_unknown_region(self):
  p=json.loads((ROOT/'configs/scene_memory_raw.json').read_text())
  p['category_regions']['models']='external_cartridge_ram'
  with self.assertRaisesRegex(ValueError,'unknown region'):simulate(self.inventory(),p)
 def test_external_limit_cannot_exceed_physical_partition(self):
  p=dict(memory_profiles.profiles())[512];p['limits_bytes']={'external_cartridge_ram':1024*1024}
  with self.assertRaisesRegex(ValueError,'exceeds declared'):simulate(self.inventory(),p)
 def test_invalid_capacity(self):
  p=dict(memory_profiles.profiles())[512];p['external_cartridge_ram']['writable_bytes']=123
  with self.assertRaisesRegex(ValueError,'unsupported'):simulate(self.inventory(),p)

class ResourceCTest(unittest.TestCase):
 def test_bounded_cross_region_transfer_and_ownership(self):
  with tempfile.TemporaryDirectory() as d:
   exe=Path(d)/'resource-test'
   subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-Isrc/common','tests/phase1/resource_test.c','src/common/resource.c','src/common/resource_memory.c','src/common/resource_sector.c','-o',str(exe)],cwd=ROOT,check=True)
   subprocess.run([str(exe)],check=True)
