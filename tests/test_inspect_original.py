"""Synthetic format fixtures only: no game or BIOS bytes."""
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('inspect_original', Path(__file__).parents[1] / 'tools/inspect_original.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def archive(payload=b'ABC', decoded=3, mode=0, padding=b''):
    offset = 8 + len(padding)
    entry = struct.pack('<IIH', decoded, len(payload), mode) + payload
    return struct.pack('<II', offset, offset + len(entry)) + padding + entry


def sector(data=b'', mode=2, form2=False):
    out = bytearray(2352)
    out[:12] = b'\x00' + b'\xff' * 10 + b'\x00'
    out[15] = mode
    if mode == 2:
        out[18] = out[22] = 0x20 if form2 else 0x08
    start = 24 if mode == 2 else 16
    out[start:start + len(data)] = data
    return out


def record(lba, size, name, directory=False):
    name = name if isinstance(name, bytes) else name.encode('ascii')
    out = bytearray(33 + len(name) + (len(name) % 2 == 0))
    out[0] = len(out)
    struct.pack_into('<I', out, 2, lba)
    struct.pack_into('>I', out, 6, lba)
    struct.pack_into('<I', out, 10, size)
    struct.pack_into('>I', out, 14, size)
    out[25] = 2 if directory else 0
    out[32] = len(name)
    out[33:33 + len(name)] = name
    return out


class HQRTests(unittest.TestCase):
    def test_literal_and_eof_sentinel(self):
        report = mod.hqr_inventory(archive())
        self.assertEqual(report['entry_count'], 1)
        self.assertTrue(report['terminal_eof_sentinel'])
        self.assertEqual(report['decoded_bytes'], 3)

    def test_two_byte_table_padding(self):
        report = mod.hqr_inventory(archive(padding=b'\0\0'))
        self.assertEqual(report['table_padding_bytes'], 2)
        self.assertEqual(report['entries'][0]['offset'], 10)

    def test_without_sentinel(self):
        data = struct.pack('<I', 4) + struct.pack('<IIH', 3, 3, 0) + b'ABC'
        self.assertEqual(mod.hqr_inventory(data)['entry_count'], 1)

    def test_lsb_flags(self):
        self.assertEqual(mod.decode_lz(b'\x07ABC', 3, 1), b'ABC')

    def test_overlapping_backreference_modes(self):
        self.assertEqual(mod.decode_lz(b'\x01A\x01\x00', 4, 1), b'AAAA')
        self.assertEqual(mod.decode_lz(b'\x01A\x01\x00', 5, 2), b'AAAAA')

    def test_bad_streams(self):
        cases = [(b'', 1, 1), (b'\x01', 1, 1), (b'\0\0', 2, 1),
                 (b'\0\0\0', 2, 1), (b'\x01A\x0f\0', 2, 1),
                 (b'ABCx', 3, 0), (b'\x01Ax', 1, 1), (b'', 0, 7)]
        for payload, size, mode in cases:
            with self.subTest(payload=payload, size=size, mode=mode), self.assertRaises(ValueError):
                mod.decode_lz(payload, size, mode)

    def test_bounded_output(self):
        with self.assertRaises(ValueError):
            mod.decode_lz(b'', mod.MAX_ENTRY + 1, 1)

    def test_corrupt_archives(self):
        for data in (b'', struct.pack('<I', 99), archive()[:-1], struct.pack('<II', 8, 9) + b'0' * 20):
            with self.subTest(data=data), self.assertRaises(ValueError):
                mod.hqr_inventory(data)


class TextTests(unittest.TestCase):
    def test_pairs_and_corrupt_offsets(self):
        ids = struct.pack('<H', 42)
        text = struct.pack('<HH', 4, 6) + b'A\0'
        data = bytearray()
        entries = []
        for chunk in [ids, text] * 14:
            entries.append({'offset': len(data), 'stored_payload_bytes': len(chunk),
                            'decoded_bytes': len(chunk), 'mode': 0})
            data.extend(bytes(10) + chunk)
        report = mod.text_structure(data, {'entries': entries})
        self.assertEqual(report['validated_pairs'], 14)
        self.assertEqual(report['group_count'], 1)
        data[entries[1]['offset'] + 10] = 0
        with self.assertRaises(ValueError):
            mod.text_structure(data, {'entries': entries})

    def test_wrong_group_count(self):
        with self.assertRaises(ValueError):
            mod.text_structure(b'', {'entries': [{}]})


class DiscTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_cue_hashes_indexes(self):
        (self.root / 'one.bin').write_bytes(sector())
        cue = self.root / 'disc.cue'
        cue.write_text('FILE "one.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:00\n')
        tracks = mod.cue_tracks(cue)
        self.assertEqual(tracks[0]['sectors'], 1)
        self.assertEqual(len(tracks[0]['sha256']), 64)

    def test_cue_rejects_escape_and_malformed(self):
        cue = self.root / 'disc.cue'
        for text in ('FILE "../escape.bin" BINARY', 'TRACK 01 AUDIO',
                     'FILE "a.bin" BINARY\nTRACK 01 AUDIO\nINDEX 01 00:60:00', 'PREGAP 00:02:00'):
            cue.write_text(text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                mod.cue_tracks(cue)

    def test_raw_modes_form2_and_bounds(self):
        image = self.root / 'raw.bin'
        image.write_bytes(sector(b'A') + sector(b'B', mode=1) + sector(form2=True))
        raw = mod.RawISO(image)
        try:
            self.assertEqual(raw.read(0, 1), b'A')
            self.assertEqual(raw.read(1, 1), b'B')
            for lba, size in ((2, 1), (3, 1), (-1, 1), (0, mod.MAX_ENTRY + 1)):
                with self.subTest(lba=lba, size=size), self.assertRaises(ValueError):
                    raw.read(lba, size)
        finally:
            raw.close()

    def test_iso_inventory_and_external_audio_extent(self):
        pvd = bytearray(2048)
        pvd[:7] = b'\x01CD001\x01'
        pvd[8:40] = b'TEST'.ljust(32)
        pvd[40:72] = b'SYNTHETIC'.ljust(32)
        struct.pack_into('<H', pvd, 128, 2048)
        root_record = record(20, 2048, b'\0', True)
        pvd[156:156 + len(root_record)] = root_record
        directory = record(21, 3, 'TEST.DAT;1') + record(172, 2048, 'AUDIO.WAV;1')
        blocks = [sector() for _ in range(22)]
        blocks[16] = sector(pvd)
        blocks[20] = sector(directory)
        blocks[21] = sector(b'ABC')
        image = self.root / 'raw.bin'
        image.write_bytes(b''.join(blocks))
        raw = mod.RawISO(image)
        try:
            inventory = raw.inventory()
        finally:
            raw.close()
        self.assertEqual(inventory['volume_id'], 'SYNTHETIC')
        by_name = {f['path']: f for f in inventory['files']}
        self.assertEqual(by_name['TEST.DAT']['logical_sha256'], mod.hashlib.sha256(b'ABC').hexdigest())
        self.assertIn('outside data track', by_name['AUDIO.WAV']['read_status'])
        (self.root / 'audio.bin').write_bytes(bytes(2352 * 151))
        cue = self.root / 'disc.cue'
        cue.write_text('FILE "raw.bin" BINARY\nTRACK 01 MODE2/2352\nINDEX 01 00:00:00\n'
                       'FILE "audio.bin" BINARY\nTRACK 02 AUDIO\nINDEX 00 00:00:00\nINDEX 01 00:02:00\n')
        report = mod.inspect(cue)
        audio = next(f for f in report['iso9660']['files'] if f['path'] == 'AUDIO.WAV')
        self.assertEqual(audio['audio_track_match'], 2)

    def test_sample_table_and_suffix(self):
        block = bytearray(64)
        block[1:4] = b'APp'
        report = mod.leading_samples(struct.pack('<II', 1, len(block)) + block + b'unknown')
        self.assertEqual(report['count'], 1)
        self.assertEqual(report['unclassified_suffix_bytes'], 7)
        with self.assertRaises(ValueError):
            mod.leading_samples(struct.pack('<II', 1, 128) + block)


if __name__ == '__main__':
    unittest.main()
