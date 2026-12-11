#!/usr/bin/env python3
"""Preserve Phase 0B resource identities; assign stable numeric wire IDs only.

Physical placement is deliberately unresolved until an actual pack manifest
provides store-relative offsets. Source files/retail payloads are never opened.
"""
import argparse
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def catalog(inventory):
    ids=sorted(r['id'] for r in inventory['resources'])
    if len(set(ids))!=len(ids):raise ValueError('duplicate Phase 0B ID')
    by_id={r['id']:r for r in inventory['resources']}
    return {'version':1,'stores':['cartridge_rom','sh2_sdram','sub_program_ram','word_ram','cd','external_cartridge_ram'],
      'resources':[{'wire_id':i+1,'phase0b_id':ident,'decoded_bytes':by_id[ident].get('decoded_bytes'),'stored_bytes':by_id[ident].get('stored_bytes'),'location':None,'generation':1} for i,ident in enumerate(ids)]}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inventory',type=Path,default=ROOT/'docs/research/phase0b-resource-inventory.json');p.add_argument('--out',type=Path,default=ROOT/'build/phase1/resource-catalog.json');a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(catalog(json.loads(a.inventory.read_text())),indent=2,sort_keys=True)+'\n')
