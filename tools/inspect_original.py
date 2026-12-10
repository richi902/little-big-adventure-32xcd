#!/usr/bin/env python3
"""Read-only CUE/raw ISO9660 and HQR metadata inventory. No asset extraction.

Scope: separate-file MODE2/2352 or MODE1/2352 data track at INDEX 01 00:00:00;
ordinary ISO9660 directories; HQR primary entries. Not a general disc validator.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct

SECTOR = 2352
LOGICAL = 2048
MAX_ENTRY = 64 * 1024 * 1024


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def u32(data, offset=0):
    return struct.unpack_from('<I', data, offset)[0]


def decode_lz(payload, size, mode, *, padding_limit=0, return_consumed=False):
    """HQR flag bits LSB first: literal=1, 12-bit backwards distance=0."""
    if not 0 <= size <= MAX_ENTRY:
        raise ValueError('HQR output exceeds inventory limit')
    if mode == 0:
        if len(payload) != size:
            raise ValueError('uncompressed HQR size mismatch')
        return (payload, len(payload)) if return_consumed else payload
    if mode not in (1, 2):
        raise ValueError(f'unsupported HQR compression mode {mode}')
    out = bytearray()
    pos = 0
    while len(out) < size:
        if pos >= len(payload):
            raise ValueError('truncated HQR flags')
        flags = payload[pos]
        pos += 1
        for bit in range(8):
            if len(out) == size:
                break
            if flags & (1 << bit):
                if pos >= len(payload):
                    raise ValueError('truncated HQR literal')
                out.append(payload[pos])
                pos += 1
            else:
                if pos + 2 > len(payload):
                    raise ValueError('truncated HQR backreference')
                word = int.from_bytes(payload[pos:pos + 2], 'little')
                pos += 2
                distance = (word >> 4) + 1
                count = (word & 15) + mode + 1
                if distance > len(out) or len(out) + count > size:
                    raise ValueError('invalid HQR backreference')
                for _ in range(count):
                    out.append(out[-distance])
    if not 0 <= len(payload) - pos <= padding_limit:
        raise ValueError('unused compressed HQR bytes')
    return (bytes(out), pos) if return_consumed else bytes(out)


def hqr_inventory(data):
    if len(data) < 4:
        raise ValueError('short HQR')
    table_size = u32(data)
    if table_size < 4 or table_size > len(data):
        raise ValueError('invalid HQR offset table')
    offsets = struct.unpack_from(f'<{table_size // 4}I', data)
    entries = []
    terminal_sentinel = bool(offsets and offsets[-1] == len(data))
    resource_offsets = offsets[:-1] if terminal_sentinel else offsets
    for index, offset in enumerate(resource_offsets):
        if not offset:
            entries.append({'index': index, 'empty': True})
            continue
        if offset < table_size or offset + 10 > len(data):
            raise ValueError('HQR entry outside file')
        size, packed, mode = struct.unpack_from('<IIH', data, offset)
        end = offset + 10 + packed
        if end > len(data):
            raise ValueError('HQR payload outside file')
        following = min((o for o in offsets if o > offset), default=len(data))
        if end > following:
            raise ValueError('overlapping HQR entries')
        decoded = decode_lz(data[offset + 10:end], size, mode)
        entries.append({'index': index, 'offset': offset, 'stored_payload_bytes': packed,
                        'decoded_bytes': size, 'mode': mode,
                        'decoded_sha256': hashlib.sha256(decoded).hexdigest(),
                        'bytes_after_primary_before_next_offset': following - end})
    active = [e for e in entries if not e.get('empty')]
    return {'table_bytes': table_size, 'table_padding_bytes': table_size % 4,
            'terminal_eof_sentinel': terminal_sentinel, 'entry_count': len(entries),
            'stored_payload_bytes': sum(e['stored_payload_bytes'] for e in active),
            'decoded_bytes': sum(e['decoded_bytes'] for e in active),
            'maximum_decoded_entry_bytes': max((e['decoded_bytes'] for e in active), default=0),
            'compression_modes': dict(sorted(Counter(str(e['mode']) for e in active).items())),
            'entries': entries,
            'coverage': 'primary indexed entries; gaps may contain hidden entries or padding'}


def text_structure(data, hqr):
    """Check DOS-style LBA1 text ID/offset pairs without emitting dialogue."""
    entries = hqr['entries']
    if len(entries) % 28:
        raise ValueError('not a multiple of 14 LBA1 text-bank pairs')
    banks = []
    for first in range(0, len(entries), 2):
        parts = []
        for entry in entries[first:first + 2]:
            if entry.get('empty'):
                raise ValueError('missing text-bank entry')
            start = entry['offset'] + 10
            parts.append(decode_lz(data[start:start + entry['stored_payload_bytes']],
                                   entry['decoded_bytes'], entry['mode']))
        ids, text = parts
        count = len(ids) // 2
        if len(ids) % 2 or len(text) < (count + 1) * 2:
            raise ValueError('invalid text ID/offset table lengths')
        offsets = struct.unpack_from(f'<{count + 1}H', text)
        if list(offsets) != sorted(offsets) or offsets[-1] > len(text) or offsets[0] < (count + 1) * 2:
            raise ValueError('text offset outside bank or nonmonotonic')
        banks.append({'first_hqr_index': first, 'text_id_count': count,
                      'id_and_text_decoded_bytes': len(ids) + len(text)})
    return {'group_count': len(entries) // 28, 'banks_per_group': 14,
            'validated_pairs': len(banks), 'banks': banks,
            'limitation': 'validates structure; language ordering and gameplay text IDs need semantic confirmation'}


def cue_tracks(path):
    tracks = []
    current_file = None
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        match = re.fullmatch(r'FILE "([^"]+)" BINARY', line, re.I)
        if match:
            current_file = match[1]
            # Never follow user-supplied CUE paths outside its directory.
            if Path(current_file).name != current_file or '\\' in current_file:
                raise ValueError('CUE file must be a sibling basename')
        elif match := re.fullmatch(r'TRACK (\d+) (\S+)', line, re.I):
            if current_file is None:
                raise ValueError('TRACK without FILE')
            tracks.append({'number': int(match[1]), 'mode': match[2].upper(),
                           'file': current_file, 'indexes': {}})
        elif match := re.fullmatch(r'INDEX (\d+) (\d+):(\d+):(\d+)', line, re.I):
            if not tracks:
                raise ValueError('INDEX without TRACK')
            idx, minute, second, frame = map(int, match.groups())
            if second >= 60 or frame >= 75:
                raise ValueError('invalid CUE time')
            tracks[-1]['indexes'][str(idx)] = (minute * 60 + second) * 75 + frame
        elif line and not line.upper().startswith(('REM ', 'FLAGS ')):
            raise ValueError(f'unsupported CUE directive: {line}')
    if not tracks or len({t['file'] for t in tracks}) != len(tracks):
        raise ValueError('inventory requires one separate file per track')
    if len({t['number'] for t in tracks}) != len(tracks):
        raise ValueError('duplicate CUE track number')
    for track in tracks:
        image = Path(path).parent / track['file']
        if image.is_symlink() or not image.is_file():
            raise ValueError('CUE image must be a regular sibling file')
        size = image.stat().st_size
        if size % SECTOR or not size:
            raise ValueError('raw track is not a whole number of sectors')
        if '1' not in track['indexes'] or any(i >= size // SECTOR for i in track['indexes'].values()):
            raise ValueError('CUE index outside track')
        track.update(bytes=size, sectors=size // SECTOR, sha256=digest(image))
    return tracks


class RawISO:
    def __init__(self, path):
        self.path = Path(path)
        self.stream = self.path.open('rb')
        self.sectors = self.path.stat().st_size // SECTOR

    def close(self):
        self.stream.close()

    def read(self, lba, size):
        if lba < 0 or size < 0 or size > MAX_ENTRY or lba + (size + LOGICAL - 1) // LOGICAL > self.sectors:
            raise ValueError('logical extent outside data track or inventory limit')
        result = bytearray()
        for block in range((size + LOGICAL - 1) // LOGICAL):
            self.stream.seek((lba + block) * SECTOR)
            raw = self.stream.read(SECTOR)
            if len(raw) != SECTOR or raw[:12] != b'\x00' + b'\xff' * 10 + b'\x00':
                raise ValueError('invalid raw sector sync')
            if raw[15] == 1:
                result.extend(raw[16:2064])
            elif raw[15] == 2:
                if raw[16:20] != raw[20:24]:
                    raise ValueError('XA subheader copies differ')
                if raw[18] & 0x20:
                    raise ValueError('Form 2 media needs sector-aware decoding')
                result.extend(raw[24:2072])
            else:
                raise ValueError('unsupported raw sector mode')
        return bytes(result[:size])

    def inventory(self):
        pvd = self.read(16, LOGICAL)
        if pvd[:7] != b'\x01CD001\x01' or int.from_bytes(pvd[128:130], 'little') != LOGICAL:
            raise ValueError('not a supported ISO9660 primary volume')
        files = []
        seen = set()

        def walk(record, prefix='', depth=0):
            if depth > 16:
                raise ValueError('ISO directory depth limit')
            lba, size = u32(record, 2), u32(record, 10)
            if (lba, size) in seen:
                raise ValueError('cyclic or aliased ISO directory')
            seen.add((lba, size))
            data = self.read(lba, size)
            pos = 0
            while pos < len(data):
                length = data[pos]
                if not length:
                    pos = (pos // LOGICAL + 1) * LOGICAL
                    continue
                if length < 34 or pos + length > len(data) or pos % LOGICAL + length > LOGICAL:
                    raise ValueError('invalid ISO directory record')
                entry = data[pos:pos + length]
                pos += length
                if entry[32] + 33 > length:
                    raise ValueError('invalid ISO name length')
                name = entry[33:33 + entry[32]].decode('ascii')
                if name in ('\x00', '\x01'):
                    continue
                name = name.removesuffix(';1')
                if name in ('.', '..') or '/' in name or '\\' in name:
                    raise ValueError('invalid ISO filename')
                if entry[25] & 0x80:
                    raise ValueError('multi-extent ISO file unsupported')
                location, count = u32(entry, 2), u32(entry, 10)
                if location != int.from_bytes(entry[6:10], 'big') or count != int.from_bytes(entry[14:18], 'big'):
                    raise ValueError('ISO endian copies differ')
                filename = prefix + name
                if entry[25] & 2:
                    walk(entry, filename + '/', depth + 1)
                    continue
                item = {'path': filename, 'lba': location, 'iso_logical_bytes': count}
                try:
                    content = self.read(location, count)
                    item['logical_sha256'] = hashlib.sha256(content).hexdigest()
                    item['read_status'] = 'Form 1 logical bytes read'
                    if name.endswith(('.HQR', '.IDX')):
                        item['hqr'] = hqr_inventory(content)
                    if name == 'TEXT.HQR':
                        item['lba1_text_structure'] = text_structure(content, item['hqr'])
                    if name == 'SYSTEM.CNF':
                        # Only report boot identity, not executable or other payloads.
                        boot = re.search(rb'BOOT\s*=\s*([^\r\n]+)', content)
                        item['boot_path'] = boot[1].decode('ascii') if boot else None
                    if name == 'SCENES.BLK':
                        item['leading_sample_pack'] = leading_samples(content)
                except ValueError as exc:
                    item['read_status'] = str(exc)
                files.append(item)
        walk(pvd[156:156 + pvd[156]])
        return {'system_id': pvd[8:40].decode('ascii').strip(),
                'volume_id': pvd[40:72].decode('ascii').strip(' \0'),
                'volume_space_sectors': u32(pvd, 80),
                'creation_timestamp_raw': pvd[813:830].hex(),
                'files': sorted(files, key=lambda x: x['path'])}


def leading_samples(data):
    count = u32(data)
    if not 0 < count <= 4096 or (count + 1) * 4 > len(data):
        raise ValueError('invalid leading sample table')
    sizes = struct.unpack_from(f'<{count}I', data, 4)
    offset = (count + 1) * 4
    blocks = []
    for size in sizes:
        if size < 64 or offset + size > len(data) or data[offset + 1:offset + 4] != b'APp':
            raise ValueError('leading sample block signature/size mismatch')
        blocks.append({'offset': offset, 'stored_bytes': size,
                       'header_payload_bytes_le': u32(data, offset + 12)})
        offset += size
    return {'count': count, 'table_bytes': (count + 1) * 4,
            'stored_block_bytes': sum(sizes), 'unclassified_suffix_offset': offset,
            'unclassified_suffix_bytes': len(data) - offset, 'blocks': blocks,
            'interpretation': 'observed APp signatures at cumulative size boundaries; codec not decoded'}


def inspect(cue):
    cue = Path(cue)
    tracks = cue_tracks(cue)
    cursor = 0
    for item in tracks:
        item['disc_index01_lba'] = cursor + item['indexes']['1']
        cursor += item['sectors']
    data_tracks = [t for t in tracks if t['mode'].startswith('MODE')]
    if len(data_tracks) != 1 or data_tracks[0]['mode'] not in ('MODE2/2352', 'MODE1/2352'):
        raise ValueError('requires exactly one MODE1/2352 or MODE2/2352 track')
    track = data_tracks[0]
    if track['indexes']['1'] != 0:
        raise ValueError('data INDEX 01 must start at file sector zero')
    image = RawISO(cue.parent / track['file'])
    try:
        iso = image.inventory()
    finally:
        image.close()
    for item in iso['files']:
        for audio in tracks:
            if (audio['mode'] == 'AUDIO' and audio['disc_index01_lba'] == item['lba']
                    and item['iso_logical_bytes'] == (audio['sectors'] - audio['indexes']['1']) * LOGICAL):
                item['audio_track_match'] = audio['number']
                item['interpretation'] = 'ISO extent matches CDDA program sectors; not an extracted RIFF WAV'
    return {'schema': 1, 'cue': cue.name, 'cue_sha256': digest(cue), 'tracks': tracks,
            'iso9660': iso, 'limitations': [
                'No EDC/ECC, subchannel, pressing revision or authenticity validation.',
                'Form 2 media and ISO pseudo-files outside data track not decoded.',
                'HQR decoded hashes validate decoder consistency, not game semantics.',
                'This inspector only checks leading BLK samples; use phase0b.py for recovered scene sections. No DOS corpus compared.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cue', type=Path, nargs='?', default=Path('original'),
                        help='CUE path or directory containing exactly one CUE (default: original/)')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.cue.is_dir():
            candidates = sorted(p for p in args.cue.iterdir() if p.suffix.lower() == '.cue')
            if len(candidates) != 1:
                raise ValueError('input directory must contain exactly one CUE')
            args.cue = candidates[0]
        if args.output.resolve().is_relative_to(args.cue.parent.resolve()):
            raise ValueError('output must be outside the original input directory')
        report = inspect(args.cue)
    except (ValueError, OSError, UnicodeError, struct.error) as exc:
        parser.exit(1, f'inventory failed: {exc}\n')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(f"Inventoried {len(report['tracks'])} tracks and {len(report['iso9660']['files'])} files -> {args.output}")


if __name__ == '__main__':
    main()
