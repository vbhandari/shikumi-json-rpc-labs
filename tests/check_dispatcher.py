"""Behavioral checks for the student dispatcher; invoked with its file path."""
import importlib.util
import logging
import sys


def main(path):
    spec = importlib.util.spec_from_file_location("student_jsonrpc_core", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rpc = module.Dispatcher()
    rpc.register("subtract", lambda minuend, subtrahend: minuend - subtrahend)

    def expect(code, message, request_id):
        result = rpc.dispatch(message)
        assert result["error"]["code"] == code, result
        assert result["id"] == request_id, result

    assert rpc.dispatch({"jsonrpc": "2.0", "method": "subtract",
                         "params": [8, 3], "id": 0}) == {
        "jsonrpc": "2.0", "result": 5, "id": 0}
    assert rpc.dispatch({"jsonrpc": "2.0", "method": "subtract",
                         "params": {"minuend": 8, "subtrahend": 3}, "id": "n"}) == {
        "jsonrpc": "2.0", "result": 5, "id": "n"}
    assert rpc.dispatch({"jsonrpc": "2.0", "method": "subtract",
                         "params": [2, 1]}) is None
    logger = logging.getLogger(module.__name__)
    was_disabled = logger.disabled
    logger.disabled = True
    try:
        assert rpc.dispatch({"jsonrpc": "2.0", "method": "missing"}) is None
    finally:
        logger.disabled = was_disabled
    assert rpc.dispatch({"jsonrpc": "2.0", "method": "subtract",
                         "params": [1], "id": None})["id"] is None
    expect(-32600, {"jsonrpc": "2.0", "method": "subtract", "id": True}, None)
    expect(-32600, {"jsonrpc": "1.0", "method": "subtract", "id": 1}, 1)
    expect(-32601, {"jsonrpc": "2.0", "method": "missing", "id": 2}, 2)
    expect(-32602, {"jsonrpc": "2.0", "method": "subtract",
                    "params": [1], "id": 3}, 3)
    batch = rpc.dispatch([
        {"jsonrpc": "2.0", "method": "subtract", "params": [5, 2], "id": 4},
        {"jsonrpc": "2.0", "method": "subtract", "params": [1, 0]},
    ])
    assert len(batch) == 1 and batch[0]["id"] == 4, batch
    assert rpc.dispatch([
        {"jsonrpc": "2.0", "method": "subtract", "params": [5, 2]},
        {"jsonrpc": "2.0", "method": "subtract", "params": [1, 0]},
    ]) is None
    assert rpc.dispatch([])["error"]["code"] == -32600
    print("dispatcher checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
