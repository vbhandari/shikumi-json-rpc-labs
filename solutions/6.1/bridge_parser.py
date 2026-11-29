"""Decode and normalize a few recorded protocol transcript shapes."""

import argparse
import json
import math
from pathlib import Path

MAX_FRAME_BYTES = 1024 * 1024
MAX_HEADER_BYTES = 8192


def normalize(message, dialect):
    if dialect not in ("lsp", "acp", "codex"):
        raise ValueError(f"Unknown dialect: {dialect}")
    if not isinstance(message, dict):
        raise ValueError("A frame must contain one object")
    normalized = message.copy()
    if "jsonrpc" not in normalized and dialect == "codex":
        normalized["jsonrpc"] = "2.0"
    if normalized.get("jsonrpc") != "2.0":
        raise ValueError("Expected jsonrpc 2.0")
    if "method" in normalized:
        if not isinstance(normalized["method"], str) or not normalized["method"]:
            raise ValueError("Invalid method")
        if "result" in normalized or "error" in normalized:
            raise ValueError("Request cannot also be a response")
        if "params" in normalized and not isinstance(normalized["params"], (dict, list)):
            raise ValueError("params must be an object or array")
    elif "id" not in normalized or ("result" in normalized) == ("error" in normalized):
        raise ValueError("Response needs an id and exactly one of result or error")
    if "id" in normalized:
        value = normalized["id"]
        if (isinstance(value, bool) or not isinstance(value, (str, int, float, type(None)))
                or isinstance(value, float) and not math.isfinite(value)):
            raise ValueError("Invalid id")
    return normalized


def reject_nonfinite(value):
    raise ValueError(f"Invalid JSON number: {value}")


def parse_transcript(wire, framing, dialect):
    if not isinstance(wire, bytes):
        raise ValueError("wire must be bytes")
    if dialect not in ("lsp", "acp", "codex"):
        raise ValueError(f"Unknown dialect: {dialect}")
    frames = []
    if framing == "ndjson":
        frames = [line for line in wire.splitlines() if line.strip()]
    elif framing == "content-length":
        position = 0
        while position < len(wire):
            end = wire.find(b"\r\n\r\n", position)
            if end < 0 or end - position > MAX_HEADER_BYTES:
                raise ValueError("Missing or oversized header")
            header = wire[position:end]
            lengths = []
            for line in header.split(b"\r\n"):
                name, separator, value = line.partition(b":")
                if not separator:
                    raise ValueError("Malformed header")
                if name.strip().lower() == b"content-length":
                    value = value.strip()
                    if not value.isdigit():
                        raise ValueError("Invalid Content-Length")
                    lengths.append(int(value))
            if len(lengths) != 1 or lengths[0] > MAX_FRAME_BYTES:
                raise ValueError("Expected one bounded Content-Length")
            start = end + 4
            stop = start + lengths[0]
            if stop > len(wire):
                raise ValueError("Truncated frame")
            frames.append(wire[start:stop])
            position = stop
    else:
        raise ValueError(f"Unknown framing: {framing}")
    messages = []
    for frame in frames:
        if len(frame) > MAX_FRAME_BYTES:
            raise ValueError("Frame too large")
        try:
            decoded = json.loads(frame.decode("utf-8"), parse_constant=reject_nonfinite)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid UTF-8 or JSON frame") from exc
        messages.append(normalize(decoded, dialect))
    return messages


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
