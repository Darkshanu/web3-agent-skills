"""Offline smoke test that spawns the MCP stdio server and verifies initialize + tools/list."""

import json
import os
import subprocess
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI_PATH = os.path.join(ROOT_DIR, "cli.py")


def main() -> int:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
    ]
    stdin_payload = "\n".join(json.dumps(req) for req in requests) + "\n"

    proc = subprocess.run(
        [sys.executable, CLI_PATH, "--mcp"],
        input=stdin_payload,
        text=True,
        capture_output=True,
        check=True,
        timeout=15,
    )
    responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(responses) == 3, f"Expected 3 JSON-RPC responses, got {len(responses)}"
    assert responses[0]["result"]["serverInfo"]["name"] == "web3-agent-skills"
    assert responses[1]["result"] == {}
    tool_names = [tool["name"] for tool in responses[2]["result"]["tools"]]
    print(f"MCP stdio smoke check passed ({len(tool_names)} tools): {', '.join(tool_names)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
