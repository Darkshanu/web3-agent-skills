import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from web3_agent_skills.abi import (  # noqa: E402
    decode_abi_string,
    decode_uint256,
    encode_call,
)
from web3_agent_skills.cli import main as cli_main  # noqa: E402
from web3_agent_skills.mcp_server import handle_mcp_request  # noqa: E402
from web3_agent_skills.rpc import (  # noqa: E402
    PUBLIC_EVM_RPCS,
    check_contract_safety,
    check_erc20_allowance,
    get_injective_telemetry,
    inspect_erc20_token,
    inspect_evm_wallet,
    resolve_rpc_url,
    scan_multichain_wallet,
    validate_evm_address,
    validate_injective_address,
)


def _encode_abi_string(value: str) -> str:
    raw = value.encode("utf-8")
    offset = (32).to_bytes(32, "big")
    length = len(raw).to_bytes(32, "big")
    padded = raw + b"\x00" * ((32 - len(raw) % 32) % 32)
    return "0x" + (offset + length + padded).hex()


def _encode_uint256(value: int) -> str:
    return "0x" + value.to_bytes(32, "big").hex()


class ValidationAndAbiTests(unittest.TestCase):
    def test_valid_evm_address(self):
        addr = "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
        self.assertEqual(validate_evm_address(addr), addr)

    def test_invalid_evm_address_raises(self):
        with self.assertRaises(ValueError):
            validate_evm_address("0x1234")

    def test_valid_injective_address(self):
        addr = "inj1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqe2hm49"
        self.assertEqual(validate_injective_address(addr), addr)

    def test_invalid_injective_address_raises(self):
        with self.assertRaises(ValueError):
            validate_injective_address("0x1234")

    def test_resolve_rpc_alias_and_invalid_url(self):
        self.assertEqual(resolve_rpc_url("base"), PUBLIC_EVM_RPCS["base"])
        self.assertEqual(resolve_rpc_url("https://rpc.example.com"), "https://rpc.example.com")
        with self.assertRaises(ValueError):
            resolve_rpc_url("ftp://bad-rpc.local")

    def test_abi_encode_and_decode(self):
        calldata = encode_call("balanceOf", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045")
        self.assertTrue(calldata.startswith("0x70a08231"))
        self.assertEqual(len(calldata), 10 + 64)
        self.assertEqual(decode_uint256(_encode_uint256(42_000_000)), 42_000_000)
        self.assertEqual(decode_abi_string(_encode_abi_string("USD Coin")), "USD Coin")
        bytes32_mkr = "0x" + b"MKR".ljust(32, b"\x00").hex()
        self.assertEqual(decode_abi_string(bytes32_mkr), "MKR")


class RpcHelpersTests(unittest.TestCase):
    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_inspect_evm_wallet_eoa(self, mock_rpc):
        mock_rpc.side_effect = ["0xde0b6b3a7640000", "0x5", "0x"]
        res = inspect_evm_wallet("0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045")
        self.assertEqual(res["account_type"], "EOA")
        self.assertEqual(res["balance_eth"], 1.0)
        self.assertEqual(res["nonce"], 5)

    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_check_contract_safety_proxy_detection(self, mock_rpc):
        impl_slot = "0x0000000000000000000000001111111111111111111111111111111111111111"
        mock_rpc.side_effect = ["0x60806040", impl_slot]
        res = check_contract_safety("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
        self.assertTrue(res["has_bytecode"])
        self.assertEqual(res["bytecode_bytes"], 4)
        self.assertTrue(res["is_proxy"])
        self.assertEqual(res["proxy_type"], "ERC-1967")
        self.assertTrue(res["is_erc1967_proxy"])
        self.assertEqual(
            res["implementation_address"],
            "0x1111111111111111111111111111111111111111",
        )

    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_check_contract_safety_eip1167_minimal_proxy(self, mock_rpc):
        clone_bytecode = (
            "0x363d3d373d3d3d363d73"
            "3333333333333333333333333333333333333333"
            "5af43d82803e903d91602b57fd5bf3"
        )
        mock_rpc.return_value = clone_bytecode
        res = check_contract_safety("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
        self.assertTrue(res["is_proxy"])
        self.assertEqual(res["proxy_type"], "EIP-1167-MinimalProxy")
        self.assertEqual(
            res["implementation_address"],
            "0x3333333333333333333333333333333333333333",
        )

    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_check_contract_safety_erc1967_beacon_proxy(self, mock_rpc):
        zero_slot = "0x" + ("0" * 64)
        beacon_slot = "0x0000000000000000000000004444444444444444444444444444444444444444"
        mock_rpc.side_effect = ["0x60806040", zero_slot, beacon_slot]
        res = check_contract_safety("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
        self.assertTrue(res["is_proxy"])
        self.assertEqual(res["proxy_type"], "ERC-1967-Beacon")
        self.assertEqual(
            res["implementation_address"],
            "0x4444444444444444444444444444444444444444",
        )

    @patch("web3_agent_skills.rpc.inspect_evm_wallet")
    def test_scan_multichain_wallet(self, mock_inspect):
        def _fake_inspect(addr, rpc_url):
            if rpc_url == "base":
                raise RuntimeError("RPC timeout")
            return {
                "address": addr,
                "account_type": "EOA",
                "balance_wei": "1000000000000000000",
                "balance_eth": 1.0,
                "nonce": 3,
                "rpc_url": PUBLIC_EVM_RPCS[rpc_url],
            }

        mock_inspect.side_effect = _fake_inspect
        res = scan_multichain_wallet(
            "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045",
            chains=["ethereum", "base"],
        )
        self.assertEqual(res["chains_scanned"], 2)
        self.assertEqual(res["chains_succeeded"], 1)
        self.assertEqual(res["active_chains"], ["ethereum"])
        self.assertFalse(res["results"][1]["ok"])

    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_inspect_erc20_token_metadata_and_proxy(self, mock_rpc):
        impl_slot = "0x0000000000000000000000002222222222222222222222222222222222222222"
        mock_rpc.side_effect = [
            "0x60806040",  # eth_getCode
            impl_slot,  # eth_getStorageAt (ERC-1967)
            _encode_abi_string("USD Coin"),  # name()
            _encode_abi_string("USDC"),  # symbol()
            _encode_uint256(6),  # decimals()
            _encode_uint256(1_000_000 * 10**6),  # totalSupply()
        ]
        res = inspect_erc20_token("0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48")
        self.assertTrue(res["is_contract"])
        self.assertEqual(res["name"], "USD Coin")
        self.assertEqual(res["symbol"], "USDC")
        self.assertEqual(res["decimals"], 6)
        self.assertEqual(res["total_supply"], 1_000_000.0)
        self.assertTrue(res["is_erc1967_proxy"])

    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_check_erc20_allowance_unlimited_flagged(self, mock_rpc):
        max_uint256 = (1 << 256) - 1
        mock_rpc.side_effect = [
            _encode_abi_string("USDC"),  # symbol()
            _encode_uint256(6),  # decimals()
            _encode_uint256(10_000_000 * 10**6),  # totalSupply()
            _encode_uint256(250 * 10**6),  # balanceOf(owner)
            _encode_uint256(max_uint256),  # allowance(owner, spender)
        ]
        res = check_erc20_allowance(
            "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
            "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045",
            "0x000000000022D473030F116dDEE9F6B43aC78BA3",
        )
        self.assertTrue(res["is_unlimited"])
        self.assertEqual(res["risk_level"], "UNLIMITED")
        self.assertEqual(res["owner_balance"], 250.0)

    @patch("web3_agent_skills.rpc.evm_rpc_call")
    def test_check_erc20_allowance_zero(self, mock_rpc):
        mock_rpc.side_effect = [
            _encode_abi_string("USDC"),
            _encode_uint256(6),
            _encode_uint256(10_000_000 * 10**6),
            _encode_uint256(500 * 10**6),
            _encode_uint256(0),
        ]
        res = check_erc20_allowance(
            "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
            "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045",
            "0x000000000022D473030F116dDEE9F6B43aC78BA3",
        )
        self.assertFalse(res["is_unlimited"])
        self.assertEqual(res["risk_level"], "NONE")

    @patch("web3_agent_skills.rpc._http_json")
    def test_get_injective_telemetry_with_balance(self, mock_http):
        mock_http.side_effect = [
            {
                "block": {
                    "header": {
                        "chain_id": "injective-1",
                        "height": "98765432",
                        "time": "2026-12-03T00:00:00Z",
                    }
                }
            },
            {
                "balances": [
                    {"denom": "inj", "amount": "2500000000000000000"},
                ]
            },
        ]
        res = get_injective_telemetry("inj1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqe2hm49")
        self.assertEqual(res["chain_id"], "injective-1")
        self.assertEqual(res["latest_height"], 98765432)
        self.assertEqual(res["inj_balance"], 2.5)


class McpServerAndCliTests(unittest.TestCase):
    def test_initialize_ping_and_list_tools(self):
        init_res = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "web3-agent-skills")

        ping_res = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})
        self.assertEqual(ping_res["result"], {})

        list_res = handle_mcp_request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        tool_names = [t["name"] for t in list_res["result"]["tools"]]
        self.assertEqual(
            set(tool_names),
            {
                "inspect_evm_wallet",
                "check_contract_safety",
                "inspect_erc20_token",
                "check_erc20_allowance",
                "get_evm_network_stats",
                "scan_multichain_wallet",
                "get_injective_telemetry",
            },
        )

    def test_unknown_method_returns_error(self):
        res = handle_mcp_request({"jsonrpc": "2.0", "id": 4, "method": "does/not/exist"})
        self.assertEqual(res["error"]["code"], -32601)

    def test_invalid_tool_call_returns_is_error(self):
        res = handle_mcp_request(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "missing_tool", "arguments": {}},
            }
        )
        self.assertTrue(res["result"]["isError"])

    @patch("web3_agent_skills.cli.inspect_evm_wallet")
    def test_cli_wallet_json_output(self, mock_inspect):
        mock_inspect.return_value = {"address": "0x0", "account_type": "EOA"}
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli_main(["wallet", "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["account_type"], "EOA")


class SkillsFrontmatterTests(unittest.TestCase):
    def test_all_skills_have_valid_frontmatter(self):
        skills_dir = os.path.join(ROOT_DIR, "skills")
        entries = sorted(os.listdir(skills_dir))
        self.assertGreaterEqual(len(entries), 4)
        for name in entries:
            skill_md = os.path.join(skills_dir, name, "SKILL.md")
            self.assertTrue(os.path.isfile(skill_md), f"Missing SKILL.md in {name}")
            with open(skill_md, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertTrue(content.startswith("---\n"), f"{name} missing YAML start")
            self.assertIn(f"name: {name}", content)
            self.assertIn("description:", content)


if __name__ == "__main__":
    unittest.main()
