"""Regression: a fake self-test must not satisfy the external framing checker."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class FramingCheckerTests(unittest.TestCase):
    def test_self_test_cannot_hide_broken_wire_output(self):
        checker = Path(__file__).with_name("check_stdio_framing.py")
        with tempfile.TemporaryDirectory() as directory:
            server = Path(directory) / "fake_server.py"
            server.write_text(
                "import sys\n"
                "if '--self-test' in sys.argv: sys.exit(0)\n"
                "print('debug output instead of JSON')\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(checker), str(server)],
                capture_output=True, timeout=10, check=False,
            )
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
