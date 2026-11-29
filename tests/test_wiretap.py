import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIRETAP = os.path.join(REPO, "bin", "wiretap")

ECHO = (
    "import sys, json\n"
    "for line in sys.stdin:\n"
    "    msg = json.loads(line)\n"
    "    print(json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': msg['params']}), flush=True)\n"
    "    print('debug: handled', file=sys.stderr, flush=True)\n"
)


class WiretapTest(unittest.TestCase):
    def test_passes_bytes_through_and_logs_both_directions(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "wire.log")
            req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "echo", "params": [1, 2]})
            proc = subprocess.run(
                [sys.executable, WIRETAP, "--log", log, "--", sys.executable, "-c", ECHO],
                input=(req + "\nnot json\n").encode(),
                capture_output=True,
                timeout=20,
            )
            out = proc.stdout.decode().splitlines()
            self.assertEqual(json.loads(out[0]), {"jsonrpc": "2.0", "id": 1, "result": [1, 2]})
            self.assertIn("debug: handled", proc.stderr.decode())
            with open(log, encoding="utf-8") as f:
                text = f.read()
            self.assertIn(f"--> {req}", text)
            self.assertIn('<-- {"jsonrpc": "2.0", "id": 1, "result": [1, 2]}', text)
            self.assertIn("!! --> not json", text)
            self.assertIn("err debug: handled", text)


if __name__ == "__main__":
    unittest.main()
