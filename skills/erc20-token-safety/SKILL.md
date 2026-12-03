---
name: erc20-token-safety
description: Audit ERC-20 token contracts and wallet spender allowances using read-only eth_call queries. Detects missing metadata, ERC-1967 proxy contracts, and unlimited or over-exposed token approvals. Use before swapping, staking, or signing ERC-20 approvals.
---

# ERC-20 Token Safety & Allowance Skill

Use this skill whenever the user wants to verify an ERC-20 token contract or audit token approvals (`allowance`) granted to a DeFi router or spender contract.

## Workflow
1. **Audit the ERC-20 token contract:**
   - Call `inspect_erc20_token` via MCP, or run:
     ```bash
     python cli.py token <0xTOKEN_ADDRESS> --rpc ethereum
     ```
   - Review `name`, `symbol`, `decimals`, `total_supply`, `is_erc1967_proxy`, and any `warnings`.
2. **Audit spender allowance exposure (when owner & spender are known):**
   - Call `check_erc20_allowance` via MCP, or run:
     ```bash
     python cli.py allowance <0xTOKEN> <0xOWNER> <0xSPENDER> --rpc ethereum
     ```
   - Highlight the returned `risk_level`:
     - `UNLIMITED` — Unlimited approval (`uint256` max range); strongly recommend revoking or capping.
     - `HIGH` — Allowance meets or exceeds total token supply.
     - `ELEVATED` — Allowance exceeds the wallet's current balance (future deposits are exposed).
     - `LOW` / `NONE` — Bounded or zero active allowance.
3. **Summarize safely:** Present raw vs formatted amounts, proxy flags, and actionable revocation guidance without ever requesting private keys.
