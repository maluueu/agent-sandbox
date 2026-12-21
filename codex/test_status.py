"""Run with python3 test_status.py from the marketplace root."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SandboxStatus(unittest.TestCase):
    def probe(self, script=None, **markers):
        with tempfile.TemporaryDirectory() as directory:
            if script:
                executable = Path(directory) / "agent-sandbox"
                executable.write_text('#!/bin/sh\n[ "$1" = --check ] || exit 2\n' + script)
                executable.chmod(0o700)
            output = subprocess.check_output(
                [sys.executable, "-I", "plugins/sandbox-status/hooks/status.py"],
                env={"PATH": directory, **markers},
                timeout=5,
            )
        result = json.loads(output)
        hook = result["hookSpecificOutput"]
        self.assertEqual(hook["hookEventName"], "SessionStart")
        self.assertTrue(hook["additionalContext"].startswith(result["systemMessage"]))
        return result["systemMessage"]

    def test_inside(self):
        self.assertEqual(self.probe("exit 0"), "agent-sandbox: inside.")

    def test_outside_overrides_markers(self):
        self.assertEqual(self.probe("echo outside sandbox; exit 1", AGENT_SANDBOX_CMD="x"),
                         "agent-sandbox: outside.")

    def test_error(self):
        self.assertIn("unknown", self.probe("exit 1"))

    def test_missing(self):
        self.assertIn("likely inside", self.probe(AGENT_SANDBOX_REAL="x"))

    def test_timeout(self):
        self.assertIn("likely inside", self.probe("exec /bin/sleep 10", AGENT_SANDBOX_CMD="x"))


if __name__ == "__main__":
    unittest.main()
