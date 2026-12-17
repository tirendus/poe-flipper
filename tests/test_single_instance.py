"""Single-instance guard: a second process must see the first one's mutex,
and must get it once the first lets go (self-update restart) or dies."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import flipper  # noqa: E402

# not the real name: the suite must pass while the app itself is running
NAME = f"Local\\PoEFlipper.Test.{os.getpid()}"
CHILD = ("import sys; sys.path.insert(0, sys.argv[1]); import flipper; "
         "i = flipper.SingleInstance(sys.argv[2]); "
         "print(i.acquire(), flush=True); sys.stdin.read()")


class SingleInstanceTest(unittest.TestCase):
    def spawn(self):
        p = subprocess.Popen([sys.executable, "-c", CHILD, str(ROOT), NAME],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             text=True)
        self.addCleanup(p.communicate)
        return p, p.stdout.readline().strip() == "True"

    def test_second_process_refused_until_release(self):
        mine = flipper.SingleInstance(NAME)
        self.addCleanup(mine.release)
        self.assertTrue(mine.acquire())
        self.assertFalse(self.spawn()[1])
        mine.release()
        self.assertTrue(self.spawn()[1])

    def test_freed_when_holder_exits(self):
        mine = flipper.SingleInstance(NAME)
        self.addCleanup(mine.release)
        child, got = self.spawn()
        self.assertTrue(got)
        self.assertFalse(mine.acquire())
        child.stdin.close()
        child.wait(10)
        child.stdin = None
        self.assertTrue(mine.acquire())


if __name__ == "__main__":
    unittest.main()
