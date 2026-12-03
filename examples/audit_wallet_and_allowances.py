"""Example workflow: audit an EVM wallet, ERC-20 token, allowance, and Injective telemetry."""

import argparse
import json
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from web3_agent_skills.rpc import (  # noqa: E402
    check_contract_safety,
    check_erc20_allowance,
    get_evm_network_stats,
    get_injective_telemetry,
    inspect_erc20_token,
    inspect_evm_wallet,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a read-only multi-chain Web3 audit workflow.")
    parser.add_argument(
        "--wallet",
        default="0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045",
        help="Owner EVM address",
    )
    parser.add_argument(
        "--token",
        default="0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        help="ERC-20 token contract (default: USDC on Ethereum)",
    )
    parser.add_argument(
        "--spender",
        default="0x000000000022D473030F116dDEE9F6B43aC78BA3",
        help="Spender contract (default: Uniswap Permit2)",
    )
    parser.add_argument("--rpc", default="ethereum", help="EVM RPC URL or chain alias")
    parser.add_argument("--inj", default=None, help="Optional Injective inj1... address")
    args = parser.parse_args()

    report = {
        "evm_network": get_evm_network_stats(rpc_url=args.rpc),
        "wallet_audit": inspect_evm_wallet(args.wallet, rpc_url=args.rpc),
        "token_audit": inspect_erc20_token(args.token, rpc_url=args.rpc),
        "spender_contract_safety": check_contract_safety(args.spender, rpc_url=args.rpc),
        "erc20_allowance": check_erc20_allowance(
            args.token, args.wallet, args.spender, rpc_url=args.rpc
        ),
        "injective_telemetry": get_injective_telemetry(address=args.inj),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
