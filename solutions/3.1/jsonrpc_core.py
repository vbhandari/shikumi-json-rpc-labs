"""Small synchronous JSON-RPC 2.0 dispatcher used by the course labs."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from inspect import signature
from typing import Any

log = logging.getLogger(__name__)


class MethodNotFound(Exception):
    """Raised internally when a request names an unregistered method."""


class RpcError(Exception):
    """A JSON-RPC error with an optional application-defined data value."""

    def __init__(self, code: int, message: str, data: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data

    def as_object(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.data is not None:
            error["data"] = self.data
        return error


Handler = Callable[..., Any]


class Dispatcher:
    """Validate and dispatch JSON-RPC requests; omit replies to notifications."""

    def __init__(self) -> None:
        self._methods: dict[str, Handler] = {}

    def method(self, name: str) -> Callable[[Handler], Handler]:
        """Register a named method as a decorator."""

        def register(handler: Handler) -> Handler:
            if not isinstance(name, str) or not name:
                raise ValueError("method name must be a non-empty string")
            if name in self._methods:
                raise ValueError(f"method already registered: {name}")
            self._methods[name] = handler
            return handler

        return register

    def register(self, name: str, handler: Handler) -> None:
        self.method(name)(handler)

    @staticmethod
    def _error(code: int, message: str, request_id: Any = None, data: Any = None) -> dict[str, Any]:
        error: dict[str, Any] = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return {"jsonrpc": "2.0", "error": error, "id": request_id}

    @staticmethod
    def _valid_id(value: Any) -> bool:
        return value is None or (
            isinstance(value, (str, int, float)) and not isinstance(value, bool)
        )

    def dispatch(self, message: Any) -> dict[str, Any] | list[dict[str, Any]] | None:
        """Return a response object, batch responses, or None for notifications."""
        if isinstance(message, list):
            if not message:
                return self._error(-32600, "Invalid Request")
            responses = [self._dispatch_one(item) for item in message]
            return [response for response in responses if response is not None] or None
        return self._dispatch_one(message)

    def _dispatch_one(self, request: Any) -> dict[str, Any] | None:
        if not isinstance(request, dict):
            return self._error(-32600, "Invalid Request")

        request_id = request.get("id")
        has_id = "id" in request
        if has_id and not self._valid_id(request_id):
            return self._error(-32600, "Invalid Request")

        if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            return self._error(-32600, "Invalid Request", request_id if has_id else None)

        method_name = request["method"]
        if not method_name:
            return self._error(-32600, "Invalid Request", request_id if has_id else None)

        # A request without an id is a notification: it must never get a response,
        # including when the method is unknown or its arguments are invalid.
        if not has_id:
            params = request.get("params")
            if "params" in request and not isinstance(params, (dict, list)):
                log.warning("invalid params on notification: %s", method_name)
                return None
            try:
                self._invoke(method_name, params)
            except Exception:
                log.exception("notification handler failed: %s", method_name)
            return None

        params = request.get("params")
        if "params" in request and not isinstance(params, (dict, list)):
            return self._error(-32600, "Invalid Request", request_id)

        try:
            result = self._invoke(method_name, params)
        except RpcError as exc:
            return self._error(exc.code, exc.message, request_id, exc.data)
        except MethodNotFound:
            return self._error(-32601, "Method not found", request_id)
        except Exception:
            log.exception("JSON-RPC method failed: %s", method_name)
            return self._error(-32603, "Internal error", request_id)

        return {"jsonrpc": "2.0", "result": result, "id": request_id}

    def _invoke(self, name: str, params: Any) -> Any:
        handler = self._methods.get(name)
        if handler is None:
            raise MethodNotFound(name)
        if isinstance(params, list):
            try:
                signature(handler).bind(*params)
            except TypeError as exc:
                raise RpcError(-32602, "Invalid params") from exc
            return handler(*params)
        if isinstance(params, dict):
            try:
                signature(handler).bind(**params)
            except TypeError as exc:
                raise RpcError(-32602, "Invalid params") from exc
            return handler(**params)
        try:
            signature(handler).bind()
        except TypeError as exc:
            raise RpcError(-32602, "Invalid params") from exc
        return handler()


def parse_and_dispatch(dispatcher: Dispatcher, line: str) -> str | None:
    """Parse one JSON text and return its compact JSON-RPC response, if any."""
    try:
        message = json.loads(line)
    except json.JSONDecodeError:
        response: Any = dispatcher._error(-32700, "Parse error")
    else:
        response = dispatcher.dispatch(message)
    if response is None:
        return None
    return json.dumps(response, separators=(",", ":"), ensure_ascii=False)
