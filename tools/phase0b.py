#!/usr/bin/env python3
"""Reproduce retail PS1 Phase 0B measurements and hybrid layout simulations.

Writes only factual metadata unless --write-scene-packs explicitly requests
local derived asset packs under ignored build/. Requires user-supplied disc.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

from inspect_original import RawISO
from ps1_resources import recover
from cartridge_pack import compare, pack
from scene_memory import simulate, build_pack, read_pack


def write_json(path, data, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, sort_keys=True, indent=None if compact else 2,
                              separators=(',', ':') if compact else None)+'\n')


def summarize(inventory):
    categories = defaultdict(Counter)
    for r in inventory['resources']:
        c = categories[r['category']]
        c['unique_resources'] += 1
        c['logical_occurrences'] += r['logical_occurrences']
        c['decoded_bytes'] += r['decoded_bytes']
        c['zlib_bytes'] += r['compressed_bytes']
        c['before_dedup_decoded_bytes'] += r['decoded_bytes']*r['logical_occurrences']
    section_totals = defaultdict(Counter)
    for scene in inventory['scenes']:
        for s in scene['sections']:
            c = section_totals[s['category']]
            c['decoded_bytes'] += s['decoded_bytes']; c['stored_bytes'] += s['stored_bytes']
            c['max_decoded_bytes'] = max(c['max_decoded_bytes'],s['decoded_bytes'])
    def ranking(key):
        rows = [{'id': s['id'], 'value': key(s)} for s in inventory['scenes']]
        return sorted(rows, key=lambda x: (-x['value'], x['id']))
    rankings = {
        'actors': ranking(lambda s: s['analysis']['scene']['actors']),
        'non_sprite_actor_records': ranking(lambda s: s['analysis']['scene']['actors']-s['analysis']['scene']['sprite_actors']),
        'script_bytes': ranking(lambda s: s['analysis']['scene']['scripts_bytes']),
        'model_count': ranking(lambda s: s['analysis']['models']['count']),
        'animation_count': ranking(lambda s: s['analysis']['animations']['count']),
        'brick_count': ranking(lambda s: s['analysis']['bricks']['count']),
        'brick_pixel_bytes': ranking(lambda s: s['analysis']['bricks']['normalized_pixel_bytes']),
        'source_decoded_bytes': ranking(lambda s:sum(e['decoded_bytes']for e in s['sections'])),
        'maximum_grid_nonempty_cells': ranking(lambda s:max(g['nonempty_cells']for g in s['analysis']['collision']['grids']))
    }
    hero = [r for r in inventory['resources']if r.get('priority_group')=='twinsen']
    hero_stats = {c: {'count':sum(r['category']==c for r in hero),
                      'decoded_bytes':sum(r['decoded_bytes']for r in hero if r['category']==c),
                      'zlib_bytes':sum(r['compressed_bytes']for r in hero if r['category']==c)}
                  for c in ('models','animations')}
    return {'categories': dict(categories), 'original_sections': dict(section_totals),
            'hero_initial_entity_alternatives':hero_stats, 'scene_rankings':rankings,
            'resource_count': len(inventory['resources']), 'scene_count': len(inventory['scenes']),
            'directory': inventory['directory'], 'executable': inventory['executable']}


def compact_memory(result):
    result = dict(result)
    trace = result.pop('trace')
    result['trace_event_count'] = len(trace)
    # Full trace remains in build, the committed report retains per-scene peaks
    # and counts plus the hash of the deterministic trace for auditing.
    result['trace_sha256'] = hashlib.sha256(json.dumps(trace,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    result['scenes'] = [dict((k,v) for k,v in s.items() if k != 'resource_ids') for s in result['scenes']]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original',type=Path,default=Path('original'))
    parser.add_argument('--output-dir',type=Path,default=Path('build/phase0b'))
    parser.add_argument('--profile',type=Path,default=Path('configs/scene_memory_raw.json'))
    parser.add_argument('--write-scene-packs',action='store_true')
    args = parser.parse_args()
    try:
        image_candidates = sorted(p for p in args.original.iterdir() if 'Track 01' in p.name and p.suffix.lower()=='.bin')
        if len(image_candidates)!=1:
            raise ValueError('exactly one retail Track 01 BIN required')
        if args.output_dir.resolve().is_relative_to(args.original.resolve()):
            raise ValueError('output directory must be outside original input')
        if args.write_scene_packs and not args.output_dir.resolve().is_relative_to(Path('build').resolve()):
            raise ValueError('derived asset packs must stay under ignored build/')
        image = RawISO(image_candidates[0])
        try:
            inventory,payloads = recover(image.inventory()['files'],image.read)
        finally:
            image.close()
        inventory['provenance']={'schema_version':1,'python':sys.version.split()[0],
            'zlib_runtime':zlib.ZLIB_RUNTIME_VERSION,
            'tools_sha256':{name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                            for name in ('phase0b.py','ps1_resources.py','ps1_scene.py','inspect_original.py','cartridge_pack.py','scene_memory.py')}}
        print(f"Recovered {len(inventory['scenes'])} scenes, {len(inventory['resources'])} unique category/content resources",flush=True)
        # One resource/scene per line permits useful diffs without proprietary data.
        args.output_dir.mkdir(parents=True,exist_ok=True)
        top={k:v for k,v in inventory.items()if k not in ('resources','scenes')}
        with (args.output_dir/'resource-inventory.json').open('w') as stream:
            stream.write(json.dumps(top,sort_keys=True)[:-1]+',\n"resources":[\n')
            stream.write(',\n'.join(json.dumps(r,sort_keys=True,separators=(',',':'))for r in inventory['resources']))
            stream.write('],\n"scenes":[\n')
            stream.write(',\n'.join(json.dumps(r,sort_keys=True,separators=(',',':'))for r in inventory['scenes']))
            stream.write(']}\n')
        write_json(args.output_dir/'summary.json',summarize(inventory))
        layouts = compare(inventory)
        write_json(args.output_dir/'cartridge-layouts.json',layouts,compact=True)
        write_json(args.output_dir/'packing-summary.json',dict(layouts,policies=[
            {k:v for k,v in p.items()if k not in ('selected','rejected_ids')}for p in layouts['policies']]))
        profile=json.loads(args.profile.read_text())
        memory=simulate(inventory,profile)
        write_json(args.output_dir/'memory-raw.json',compact_memory(memory))
        write_json(args.output_dir/'memory-raw-trace.json',memory['trace'],compact=True)
        selected=next(p for p in layouts['policies'] if p['capacity_bytes']==4*1024*1024 and p['mode']=='mixed')
        resource_by_id={r['id']:r for r in inventory['resources']}
        rom_ids=[i for e in selected['selected'] if e['codec']=='raw' for i in e['ids']
                 if resource_by_id[i]['category']in ('models','brick_textures')]
        rom_profile=dict(profile,direct_rom_ids=rom_ids)
        memory_rom=simulate(inventory,rom_profile)
        write_json(args.output_dir/'memory-rom.json',compact_memory(memory_rom))
        write_json(args.output_dir/'memory-rom-trace.json',memory_rom['trace'],compact=True)
        bounded=json.loads(Path('configs/scene_memory_bounded.json').read_text())
        bounded['direct_rom_ids']=rom_ids
        memory_bounded=simulate(inventory,bounded)
        write_json(args.output_dir/'memory-bounded.json',compact_memory(memory_bounded))
        write_json(args.output_dir/'memory-bounded-trace.json',memory_bounded['trace'],compact=True)
        # Quantify dedup against the same candidate set and policy.
        without=pack(inventory['resources'],4*1024*1024,'mixed',deduplicate=False)
        write_json(args.output_dir/'dedup-comparison.json',{
            'canonical_resource_deduplication': 'resource inventory already merges equal category/content with local slot maps retained',
            'mixed_4mib_with_representation_dedup': {k:v for k,v in selected.items() if k not in ('selected','rejected_ids')},
            'mixed_4mib_without_cross_category_dedup': {k:v for k,v in without.items() if k not in ('selected','rejected_ids')}})
        packs=[]
        for s in inventory['scenes']:
            # Include local slot maps, source section hashes and parser metadata
            # in each pack; it never relies on a previous scene's assets.
            mapping=json.dumps({'scene':s['id'],'local_resource_map':s['local_resource_map'],
                                'analysis':s['analysis'], 'dependency_edges':s['dependency_edges']},sort_keys=True,separators=(',',':')).encode()
            mapping_id=f"scene/{s['id']:03}/manifest"
            source={r:payloads[r] for r in s['resources']}; source[mapping_id]=mapping
            blob=build_pack(source,{mapping_id:s['resources']},[mapping_id])
            restored=read_pack(blob)
            if restored!=source:
                raise AssertionError('scene pack roundtrip changed payloads')
            metadata={'scene':s['id'],'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),
                      'resources':len(source),'payload_bytes':sum(len(v) for v in source.values())}
            packs.append(metadata)
            if args.write_scene_packs:
                p=args.output_dir/'scene-packs'/f"scene-{s['id']:03}.lbapack"
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
        write_json(args.output_dir/'scene-packs.json',{'format':'LBA0BPK version1; raw deduplicated host validation packs',
                                                    'roundtrip_validated':len(packs),'packs':packs})
        print(f"Compared nine cartridge layouts; memory {memory['status']}; independently roundtripped {len(packs)} packs -> {args.output_dir}")
    except (ValueError, KeyError, OSError, TypeError, struct.error) as error:
        parser.exit(1,f'Phase0B analysis failed: {error}\n')

if __name__=='__main__':
    main()
