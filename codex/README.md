# Sandbox status for Codex CLI

Run these commands from this directory to install for the current user.

```sh
codex plugin marketplace add "$PWD"
codex plugin add sandbox-status@agent-sandbox
```

Open a new Codex CLI session, review the sandbox-status SessionStart hook
in /hooks and trust it. Start a fresh session to see the result.

The hook needs Python 3 and uses agent-sandbox --check on PATH. It sends
a startup message to the operator and adds the result to model context.
A missing or timed-out executable triggers the Pi launcher marker checks.
PID 1 alone can only identify bubblewrap. Unknown means the hook could
not establish the launch state. This check does not assess Codex's own
permission settings or determine which paths are writable.

Run `python3 test_status.py` here to test. Run
`python3 -I plugins/sandbox-status/hooks/status.py` for live JSON output.
To uninstall, run `codex plugin remove sandbox-status@agent-sandbox`.

## CLI footer

From this directory, register the companion provider with
`codex mcp add agent-sandbox -- python3 -I -u "$PWD/footer.py"`.
Select Agent Sandbox under /statusline → Choose a status line provider.
To restore the built-in footer select Default status line there, then
run `codex mcp remove agent-sandbox` to remove the companion.

The badge checks the MCP server's namespace at startup. Green means
inside agent-sandbox, red means outside, and yellow means unconfirmed.
Launch `codex --no-daemon` inside agent-sandbox to keep the backend in
the same namespace as the terminal. A shared server can run elsewhere.
The provider replaces the built-in footer and shows the model, reasoning
level, directory and remaining context when available.
