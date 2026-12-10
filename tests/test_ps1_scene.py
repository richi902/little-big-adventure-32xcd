"""Synthetic retail-structure fixtures; no original game data."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.ps1_scene import (analyze_sections, brick_atlas, brick_libraries,
                             entity_definitions, extract_bricks, grids,
                             local_entries, scene_record)


def archive(parts):
    pos = 4*len(parts)
    offsets = []
    for p in parts:
        offsets.append(pos);pos += len(p)
    return struct.pack(f'<{len(parts)}I', *offsets)+b''.join(parts)


def atlas():
    # Two equal indexed images at different coordinates in a six-pixel page.
    descriptors = struct.pack('<H6B', 0, 0, 0, 3, 4, 2, 1)
    descriptors += struct.pack('<H6B', 0, 1, 1, 3, 4, 2, 1)
    return struct.pack('<H', 2)+descriptors+struct.pack('<3H', 0, 3, 2)+b'abxcab'


def grid(cell=1):
    payload = struct.pack('<4096H', *([4096]*4096))+bytes((0, 1))+struct.pack('<H', cell)
    return struct.pack('<HI', 0, len(payload))+payload


def definitions():
    return archive([b'\x01\x00\x03\x00\x00\x03\x00\x03\x00\x00\xffz'])


def scene():
    header = bytearray(44)
    struct.pack_into('<3H', header, 36, 1, 0, 0)
    actor = bytearray(44)
    struct.pack_into('<2H', actor, 40, 2, 3)
    data = bytes(header+actor)+b'abcde'
    data += bytes((-len(data))%4)
    return data+struct.pack('<I', 0)


class SceneTests(unittest.TestCase):
    def test_atlas_dedup_normalizes_placement(self):
        bricks = extract_bricks(atlas())
        self.assertEqual(bricks, [bytes((3,4,2,1))+b'ab']*2)
        ds, pages = brick_atlas(atlas())
        self.assertEqual(len(ds), 2)
        self.assertEqual(pages[0]['bytes'], 6)

    def test_atlas_bounds_and_trailing_bytes(self):
        for malformed in (atlas()[:-1], atlas()+b'x'):
            with self.assertRaises(ValueError):
                brick_atlas(malformed)
        data = bytearray(atlas())
        data[4] = 3  # u=3, width=2 crosses three-pixel page boundary
        with self.assertRaises(ValueError):
            brick_atlas(data)

    def test_local_directory_and_library_references(self):
        data = archive([b'a', b'bc'])
        self.assertEqual(local_entries(data), [b'a', b'bc'])
        with self.assertRaises(ValueError):
            local_entries(struct.pack('<2I', 8, 4))
        with self.assertRaises(ValueError):
            brick_libraries(archive([bytes((2,1,1,0))+bytes(4)]), 2)
        with self.assertRaises(ValueError):
            brick_libraries(archive([bytes((1,1,1,0))+struct.pack('<BBH', 0,0,3)]), 2)

    def test_grid_word_offsets_and_unresolved_references(self):
        result = grids(grid(), [1])
        self.assertEqual(result['grids'][0]['nonempty_cells'], 4096)
        self.assertEqual(result['grids'][0]['unique_columns'], 1)
        self.assertEqual(result['grids'][0]['unresolved_cell_references'], [])
        self.assertEqual(grids(grid(0x0201), [1])['grids'][0]['unresolved_cell_references'], [0x0201])
        with self.assertRaises(ValueError):
            grids(grid()[:-1], [1])
        data = bytearray(grid())
        struct.pack_into('<H', data, 6, 1) # offset overlaps directory
        with self.assertRaises(ValueError):
            grids(data, [1])

    def test_entity_alternatives_and_nonzero_alignment(self):
        e = entity_definitions(definitions(), 1, 1)
        self.assertEqual(e[0]['model_mapping'], {0:0})
        self.assertEqual(e[0]['animation_mapping'], {0:0})
        self.assertEqual(e[0]['alignment_bytes'], 1)
        bad = bytearray(definitions())
        struct.pack_into('<H', bad, 7, 1)
        with self.assertRaises(ValueError):
            entity_definitions(bad, 1, 1)

    def test_actor_script_lifetimes_and_relocation_boundary(self):
        e = entity_definitions(definitions(), 1, 1)
        s = scene_record(scene(), e)
        self.assertEqual(s['actors'], 1)
        self.assertEqual(s['scripts_offset'], 88)
        self.assertEqual(s['scripts_bytes'], 5)
        self.assertEqual(s['actor_records'][0]['life_script_offset'], 90)
        self.assertEqual(s['initial_model_indices'], [0])
        for bad in (scene()[:-1], scene()+b'x'):
            with self.assertRaises(ValueError):
                scene_record(bad, e)
        bad = bytearray(scene())
        struct.pack_into('<H', bad, 44+42, 500)
        with self.assertRaises(ValueError):
            scene_record(bad, e)

    def test_complete_static_dependency_analysis(self):
        library = archive([bytes((1,1,1,0))+struct.pack('<BBH', 0,0,1)])
        sections = [b'', atlas(), b'', archive([b'3DP!']), archive([b'keys']),
                    library, grid(), definitions(), scene()]
        result = analyze_sections(sections)
        self.assertEqual(result['hero_resources'], {'models':[0], 'animations':[0]})
        self.assertEqual(result['scene']['initial_animation_indices'], [0])
        self.assertTrue(result['unknowns'])
        with self.assertRaises(ValueError):
            analyze_sections(sections[:-1])


if __name__ == '__main__':
    unittest.main()
