"""Test a learner stdio server from outside the process."""

import json
import subprocess
import sys


def run(server, framing, data):
    process = subprocess.run(
        [sys.executable, server, "--framing", framing],
        input=data, capture_output=True, timeout=10, check=False,
    )
    if process.returncode:
        raise RuntimeError(f"{framing} server failed: {process.stderr.decode(errors='replace')}")
    return process.stdout


def main(server):
    messages = [
        {"jsonrpc": "2.0", "method": "echo", "params": {"text": "caf\u00e9"}, "id": 7},
        {"jsonrpc": "2.0", "method": "echo", "params": {"value": 42}, "id": "second"},
    ]
    payloads = [json.dumps(message, ensure_ascii=False).encode("utf-8") for message in messages]
    output = run(server, "ndjson", b"\n".join(payloads) + b"\n")
    lines = output.splitlines()
    assert len(lines) == 2, f"Expected two NDJSON replies, got {output!r}"
    for line, message in zip(lines, messages):
        reply = json.loads(line)
        assert reply == {"jsonrpc": "2.0", "result": message["params"], "id": message["id"]}

    frames = b"".join(
        b"Content-Length: " + str(len(payload)).encode("ascii") + b"\r\n\r\n" + payload
        for payload in payloads
    )
    output = run(server, "content-length", frames)
    position = 0
    for message in messages:
        end = output.find(b"\r\n\r\n", position)
        assert end >= 0, f"Missing Content-Length header: {output!r}"
        header = output[position:end]
        name, separator, value = header.partition(b":")
        assert separator and name.lower() == b"content-length" and value.strip().isdigit(), header
        length = int(value.strip())
        start = end + 4
        body = output[start:start + length]
        assert len(body) == length
        assert json.loads(body) == {
            "jsonrpc": "2.0", "result": message["params"], "id": message["id"]
        }
        position = start + length
    assert position == len(output), f"Unexpected stdout after frames: {output[position:]!r}"
    print("PASS: two real NDJSON and Content-Length exchanges, including UTF-8 bytes")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_stdio_framing.py SERVER")
    main(sys.argv[1])
