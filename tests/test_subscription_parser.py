import base64
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from subscription_parser import decode_subscription, parse_subscription


UUID = "00000000-0000-4000-8000-000000000000"


class SubscriptionParserTests(unittest.TestCase):
    def test_parse_tcp_reality(self):
        uri = (
            f"vless://{UUID}@edge.example.invalid:443"
            "?encryption=none&security=reality&type=tcp"
            "&sni=cover.example.invalid&fp=chrome"
            "&pbk=FAKE_PUBLIC_KEY&sid=0123456789abcdef"
            "#TCP-Reality"
        )
        node = parse_subscription(uri)[0]
        self.assertEqual(node["type"], "vless")
        self.assertEqual(node["network"], "tcp")
        self.assertEqual(node["encryption"], "")
        self.assertEqual(node["reality-opts"]["public-key"], "FAKE_PUBLIC_KEY")
        self.assertEqual(node["reality-opts"]["short-id"], "0123456789abcdef")
        self.assertEqual(node["servername"], "cover.example.invalid")

    def test_parse_xhttp_reality(self):
        uri = (
            f"vless://{UUID}@edge.example.invalid:443"
            "?security=reality&type=xhttp&pbk=FAKE_PUBLIC_KEY"
            "&sni=cover.example.invalid&path=%2Fsample&host=cover.example.invalid"
            "&mode=auto#XHTTP-Reality"
        )
        node = parse_subscription(uri)[0]
        self.assertEqual(node["network"], "xhttp")
        self.assertEqual(node["xhttp-opts"]["path"], "/sample")
        self.assertEqual(node["xhttp-opts"]["host"], "cover.example.invalid")
        self.assertNotIn("mode", node["xhttp-opts"])  # Mihomo uses its own default for URI mode=auto.

    def test_decode_base64_subscription(self):
        uri = f"vless://{UUID}@edge.example.invalid:443?security=none&type=tcp#Example"
        encoded = base64.urlsafe_b64encode(uri.encode()).decode().rstrip("=")
        self.assertIn("vless://", decode_subscription(encoded))

    def test_duplicate_names_are_unique(self):
        uri = f"vless://{UUID}@edge.example.invalid:443?security=none&type=tcp#Same"
        nodes = parse_subscription(uri + "\n" + uri)
        self.assertEqual([n["name"] for n in nodes], ["Same", "Same-2"])

    def test_reality_requires_public_key(self):
        uri = f"vless://{UUID}@edge.example.invalid:443?security=reality&type=tcp#Missing"
        with self.assertRaisesRegex(ValueError, "公钥"):
            parse_subscription(uri)


if __name__ == "__main__":
    unittest.main()
