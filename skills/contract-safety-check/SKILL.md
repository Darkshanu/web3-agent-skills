---
name: contract-safety-check
description: Perform read-only pre-interaction safety checks on EVM smart contracts, including bytecode verification and ERC-1967 upgradeable proxy slot inspection. Use before interacting with an unfamiliar contract address.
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
   - **`is_erc1967_proxy: true`:** Contract is an upgradeable proxy pointing to `implementation_address`. Warn the user to inspect proxy admin ownership and timelock controls before trusting it.
3. **Summarize safely:** Present bytecode size, proxy implementation address (if any), and explicit warnings.
