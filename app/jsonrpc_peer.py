"""A small thread-safe JSON-RPC client peer for the Module 3 labs."""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import CancelledError, Future, TimeoutError as FutureTimeoutError
from typing import Any


class RemoteError(Exception):
    """A JSON-RPC error returned by the peer."""

    def __init__(self, error: dict[str, Any]):
        self.code = error["code"]
        self.data = error.get("data")
        super().__init__(error["message"])


class JsonRpcPeer:
    """Correlate concurrent requests with responses received in any order.

    The transport is supplied by the caller. ``send`` must serialize writes so
    two threads cannot interleave JSON messages on a byte stream.
    """

    def __init__(self, send: Callable[[dict[str, Any]], None]):
        self._send = send
        self._lock = threading.Lock()
        self._next_id = 1
        self._pending: dict[int, Future[Any]] = {}
        self._closed: Exception | None = None

    def request(self, method: str, params: Any = None) -> tuple[int, Future[Any]]:
        with self._lock:
            if self._closed is not None:
                raise ConnectionError("peer is closed") from self._closed
            request_id = self._next_id
            self._next_id += 1
            future: Future[Any] = Future()
            self._pending[request_id] = future

        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "id": request_id}
        if params is not None:
            message["params"] = params
        try:
            self._send(message)
        except Exception as exc:
            with self._lock:
                self._pending.pop(request_id, None)
            future.set_exception(exc)
        return request_id, future

    def notify(self, method: str, params: Any = None) -> None:
        with self._lock:
            if self._closed is not None:
                raise ConnectionError("peer is closed") from self._closed
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self._send(message)

    def receive(self, message: dict[str, Any]) -> bool:
        """Resolve a matching request future; return False for an unknown id."""
        if not isinstance(message, dict):
            return False
        request_id = message.get("id")
        if isinstance(request_id, bool) or not isinstance(request_id, (int, str)):
            return False
        with self._lock:
            future = self._pending.pop(request_id, None)
        if future is None:
            return False
        if message.get("jsonrpc") != "2.0":
            future.set_exception(ValueError("response jsonrpc must be '2.0'"))
        elif "error" in message and "result" in message:
            future.set_exception(ValueError("response cannot contain both error and result"))
        elif "error" in message:
            error = message["error"]
            if (
                not isinstance(error, dict)
                or isinstance(error.get("code"), bool)
                or not isinstance(error.get("code"), int)
                or not isinstance(error.get("message"), str)
            ):
                future.set_exception(ValueError("malformed JSON-RPC error object"))
            else:
                future.set_exception(RemoteError(error))
        elif "result" in message:
            future.set_result(message["result"])
        else:
            future.set_exception(ValueError("response must contain result or error"))
        return True

    def cancel(self, request_id: int) -> bool:
        """Cancel locally and send the conventional $/cancelRequest notification."""
        with self._lock:
            future = self._pending.pop(request_id, None)
        if future is None:
            return False
        if not future.done():
            future.set_exception(CancelledError())
        self.notify("$/cancelRequest", {"id": request_id})
        return True

    def wait(self, request_id: int, future: Future[Any], timeout: float | None = None) -> Any:
        """Wait for a call; on timeout, discard it and notify the remote peer."""
        try:
            return future.result(timeout=timeout)
        except FutureTimeoutError:
            if future.done():
                return future.result()
            with self._lock:
                pending = self._pending.pop(request_id, None)
            if pending is None:
                if future.done():
                    return future.result()
            else:
                if not pending.done():
                    pending.set_exception(FutureTimeoutError("JSON-RPC request timed out"))
                self.notify("$/cancelRequest", {"id": request_id})
            raise

    def close(self, reason: Exception | None = None) -> None:
        """Fail every outstanding call after transport EOF or shutdown."""
        error = reason or EOFError("JSON-RPC transport closed")
        with self._lock:
            if self._closed is not None:
                return
            self._closed = error
            pending, self._pending = self._pending, {}
        for future in pending.values():
            if not future.done():
                future.set_exception(ConnectionError("JSON-RPC transport closed"))

    @property
    def pending_count(self) -> int:
        with self._lock:
            return len(self._pending)
