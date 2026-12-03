"""Zero-dependency EVM JSON-RPC, ERC-20 safety, and Injective LCD telemetry helpers."""

import json
import os
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from .abi import decode_abi_string, decode_uint256, encode_call

PUBLIC_EVM_RPCS: Dict[str, str] = {
    "ethereum": "https://ethereum-rpc.publicnode.com",
    "base": "https://base-rpc.publicnode.com",
    "arbitrum": "https://arbitrum-one-rpc.publicnode.com",
    "optimism": "https://optimism-rpc.publicnode.com",
    "polygon": "https://polygon-bor-rpc.publicnode.com",
    "injective-evm": "https://sentry.evm-rpc.injective.network",
}

DEFAULT_EVM_RPC = os.environ.get("WEB3_RPC_URL", PUBLIC_EVM_RPCS["ethereum"])
DEFAULT_INJECTIVE_LCD = os.environ.get(
    "INJECTIVE_LCD_URL", "https://sentry.lcd.injective.network"
)

EVM_ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
INJ_ADDRESS_RE = re.compile(r"^inj1[0-9a-z]{38}$")
ERC1967_IMPL_SLOT = (
    "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
)
UNLIMITED_ALLOWANCE_THRESHOLD = 1 << 255


def validate_http_url(url: str) -> str:
    """Validate that a URL uses http/https with a non-empty host."""
    cleaned = (url or "").strip()
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid RPC/LCD URL: {url}")
    return cleaned


def resolve_rpc_url(rpc_or_chain: Optional[str]) -> str:
    """Resolve a preset chain alias (e.g. 'base') or validate a full RPC URL."""
    if not rpc_or_chain:
        return DEFAULT_EVM_RPC
    key = rpc_or_chain.strip().lower()
    if key in PUBLIC_EVM_RPCS:
        return PUBLIC_EVM_RPCS[key]
    return validate_http_url(rpc_or_chain)


def validate_evm_address(address: str) -> str:
    """Validate 0x + 40 hex character EVM address format."""
    addr = (address or "").strip()
    if not EVM_ADDRESS_RE.match(addr):
        raise ValueError(
            "Invalid EVM address format (expected 0x followed by 40 hex characters)."
        )
    return addr


def validate_injective_address(address: str) -> str:
    """Validate inj1... bech32 Injective address format."""
    addr = (address or "").strip()
    if not INJ_ADDRESS_RE.match(addr):
        raise ValueError("Invalid Injective address format (expected inj1... bech32).")
    return addr


