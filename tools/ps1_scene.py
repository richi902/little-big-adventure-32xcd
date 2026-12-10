#!/usr/bin/env python3
"""Bounded parsers for recovered retail PS1 scene-local structures.

These are host measurements and static dependencies, not runtime equivalence.
The retail loader and resolvers at 0x8002a978, 0x800533e8 and 0x80053570
establish the SCX/FIX field interpretation for the supplied SLES-00698.
"""
from __future__ import annotations

import struct


def _need(data, off, count):
    if off < 0 or count < 0 or off + count > len(data):
        raise ValueError('scene structure outside section')


def _u16(data, off=0):
    _need(data, off, 2)
    return struct.unpack_from('<H', data, off)[0]


def _u32(data, off=0):
    _need(data, off, 4)
    return struct.unpack_from('<I', data, off)[0]


def local_entries(data):
    first = _u32(data)
    if first < 4 or first % 4 or first > len(data):
        raise ValueError('invalid local resource directory')
    offsets = struct.unpack_from(f'<{first // 4}I', data)
    if any(v < first or v > len(data) for v in offsets) or list(offsets) != sorted(offsets):
        raise ValueError('invalid local resource offsets')
    return [data[a:b] for a, b in zip(offsets, offsets[1:] + (len(data),))]


def brick_atlas(data):
    """Return descriptors and page locations; never emit pixels in metadata."""
    count = _u16(data)
    _need(data, 2, count * 8 + 2)
    descriptors = []
    for i in range(count):
        page, u, v, x, y, w, h = struct.unpack_from('<H6B', data, 2 + i * 8)
        descriptors.append(dict(page=page, u=u, v=v, x_offset=x, y_offset=y,
                                width=w, height=h))
    pos = 2 + count * 8
    page_count = _u16(data, pos) + 1
    pos += 2
    pages = []
    for _ in range(page_count):
        w, h = _u16(data, pos), _u16(data, pos+2)
        pos += 4
        _need(data, pos, w*h)
        pages.append(dict(width=w, height=h, offset=pos, bytes=w*h))
        pos += w*h
    if pos != len(data):
        raise ValueError('unaccounted brick atlas bytes')
    for d in descriptors:
        if d['page'] >= len(pages):
            raise ValueError('brick references missing texture page')
        p = pages[d['page']]
        if d['u']+d['width'] > p['width'] or d['v']+d['height'] > p['height']:
            raise ValueError('brick pixels outside atlas page')
    return descriptors, pages


def extract_bricks(data):
    """Normalize atlas bricks for dedup: x/y offsets, dimensions, indexed pixels.

    Atlas placement is deliberately omitted. The original source descriptors
    remain recoverable in the source section metadata and scene local indices.
    No resampling, palette reduction or proprietary payload output occurs here.
    """
    descriptors, pages = brick_atlas(data)
    out = []
    for d in descriptors:
        p = pages[d['page']]
        pixels = b''.join(data[p['offset']+(d['v']+row)*p['width']+d['u']:
                              p['offset']+(d['v']+row)*p['width']+d['u']+d['width']]
                          for row in range(d['height']))
        out.append(bytes((d['x_offset'], d['y_offset'], d['width'], d['height']))+pixels)
    return out


def brick_libraries(data, brick_count):
    entries = local_entries(data)
    counts = []
    references = set()
    collision_shapes = set()
    for entry in entries:
        _need(entry, 0, 4)
        x, y, z = entry[:3]
        count = x*y*z
        expected = 4+count*4
        if len(entry) != expected:
            raise ValueError('brick library dimensions/size mismatch')
        counts.append(count)
        for p in range(4, len(entry), 4):
            shape, collision, brick = struct.unpack_from('<BBH', entry, p)
            if brick > brick_count:
                raise ValueError('brick library references missing atlas brick')
            if brick:
                references.add(brick-1)
            collision_shapes.add(collision)
    return dict(count=len(entries), cell_counts=counts, cells=sum(counts),
                brick_indices=sorted(references), collision_values=sorted(collision_shapes))


