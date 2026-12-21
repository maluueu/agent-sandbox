"""A Codex statusline provider using newline-delimited MCP over stdio."""

import json
from pathlib import Path
import runpy
import sys

# The outer namespace lasts for the lifetime of the stdio process.
detector = Path(__file__).parent / "plugins/sandbox-status/hooks/status.py"
status = runpy.run_path(str(detector))["detect"]()



URI = "ui://agent-sandbox/footer"
TOOL = {
    "name": "statusline",
    "title": "Agent Sandbox",
    "description": "Display the outer agent-sandbox status and thread details in the footer.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}


def render(state):
    """Return the UI tree for this resource read's thread."""
    thread = state.get("thread", {})
    model = thread.get("model", {})
    name = model.get("display_name") or "Codex"
    if effort := model.get("reasoning_level"):
        name += f" {effort}"
    color, label = {
        "inside": ("success", "🔒 sandboxed"),
        "outside": ("danger", "⚠ no sandbox"),
    }.get(status, ("warning", "⚠ sandbox unconfirmed"))
    children = [
        {"type": "badge", "props": {"color": color}, "children": [label]},
        {"type": "text", "props": {"color": "status-model"}, "children": [name]},
    ]
    if cwd := thread.get("workspace", {}).get("cwd"):
        children.append({"type": "text", "props": {"color": "status-path"},
                         "children": [Path(cwd).name or cwd]})
    used = thread.get("usage", {}).get("context", {}).get("used_percentage")
    if used is not None:
        children.append({"type": "text", "props": {"color": "status-usage"},
                         "children": [f"{max(0, 100 - used):.0f}% left"]})
    return {
        "type": "row",
        "props": {"gap": 1, "rowGap": 0, "wrap": "wrap"},
        "children": children,
    }


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "agent-sandbox", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {
            "content": [{"type": "text", "text": f"The statusline resource is {URI}."}]
        }
    if method == "resources/list":
        return {
            "resources": [
                {"name": "footer", "uri": URI, "mimeType": "application/json"}
            ]
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(
                request.get("method"), str
            ):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
