"""Minimal zero-dependency ABI encoder/decoder for read-only ERC-20 eth_call queries."""

from typing import Optional

ERC20_SELECTORS = {
    "name": "0x06fdde03",
    "symbol": "0x95d89b41",
    "decimals": "0x313ce567",
    "totalSupply": "0x18160ddd",
    "balanceOf": "0x70a08231",
    "allowance": "0xdd62ed3e",
}


def encode_address_arg(address: str) -> str:
    """Encode an EVM 0x-address into a 32-byte left-padded ABI word."""
    clean = address.strip().lower()
    if clean.startswith("0x"):
        clean = clean[2:]
    if len(clean) != 40:
        raise ValueError(f"Expected 20-byte address hex, got length {len(clean)}")
    return clean.rjust(64, "0")


def encode_call(selector_name: str, *addresses: str) -> str:
    """Build ABI-encoded calldata for a supported ERC-20 selector."""
    if selector_name not in ERC20_SELECTORS:
        raise ValueError(f"Unsupported selector: {selector_name}")
    encoded_args = "".join(encode_address_arg(addr) for addr in addresses)
    return ERC20_SELECTORS[selector_name] + encoded_args


def decode_uint256(hex_data: Optional[str]) -> int:
    """Decode a 32-byte ABI uint256 return payload into an integer."""
    if not hex_data or hex_data == "0x":
        return 0
    clean = hex_data[2:] if hex_data.startswith("0x") else hex_data
    if not clean:
        return 0
    return int(clean[:64], 16)


def decode_abi_string(hex_data: Optional[str]) -> Optional[str]:
    """Decode either a dynamic ABI string or a fixed bytes32 ASCII/UTF-8 string."""
    if not hex_data or hex_data == "0x":
        return None
    clean = hex_data[2:] if hex_data.startswith("0x") else hex_data
    if len(clean) < 64:
        return None

    try:
        raw_bytes = bytes.fromhex(clean)
    except ValueError:
        return None

    # Dynamic ABI string: 32-byte offset (usually 0x20), 32-byte length, UTF-8 bytes
    if len(raw_bytes) >= 64:
        offset = int.from_bytes(raw_bytes[0:32], "big")
        if offset == 32 and len(raw_bytes) >= 64:
            str_len = int.from_bytes(raw_bytes[32:64], "big")
            payload = raw_bytes[64 : 64 + str_len]
            text = payload.decode("utf-8", errors="replace").strip("\x00").strip()
            if text:
                return text

    # Fallback: fixed bytes32 string (e.g. legacy tokens like MKR)
    fixed = raw_bytes[:32].rstrip(b"\x00").decode("utf-8", errors="replace").strip()
    return fixed or None
