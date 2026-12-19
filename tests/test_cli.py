import contextlib
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import gme


class CliTest(unittest.TestCase):
    def test_both_summaries(self):
        buf = StringIO()
        with contextlib.redirect_stdout(buf):
            gme.main([])
        self.assertIn("3.0655", buf.getvalue())
        self.assertIn("cache + trihelix", buf.getvalue())

    def test_conversion_and_no_overwrite(self):
        with TemporaryDirectory() as directory:
            src = Path(directory) / "source"
            dst = Path(directory) / "target"
            src.write_bytes(bytes(144))
            with contextlib.redirect_stdout(StringIO()):
                gme.main(["convert-row", str(src), str(dst)])
            self.assertEqual(len(dst.read_bytes()), 84)
            dst.write_bytes(b"keep")
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(StringIO()):
                gme.main(["convert-row", str(src), str(dst)])
            self.assertEqual(dst.read_bytes(), b"keep")

    def test_reject_large_input(self):
        with TemporaryDirectory() as directory:
            src = Path(directory) / "large"
            dst = Path(directory) / "output"
            src.write_bytes(bytes(145))
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(StringIO()):
                gme.main(["convert-row", str(src), str(dst)])
            self.assertFalse(dst.exists())
