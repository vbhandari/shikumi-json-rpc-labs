"""Probe the course's reference dispatcher with the Lab 1.2 fixtures."""

import argparse
from pathlib import Path

from jsonrpc_core import Dispatcher, RpcError, parse_and_dispatch


def fail():
    raise RpcError(-32001, "Demo application error")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", default="requests.jsonl")
    args = parser.parse_args()
    dispatcher = Dispatcher()
    dispatcher.register("subtract", lambda minuend, subtrahend: minuend - subtrahend)
    dispatcher.register("fail", fail)
    for line in Path(args.requests).read_text(encoding="utf-8").splitlines():
        response = parse_and_dispatch(dispatcher, line)
        if response is not None:
            print(response)


if __name__ == "__main__":
    main()
