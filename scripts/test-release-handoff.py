"""Replay the published packet without a checkout, registry or AWS credential dependency."""

import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().with_name("verify-release-handoff.py")
PACKET = SCRIPT.parents[1] / "docs/release-replay/packet.json"
verify = runpy.run_path(str(SCRIPT))["verify"]


class Handoff(unittest.TestCase):
    def setUp(self):
        self.packet = json.loads(PACKET.read_text())

    def test_academy_command(self):
        for case, expected in (("good", 0), ("moved-tag", 1), ("missing-test", 1), ("stale-run", 1)):
            with self.subTest(case=case):
                result = subprocess.run([sys.executable, str(SCRIPT), case], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertTrue(result.stdout.startswith("PASS:" if not expected else "HOLD:"))

    def test_only_digest_changes(self):
        self.assertEqual(self.packet["checks"]["good"], self.packet["checks"]["moved-tag"])
        good = self.packet["resolution"]["good"]
        moved = self.packet["resolution"]["moved-tag"]
        self.assertEqual({key for key in good if good[key] != moved[key]}, {"digest"})

    def test_wrong_image_detail_with_valid_check_and_digest(self):
        for uri in ("registry.example.invalid/unrelated:b2d72ff",
                    "registry.example.invalid/aws-java:latest", None):
            self.packet["originalImageDetail"]["ImageURI"] = uri
            self.assertTrue(verify(self.packet, "good").startswith("HOLD:"))

    def test_missing_evidence(self):
        for key in ("originalImageDetail", "candidate", "checks", "resolution"):
            with self.subTest(key=key):
                partial = self.packet.copy()
                del partial[key]
                self.assertEqual(verify(partial, "good"), "HOLD: incomplete release evidence")

    def test_short_source_even_if_all_three_match(self):
        for obj in (self.packet["candidate"], self.packet["resolution"]["good"], self.packet["checks"]["good"]):
            obj["source"] = "b2d72ff"
        self.assertTrue(verify(self.packet, "good").startswith("HOLD:"))


if __name__ == "__main__":
    unittest.main()
