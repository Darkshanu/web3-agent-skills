# Example Workflows

Runnable scripts and agent prompt recipes demonstrating `web3-agent-skills`.

## 1. End-to-End Wallet, ERC-20 & Injective Audit (Python)

Run against live public RPC/LCD endpoints:

```bash
python examples/audit_wallet_and_allowances.py
```

Or pass custom addresses/chains:

```bash
python examples/audit_wallet_and_allowances.py \
  --wallet 0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045 \
  --token 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 \
  --spender 0x000000000022D473030F116dDEE9F6B43aC78BA3 \
  --rpc ethereum
```

## 2. MCP Stdio Handshake & Tool Discovery Smoke Test

Spawns `python cli.py --mcp` and runs `initialize` + `tools/list` over stdin/stdout:

```bash
python examples/mcp_stdio_smoke.py
```

## 3. Agent Prompt Recipes (Claude Code / Cursor / Gemini CLI / Antigravity)

- **Wallet + Gas Audit:**
  > "Audit `0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045` on Ethereum and check current gas prices."
- **ERC-20 Token & Approval Risk Check:**
  > "Verify token `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`, check if it's an upgradeable proxy, and inspect my allowance for Permit2 (`0x000000000022D473030F116dDEE9F6B43aC78BA3`)."
- **Injective Telemetry:**
  > "Check live Injective Mainnet block height and inspect `inj1...` bank balances."
