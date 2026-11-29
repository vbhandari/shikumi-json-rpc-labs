"""Decode and normalize a few recorded protocol transcript shapes."""

import argparse
import json
from pathlib import Path

MAX_FRAME_BYTES = 1024 * 1024
MAX_HEADER_BYTES = 8192


def parse_transcript(wire, framing, dialect):
    """Return normalized envelopes from complete transcript bytes."""
    raise NotImplementedError("TODO: decode frames and normalize envelopes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", choices=("lsp", "acp", "codex"), required=True)
    parser.add_argument("--transcripts", default="transcripts.json")
    args = parser.parse_args()
    fixtures = json.loads(Path(args.transcripts).read_text(encoding="utf-8"))
    fixture = fixtures[args.fixture]
    messages = parse_transcript(
        fixture["wire"].encode("utf-8"), fixture["framing"], fixture["dialect"]
    )
    print(json.dumps(messages, indent=2))


if __name__ == "__main__":
    main()
