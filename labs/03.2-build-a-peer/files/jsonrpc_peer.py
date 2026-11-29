"""Implement a JSON-RPC client peer here using only the Python standard library."""


class RemoteError(Exception):
    def __init__(self, error):
        raise NotImplementedError("TODO: expose the remote code, message, and data")


class JsonRpcPeer:
    def __init__(self, send):
        self.send = send
        self.pending = {}

    def request(self, method, params=None):
        raise NotImplementedError("TODO: allocate an ID, remember a Future, and send a request")

    def receive(self, message):
        raise NotImplementedError("TODO: resolve the matching pending call")

    def cancel(self, request_id):
        raise NotImplementedError("TODO: remove the call and send a cancellation notification")

    def wait(self, request_id, future, timeout=None):
        raise NotImplementedError("TODO: wait for a result and cancel on timeout")

    def close(self):
        raise NotImplementedError("TODO: fail all pending calls on EOF")

    @property
    def pending_count(self):
        raise NotImplementedError("TODO: report the number of pending requests")