def grids(data, library_counts):
    """Recover length-prefixed grids and indexed compact columns.

    Low cell byte selects a 1-based BLK; high byte selects its cell. Zero BLK
    means empty regardless of high byte. Retain all overlay grids separately.
    """
    overlays = _u16(data)
    pos = 2
    result = []
    all_libraries = set()
    for grid_id in range(overlays+1):
        length = _u32(data, pos)
        pos += 4
        _need(data, pos, length)
        payload = data[pos:pos+length]
        pos += length
        _need(payload, 0, 8192)
        offsets = struct.unpack_from('<4096H', payload)
        columns = {}
        nonempty = 0
        highest = 0
        refs = set()
        unresolved = set()
        for word_offset in offsets:
            offset = word_offset*2
            if offset < 8192:
                raise ValueError('grid column overlaps its directory')
            if offset not in columns:
                _need(payload, offset, 2)
                first, count = payload[offset:offset+2]
                if first+count > 25:
                    raise ValueError('grid column exceeds 25-cell height')
                _need(payload, offset+2, count*2)
                cells = struct.unpack_from(f'<{count}H', payload, offset+2)
                for cell in cells:
                    lib = cell & 255
                    if lib:
                        if lib > len(library_counts) or cell>>8 >= library_counts[lib-1]:
                            unresolved.add(cell)
                        refs.add(lib-1)
                columns[offset] = (first, count, cells)
            first, count, cells = columns[offset]
            highest = max(highest, first+count)
            nonempty += sum(bool(cell & 255) for cell in cells)
        result.append(dict(index=grid_id, bytes=length, unique_columns=len(columns),
                           nonempty_cells=nonempty, highest_column_extent=highest,
                           library_indices=sorted(refs),
                           unresolved_cell_references=sorted(unresolved)))
        all_libraries.update(refs)
    if pos != len(data):
        raise ValueError('unaccounted grid section bytes')
    return dict(overlays=overlays, grids=result, library_indices=sorted(all_libraries),
                dense_16bit_bytes=64*64*25*2,
                dense_8bit_collision_bytes=64*64*25,
                packed_4bit_collision_bytes=64*64*25//2)


def entity_definitions(data, model_count, animation_count):
    entries = local_entries(data)
    entities = []
    for index, entry in enumerate(entries):
        pos = 0
        body_refs, anim_refs = {}, {}
        kinds = set()
        while True:
            _need(entry, pos, 1)
            kind = entry[pos]
            if kind == 255:
                pos += 1
                # The retail local archive aligns entries; retain those bytes as
                # metadata rather than interpreting a second definition.
                if len(entry)-pos > 3:
                    raise ValueError('unexpected bytes after entity terminator')
                break
            _need(entry, pos, 3)
            generic, length = entry[pos+1:pos+3]
            total = length+2
            if total < 5:
                raise ValueError('short entity definition record')
            _need(entry, pos, total)
            resource = _u16(entry, pos+3)
            kinds.add(kind)
            if kind == 1:
                if resource >= model_count:
                    raise ValueError('entity references missing model')
                body_refs[generic] = resource
            elif kind == 3:
                # Resolver 0x800535f8 reads only the low byte, then skips a
                # second byte before optional animation action records.
                resource &= 255
                if resource >= animation_count:
                    raise ValueError('entity references missing animation')
                anim_refs[generic] = resource
            pos += total
        entities.append(dict(index=index, model_mapping=body_refs, animation_mapping=anim_refs,
                             record_kinds=sorted(kinds), alignment_bytes=len(entry)-pos))
    return entities


def scene_record(data, entities):
    _need(data, 0, 44)
    actors, zones, points = struct.unpack_from('<3H', data, 36)
    fixed_end = 44+actors*44+zones*24+points*8
    _need(data, 0, fixed_end)
    pos = fixed_end
    records = []
    used_models, used_animations = set(), set()
    sprite_actors = 0
    for i in range(actors):
        off = 44+i*44
        flags, entity = struct.unpack_from('<Hh', data, off)
        body, anim = data[off+4:off+6]
        track, life = struct.unpack_from('<2H', data, off+40)
        _need(data, pos, track+life)
        rec = dict(index=i, flags=flags, entity_index=entity,
                   generic_body=body, generic_animation=anim,
                   track_script_offset=pos, track_script_bytes=track,
                   life_script_offset=pos+track, life_script_bytes=life)
        if flags & 0x400:
            sprite_actors += 1
        elif entity >= 0:
            if entity >= len(entities):
                raise ValueError('actor references missing entity definition')
            e = entities[entity]
            model = e['model_mapping'].get(body)
            animation = e['animation_mapping'].get(anim)
            rec['initial_model_index'] = model
            rec['initial_animation_index'] = animation
            if model is not None:
                used_models.add(model)
            if animation is not None:
                used_animations.add(animation)
        records.append(rec)
        pos += track+life
    scripts_end = pos
    pos = (pos+3)//4*4
    _need(data, pos, 4)
    relocations = _u32(data, pos)
    if pos+4+relocations*8 != len(data):
        raise ValueError('SCX relocation table does not end at section boundary')
    # Relocation interpretation remains unknown: validating range/count does
    # not establish each opcode or runtime patch semantic.
    return dict(actors=actors, sprite_actors=sprite_actors, zones=zones,
                track_points=points, actor_records=records,
                scripts_offset=fixed_end, scripts_bytes=scripts_end-fixed_end,
                track_script_bytes=sum(r['track_script_bytes'] for r in records),
                life_script_bytes=sum(r['life_script_bytes'] for r in records),
                relocation_table_offset=pos, relocation_count=relocations,
                initial_model_indices=sorted(used_models),
                initial_animation_indices=sorted(used_animations))


def analyze_sections(sections):
    if len(sections) != 9:
        raise ValueError('expected nine retail scene sections')
    descriptors, pages = brick_atlas(sections[1])
    libraries = brick_libraries(sections[5], len(descriptors))
    grid_info = grids(sections[6], libraries['cell_counts'])
    models = local_entries(sections[3])
    for body in models:
        if body and body[:4] != b'3DP!':
            raise ValueError('local model lacks retail 3DP signature')
    animations = local_entries(sections[4])
    entities = entity_definitions(sections[7], len(models), len(animations))
    scene = scene_record(sections[8], entities)
    hero = dict(models=[], animations=[])
    if scene['actor_records']:
        slot = scene['actor_records'][0]
        if not slot['flags'] & 0x400 and slot['entity_index'] >= 0:
            # All alternatives of the initial hero entity; later behavior/FIX
            # switches are separately unknown until script semantics are traced.
            e = entities[slot['entity_index']]
            hero = dict(models=sorted(set(e['model_mapping'].values())),
                        animations=sorted(set(e['animation_mapping'].values())))
    return dict(bricks=dict(count=len(descriptors), pages=len(pages),
                            atlas_pixel_bytes=sum(p['bytes'] for p in pages),
                            normalized_pixel_bytes=sum(d['width']*d['height'] for d in descriptors)),
                brick_library=libraries, collision=grid_info,
                models=dict(count=len(models), bytes=sum(map(len, models)),
                            maximum_bytes=max(map(len, models), default=0)),
                animations=dict(count=len(animations), bytes=sum(map(len, animations)),
                                maximum_bytes=max(map(len, animations), default=0)),
                entities=entities, scene=scene, hero_resources=hero,
                all_entity_model_indices=sorted(set(v for e in entities for v in e['model_mapping'].values())),
                all_entity_animation_indices=sorted(set(v for e in entities for v in e['animation_mapping'].values())),
                unknowns=['full model polygon/material and animation key semantics',
                          'script opcode and relocation semantics; dynamic dependencies and simultaneous active states',
                          'sprite atlas internals and mutable scenery runtime behavior',
                          'actor zero identity/behavior changes require runtime corroboration',
                          '4-bit collision size is layout arithmetic and needs a validated value remapping'])
