---
name: contract-safety-check
description: Perform read-only pre-interaction safety checks on EVM smart contracts, including bytecode verification, EIP-1167 minimal proxy clone detection, and ERC-1967 implementation/beacon proxy slot inspection. Use before interacting with an unfamiliar contract address.
---

# Contract Safety Check Skill

Use this skill before approving tokens or sending transactions to an unfamiliar EVM contract address.

## Workflow
1. **Verify deployed bytecode & proxy status:**
   - Call the `check_contract_safety` MCP tool, or run:
     ```bash
     python cli.py contract <0xCONTRACT_ADDRESS>
     ```
2. **Check red flags:**
   - **`has_bytecode: false`:** Address is an EOA or self-destructed — do not treat it as an active smart contract.
   - **`is_proxy: true` (`ERC-1967`, `ERC-1967-Beacon`, or `EIP-1167-MinimalProxy`):** Contract delegates execution to `implementation_address`. Warn the user to inspect the target implementation, proxy admin ownership, and timelock controls before trusting it.
3. **Summarize safely:** Present bytecode size, proxy implementation address (if any), and explicit warnings.
