import unittest
from tools.cartridge_pack import pack, KIB


def resource(ident, size, compressed=None, **extra):
    return dict(id=ident, category='global', sha256='a'*64, decoded_bytes=size,
                compressed_bytes=size if compressed is None else compressed, **extra)


class CartridgeTests(unittest.TestCase):
    def test_alignment_directory_and_reserve(self):
        rows=[resource('a', 31),resource('b', 33)]
        rows[1]['sha256']='b'*64
        result=pack(rows,4*1024*KIB,'direct',engine_reserve_bytes=0)
        self.assertEqual(result['used_bytes'],64+128+32+48)
        self.assertEqual(result['selected'][0]['offset']%16,0)
        self.assertGreaterEqual(result['unallocated_physical_bytes'],512*KIB)
        self.assertLessEqual(result['used_bytes'],3584*KIB)

    def test_dedup_content_not_name_and_representation(self):
        rows=[resource('a',100,20),resource('b',100,20)]
        result=pack(rows,2*1024*KIB,'compressed',engine_reserve_bytes=0)
        self.assertEqual(result['selected_payloads'],1)
        self.assertEqual(result['selected_logical_ids'],2)
        self.assertEqual(result['used_bytes'],64+128+32)
        raw=pack(rows,2*1024*KIB,'direct',engine_reserve_bytes=0)
        self.assertEqual(raw['selected'][0]['codec'],'raw')
        self.assertEqual(raw['used_bytes'],64+128+112)

    def test_higher_priority_and_reuse_win(self):
        a=resource('global',1300*KIB);b=resource('hero',1300*KIB,priority_group='twinsen')
        b['sha256']='b'*64
        r=pack([a,b],2*1024*KIB,'direct',engine_reserve_bytes=0)
        self.assertEqual(r['selected'][0]['ids'],['hero'])
        self.assertIn('global',r['rejected_ids'])

    def test_unknown_does_not_become_free(self):
        a=resource('unknown',100);a['compressed_bytes']=None
        r=pack([a],4*1024*KIB,'compressed')
        self.assertEqual(r['unknown_ids'],['unknown'])
        self.assertEqual(r['gate'],'unknown')

    def test_reserves_and_metadata_must_be_integral_and_well_formed(self):
        for rows in ([None],[dict(resource('a',1),sha256=3)]):
            with self.assertRaises(ValueError):pack(rows,4*1024*KIB)
        for amount in (True,1.5):
            with self.assertRaises(ValueError):pack([],4*1024*KIB,engine_reserve_bytes=amount)

    def test_exact_capacity_boundary(self):
        cap=2*1024*KIB
        r=pack([resource('exact',cap-512*KIB-128)],cap,'direct',engine_reserve_bytes=0)
        self.assertEqual(r['used_bytes'],r['used_budget_bytes'])
        r=pack([resource('too_large',cap-512*KIB-127)],cap,'direct',engine_reserve_bytes=0)
        self.assertEqual(r['selected_payloads'],0)

    def test_invalid_and_inconsistent_metadata(self):
        for rows in [[resource('x',-1)], [resource('x',1),resource('x',1)],
                     [resource('x',100,20),resource('y',100,21)]]:
            with self.assertRaises(ValueError):
                pack(rows,4*1024*KIB,'compressed')
        with self.assertRaises(ValueError):
            pack([],4*1024*KIB,future_reserve_bytes=0)

if __name__=='__main__':unittest.main()
