"""Check an offline image resolution against the accepted source and required job."""

import argparse
import json
from pathlib import Path
import re


def verify(packet, case):
    try:
        return check_handoff(packet, case)
    except (KeyError, TypeError, AttributeError):
        return "HOLD: incomplete release evidence"


def check_handoff(packet, case):
    candidate = packet["candidate"]
    job = packet["checks"][case]
    resolved = packet["resolution"][case]
    # CodeBuild tags this image with the first seven characters of the revision.
    # Check the incoming handoff too, even if the registry answer looks right.
    if not re.fullmatch(r"[0-9a-f]{40}", candidate["source"]):
        return "HOLD: expected a full source revision"
    if not re.fullmatch(r"[a-z0-9.-]+/[a-z0-9._/-]+", candidate["repository"]):
        return "HOLD: expected an image repository without a tag"
    expected = candidate["repository"] + ":" + candidate["source"][:7]
    if packet["originalImageDetail"]["ImageURI"] != expected:
        return "HOLD: CodeBuild image tag differs from the candidate"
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
