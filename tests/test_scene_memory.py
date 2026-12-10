"""Synthetic pack corruption and resource-lifetime checks; no game data needed."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from scene_memory import HEADER, MAGIC, build_pack, dependency_closure, read_pack, simulate


def change_directory(pack, update):
    magic, directory_size, _, _ = HEADER.unpack_from(pack)
    directory = json.loads(pack[HEADER.size:HEADER.size + directory_size])
    update(directory)
    encoded = json.dumps(directory, sort_keys=True, separators=(',', ':')).encode()
    payload = pack[HEADER.size + directory_size:]
    return HEADER.pack(magic, len(encoded), len(payload), hashlib.sha256(encoded).digest()) + encoded + payload


class PackTests(unittest.TestCase):
    def test_self_contained_closure_dedup_and_determinism(self):
        data = {'a': b'hero', 'b': b'hero', 'c': b'bricks', 'unused': b'not selected'}
        deps = {'a': ['b', 'c'], 'c': ['a']}
        pack = build_pack(data, deps, ['a'])
        self.assertEqual(read_pack(pack), {k: data[k] for k in ('a', 'b', 'c')})
        self.assertEqual(pack, build_pack(dict(reversed(list(data.items()))), deps, ['a']))
        _, directory_size, payload_size, _ = HEADER.unpack_from(pack)
        directory = json.loads(pack[HEADER.size:HEADER.size + directory_size])
        offsets = {e['id']: e['offset'] for e in directory['entries']}
        self.assertEqual(offsets['a'], offsets['b'])
        self.assertEqual(payload_size, 10)

    def test_missing_dependency_and_malformed_roots_fail(self):
        with self.assertRaisesRegex(ValueError, 'missing dependency'):
            build_pack({'a': b'a'}, {'a': ['missing']}, ['a'])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            build_pack({'a': b'a'}, {}, ['a', 'a'])
        with self.assertRaises(ValueError):
            dependency_closure({'a': None}, ['a'])

    def test_empty_resources_and_empty_pack(self):
        self.assertEqual(read_pack(build_pack({}, {}, [])), {})
        self.assertEqual(read_pack(build_pack({'a': b'', 'b': b'x'}, {}, ['a', 'b'])),
                         {'a': b'', 'b': b'x'})

    def test_truncation_header_directory_and_payload_corruption(self):
        pack = build_pack({'a': b'abcd'}, {}, ['a'])
        for bad in (pack[:10], b'INVALID!' + pack[8:], pack[:-1], pack + b'x'):
            with self.subTest(bad=bad[:8]), self.assertRaises(ValueError):
                read_pack(bad)
        bad = bytearray(pack); bad[HEADER.size] ^= 1
        with self.assertRaisesRegex(ValueError, 'directory hash'):
            read_pack(bytes(bad))
        bad = bytearray(pack); bad[-1] ^= 1
        with self.assertRaisesRegex(ValueError, 'resource hash'):
            read_pack(bytes(bad))

    def test_forged_extents_ids_dependencies_and_unreachable_records(self):
        pack = build_pack({'a': b'abcd', 'b': b'efgh'}, {'a': ['b']}, ['a'])
        changes = [lambda d: d['entries'][0].update(offset=-1),
                   lambda d: d['entries'][0].update(offset=1),
                   lambda d: d['entries'][0].update(bytes=100000),
                   lambda d: d['entries'][1].update(id='a'),
                   lambda d: d['entries'][0].update(dependencies=['missing']),
                   lambda d: d.update(roots=[])]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                read_pack(change_directory(pack, change))

    def test_partial_overlapping_extent_even_with_valid_hash_rejected(self):
        pack = build_pack({'a': b'abcdefgh', 'b': b'efgh'}, {'a': ['b']}, ['a'])
        bad = change_directory(pack, lambda d: d['entries'][1].update(offset=4))
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            read_pack(bad)

    def test_unreferenced_payload_bytes_and_boolean_version_rejected(self):
        pack = build_pack({'a': b'a'}, {}, ['a'])
        magic, directory_size, payload_size, digest = HEADER.unpack_from(pack)
        bad = HEADER.pack(magic, directory_size, payload_size + 1, digest) + pack[HEADER.size:] + b'x'
        with self.assertRaisesRegex(ValueError, 'unreferenced trailing'):
            read_pack(bad)
        bad = change_directory(pack, lambda d: d.update(version=True))
        with self.assertRaisesRegex(ValueError, 'version'):
            read_pack(bad)


class LifetimeTests(unittest.TestCase):
    def profile(self):
        return {'persistent': {
                    'sh2_sdram': [{'name': 'code', 'bytes': 40}, {'name': 'stacks', 'bytes': 12}],
                    'sub_program_ram': [{'name': 'sub_code_and_state', 'bytes': 24}],
                    'main_ram': [{'name': 'main_code_state_stack', 'bytes': 8}]},
                'category_regions': {'model': 'sh2_sdram', 'grid': 'sub_program_ram'},
                'transfer_chunk_bytes': 16, 'decoder_history_bytes': 4,
                'scratch': {'sub_program_ram': 3}}

    def inventory(self):
        return {'resources': [
                    {'id': 'a', 'category': 'model', 'decoded_bytes': 80, 'stored_bytes': 30},
                    {'id': 'b', 'category': 'grid', 'decoded_bytes': 100, 'stored_bytes': 50}],
                'scenes': [{'id': 0, 'resources': ['a']}, {'id': 1, 'resources': ['b']}]}

    def test_transient_peak_and_whole_scene_eviction(self):
        result = simulate(self.inventory(), self.profile())
        first, second = result['scenes']
        self.assertEqual(first['regions']['sh2_sdram']['steady_bytes'], 132)
        self.assertEqual(first['regions']['sub_program_ram']['peak_bytes'], 24 + 16 + 4 + 16 + 3)
        self.assertEqual(first['regions']['word_ram']['peak_bytes'], 16)
        self.assertEqual(first['regions']['main_ram']['peak_bytes'], 24)
        self.assertEqual(second['regions']['sh2_sdram']['steady_bytes'], 52)
        self.assertEqual(second['regions']['sub_program_ram']['steady_bytes'], 124)
        begin = next(i for i, e in enumerate(result['trace']) if e['event'] == 'scene_begin' and e['scene'] == 1)
        eviction = result['trace'][begin - 1]
        self.assertEqual(eviction['event'], 'scene_evicted')
        self.assertEqual(eviction['totals_bytes'], result['baseline_known_bytes'])
        self.assertEqual(result['trace'][-1]['totals_bytes'], result['baseline_known_bytes'])
        self.assertTrue(all(v >= 0 for e in result['trace'] if 'total_bytes' in e for v in [e['total_bytes']]))

    def test_peak_over_budget_despite_fitting_steady_state(self):
        profile = self.profile(); profile['limits_bytes'] = {'sub_program_ram': 60}
        result = simulate(self.inventory(), profile)
        self.assertEqual(result['scenes'][0]['regions']['sub_program_ram']['steady_bytes'], 24)
        self.assertFalse(result['scenes'][0]['regions']['sub_program_ram']['fits'])
        self.assertEqual(result['status'], 'over_budget')

    def test_null_output_and_null_persistent_sizes_fail_closed(self):
        inventory = self.inventory(); inventory['resources'][0]['decoded_bytes'] = None
        profile = self.profile(); profile['persistent']['sh2_sdram'].append({'name': 'future code', 'bytes': None})
        result = simulate(inventory, profile)
        region = result['scenes'][0]['regions']['sh2_sdram']
        self.assertIsNone(region['peak_bytes']); self.assertIsNone(region['fits'])
        self.assertEqual(region['known_peak_bytes'], 52)
        self.assertTrue(region['unknowns'])
        self.assertEqual(result['status'], 'unknown')

    def test_unmapped_category_never_counts_as_zero_success(self):
        profile = self.profile(); profile['category_regions'].pop('model')
        result = simulate(self.inventory(), profile)
        self.assertEqual(result['scenes'][0]['status'], 'unknown')
        self.assertTrue(all(v['fits'] is None for v in result['scenes'][0]['regions'].values()))

    def test_direct_rom_dependencies_still_loaded(self):
        inventory = self.inventory(); inventory['resources'][0]['dependencies'] = ['b']
        inventory['scenes'] = inventory['scenes'][:1]
        profile = self.profile(); profile['direct_rom_ids'] = ['a']
        result = simulate(inventory, profile)
        scene = result['scenes'][0]
        self.assertEqual(scene['resource_ids'], ['a', 'b'])
        self.assertEqual(scene['regions']['sh2_sdram']['steady_bytes'], 52)
        self.assertEqual(scene['regions']['sub_program_ram']['steady_bytes'], 124)
        self.assertEqual(scene['direct_rom_resource_count'], 1)
        self.assertEqual(scene['direct_rom_bytes'], 80)
        self.assertEqual(result['direct_rom_bytes'], 80)
        self.assertFalse(any(e.get('name') == 'resource:a' for e in result['trace']))
        self.assertTrue(any(e['event'] == 'direct_rom' for e in result['trace']))

    def test_direct_rom_missing_and_unknown_sizes_rejected(self):
        profile = self.profile(); profile['direct_rom_ids'] = ['missing']
        with self.assertRaisesRegex(ValueError, 'direct ROM ID missing'):
            simulate(self.inventory(), profile)
        profile['direct_rom_ids'] = ['a']
        inventory = self.inventory(); inventory['resources'][0]['decoded_bytes'] = None
        with self.assertRaisesRegex(ValueError, 'direct ROM resource a decoded_bytes'):
            simulate(inventory, profile)

    def test_missing_dependencies_invalid_sizes_and_regions_fail(self):
        for mutate in [lambda x: x['resources'][0].update(dependencies=['missing']),
                       lambda x: x['resources'][0].update(decoded_bytes=-1),
                       lambda x: x['resources'][0].update(stored_bytes=True)]:
            inventory = self.inventory(); mutate(inventory)
            with self.assertRaises(ValueError):
                simulate(inventory, self.profile())
        profile = self.profile(); profile['category_regions']['model'] = 'made_up_ram'
        with self.assertRaisesRegex(ValueError, 'unknown region'):
            simulate(self.inventory(), profile)

    def test_empty_inventory_is_unknown_and_raw_codec_omits_history(self):
        self.assertEqual(simulate({'resources': [], 'scenes': []}, {})['status'], 'unknown')
        inventory = self.inventory(); inventory['resources'][0]['codec'] = 'raw'
        result = simulate(inventory, self.profile())
        self.assertFalse(any(e.get('name') == 'history:a' for e in result['trace']))

    def test_category_cache_shared_bounded_and_evicted(self):
        inventory = self.inventory()
        inventory['resources'].append({'id': 'c', 'category': 'model', 'decoded_bytes': 70, 'stored_bytes': 40})
        inventory['scenes'][0]['resources'].append('c')
        profile = self.profile()
        profile['bounded_caches'] = {'model': {'region': 'sh2_sdram', 'bytes': 90}}
        result = simulate(inventory, profile)
        first = result['scenes'][0]
        self.assertEqual(first['regions']['sh2_sdram']['steady_bytes'], 52 + 90)
        self.assertEqual(first['bounded_caches']['model']['source_bytes'], 150)
        self.assertEqual(first['bounded_caches']['model']['cache_bytes'], 90)
        self.assertEqual(first['bounded_caches']['model']['status'], 'bounded_memory_only')
        self.assertEqual(first['regions']['sub_program_ram']['peak_bytes'], 24 + 16 + 4 + 16 + 3)
        self.assertEqual(result['scenes'][1]['regions']['sh2_sdram']['steady_bytes'], 52)
        self.assertEqual(sum(e.get('name') == 'cache:model' and e['event'] == 'allocate' for e in result['trace']), 1)
        self.assertEqual(sum(e.get('name') == 'cache:model' and e['event'] == 'free' for e in result['trace']), 1)

    def test_oversized_cache_resource_unknown_unless_streaming_explicit(self):
        profile = self.profile()
        profile['bounded_caches'] = {'model': {'region': 'sh2_sdram', 'bytes': 10}}
        result = simulate(self.inventory(), profile)
        first = result['scenes'][0]
        self.assertIsNone(first['regions']['sh2_sdram']['fits'])
        self.assertEqual(first['regions']['sh2_sdram']['known_steady_bytes'], 62)
        self.assertEqual(first['bounded_caches']['model']['resources_too_large'], ['a'])
        profile['bounded_caches']['model']['streaming'] = True
        result = simulate(self.inventory(), profile)
        self.assertTrue(result['scenes'][0]['regions']['sh2_sdram']['fits'])
        self.assertEqual(result['scenes'][0]['regions']['sub_program_ram']['peak_bytes'], 24 + 16 + 4 + 10 + 3)
        self.assertEqual(result['scenes'][0]['bounded_caches']['model']['status'], 'bounded_memory_only')

    def test_cache_sources_deduplicate_and_direct_rom_bypasses_cache(self):
        inventory = self.inventory()
        inventory['resources'][0]['sha256'] = 'same-source'
        inventory['resources'].append(dict(inventory['resources'][0], id='alias'))
        inventory['scenes'][0]['resources'].append('alias')
        profile = self.profile()
        profile['bounded_caches'] = {'model': {'region': 'sh2_sdram', 'bytes': 100}}
        result = simulate(inventory, profile)
        cache = result['scenes'][0]['bounded_caches']['model']
        self.assertEqual(cache['source_bytes'], 80)
        self.assertEqual(cache['unique_resource_count'], 1)
        profile['direct_rom_ids'] = ['a', 'alias']
        result = simulate(inventory, profile)
        self.assertEqual(result['scenes'][0]['bounded_caches'], {})
        self.assertEqual(result['scenes'][0]['regions']['sh2_sdram']['steady_bytes'], 52)
        self.assertEqual(result['direct_rom_resource_count'], 2)
        self.assertEqual(result['direct_rom_unique_resource_count'], 1)
        self.assertEqual(result['direct_rom_bytes'], 80)

    def test_invalid_cache_definitions_fail(self):
        for cache in [{'region': 'missing', 'bytes': 10},
                      {'region': 'sh2_sdram', 'bytes': 0},
                      {'region': 'sh2_sdram', 'bytes': -1},
                      {'region': 'sh2_sdram', 'bytes': 10, 'streaming': 'yes'}]:
            profile = self.profile(); profile['bounded_caches'] = {'model': cache}
            with self.subTest(cache=cache), self.assertRaises(ValueError):
                simulate(self.inventory(), profile)

    def test_malformed_manifests_and_persistent_allocations_fail(self):
        for inventory in [[], {'resources': None}, {'resources': [None]}, {'scenes': None}]:
            with self.subTest(inventory=inventory), self.assertRaises(ValueError):
                simulate(inventory, self.profile())
        for allocations in [None, {}, [None], [{'name': ''}], [{'name': 7}]]:
            profile = self.profile(); profile['persistent']['sh2_sdram'] = allocations
            with self.subTest(allocations=allocations), self.assertRaises(ValueError):
                simulate(self.inventory(), profile)

    def test_cli_malformed_json_reports_error_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'inventory.json').write_text('{invalid')
            (root / 'profile.json').write_text('{}')
            result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / 'tools' / 'scene_memory.py'),
                                     '--inventory', str(root / 'inventory.json'), '--profile', str(root / 'profile.json'),
                                     '--output', str(root / 'result.json')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('scene memory simulation failed:', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
            self.assertFalse((root / 'result.json').exists())


if __name__ == '__main__':
    unittest.main()
