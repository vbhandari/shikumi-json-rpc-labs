import json
import unittest

from app.jsonrpc_core import Dispatcher, RpcError, parse_and_dispatch
from app.jsonrpc_peer import JsonRpcPeer, RemoteError


class DispatcherTests(unittest.TestCase):
    def setUp(self):
        self.rpc = Dispatcher()
        self.rpc.register("subtract", lambda minuend, subtrahend: minuend - subtrahend)

    def test_positional_and_named_params(self):
        positional = self.rpc.dispatch(
            {"jsonrpc": "2.0", "method": "subtract", "params": [8, 3], "id": 1}
        )
        named = self.rpc.dispatch(
            {"jsonrpc": "2.0", "method": "subtract", "params": {"minuend": 8, "subtrahend": 3}, "id": 2}
        )
        self.assertEqual(positional, {"jsonrpc": "2.0", "result": 5, "id": 1})
        self.assertEqual(named, {"jsonrpc": "2.0", "result": 5, "id": 2})

    def test_notification_has_no_response(self):
        self.assertIsNone(self.rpc.dispatch(
            {"jsonrpc": "2.0", "method": "subtract", "params": [2, 1]}
        ))
        with self.assertLogs("app.jsonrpc_core", level="WARNING"):
            self.assertIsNone(self.rpc.dispatch(
                {"jsonrpc": "2.0", "method": "subtract", "params": None}
            ))

    def test_standard_errors(self):
        cases = [
            ([], -32600),
            ({"jsonrpc": "1.0", "method": "subtract", "id": 1}, -32600),
            ({"jsonrpc": "2.0", "method": "missing", "id": 2}, -32601),
            ({"jsonrpc": "2.0", "method": "subtract", "params": {"extra": 1}, "id": 3}, -32602),
        ]
        for request, code in cases:
            response = self.rpc.dispatch(request)
            self.assertEqual(response["error"]["code"], code)

    def test_batch_omits_notifications_and_rejects_empty_batch(self):
        result = self.rpc.dispatch(
            [
                {"jsonrpc": "2.0", "method": "subtract", "params": [9, 4], "id": "call"},
                {"jsonrpc": "2.0", "method": "subtract", "params": [1, 2]},
                7,
            ]
        )
        self.assertEqual(result, [
            {"jsonrpc": "2.0", "result": 5, "id": "call"},
            {"jsonrpc": "2.0", "error": {"code": -32600, "message": "Invalid Request"}, "id": None},
        ])
        self.assertEqual(self.rpc.dispatch([])["error"]["code"], -32600)

    def test_parse_error_and_application_error(self):
        self.assertEqual(json.loads(parse_and_dispatch(self.rpc, "{") )["error"]["code"], -32700)
        self.rpc.register("fail", lambda: (_ for _ in ()).throw(RpcError(-32001, "not found")))
        self.assertEqual(
            self.rpc.dispatch({"jsonrpc": "2.0", "method": "fail", "id": 9})["error"]["code"],
            -32001,
        )


class PeerTests(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.peer = JsonRpcPeer(self.sent.append)

    def test_out_of_order_responses_are_correlated(self):
        first_id, first = self.peer.request("first")
        second_id, second = self.peer.request("second")
        self.assertTrue(self.peer.receive({"jsonrpc": "2.0", "id": second_id, "result": "second"}))
        self.assertTrue(self.peer.receive({"jsonrpc": "2.0", "id": first_id, "result": "first"}))
        self.assertEqual(first.result(), "first")
        self.assertEqual(second.result(), "second")
        self.assertEqual(self.peer.pending_count, 0)

    def test_remote_error_and_unknown_response(self):
        request_id, future = self.peer.request("fail")
        self.assertFalse(self.peer.receive({"jsonrpc": "2.0", "id": 999, "result": None}))
        self.assertFalse(self.peer.receive({"jsonrpc": "2.0", "id": [], "result": None}))
        self.peer.receive({
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32000, "message": "no"},
        })
        with self.assertRaises(RemoteError):
            future.result()

    def test_cancel_is_a_notification_and_eof_fails_pending_calls(self):
        request_id, future = self.peer.request("slow")
        self.assertTrue(self.peer.cancel(request_id))
        self.assertNotIn("id", self.sent[-1])
        self.assertEqual(self.sent[-1]["method"], "$/cancelRequest")
        with self.assertRaises(Exception):
            future.result()

        _, outstanding = self.peer.request("also-slow")
        self.peer.close()
        with self.assertRaises(ConnectionError):
            outstanding.result()
        with self.assertRaises(ConnectionError):
            self.peer.request("after-close")

    def test_timeout_removes_pending_call_and_notifies_peer(self):
        request_id, future = self.peer.request("slow")
        with self.assertRaises(TimeoutError):
            self.peer.wait(request_id, future, timeout=0.001)
        self.assertEqual(self.peer.pending_count, 0)
        self.assertEqual(self.sent[-1]["method"], "$/cancelRequest")
        with self.assertRaises(TimeoutError):
            future.result()


if __name__ == "__main__":
    unittest.main()
