"""Run directly from the repository root with Python 3.12."""

import unittest

from multi_node import HOST, PEERS, RESULTS, Peer, experiment, loopback


class RoutingTests(unittest.TestCase):
    def check_delivery(self, received, chosen=None):
        for name, messages in received.items():
            self.assertEqual(messages[0], {"type": "capabilities.request", "requestId": "q-01"})
            self.assertEqual(len(messages), 2 if name == chosen else 1)
            if name == chosen:
                self.assertEqual(messages[1]["type"], "task.request")
                self.assertEqual(messages[1]["requestId"], "t-01")

    def test_only_selected_peer_gets_input(self):
        for peer in PEERS:
            with self.subTest(peer=peer.name):
                result, received = experiment(peer.capability)
                self.assertEqual(set(received), {"A", "B", "C"})
                self.check_delivery(received, peer.name)
                self.assertEqual(result["peer"], peer.name)
                self.assertEqual(result["outcome"], "succeeded")
                self.assertEqual(result["reply"]["result"], RESULTS[peer.capability])
                task = received[peer.name][1]
                self.assertEqual(task["capability"], peer.capability)
                if peer.capability == "translate":
                    self.assertEqual(task["input"]["targetLanguage"], "fr")

    def test_missing_and_wrong_case(self):
        for task in ("archive", "Summarize"):
            result, received = experiment(task)
            self.assertEqual(result, {"outcome": "no_eligible_peer"})
            self.check_delivery(received)

    def test_permission_and_configured_order(self):
        peers = (Peer("blocked", "analyze", allowed=False),
                 Peer("first", "analyze"), Peer("second", "analyze"))
        result, received = experiment("analyze", peers)
        self.assertEqual(result["peer"], "first")
        self.check_delivery(received, "first")

    def test_no_authorized_match(self):
        result, received = experiment("summarize", (Peer("blocked", "summarize", allowed=False),))
        self.assertEqual(result, {"outcome": "no_eligible_peer"})
        self.check_delivery(received)

    def test_lost_reply_does_not_trigger_failover(self):
        peers = (Peer("first", "summarize", drop_reply=True), Peer("second", "summarize"))
        result, received = experiment("summarize", peers)
        self.assertEqual(result, {"peer": "first", "outcome": "unconfirmed"})
        self.check_delivery(received, "first")

    def test_loopback_endpoints_close_on_error(self):
        with self.assertRaisesRegex(RuntimeError, "stop"):
            with loopback() as (client, server):
                self.assertEqual(client.getpeername()[0], HOST)
                self.assertEqual(server.getsockname()[0], HOST)
                raise RuntimeError("stop")
        self.assertEqual((client.fileno(), server.fileno()), (-1, -1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
