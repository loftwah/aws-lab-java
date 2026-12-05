"""Check an offline image resolution against the accepted source and required job."""

import argparse
import json
from pathlib import Path
import re


def verify(packet, case):
    candidate = packet["candidate"]
    job = packet["checks"][case]
    resolved = packet["resolution"][case]
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", candidate["digest"]):
        return "HOLD: candidate must specify an image digest"
    if job["source"] != candidate["source"] or job["required"] != "Build and Test (Gradle)" or job["result"] != "success":
        return "HOLD: rerun the required Gradle check on the exact revision"
    if (resolved["source"], resolved["digest"], resolved["repository"]) != (
        candidate["source"], candidate["digest"], candidate["repository"]
    ):
        return "HOLD: tag resolved to a different image"
    return "PASS: accepted revision, required check and immutable image match"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["good", "moved-tag", "stale-run", "missing-test"])
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    packet = json.loads((root / "docs/release-replay/packet.json").read_text())
    verdict = verify(packet, args.case)
    print(verdict)
    raise SystemExit(0 if verdict.startswith("PASS") else 1)
