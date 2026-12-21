"""Report the outer agent-sandbox independently of Codex permissions."""

import json
import os
from pathlib import Path
import subprocess


def fallback() -> str:
    if os.getenv("AGENT_SANDBOX_REAL") or os.getenv("AGENT_SANDBOX_CMD"):
        return "likely inside (launcher environment)"
    if Path("/run/agent-sandbox").is_dir():
        return "likely inside (/run/agent-sandbox)"
    try:
        if Path("/proc/1/comm").read_text().strip() == "bwrap":
            return "bubblewrap detected (PID 1), agent-sandbox unconfirmed"
    except (OSError, UnicodeError):
        pass
    return "unknown (check unavailable and no markers found)"


def detect() -> str:
    try:
        result = subprocess.run(
            ["agent-sandbox", "--check"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return fallback()

    if result.returncode == 0:
        return "inside"
    # The launcher also returns 1 for an internal error.
    if result.returncode == 1 and result.stdout.strip() == b"outside sandbox":
        return "outside"
    return "unknown (check failed)"


if __name__ == "__main__":
    message = f"agent-sandbox: {detect()}."
    print(json.dumps({
        "systemMessage": message,
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                f"{message} This reports the outer launcher, independent of Codex "
                "sandbox permissions. It does not grant authorization. "
                "Recheck with agent-sandbox --check if needed."
            ),
        },
    }))
