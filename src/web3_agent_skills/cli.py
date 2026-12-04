"""Command-line interface for Web3 Agent Skills and MCP server."""

import argparse
import json
import sys
from typing import List, Optional

from .mcp_server import serve_stdio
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="web3-agent-skills",
        description="Web3 Agent Skills CLI & MCP JSON-RPC 2.0 server.",
    )
    parser.add_argument(
        "--mcp",
        action="store_true",
        help="Run as an MCP stdio server for Claude Code, Cursor, Gemini CLI, and Antigravity.",
    )

    sub = parser.add_subparsers(dest="command")

    wallet_p = sub.add_parser("wallet", help="Inspect an EVM wallet address")
    wallet_p.add_argument("address", help="EVM address (0x...)")
    wallet_p.add_argument(
        "--rpc", default=DEFAULT_EVM_RPC, help="EVM JSON-RPC URL or chain alias"
    )

    contract_p = sub.add_parser("contract", help="Check contract bytecode and proxy slot")
    contract_p.add_argument("address", help="Contract address (0x...)")
    contract_p.add_argument(
        "--rpc", default=DEFAULT_EVM_RPC, help="EVM JSON-RPC URL or chain alias"
    )

    token_p = sub.add_parser("token", help="Inspect ERC-20 token metadata and safety")
    token_p.add_argument("address", help="ERC-20 token contract address (0x...)")
    token_p.add_argument(
        "--rpc", default=DEFAULT_EVM_RPC, help="EVM JSON-RPC URL or chain alias"
    )

    allow_p = sub.add_parser("allowance", help="Check ERC-20 spender allowance risk")
    allow_p.add_argument("token", help="ERC-20 token address (0x...)")
    allow_p.add_argument("owner", help="Token owner wallet address (0x...)")
    allow_p.add_argument("spender", help="Approved spender address (0x...)")
    allow_p.add_argument(
        "--rpc", default=DEFAULT_EVM_RPC, help="EVM JSON-RPC URL or chain alias"
    )

    net_p = sub.add_parser("network", help="Fetch live EVM chain ID, block, and gas")
    net_p.add_argument(
        "--rpc", default=DEFAULT_EVM_RPC, help="EVM JSON-RPC URL or chain alias"
    )

    mc_p = sub.add_parser("multichain", help="Scan an EVM wallet across multiple chains")
    mc_p.add_argument("address", help="EVM address (0x...)")
    mc_p.add_argument(
        "--chains",
        nargs="+",
        default=None,
        help="Optional chain aliases (ethereum base arbitrum optimism polygon injective-evm)",
    )

    inj_p = sub.add_parser("injective", help="Fetch live Injective Mainnet telemetry")
    inj_p.add_argument(
        "--address", default=None, help="Optional Injective inj1... address"
    )
    inj_p.add_argument("--lcd", default=DEFAULT_INJECTIVE_LCD, help="Injective LCD URL")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.mcp:
        serve_stdio()
        return 0

    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command == "wallet":
            result = inspect_evm_wallet(args.address, rpc_url=args.rpc)
        elif args.command == "contract":
            result = check_contract_safety(args.address, rpc_url=args.rpc)
        elif args.command == "token":
            result = inspect_erc20_token(args.address, rpc_url=args.rpc)
        elif args.command == "allowance":
            result = check_erc20_allowance(
                args.token, args.owner, args.spender, rpc_url=args.rpc
            )
        elif args.command == "network":
            result = get_evm_network_stats(rpc_url=args.rpc)
        elif args.command == "multichain":
            result = scan_multichain_wallet(args.address, chains=args.chains)
        elif args.command == "injective":
            result = get_injective_telemetry(address=args.address, lcd_url=args.lcd)
        else:
            parser.print_help()
            return 1
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
