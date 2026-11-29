"""Behavioral checks for a student peer, loaded from its file path."""
import importlib.util
import sys
from concurrent.futures import CancelledError


def main(path):
    spec = importlib.util.spec_from_file_location("student_jsonrpc_peer", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sent = []
    peer = module.JsonRpcPeer(sent.append)

    first_id, first = peer.request("first")
    second_id, second = peer.request("second")
    assert peer.receive({"jsonrpc": "2.0", "id": second_id, "result": "two"})
    assert peer.receive({"jsonrpc": "2.0", "id": first_id, "result": "one"})
    assert first.result() == "one" and second.result() == "two"
    assert peer.receive({"jsonrpc": "2.0", "id": 999, "result": None}) is False

    error_id, remote_error = peer.request("remote-error")
    assert peer.receive({"jsonrpc": "2.0", "id": error_id, "error": {
        "code": -32001, "message": "unavailable", "data": {"retry": False},
    }})
    try:
        remote_error.result()
    except module.RemoteError as exc:
        assert exc.code == -32001 and exc.data == {"retry": False}
    else:
        raise AssertionError("remote error did not become RemoteError")

    cancel_id, cancelled = peer.request("slow")
    assert peer.cancel(cancel_id)
    assert "id" not in sent[-1] and sent[-1]["method"] == "$/cancelRequest"
    try:
        cancelled.result()
    except CancelledError:
        pass
    else:
        raise AssertionError("cancelled call did not fail")
    assert sent[-1]["params"]["id"] == cancel_id

    timeout_id, timed_out = peer.request("timeout")
    try:
        peer.wait(timeout_id, timed_out, timeout=0.001)
    except TimeoutError:
        pass
    else:
        raise AssertionError("call did not time out")
    assert peer.pending_count == 0
    assert sent[-1]["method"] == "$/cancelRequest"
    assert sent[-1]["params"]["id"] == timeout_id
    assert peer.receive({"jsonrpc": "2.0", "id": timeout_id, "result": "late"}) is False

    _, pending = peer.request("wait")
    peer.close()
    try:
        pending.result()
    except (ConnectionError, EOFError):
        pass
    else:
        raise AssertionError("pending call did not fail on EOF")
    try:
        peer.request("after-close")
    except ConnectionError:
        pass
    else:
        raise AssertionError("closed peer accepted a new request")
    print("peer checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
