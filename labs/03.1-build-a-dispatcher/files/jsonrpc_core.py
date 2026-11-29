"""Implement a JSON-RPC 2.0 dispatcher here. Keep this file dependency-free."""


class RpcError(Exception):
    # TODO: store code, message, optional data
    pass


class Dispatcher:
    def __init__(self):
        # TODO: registry for method name -> callable
        pass

    def register(self, name, handler):
        raise NotImplementedError("TODO")

    def dispatch(self, message):
        """Return response object/list, or None for a notification."""
        raise NotImplementedError("TODO")
