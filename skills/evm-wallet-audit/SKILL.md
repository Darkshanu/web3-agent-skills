---
name: evm-wallet-audit
description: Audit EVM wallet addresses using read-only JSON-RPC checks for native balance, transaction nonce, EOA vs contract status, and gas telemetry across Ethereum, Base, Arbitrum, Optimism, Polygon, and Injective EVM. Use when inspecting an Ethereum or EVM address.
---

# EVM Wallet Audit Skill

Use this skill whenever the user asks to inspect, verify, or audit an EVM address (`0x...`) without modifying state or handling private keys.

## Workflow
1. **Validate address format:** Ensure the address matches `0x` + 40 hexadecimal characters before calling RPC tools.
2. **Run read-only wallet inspection:**
   - If the `web3-agent-skills` MCP server is connected, call `inspect_evm_wallet`, `scan_multichain_wallet`, and `get_evm_network_stats`.
   - You can pass a preset chain alias (`ethereum`, `base`, `arbitrum`, `optimism`, `polygon`, `injective-evm`) or a custom `rpc_url`.
   - Otherwise run via CLI:
     ```bash
     python cli.py wallet <0xADDRESS> --rpc ethereum
     python cli.py multichain <0xADDRESS>
     python cli.py network --rpc ethereum
     ```
3. **Interpret results clearly:**
   - Report whether the address is an **EOA** (Externally Owned Account) or a **Contract**.
   - Report the native balance, current **nonce**, and network **gas price (Gwei)**.
   - Never ask for or accept seed phrases or private keys during an audit.
