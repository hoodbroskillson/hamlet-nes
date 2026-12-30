import argparse
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import audit
import build


class AuditTests(unittest.TestCase):
    def test_reference(self):
        got = audit.verify()
        self.assertEqual(got["begin"], 91139018)
        self.assertEqual(got["end"] - got["begin"], 2 * 33442)
        self.assertEqual(got["latches"], 150646311)
        self.assertEqual(got["words"], 29440)

    def test_wrap_at_period(self):
        before, after = audit.bounds(audit.EVIDENCE, 335, 336)
        self.assertEqual(after - before, 87785)

    def test_count_once_per_pair(self):
        self.assertEqual(audit.count_opposites(bytes([48, 192, 1, 48, 16, 32, 0, 0])), 2)
        with self.assertRaises(ValueError):
            audit.count_opposites(bytes([48]))

    def test_tampered_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "evidence"
            shutil.copytree(audit.EVIDENCE, d)
            f = d / "overlaps.json"
            hashes = json.loads(f.read_text())
            hashes["13.tail"] = "0" * 64
            f.write_text(json.dumps(hashes))
            with self.assertRaisesRegex(ValueError, "join 13"):
                audit.verify(d)

    def test_timeline_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "cues.csv"
            f.write_text(
                (audit.EVIDENCE / f.name)
                .read_text()
                .replace("0,246,1,1,0,title", "0,245,1,1,0,title")
            )
            with self.assertRaisesRegex(ValueError, "Gap"):
                audit.verify(f.parent)

    def test_private_files_stay_out(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            build.outside(build.ROOT / "private")
        self.assertEqual(build.outside(build.ROOT.parent), build.ROOT.parent)

    def test_wrong_speaker(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "cues.csv"
            cues = (audit.EVIDENCE / f.name).read_text(encoding="utf8")
            f.write_text(cues.replace("HAMLET,692,3", "HORATIO,692,3"), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "attribution"):
                audit.verify(f.parent)

    def test_wrong_recording_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "Hamlet.pads"
            f.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "differs"):
                audit.check_file(f, audit.verify())
