"""Independent synthetic native heap chains and corrupted capture rejection."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import inspect_heap


class HeapInspectionTests(unittest.TestCase):
    def setUp(self):
        self.ewram = bytearray(0x40000)
        self.iwram = bytearray(0x8000)
        self.free1 = 0x02000010
        self.character_header = 0x02001020
        self.character_payload = self.character_header + 16
        self.free2 = self.character_payload + 0xEAC
        self.end = self.free2 + 0x2010
        # Physical order: allocated start sentinel, free1, character, free2,
        # allocated end sentinel. The free list has its own IWRAM sentinel.
        self.words(0x02000000, [0x80000000, self.free1, 0, 0])
        self.words(self.free1, [0x02000000, self.character_header,
                               inspect_heap.SENTINEL, self.free2])
        self.words(self.character_header, [0x80000000 | self.free1, self.free2, 0, 0])
        self.words(self.free2, [self.character_header, self.end,
                               self.free1, inspect_heap.SENTINEL])
        self.words(self.end, [0x80000000 | self.free2, 0, 0, 0])
        self.words(inspect_heap.SENTINEL + 8, [self.free2, self.free1])
        self.words(0x03003580, [self.character_payload])

    def words(self, address, values):
        target, base = ((self.ewram, 0x02000000) if address < 0x03000000
                        else (self.iwram, 0x03000000))
        struct.pack_into('<' + 'I' * len(values), target, address - base, *values)

    def inspect(self):
        return inspect_heap.inspect(bytes(self.ewram), bytes(self.iwram))

    def test_correct_chain_reports_payload_not_raw_header_spans(self):
        result = self.inspect()
        self.assertEqual(result['free_payload_bytes'], 0x3000)
        self.assertEqual(result['largest_free_payload_bytes'], 0x2000)
        self.assertEqual([b['raw_span'] for b in result['free_blocks']], [0x1010, 0x2010])
        self.assertEqual(result['character_allocation_bytes'], 0xEAC)
        self.assertEqual(result['character_payload_pointer'], self.character_payload)
        self.assertEqual(result, self.inspect())

    def test_empty_free_list_and_absent_character(self):
        self.words(inspect_heap.SENTINEL + 8, [inspect_heap.SENTINEL] * 2)
        self.words(0x03003580, [0])
        result = self.inspect()
        self.assertEqual(result['free_blocks'], [])
        self.assertEqual(result['free_payload_bytes'], 0)
        self.assertEqual(result['largest_free_payload_bytes'], 0)
        self.assertIsNone(result['character_allocation_bytes'])

    def test_free_list_cycle_is_rejected(self):
        self.words(self.free2 + 12, [self.free2])
        with self.assertRaisesRegex(ValueError, 'Cyclic'):
            self.inspect()

    def test_nonreciprocal_free_links_and_wrong_tail_are_rejected(self):
        self.words(self.free2 + 8, [inspect_heap.SENTINEL])
        with self.assertRaisesRegex(ValueError, 'not reciprocal'):
            self.inspect()
        self.words(self.free2 + 8, [self.free1])
        self.words(inspect_heap.SENTINEL + 8, [self.free1])
        with self.assertRaisesRegex(ValueError, 'tail'):
            self.inspect()

    def test_allocated_free_block_and_reversed_extent_are_rejected(self):
        self.words(self.free1, [0x82000000])
        with self.assertRaisesRegex(ValueError, 'physical extent'):
            self.inspect()
        self.words(self.free1, [0x02000000, self.free1])
        with self.assertRaisesRegex(ValueError, 'physical extent'):
            self.inspect()

    def test_unaligned_and_out_of_capture_free_pointers_are_rejected(self):
        for pointer in (self.free1 + 1, 0x01000000, 0x0203FFF4, 0x04000000):
            with self.subTest(pointer=hex(pointer)):
                self.words(inspect_heap.SENTINEL + 12, [pointer])
                with self.assertRaisesRegex(ValueError, 'free-block address'):
                    self.inspect()

    def test_out_of_capture_physical_extent_is_rejected(self):
        self.words(self.free2 + 4, [0x02040000])
        with self.assertRaisesRegex(ValueError, 'physical extent'):
            self.inspect()

    def test_character_allocation_flags_bounds_and_links_are_checked(self):
        self.words(self.character_header, [self.free1])
        with self.assertRaisesRegex(ValueError, 'not allocated'):
            self.inspect()
        self.words(self.character_header, [0x80000000 | self.free1])
        self.words(self.free2, [0])
        with self.assertRaisesRegex(ValueError, 'not reciprocal'):
            self.inspect()
        self.words(self.free2, [self.character_header])
        self.words(self.character_header + 4, [0x03000000])
        with self.assertRaisesRegex(ValueError, 'following physical'):
            self.inspect()

    def test_odd_free_boundary_retains_native_raw_span_and_reports_anomaly(self):
        self.words(self.free2 + 4, [self.end - 15])
        result = self.inspect()
        self.assertEqual(result['free_blocks'][1]['raw_span'], 0x2001)
        self.assertEqual(result['free_payload_bytes'], 0x2FF1)
        self.assertEqual(result['largest_free_payload_bytes'], 0x1FF1)
        self.assertEqual(result['largest_allocatable_request_bytes'], 0x1FF0)
        self.assertEqual(result['anomalies'][0]['following_raw'], self.end - 15)
        self.assertTrue(result['native_free_metrics_include_anomalous_raw_spans'])
        self.assertFalse(result['physical_heap_chain_validated'])

    def test_complete_ram_lengths_are_required(self):
        for ewram, iwram in ((self.ewram[:-1], self.iwram), (self.ewram, self.iwram[:-4])):
            with self.assertRaisesRegex(ValueError, 'complete'):
                inspect_heap.inspect(ewram, iwram)


if __name__ == '__main__':
    unittest.main()
