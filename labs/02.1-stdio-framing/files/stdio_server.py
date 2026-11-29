#!/usr/bin/env python3
"""Starter: implement the NDJSON and Content-Length loops."""
import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--framing", choices=("ndjson", "content-length"), default="ndjson")
    parser.add_argument("--self-test", action="store_true")
    parser.parse_args()
    raise NotImplementedError("TODO: parse frames, handle one JSON-RPC request, and write one response")


if __name__ == "__main__":
    main()
