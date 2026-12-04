"""Zero-dependency Model Context Protocol (MCP) stdio server for Web3 workflows."""

import json
import sys
from typing import Any, Dict, Optional

from . import __version__
from .rpc import (
    DEFAULT_EVM_RPC,
    DEFAULT_INJECTIVE_LCD,
    check_contract_safety,
    check_erc20_allowance,
    get_evm_network_stats,
    get_injective_telemetry,
    inspect_erc20_token,
    inspect_evm_wallet,
    scan_multichain_wallet,
)


TOOLS_SCHEMA = [
    {
        "name": "inspect_evm_wallet",
        "description": "Inspect an EVM wallet or contract address: native ETH balance, nonce, and EOA vs Contract status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "address": {"type": "string", "description": "EVM address (0x...)"},
                "rpc_url": {
                    "type": "string",
                    "description": "Optional EVM JSON-RPC URL or preset alias (ethereum, base, arbitrum, optimism, polygon, injective-evm)",
                },
            },
            "required": ["address"],
        },
    },
    {
        "name": "check_contract_safety",
        "description": "Check whether an EVM address has deployed bytecode and inspect ERC-1967 upgradeable proxy slots.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "address": {"type": "string", "description": "Contract address (0x...)"},
                "rpc_url": {
                    "type": "string",
                    "description": "Optional EVM JSON-RPC URL or preset alias",
                },
            },
            "required": ["address"],
        },
    },
    {
        "name": "inspect_erc20_token",
        "description": "Audit an ERC-20 token contract: name, symbol, decimals, total supply, bytecode presence, and ERC-1967 proxy flags.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "token_address": {
                    "type": "string",
                    "description": "ERC-20 token contract address (0x...)",
                },
                "rpc_url": {
                    "type": "string",
                    "description": "Optional EVM JSON-RPC URL or preset alias",
                },
            },
            "required": ["token_address"],
        },
    },
    {
        "name": "check_erc20_allowance",
        "description": "Inspect ERC-20 owner balance and spender allowance, flagging unlimited or over-exposed approvals.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "token_address": {
                    "type": "string",
                    "description": "ERC-20 token contract address (0x...)",
                },
                "owner_address": {
                    "type": "string",
                    "description": "Token owner wallet address (0x...)",
                },
                "spender_address": {
                    "type": "string",
                    "description": "Approved spender contract/wallet address (0x...)",
                },
                "rpc_url": {
                    "type": "string",
                    "description": "Optional EVM JSON-RPC URL or preset alias",
                },
            },
            "required": ["token_address", "owner_address", "spender_address"],
        },
    },
    {
        "name": "get_evm_network_stats",
        "description": "Fetch live EVM chain ID, latest block number, and gas price in Gwei.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rpc_url": {
                    "type": "string",
                    "description": "Optional EVM JSON-RPC URL or preset alias",
                },
            },
        },
    },
    {
        "name": "scan_multichain_wallet",
        "description": "Concurrently audit an EVM address across Ethereum, Base, Arbitrum, Optimism, Polygon, and Injective EVM.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "address": {"type": "string", "description": "EVM address (0x...)"},
                "chains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional subset of chains (ethereum, base, arbitrum, optimism, polygon, injective-evm)",
                },
            },
            "required": ["address"],
        },
    },
    {
        "name": "get_injective_telemetry",
        "description": "Fetch live Injective Mainnet chain ID, latest block height, and optional inj1... account balances.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "address": {
                    "type": "string",
                    "description": "Optional Injective bech32 address (inj1...)",
                },
                "lcd_url": {
                    "type": "string",
                    "description": "Optional Injective LCD endpoint URL",
                },
            },
        },
    },
]


def _tool_result(payload: Any, is_error: bool = False) -> Dict[str, Any]:
    text = payload if isinstance(payload, str) else json.dumps(payload, indent=2)
    result: Dict[str, Any] = {"content": [{"type": "text", "text": text}]}
    if is_error:
        result["isError"] = True
    return result


def handle_mcp_request(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Handle a single MCP JSON-RPC 2.0 request message."""
    req_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "web3-agent-skills", "version": __version__},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS_SCHEMA}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        rpc = str(args.get("rpc_url") or DEFAULT_EVM_RPC)
        try:
            if name == "inspect_evm_wallet":
                out = inspect_evm_wallet(
                    address=str(args.get("address", "")),
                    rpc_url=rpc,
                )
            elif name == "check_contract_safety":
                out = check_contract_safety(
                    address=str(args.get("address", "")),
                    rpc_url=rpc,
                )
            elif name == "inspect_erc20_token":
                out = inspect_erc20_token(
                    token_address=str(args.get("token_address", "")),
                    rpc_url=rpc,
                )
            elif name == "check_erc20_allowance":
                out = check_erc20_allowance(
                    token_address=str(args.get("token_address", "")),
                    owner_address=str(args.get("owner_address", "")),
                    spender_address=str(args.get("spender_address", "")),
                    rpc_url=rpc,
                )
            elif name == "get_evm_network_stats":
                out = get_evm_network_stats(rpc_url=rpc)
            elif name == "scan_multichain_wallet":
                chains = args.get("chains")
                out = scan_multichain_wallet(
                    address=str(args.get("address", "")),
                    chains=list(chains) if isinstance(chains, list) else None,
                )
            elif name == "get_injective_telemetry":
                addr = args.get("address")
                out = get_injective_telemetry(
                    address=str(addr) if addr else None,
                    lcd_url=str(args.get("lcd_url") or DEFAULT_INJECTIVE_LCD),
                )
            else:
                raise ValueError(f"Unknown tool: {name}")
            return {"jsonrpc": "2.0", "id": req_id, "result": _tool_result(out)}
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": _tool_result(f"Error: {exc}", is_error=True),
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> None:
    """Run the newline-delimited JSON-RPC 2.0 MCP server over stdin/stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle_mcp_request(msg)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
