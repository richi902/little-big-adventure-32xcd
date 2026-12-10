import hashlib
import struct
import unittest
from tools.inspect_original import decode_lz
from tools.ps1_resources import decode_section, scene_directory, offset_entries, sample_entries, executable_evidence


class RetailSectionTests(unittest.TestCase):
    def test_external_directory_two_aligned_groups(self):
        data=b''.join(struct.pack('<II',8,8) for _ in range(18))
        rows=scene_directory(data,8192)
        self.assertEqual(len(rows),18)
        self.assertEqual(rows[3]['offset'],2048)
        self.assertEqual(rows[9]['offset'],4096)
        self.assertEqual(rows[12]['offset'],6144)
        self.assertEqual(rows[-1]['offset'],6184)
        with self.assertRaises(ValueError):scene_directory(data,4096)
        with self.assertRaises(ValueError):scene_directory(data[:-1],8192)
        with self.assertRaises(ValueError):scene_directory(struct.pack('<II',0,1)*9,4096)

    def test_scene_lz_padding_bound_is_not_silently_hqr_padding(self):
        encoded=b'\x01A\x0f\x00' # one literal, distance1 length18
        self.assertEqual(decode_section(encoded+b'\x00'*3,19),(b'A'*19,3))
        with self.assertRaises(ValueError):decode_section(encoded+b'\x00'*4,19)
        with self.assertRaises(ValueError):decode_lz(encoded+b'\x00',19,2)
        with self.assertRaises(ValueError):decode_section(b'\x00\x00\x00',19)

    def test_local_offset_tables_and_aliases(self):
        data=struct.pack('<3I',12,16,16)+b'abcd'+b'ef'
        self.assertEqual(offset_entries(data),[(12,b'abcd'),(16,b''),(16,b'ef')])
        for data in (b'\x00'*4,struct.pack('<2I',8,7),struct.pack('<I',100)):
            with self.assertRaises(ValueError):offset_entries(data)

    def test_sample_zero_slots_preserve_indices(self):
        block=b'VAPp'+b'\x00'*44
        data=struct.pack('<4I',3,48,0,48)+block+block
        entries=sample_entries(data)
        self.assertEqual([len(x[1]) for x in entries],[48,0,48])
        with self.assertRaises(ValueError):sample_entries(data[:-1])
        with self.assertRaises(ValueError):sample_entries(data+b'x')

    def test_executable_revision_signature_is_required(self):
        fake=bytearray(4096);fake[:8]=b'PS-X EXE'
        struct.pack_into('<4I',fake,0x10,0x80010000,0,0x80010000,2048)
        e=executable_evidence(bytes(fake))
        self.assertFalse(e['known_loader_signature_matches'])
        self.assertIsNone(e['static_facts'])
        with self.assertRaises(ValueError):executable_evidence(b'no')

if __name__=='__main__':unittest.main()
