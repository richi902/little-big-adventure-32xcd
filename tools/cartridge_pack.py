#!/usr/bin/env python3
"""Deterministic bounded cartridge layout simulator; no target ROM boot code.

Input sizes/hashes are measurements from a corpus or explicitly marked
estimates. zlib sizes are a host comparison, not SH-2 decoder benchmarks.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

KIB = 1024
PRIORITY = {'engine': 0, 'twinsen': 1, 'models': 2, 'frequent_bricks': 3, 'brick_textures': 9,
            'global': 4, 'inventory': 5, 'dialogue': 6, 'animations': 7,
            'resource_index': 8, 'entities': 8, 'scene_directory': 8,
            'brick_library': 9, 'grids': 10, 'scene': 11, 'sprites': 12, 'samples': 13,
            'presentation': 14, 'audio_index': 15}
HEADER_BYTES = 64
ENTRY_BYTES = 64
ALIGNMENT = 16


def align(n):
    return (n + ALIGNMENT - 1) // ALIGNMENT * ALIGNMENT


def validate_resource(resource):
    if not isinstance(resource, dict):
        raise ValueError('resource must be a mapping')
    if not isinstance(resource.get('category'),str) or not resource['category']:
        raise ValueError('resource needs a category')
    if not isinstance(resource.get('id'), str) or not resource['id']:
        raise ValueError('resource needs a nonempty ID')
    for key in ('decoded_bytes', 'compressed_bytes'):
        value = resource.get(key)
        if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
            raise ValueError(f'{key} must be a nonnegative byte count or null')
    sha = resource.get('sha256')
    if sha is not None and (not isinstance(sha,str) or len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha)):
        raise ValueError('invalid SHA-256')


def pack(resources, capacity_bytes, mode='mixed', engine_reserve_bytes=256*KIB,
         future_reserve_bytes=512*KIB, deduplicate=True):
    """Priority greedy layout, with actual alignment/index costs and hard caps.

    This is a reproducible policy comparison, not an optimal knapsack claim.
    Raw brick/model data can be accessed without full decoded RAM residency;
    compressed entries need a bounded target decoder/cache before use.
    """
    if mode not in ('direct', 'compressed', 'mixed'):
        raise ValueError('unknown storage policy')
    if capacity_bytes not in (2*1024*KIB, 3*1024*KIB, 4*1024*KIB):
        raise ValueError('cartridge capacity must be 2, 3 or 4 MiB')
    if any(type(n)is not int for n in (capacity_bytes,engine_reserve_bytes,future_reserve_bytes)):
        raise ValueError('cartridge capacity and reserves must be integer bytes')
    if engine_reserve_bytes < 0 or future_reserve_bytes < 512*KIB:
        raise ValueError('nonnegative engine reserve and at least 512 KiB future reserve required')
    ids, content_sizes = set(), {}
    groups, unknown = {}, []
    for r in resources:
        validate_resource(r)
        if r['id'] in ids:
            raise ValueError('duplicate logical resource ID')
        ids.add(r['id'])
        raw, compressed = r.get('decoded_bytes'), r.get('compressed_bytes')
        sha=r.get('sha256')
        if sha is not None and raw is not None:
            if sha in content_sizes and content_sizes[sha]!=raw:
                raise ValueError('same SHA-256 has inconsistent decoded sizes')
            content_sizes[sha]=raw
        direct = mode == 'direct' or (mode == 'mixed' and r.get('category') in ('models', 'brick_textures'))
        codec = 'raw' if direct else 'zlib'
        size = raw if direct else compressed
        # Never inflate tiny/incompressible entries merely to call them compressed.
        if raw is not None and size is not None and size >= raw:
            size, codec = raw, 'raw'
        if size is None or raw is None or r.get('sha256') is None:
            unknown.append(r['id']); continue
        key = (r['sha256'], raw, codec) if deduplicate else (r['id'],)
        if key not in groups:
            groups[key] = {'ids': [], 'sha256': r['sha256'], 'decoded_bytes': raw,
                           'stored_bytes': size, 'codec': codec, 'categories': set(),
                           'scene_ids': set(), 'priority': 999, 'occurrences': 0}
        g = groups[key]
        if g['stored_bytes'] != size:
            raise ValueError('same content/codec has inconsistent sizes')
        g['ids'].append(r['id']); g['categories'].add(r['category'])
        g['scene_ids'].update(r.get('scene_ids', []))
        g['occurrences'] += r.get('logical_occurrences', 1)
        group = r.get('priority_group', r['category'])
        if r['category'] == 'brick_textures' and len(r.get('scene_ids', [])) >= 8:
            group = 'frequent_bricks'
        g['priority'] = min(g['priority'], PRIORITY.get(group, 999))
    budget = capacity_bytes - future_reserve_bytes
    base = align(HEADER_BYTES + engine_reserve_bytes)
    if base > budget:
        raise ValueError('engine/header exceeds cartridge used budget')
    selected, rejected = [], []
    used, selected_ids = base, 0
    # Favor scene reuse, then saved reload bytes per ROM byte within a priority.
    ordered = sorted(groups.values(), key=lambda g: (g['priority'], -len(g['scene_ids']),
                     -(g['decoded_bytes'] * max(1,len(g['scene_ids'])) / max(1,g['stored_bytes'])),
                     min(g['ids'])))
    for g in ordered:
        aliases = len(g['ids'])
        cost = align(g['stored_bytes']) + aliases * ENTRY_BYTES
        g = dict(g, categories=sorted(g['categories']), scene_ids=sorted(g['scene_ids']))
        if used + cost <= budget:
            selected.append(g); used += cost; selected_ids += aliases
        else:
            rejected.append(g)
    # Directory lives before all payloads; include one mapping per selected ID.
    cursor = align(HEADER_BYTES + engine_reserve_bytes + selected_ids*ENTRY_BYTES)
    for g in selected:
        g['offset'] = cursor
        cursor += align(g['stored_bytes'])
    if cursor != used:
        raise AssertionError('layout accounting mismatch')
    by_category = defaultdict(lambda: Counter())
    for g in selected:
        # Cross-category identical payload is charged once to its first category.
        c = sorted(g['categories'],key=lambda c:PRIORITY.get(c,999))[0]
        by_category[c]['physical_payload_bytes'] += align(g['stored_bytes'])
        by_category[c]['unique_payloads'] += 1
        by_category[c]['logical_ids'] += len(g['ids'])
    return {'capacity_bytes': capacity_bytes, 'used_budget_bytes': budget,
            'future_reserve_bytes': future_reserve_bytes, 'mode': mode,
            'engine_reserve_bytes': engine_reserve_bytes, 'engine_evidence': 'estimate; no linked target engine',
            'header_bytes': HEADER_BYTES, 'directory_bytes': selected_ids*ENTRY_BYTES,
            'used_bytes': cursor, 'free_within_budget_bytes': budget-cursor,
            'unallocated_physical_bytes': capacity_bytes-cursor,
            'deduplicate': deduplicate, 'selected_payloads': len(selected),
            'selected_logical_ids': selected_ids, 'rejected_payloads': len(rejected),
            'unknown_ids': unknown, 'category_totals': dict(by_category),
            'selected': selected, 'rejected_ids': sorted(i for g in rejected for i in g['ids']),
            'gate': 'unknown' if unknown else 'layout_fits_selected_subset',
            'limitations': ['Greedy priority policy; not globally optimal.',
                            'Engine is a reserved estimate; no bootable target image.',
                            'Selection is optional ROM acceleration; all scene dependencies remain on CD.',
                            'Compression throughput and ROM contention unmeasured.']}


def compare(inventory):
    results = []
    for mib in (2, 3, 4):
        for mode in ('direct', 'compressed', 'mixed'):
            results.append(pack(inventory['resources'], mib*1024*KIB, mode))
    return {'schema': 1, 'policies': results,
            'deduplication_basis': 'SHA-256 of decoded bytes plus representation, not filenames',
            'priority_order': PRIORITY, 'frequent_brick_minimum_scenes': 8}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inventory', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    try:
        report = compare(json.loads(args.inventory.read_text()))
    except (ValueError, KeyError, OSError, TypeError) as e:
        p.exit(1, f'packing failed: {e}\n')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    print(f'Compared nine cartridge layouts -> {args.output}')

if __name__ == '__main__':
    main()
