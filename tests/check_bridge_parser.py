"""Check representative LSP, ACP and Codex transcript decoding."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def must_reject(parser, wire, framing="ndjson", dialect="lsp"):
    try:
        parser(wire, framing, dialect)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError for {wire!r}")


def main(client_path, fixture_path):
    spec = importlib.util.spec_from_file_location("bridge_parser", client_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {client_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parse = module.parse_transcript
    fixtures = json.loads(Path(fixture_path).read_text(encoding="utf-8"))
    results = {}
    for name, fixture in fixtures.items():
        results[name] = parse(
            fixture["wire"].encode("utf-8"), fixture["framing"], fixture["dialect"]
        )
        command = subprocess.run(
            [sys.executable, client_path, "--fixture", name, "--transcripts", fixture_path],
            capture_output=True, text=True, encoding="utf-8", timeout=10, check=False,
        )
        if command.returncode:
            raise RuntimeError(f"{name} command failed:\n{command.stderr}")
        assert json.loads(command.stdout) == results[name]
    assert results["lsp"][0]["params"]["name"] == "caf\u00e9"
    assert results["lsp"][0]["id"] == 1
    assert "id" not in results["lsp"][1]
    assert results["acp"][1]["result"]["sessionId"] == "session-1"
    assert results["codex"][0]["method"] == "thread/start"
    assert all(message["jsonrpc"] == "2.0" for message in results["codex"])

    sample = b'{"jsonrpc":"2.0","id":41,"result":null}'
    framed = b"content-length: " + str(len(sample)).encode() + b"\r\n\r\n" + sample
    assert parse(framed, "content-length", "lsp")[0]["id"] == 41
    must_reject(parse, framed[:-1], "content-length")
    must_reject(parse, b"Content-Length: 2\r\nContent-Length: 2\r\n\r\n{}", "content-length")
    must_reject(parse, b"Content-Length: 1048577\r\n\r\n", "content-length")
    must_reject(parse, b"Content-Length: nope\r\n\r\n{}", "content-length")
    must_reject(parse, b"Content-Length: 2\n\n{}", "content-length")
    must_reject(parse, b'{"id":1,"method":"x"}\n')
    must_reject(parse, b'{"jsonrpc":"1.0","id":1,"method":"x"}\n', dialect="codex")
    must_reject(parse, b'{"jsonrpc":"2.0","id":1,"result":1,"error":{}}\n')
    must_reject(parse, b'{"jsonrpc":"2.0","id":true,"method":"x"}\n')
    must_reject(parse, b'{"jsonrpc":"2.0","id":NaN,"method":"x"}\n')
    must_reject(parse, b'{"jsonrpc":"2.0","id":1e999,"method":"x"}\n')
    must_reject(parse, b'{"jsonrpc":"2.0","method":"x","params":1}\n')
    must_reject(parse, b'{"jsonrpc":"2.0","method":"x"}\xff\n')
    must_reject(parse, b"", dialect="unknown")
    assert parse(b'{"method":"other"}\n', "ndjson", "codex")[0]["method"] == "other"
    print("PASS: live fixture commands and framed/invalid transcript cases")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_bridge_parser.py PARSER TRANSCRIPTS")
    main(sys.argv[1], sys.argv[2])
