import hashlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import links


class ContactTests(unittest.TestCase):
    def test_published_buffer_limit(self):
        self.assertEqual([links.buffer_seconds(x) for x in (4, 8, 16, 111)], [16, 32, 64, 444])

    def test_no_contact_or_no_useful_information(self):
        for args in [(0, 0, 0), (1e-8, 0, 0), (32, 120, 0), (16, 34, 0.5), (16, 34, 1)]:
            self.assertEqual(links.yield_bits(*args), 0)

    def test_loss_error_and_duration(self):
        baseline = links.yield_bits(16, 40, 0.005)
        self.assertGreater(baseline, 0)
        self.assertLess(baseline, links.yield_bits(16, 34, 0.005))
        self.assertGreater(baseline, links.yield_bits(16, 40, 0.02))
        self.assertGreater(links.yield_bits(32, 40, 0.005), baseline * 2)

    def test_strict_rank_reversal(self):
        result = links.run(1)
        self.assertEqual(result["grid_size"], 105)
        self.assertGreater(result["strict_reversals"], 0)
        a, b = result["first_reversal"]
        self.assertGreater(a["zero_margin_bits"], b["zero_margin_bits"])
        self.assertLess(a["yield_bits"], b["yield_bits"])
        self.assertEqual(result, links.run(2))

    def test_invalid_inputs(self):
        for args in [(-1, 0, 0), (1, -3, 0), (1, 3, -1), (1, 3, 1.1),
                     (True, 1, 0), (2, float("inf"), 0), (0, 0, float("nan"))]:
            with self.assertRaises(ValueError):
                links.yield_bits(*args)

    def test_archive_fixture_only(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as archive:
            for gb in (4, 8, 16):
                archive.writestr(f"satqkd_sim_data/Fig5/Fig5a/Fig5a_LeftAxis_{gb}GB.csv",
                                 "header,yield\n12,24\n")
        raw = stream.getvalue()
        with self.assertRaisesRegex(ValueError, "MD5"):
            links.read_fig5a(raw)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            links.read_fig5a(raw, sha256="0" * 64)
        with patch.object(links, "FIG5_MD5", hashlib.md5(raw, usedforsecurity=False).hexdigest()):
            parsed = links.read_fig5a(raw, sha256=hashlib.sha256(raw).hexdigest())
            self.assertEqual(parsed["csv_by_gb"]["4"][1], ["12", "24"])
