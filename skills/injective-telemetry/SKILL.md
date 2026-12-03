---
name: injective-telemetry
description: Query live Injective Mainnet chain telemetry, latest block height, timestamp, and optional inj1... bank balances over Cosmos LCD REST endpoints.
---

# Injective Telemetry Skill

Use this skill when checking Injective chain health, latest block height, or read-only `inj1...` account balances.

## Workflow
1. **Fetch live Injective LCD telemetry:**
   - Call the `get_injective_telemetry` MCP tool, or run:
     ```bash
     python cli.py injective
     python cli.py injective --address <inj1ADDRESS>
     ```
2. **Report exact verified values:**
   - `chain_id` (e.g. `injective-1`)
   - `latest_height` and `block_time`
   - `inj_balance` and `balances` list if an `inj1...` address was supplied.
3. **Custom endpoint support:** Set `INJECTIVE_LCD_URL` or pass `--lcd` if querying testnet or a private node.
