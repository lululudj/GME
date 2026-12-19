import json
import unittest
from struct import pack, unpack_from

from benchmarks.embedding import DATA, summarize
from src.embedding import convert_row


class Study(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(DATA.read_text(encoding="utf-8"))

    def test_published_results(self):
        rows = summarize(self.data)
        for key, tps, correct in [("original", 3.1313, 9), ("compiled", 3.0655, 8)]:
            self.assertEqual(rows[key]["n"], 192)
            self.assertAlmostEqual(rows[key]["tps"], tps, places=4)
            self.assertEqual(rows[key]["correct"], correct)
        self.assertEqual(self.data["bytes"]["original"] - self.data["bytes"]["compiled"],
                         768022850 * (144 - 84))

    def test_invalid_time(self):
        for value in (0, -1, float("nan"), float("inf")):
            self.data["runs"][0]["requests"][0]["gaps_ms"][0] = value
            with self.assertRaises(ValueError):
                summarize(self.data)

    def test_missing_run(self):
        self.data["runs"].pop()
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_row_width(self):
        with self.assertRaises(ValueError):
            convert_row(bytes(143))
        out = convert_row(bytes(144))
        self.assertEqual(len(out), 84)
        self.assertEqual(out[16:], bytes(68))

    def test_nibble_order(self):
        row = (pack("<e", .125) + bytes([0xf0] * 16)) * 8
        out = convert_row(row)
        d, m = unpack_from("<ee", out, 80)
        self.assertGreater(d, 0)
        self.assertGreater(m, 0)
        for i in (16, 48):
            self.assertEqual(out[i:i+16], bytes(16))
            self.assertEqual(out[i+16:i+32], bytes([255] * 16))
