#!/usr/bin/env python3
"""Echo JSON-RPC requests using NDJSON or Content-Length framing."""
import argparse
import json
import sys


def response(payload):
    request = json.loads(payload)
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or "id" not in request:
        return {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Invalid Request"}, "id": None}
    return {"jsonrpc": "2.0", "result": request.get("params", {}), "id": request["id"]}


def read_content_length(stream):
    while True:
        headers = {}
        while True:
            line = stream.readline()
            if line == b"":
                return
            if line in (b"\r\n", b"\n"):
                break
            key, sep, value = line.partition(b":")
            if not sep:
                raise ValueError("malformed header")
            headers[key.strip().lower()] = value.strip()
        length = int(headers.get(b"content-length", b"0"))
        if length <= 0 or length > 1024 * 1024:
            raise ValueError("invalid Content-Length")
        payload = stream.read(length)
        if len(payload) != length:
            raise EOFError("truncated frame")
        yield payload


def write_content_length(stream, value):
    payload = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    stream.write(f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii") + payload)
    stream.flush()


def serve(framing, source, sink):
    if framing == "ndjson":
        for line in source:
            try:
                answer = response(line)
            except (ValueError, json.JSONDecodeError):
                answer = {"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None}
            sink.write((json.dumps(answer, separators=(",", ":"), ensure_ascii=False) + "\n").encode())
            sink.flush()
    else:
        for payload in read_content_length(source):
            try:
                answer = response(payload.decode("utf-8"))
            except (UnicodeDecodeError, ValueError, json.JSONDecodeError):
                answer = {"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None}
            write_content_length(sink, answer)


def self_test():
    import io
    request = json.dumps({"jsonrpc": "2.0", "method": "echo", "params": {"s": "café"}, "id": 7}, ensure_ascii=False)
    ndjson_out = io.BytesIO()
    serve("ndjson", io.BytesIO((request + "\n").encode()), ndjson_out)
    assert json.loads(ndjson_out.getvalue())["result"] == {"s": "café"}

    content = request.encode("utf-8")
    framed = f"Content-Length: {len(content)}\r\n\r\n".encode() + content
    framed_out = io.BytesIO()
    serve("content-length", io.BytesIO(framed), framed_out)
    header, body = framed_out.getvalue().split(b"\r\n\r\n", 1)
    assert int(header.split(b":", 1)[1]) == len(body)
    assert json.loads(body)["id"] == 7


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--framing", choices=("ndjson", "content-length"), default="ndjson")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        serve(args.framing, sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    main()
