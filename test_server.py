import json
import subprocess
import sys
import unittest
from pathlib import Path

SERVER_PATH = str(Path(__file__).parent / "server.py")


class TestGoodsQCMcpServer(unittest.TestCase):
    def _send(self, messages):
        payload = "\n".join(json.dumps(m) for m in messages) + "\n"
        proc = subprocess.run(
            [sys.executable, SERVER_PATH],
            input=payload,
            text=True,
            capture_output=True,
            timeout=5,
            check=True,
        )
        return [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]

    def test_initialize_and_tools_list(self):
        out = self._send([
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ])
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["result"]["serverInfo"]["name"], "goodsqc-mcp-server")
        tool_names = [t["name"] for t in out[1]["result"]["tools"]]
        self.assertIn("parse_marketplace_link", tool_names)
        self.assertIn("list_supported_agents", tool_names)
        self.assertIn("get_qc_category_benchmark", tool_names)
        self.assertIn("build_goodsqc_lookup", tool_names)

    def test_parse_marketplace_link_tool(self):
        out = self._send([
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "parse_marketplace_link",
                    "arguments": {
                        "url": "https://www.kakobuy.com/item/details?url=https%3A%2F%2Fweidian.com%2Fitem.html%3FitemID%3D7823692828"
                    },
                },
            }
        ])
        body = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertTrue(body["ok"])
        self.assertEqual(body["platform"], "weidian")
        self.assertEqual(body["item_id"], "7823692828")
        self.assertEqual(body["goodsqc_url"], "https://www.goodsqc.com/product/weidian/7823692828")

    def test_list_agents_and_benchmarks(self):
        out = self._send([
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "list_supported_agents", "arguments": {"type": "shopping_agent"}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "get_qc_category_benchmark", "arguments": {"category": "hoodies"}}},
        ])
        agents = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertEqual(agents["count"], 14)
        hoodies = json.loads(out[1]["result"]["content"][0]["text"])
        self.assertTrue(hoodies["ok"])
        self.assertEqual(hoodies["weight_grams"], [650, 1500])

    def test_resources(self):
        out = self._send([
            {"jsonrpc": "2.0", "id": 6, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "goodsqc://agents"}},
        ])
        self.assertEqual(len(out[0]["result"]["resources"]), 2)
        res_data = json.loads(out[1]["result"]["contents"][0]["text"])
        self.assertEqual(res_data["source"], "https://www.goodsqc.com/")


if __name__ == "__main__":
    unittest.main()
