import json
import unittest

from automation.gateway import Gateway, GatewayError, Grant, client_ip, parse_client


class FakeNDS:
    def __init__(self):
        self.state = "Preauthenticated"
        self.calls = []

    def __call__(self, argv):
        self.calls.append(argv)
        if argv[0] == "json":
            return json.dumps({"ip": argv[1], "state": self.state})
        if argv[0] == "auth":
            self.state = "Authenticated"
        if argv[0] == "deauth":
            self.state = "Preauthenticated"
        return "ok"


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeNDS()
        self.gateway = Gateway(self.fake)
        self.ip = "172.30.81.11"

    def test_grant(self):
        self.assertEqual(self.gateway.grant(Grant(self.ip)), "authorized")
        self.assertIn(["auth", self.ip, "5", "512", "1024"], self.fake.calls)
        self.assertTrue(self.gateway.authorized(self.ip))

    def test_grant_idempotent(self):
        self.gateway.grant(Grant(self.ip))
        self.assertIn("already", self.gateway.grant(Grant(self.ip)))
        self.assertEqual(sum(c[0] == "auth" for c in self.fake.calls), 1)

    def test_revoke(self):
        self.gateway.grant(Grant(self.ip))
        self.assertEqual(self.gateway.revoke(self.ip), "revoked")
        self.assertFalse(self.gateway.authorized(self.ip))

    def test_invalid(self):
        for value in ["127.0.0.1", "172.30.81.2", "172.30.81.11; id", "::1"]:
            with self.assertRaises(ValueError):
                client_ip(value)
        with self.assertRaises(ValueError):
            Grant(self.ip, 0)

    def test_unrecognized_schema(self):
        with self.assertRaises(GatewayError):
            parse_client('{"other":"data"}', self.ip)

    def test_no_auth_if_state_unexpected(self):
        self.fake.state = "Trusted"
        with self.assertRaises(GatewayError):
            self.gateway.grant(Grant(self.ip))
        self.assertFalse(any(c[0] == "auth" for c in self.fake.calls))

    def test_failed_postcondition(self):
        def fake(argv):
            return json.dumps({"ip": self.ip, "state": "Preauthenticated"})
        with self.assertRaises(GatewayError):
            Gateway(fake).grant(Grant(self.ip))

    def test_nested_json(self):
        self.assertEqual(parse_client(json.dumps({"clients": [{"ip": self.ip,
                         "state": "Authenticated"}]}), self.ip)["state"], "Authenticated")

if __name__ == "__main__":
    unittest.main()
