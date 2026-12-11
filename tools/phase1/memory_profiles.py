#!/usr/bin/env python3
"""Extend Phase 0B lifetime analysis with explicitly hypothetical external stores."""
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from scene_memory import simulate
CAPACITIES=(0,512,1024,2048,4096,7168)

def profiles():
    baseline=json.loads((ROOT/'configs/scene_memory_raw.json').read_text())
    for kib in CAPACITIES:
        p=copy.deepcopy(baseline)
        boot=1024 if kib==7168 else 4096
        p['description']='Phase 1 simulated physical placement only. No qualified mapping, bandwidth, decoder or gameplay fit claim. Full old-scene eviction retained.'
        p['external_cartridge_ram']={'kind':'simulation_only','writable_bytes':kib*1024,'boot_storage_bytes':boot*1024,'total_cartridge_backing_bytes':(boot+kib)*1024,'runtime_enabled':False,'qualified':False}
        p['direct_rom_ids']=[]
        if kib:
            for category in ('models','animations','brick_textures','sprites','samples'):
                p['category_regions'][category]='external_cartridge_ram'
            # Cold external data still needs explicitly budgeted SH2 consumer ingress.
            p['persistent']['sh2_sdram'].append({'name':'external_consumer_ingress_estimate','bytes':8192})
        yield kib,p

def main(a):
    a.out.mkdir(parents=True,exist_ok=True)
    inventory=json.loads(a.inventory.read_text());summary={}
    for kib,p in profiles():
        if a.write_configs:
            (ROOT/f'configs/scene_memory_external_{kib}k.json').write_text(json.dumps(p,indent=2,sort_keys=True)+'\n')
        r=simulate(inventory,p)
        if not a.full_trace:
            r['trace_events']=len(r.pop('trace'))
            r['trace_note']='Use --full-trace to retain the complete allocation/free trace.'
        (a.out/f'external-{kib}k.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
        summary[str(kib)]={'simulation_only':True,'boot_storage_bytes':p['external_cartridge_ram']['boot_storage_bytes'],'writable_bytes':kib*1024,'scene_count':len(r['scenes']),'report':f'external-{kib}k.json'}
    (a.out/'profiles.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory',type=Path,default=ROOT/'docs/research/phase0b-resource-inventory.json');p.add_argument('--out',type=Path,default=ROOT/'build/phase1/memory');p.add_argument('--write-configs',action='store_true');p.add_argument('--full-trace',action='store_true');main(p.parse_args())