def _http_json(
    url: str, payload: Optional[Dict[str, Any]] = None, timeout: int = 12
) -> Any:
    safe_url = validate_http_url(url)
    headers = {
        "User-Agent": "web3-agent-skills/0.1.0",
        "Accept": "application/json",
    }
    data = None
    method = "GET"
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
        method = "POST"

    req = urllib.request.Request(safe_url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def evm_rpc_call(
    method: str, params: List[Any], rpc_url: str = DEFAULT_EVM_RPC
) -> Any:
    """Execute a JSON-RPC 2.0 request against an EVM RPC endpoint or chain alias."""
    resolved = resolve_rpc_url(rpc_url)
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    response = _http_json(resolved, payload=body)
    if "error" in response:
        err = response["error"]
        msg = (
            err.get("message", "Unknown JSON-RPC error")
            if isinstance(err, dict)
            else str(err)
        )
        raise RuntimeError(f"RPC error ({method}): {msg}")
    return response.get("result")


def _safe_eth_call(
    to_address: str, calldata: str, rpc_url: str
) -> Optional[str]:
    try:
        return evm_rpc_call(
            "eth_call",
            [{"to": to_address, "data": calldata}, "latest"],
            rpc_url=rpc_url,
        )
    except RuntimeError:
        return None


def _format_token_units(raw_amount: int, decimals: int) -> float:
    scale = 10 ** max(0, min(decimals, 36))
    return round(raw_amount / scale, 6)


def get_evm_network_stats(rpc_url: str = DEFAULT_EVM_RPC) -> Dict[str, Any]:
    """Return chain ID, latest block number, and current gas price in Gwei."""
    resolved = resolve_rpc_url(rpc_url)
    block_hex = evm_rpc_call("eth_blockNumber", [], rpc_url=resolved)
    gas_hex = evm_rpc_call("eth_gasPrice", [], rpc_url=resolved)
    chain_hex = evm_rpc_call("eth_chainId", [], rpc_url=resolved)
    return {
        "chain_id": int(chain_hex, 16),
        "latest_block": int(block_hex, 16),
        "gas_price_gwei": round(int(gas_hex, 16) / 10**9, 3),
        "rpc_url": resolved,
    }


def inspect_evm_wallet(
    address: str, rpc_url: str = DEFAULT_EVM_RPC
) -> Dict[str, Any]:
    """Audit an EVM address for native balance, nonce, and EOA vs Contract status."""
    addr = validate_evm_address(address)
    resolved = resolve_rpc_url(rpc_url)
    wei_hex = evm_rpc_call("eth_getBalance", [addr, "latest"], rpc_url=resolved)
    nonce_hex = evm_rpc_call(
        "eth_getTransactionCount", [addr, "latest"], rpc_url=resolved
    )
    code_hex = evm_rpc_call("eth_getCode", [addr, "latest"], rpc_url=resolved)

    wei = int(wei_hex, 16)
    has_code = bool(code_hex and code_hex != "0x")
    return {
        "address": addr,
        "account_type": "Contract" if has_code else "EOA",
        "balance_wei": str(wei),
        "balance_eth": round(wei / 10**18, 6),
        "nonce": int(nonce_hex, 16),
        "rpc_url": resolved,
    }


def check_contract_safety(
    address: str, rpc_url: str = DEFAULT_EVM_RPC
) -> Dict[str, Any]:
    """Inspect deployed bytecode size and ERC-1967 upgradeable proxy storage slot."""
    addr = validate_evm_address(address)
    resolved = resolve_rpc_url(rpc_url)
    code_hex = evm_rpc_call("eth_getCode", [addr, "latest"], rpc_url=resolved)
    has_bytecode = bool(code_hex and code_hex != "0x")
    bytecode_bytes = (len(code_hex) - 2) // 2 if has_bytecode else 0

    impl_raw = "0x" + ("0" * 64)
    if has_bytecode:
        impl_raw = evm_rpc_call(
            "eth_getStorageAt",
            [addr, ERC1967_IMPL_SLOT, "latest"],
            rpc_url=resolved,
        )

    impl_tail = (impl_raw or "")[-40:]
    is_erc1967_proxy = len(impl_tail) == 40 and impl_tail != ("0" * 40)
    impl_address = f"0x{impl_tail}" if is_erc1967_proxy else None

    warnings: List[str] = []
    if not has_bytecode:
        warnings.append("Address has no deployed bytecode (EOA or self-destructed).")
    if is_erc1967_proxy:
        warnings.append(
            "ERC-1967 upgradeable proxy detected; verify implementation ownership and timelock."
        )

    return {
        "address": addr,
        "has_bytecode": has_bytecode,
        "bytecode_bytes": bytecode_bytes,
        "is_erc1967_proxy": is_erc1967_proxy,
        "implementation_address": impl_address,
        "warnings": warnings,
        "rpc_url": resolved,
    }


def inspect_erc20_token(
    token_address: str, rpc_url: str = DEFAULT_EVM_RPC
) -> Dict[str, Any]:
    """Inspect ERC-20 metadata, supply, bytecode presence, and upgradeability flags."""
    token = validate_evm_address(token_address)
    resolved = resolve_rpc_url(rpc_url)
    safety = check_contract_safety(token, rpc_url=resolved)

    warnings = list(safety["warnings"])
    if not safety["has_bytecode"]:
        return {
            "token_address": token,
            "is_contract": False,
            "name": None,
            "symbol": None,
            "decimals": None,
            "total_supply_raw": "0",
            "total_supply": 0.0,
            "is_erc1967_proxy": False,
            "implementation_address": None,
            "warnings": warnings,
            "rpc_url": resolved,
        }

    name = decode_abi_string(_safe_eth_call(token, encode_call("name"), resolved))
    symbol = decode_abi_string(_safe_eth_call(token, encode_call("symbol"), resolved))
    decimals_hex = _safe_eth_call(token, encode_call("decimals"), resolved)
    supply_hex = _safe_eth_call(token, encode_call("totalSupply"), resolved)

    decimals = decode_uint256(decimals_hex) if decimals_hex else None
    total_supply_raw = decode_uint256(supply_hex) if supply_hex else 0

    if not name or not symbol:
        warnings.append("Missing or non-standard ERC-20 name/symbol metadata.")
    if decimals is None:
        warnings.append("Token did not return standard decimals(); verify ABI.")
    elif decimals > 18:
        warnings.append(f"Unusually high decimals ({decimals}); verify formatting.")
    if total_supply_raw == 0:
        warnings.append("Token totalSupply() is 0 or reverted.")

    effective_decimals = decimals if decimals is not None else 18
    return {
        "token_address": token,
        "is_contract": True,
        "name": name,
        "symbol": symbol,
        "decimals": decimals,
        "total_supply_raw": str(total_supply_raw),
        "total_supply": _format_token_units(total_supply_raw, effective_decimals),
        "is_erc1967_proxy": safety["is_erc1967_proxy"],
        "implementation_address": safety["implementation_address"],
        "warnings": warnings,
        "rpc_url": resolved,
    }


def check_erc20_allowance(
    token_address: str,
    owner_address: str,
    spender_address: str,
    rpc_url: str = DEFAULT_EVM_RPC,
) -> Dict[str, Any]:
    """Check ERC-20 owner balance, spender allowance, and approval exposure risk."""
    token = validate_evm_address(token_address)
    owner = validate_evm_address(owner_address)
    spender = validate_evm_address(spender_address)
    resolved = resolve_rpc_url(rpc_url)

    symbol = decode_abi_string(_safe_eth_call(token, encode_call("symbol"), resolved))
    decimals_hex = _safe_eth_call(token, encode_call("decimals"), resolved)
    decimals = decode_uint256(decimals_hex) if decimals_hex else 18
    supply_raw = decode_uint256(_safe_eth_call(token, encode_call("totalSupply"), resolved))
    balance_raw = decode_uint256(
        _safe_eth_call(token, encode_call("balanceOf", owner), resolved)
    )
    allowance_raw = decode_uint256(
        _safe_eth_call(token, encode_call("allowance", owner, spender), resolved)
    )

    warnings: List[str] = []
    if allowance_raw == 0:
        risk_level = "NONE"
        recommendation = "No active allowance granted to this spender."
    elif allowance_raw >= UNLIMITED_ALLOWANCE_THRESHOLD:
        risk_level = "UNLIMITED"
        warnings.append(
            "Spender holds an unlimited (uint256 max-range) ERC-20 approval."
        )
        recommendation = "Revoke or cap allowance to the exact amount needed."
    elif supply_raw > 0 and allowance_raw >= supply_raw:
        risk_level = "HIGH"
        warnings.append("Spender allowance meets or exceeds total token supply.")
        recommendation = "Reduce allowance to a tight operational limit."
    elif allowance_raw > balance_raw:
        risk_level = "ELEVATED"
        warnings.append(
            "Spender allowance exceeds current owner token balance; future deposits are exposed."
        )
        recommendation = "Consider lowering allowance to match expected usage."
    else:
        risk_level = "LOW"
        recommendation = "Allowance is bounded within current owner balance."

    return {
        "token_address": token,
        "symbol": symbol,
        "decimals": decimals,
        "owner_address": owner,
        "spender_address": spender,
        "owner_balance_raw": str(balance_raw),
        "owner_balance": _format_token_units(balance_raw, decimals),
        "allowance_raw": str(allowance_raw),
        "allowance": _format_token_units(allowance_raw, decimals),
        "is_unlimited": allowance_raw >= UNLIMITED_ALLOWANCE_THRESHOLD,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "warnings": warnings,
        "rpc_url": resolved,
    }


def get_injective_telemetry(
    address: Optional[str] = None, lcd_url: str = DEFAULT_INJECTIVE_LCD
) -> Dict[str, Any]:
    """Fetch Injective Mainnet block telemetry and optional inj1... bank balances."""
    base = validate_http_url(lcd_url).rstrip("/")
    latest_block = _http_json(
        f"{base}/cosmos/base/tendermint/v1beta1/blocks/latest"
    )
    header = latest_block.get("block", {}).get("header", {})
    result: Dict[str, Any] = {
        "chain_id": header.get("chain_id"),
        "latest_height": int(header.get("height") or 0),
        "block_time": header.get("time"),
        "lcd_url": base,
    }

    if address:
        inj_addr = validate_injective_address(address)
        bal_data = _http_json(
            f"{base}/cosmos/bank/v1beta1/balances/{inj_addr}"
        )
        balances = bal_data.get("balances", [])
        inj_balance = 0.0
        for coin in balances:
            if coin.get("denom") == "inj":
                inj_balance = round(int(coin.get("amount", "0")) / 10**18, 6)
                break
        result["address"] = inj_addr
        result["inj_balance"] = inj_balance
        result["balances"] = balances

    return result
