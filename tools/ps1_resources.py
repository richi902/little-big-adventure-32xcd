#!/usr/bin/env python3
"""Recover retail SLES-00698 scene sections; emit metadata, never asset payloads.

GAME.HQR[10] is the external SCENES.BLK directory. The address/stride evidence
comes from the supplied PS-X EXE, not a filename-based DOS format assumption.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import struct
import zlib

try:
    from .inspect_original import RawISO, hqr_inventory, decode_lz, u32, MAX_ENTRY
except ImportError:
    from inspect_original import RawISO, hqr_inventory, decode_lz, u32, MAX_ENTRY

SECTION_NAMES = ('samples', 'brick_textures', 'sprites', 'models', 'animations',
                 'brick_library', 'grids', 'entities', 'scene')


def align(value, boundary=2048):
    return (value + boundary - 1) // boundary * boundary


def decode_section(payload, decoded_size):
    """PS1 uses headerless HQR mode 2, padded to four bytes in the BLK.

    Return decoded bytes and the number of trailing padding bytes. Every token,
    distance, output bound and consumed byte is checked by the common decoder.
    """
    if decoded_size == len(payload):
        return payload, 0
    if not 0 < len(payload) < decoded_size <= MAX_ENTRY:
        raise ValueError('invalid scene section size pair')
    decoded, consumed = decode_lz(payload, decoded_size, 2,
                                   padding_limit=3, return_consumed=True)
    return decoded, len(payload) - consumed


def scene_directory(directory, block_size):
    if not directory or len(directory) % 72:
        raise ValueError('scene directory must contain nine size pairs per row')
    result = []
    offset = 0
    for i, (decoded, stored) in enumerate(struct.iter_unpack('<II', directory)):
        section = i % 9
        if section in (0, 3):
            offset = align(offset)
        if not 0 < stored <= decoded <= MAX_ENTRY or offset + stored > block_size:
            raise ValueError('scene directory extent/size outside BLK')
        result.append({'scene': i // 9, 'section': section,
                       'category': SECTION_NAMES[section], 'offset': offset,
                       'decoded_bytes': decoded, 'stored_bytes': stored})
        offset += stored
    if align(offset) != block_size:
        raise ValueError('directory does not account for the complete BLK')
    return result


def offset_entries(data):
    """Headerless local offset table; no HQR entry headers or EOF sentinel."""
    if len(data) < 4:
        raise ValueError('short local offset archive')
    first = u32(data)
    if first < 4 or first % 4 or first > len(data):
        raise ValueError('invalid local offset table')
    offsets = list(struct.unpack_from(f'<{first // 4}I', data))
    if offsets != sorted(offsets) or any(o < first or o > len(data) for o in offsets):
        raise ValueError('nonmonotonic/out-of-range local offsets')
    return [(off, data[off:end]) for off, end in zip(offsets, offsets[1:] + [len(data)])]


def sample_entries(data):
    if len(data) < 4:
        raise ValueError('short scene sample pack')
    count = u32(data)
    if not 0 < count <= 4096 or (count + 1) * 4 > len(data):
        raise ValueError('invalid scene sample count')
    sizes = struct.unpack_from(f'<{count}I', data, 4)
    pos = (count + 1) * 4
    entries = []
    for n in sizes:
        if n == 0:
            entries.append((pos, b''))
            continue
        if n < 48 or pos + n > len(data) or data[pos + 1:pos + 4] != b'APp':
            raise ValueError('invalid scene sample boundary')
        entries.append((pos, data[pos:pos+n])); pos += n
    if pos != len(data):
        raise ValueError('unaccounted sample bytes')
    return entries


def hqr_payloads(data):
    inventory = hqr_inventory(data)
    return [(e, decode_lz(data[e['offset']+10:e['offset']+10+e['stored_payload_bytes']],
                          e['decoded_bytes'], e['mode']))
            for e in inventory['entries'] if not e.get('empty')]


def executable_evidence(data):
    if data[:8] != b'PS-X EXE' or len(data) < 2048:
        raise ValueError('not PS-X EXE')
    pc, gp, load, size = struct.unpack_from('<4I', data, 0x10)
    if len(data) < 2048 + size:
        raise ValueError('truncated PS-X EXE')
    def word(address):
        off = address - load + 2048
        if off < 2048 or off + 4 > len(data):
            return None
        return u32(data, off)
    # Match the actual instruction words before attributing these addresses to
    # this known loader. Other revisions remain explicitly unsupported evidence.
    checks = {0x80050884: 0x3405000a, 0x80050928: 0x28a2042f,
              0x800508b8: 0x2407f800, 0x8002aa80: 0x2a220003,
              0x8002aac0: 0x2a220009, 0x8005096c: 0x34050009}
    matches = all(word(a) == w for a, w in checks.items())
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
            'load_address': hex(load), 'entry_address': hex(pc), 'payload_bytes': size,
            'known_loader_signature_matches': matches,
            'static_facts': ({'directory_loader': '0x80050870',
                              'directory_hqr_index': 10, 'size_pairs': 1071,
                              'pairs_per_scene': 9, 'scene_loader': '0x8002a978',
                              'align_before_sections': [0, 3], 'alignment_bytes': 2048,
                              'lz_decoder': '0x8001f9b8', 'lz_mode': 2,
                              'body_loader': '0x8002b11c',
                              'animation_loader': '0x8002b224',
                              'scene_actor_count_offset': 36,
                              'inventory_loader': '0x8005094c', 'inventory_hqr_index': 9}
                             if matches else None),
            'evidence_type': 'static instruction and data inspection; no execution',
            'rea_route': 'open_binary rejected PS-X EXE: unsupported binary format',
            'unknowns': ['dynamic loader state and gameplay equivalence not observed']}


def recover(files, read):
    """Return metadata inventory plus ephemeral payload map for local pack tests."""
    by_name = {f['path']: f for f in files}
    def get(name):
        f = by_name[name]
        return read(f['lba'], f['iso_logical_bytes'])
    game = get('GAME.HQR'); block = get('SCENES.BLK')
    executable = executable_evidence(get('SLES_006.98'))
    if not executable['known_loader_signature_matches']:
        raise ValueError('unrecognized retail loader; do not assume directory revision')
    game_parts = dict((e['index'], b) for e, b in hqr_payloads(game))
    directory = scene_directory(game_parts[10], len(block))
    resources, payloads, scenes = [], {}, []
    canonical, by_id, compressed = {}, {}, {}
    def add(rid, category, payload, scene=None, **extra):
        sha = hashlib.sha256(payload).hexdigest()
        key = (category, sha)
        if key in canonical:
            resource = canonical[key]
            if scene is not None and scene not in resource['scene_ids']:
                resource['scene_ids'].append(scene)
            resource['logical_occurrences'] += 1
            return resource['id']
        if sha not in compressed:
            compressed[sha] = zlib.compress(payload, 9)
        packed = compressed[sha]
        resources.append(dict(id=rid, category=category, decoded_bytes=len(payload),
                              stored_bytes=len(packed), compressed_bytes=len(packed),
                              codec='zlib-9-host-comparison', sha256=sha,
                              scene_ids=[] if scene is None else [scene],
                              evidence='measured_original_bytes', dependencies=[],
                              logical_occurrences=1, **extra))
        canonical[key] = resources[-1]
        by_id[rid] = resources[-1]
        payloads[rid] = payload
        return rid
    try:
        from .ps1_scene import analyze_sections, extract_bricks
    except ImportError:
        from ps1_scene import analyze_sections, extract_bricks
    for scene_id in range(len(directory) // 9):
        section_data, section_records, roots, local_maps = [], [], [], {}
        for entry in directory[scene_id*9:scene_id*9+9]:
            section = entry['section']; p = entry['offset']; n = entry['stored_bytes']
            decoded, padding = decode_section(block[p:p+n], entry['decoded_bytes'])
            section_data.append(decoded)
            section_records.append(dict(entry, padding_bytes=padding,
                                        decoded_sha256=hashlib.sha256(decoded).hexdigest()))
            category = entry['category']; local = []
            # Split verified local tables to measure cross-scene sharing. The
            # original local indices are retained in each scene's resource map.
            if section in (3, 4, 5, 7):
                parts = offset_entries(decoded)
            elif section == 0:
                parts = sample_entries(decoded)
            elif section == 1:
                parts = [(0, b) for b in extract_bricks(decoded)]
            else:
                parts = [(0, decoded)]
            for index, (offset, payload) in enumerate(parts):
                rid = f'ps1/scene/{scene_id:03}/{category}/{index}'
                local.append(add(rid, category, payload, scene_id,
                                 section=section, local_index=index,
                                 source_decoded_offset=offset))
            if parts[0][0]:
                roots.append(add(f'ps1/scene/{scene_id:03}/{category}/index',
                                 'resource_index', decoded[:parts[0][0]], scene_id))
            local_maps[category] = local
            roots.extend(local)
        details = analyze_sections(section_data)
        # Actor zero is the hero slot in the static loader; retain a distinct
        # priority only when the scene parser has validated its local references.
        for category, indices in details.get('hero_resources', {}).items():
            for index in indices:
                ids = local_maps.get(category, [])
                if 0 <= index < len(ids):
                    by_id[ids[index]]['priority_group'] = 'twinsen'
        edges = []
        def edge(source, target, reason):
            edges.append({'from': source, 'to': target, 'relationship': reason})
        for entity in details['entities']:
            source = local_maps['entities'][entity['index']]
            for index in sorted(set(entity['model_mapping'].values())):
                edge(source, local_maps['models'][index], 'entity_model_alternative')
            for index in sorted(set(entity['animation_mapping'].values())):
                edge(source, local_maps['animations'][index], 'entity_animation_alternative')
        # Edges are scene scoped: identical local-index bytes can resolve to
        # different assets in different scenes. Never union them globally.
        for index, library in enumerate(offset_entries(section_data[5])):
            body = library[1]
            for brick in sorted({struct.unpack_from('<H',body,p)[0] for p in range(6,len(body),4)} - {0}):
                edge(local_maps['brick_library'][index],local_maps['brick_textures'][brick-1], 'library_brick')
        for index in details['collision']['library_indices']:
            if 0 <= index < len(local_maps['brick_library']):
                edge(local_maps['grids'][0],local_maps['brick_library'][index], 'grid_library')
        for actor in details['scene']['actor_records']:
            index = actor['entity_index']
            if not actor['flags'] & 0x400 and 0 <= index < len(local_maps['entities']):
                edge(local_maps['scene'][0],local_maps['entities'][index], 'actor_entity')
        scenes.append({'id': scene_id, 'resources': list(dict.fromkeys(roots)),
                       'dependency_edges': edges, 'local_resource_map': local_maps,
                       'sections': section_records, 'analysis': details,
                       'dependency_coverage': 'complete static section closure; script-selected dynamic IDs require validation'})
    global_maps = {}
    for name in ('GAME.HQR', 'TEXT.HQR', 'HOLOMAP.HQR', 'BUMPER.HQR', 'CREDITS.HQR',
                 'DE_VOICE/DE_VAX.IDX', 'EN_VOICE/EN_VAX.IDX', 'FR_VOICE/FR_VAX.IDX'):
        global_maps[name] = []
        data = game if name == 'GAME.HQR' else get(name)
        for e, decoded in hqr_payloads(data):
            index = e['index']
            if name == 'GAME.HQR' and index == 10:
                category = 'scene_directory'
            elif name == 'GAME.HQR' and index == 9:
                category = 'inventory'  # corroborated by the retail inventory loader
            elif name == 'TEXT.HQR':
                category = 'dialogue'
            elif name in ('BUMPER.HQR','CREDITS.HQR'):
                category = 'presentation'
            elif name.endswith('.IDX'):
                category = 'audio_index'
            else:
                category = 'global'
            if category == 'inventory':
                # Retail GAME[9] contains a second mode-2 envelope, then a
                # local offset table of 3DP bodies. Validate both layers.
                nested, consumed = decode_lz(decoded[4:],u32(decoded),2,return_consumed=True)
                parts=offset_entries(nested)
                if any(body[:4]!=b'3DP!'for _,body in parts):
                    raise ValueError('inventory local entry is not a retail 3DP body')
                ids=[add(f'ps1/{name}/{index}/body/{i}', 'inventory', body,
                         archive=name, local_index=index, inventory_index=i)
                     for i,(_,body)in enumerate(parts)]
                ids.append(add(f'ps1/{name}/{index}/index','resource_index',nested[:parts[0][0]],
                               archive=name,local_index=index))
            else:
                ids=[add(f'ps1/{name}/{index}', category, decoded, archive=name, local_index=index,
                         original_stored_bytes=e['stored_payload_bytes'])]
            global_maps[name].append({'index':index,'resources':ids})
    return {'schema': 1, 'source': 'retail PS1 SLES-00698', 'executable': executable,
            'blk_sha256': hashlib.sha256(block).hexdigest(), 'blk_bytes': len(block),
            'directory': {'archive': 'GAME.HQR', 'entry': 10, 'bytes': len(game_parts[10]),
                          'scene_count': len(scenes), 'sections_per_scene': 9,
                          'final_padding_bytes': len(block) - (directory[-1]['offset'] + directory[-1]['stored_bytes'])},
            'resources': resources, 'scenes': scenes, 'global_resource_map':global_maps,
            'unknowns': ['target engine linked code/constants size',
                         'converted rendering representation and target decoder speed',
                         'reachable script-selected dependencies and runtime states',
                         'all original scene names and most semantic global resource IDs']}, payloads
