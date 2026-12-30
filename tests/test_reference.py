import unittest
from blood_crypto_sdk.core import Detection, Evidence, ExplorerError
from blood_wallet.reference import WalletBridge, WalletCapabilities, Session

def chain(label="BTC", state="recognized", genesis="a"*64, network="regtest"):
    return Detection(label, state, Evidence(genesis, network, "utxo-rpc"))

class Fixture:
    def __init__(self, detection=None):
        self.source_id = "daemon-one"
        self.detection = detection or chain()
        self.capabilities = WalletCapabilities(True, True, True, True)
        self.loaded = ["test-wallet"]
        self.calls = []
    def wallet_capabilities(self):
        self.calls.append("capabilities")
        return self.capabilities
    def wallet_ids(self):
        self.calls.append("list")
        return self.loaded

class WalletTests(unittest.TestCase):
    def setUp(self):
        self.node = Fixture()
        self.bridge = WalletBridge(self.node.source_id, self.node.detection, self.node)
    def error(self, status, fn):
        with self.assertRaises(ExplorerError) as exc:
            fn()
        self.assertEqual(exc.exception.status, status)
    def test_no_wallet_probe_before_authorization(self):
        self.assertEqual(self.bridge.offer().mode, "authorization_required")
        self.assertEqual(self.node.calls, [])
    def test_auto_mode_read_only(self):
        result = self.bridge.offer(True)
        self.assertEqual(result.mode, "daemon_read_only")
        self.assertEqual(result.candidates, ("test-wallet",))
        self.assertTrue(result.read_allowed)
        self.assertFalse(result.spend_allowed)
    def test_unknown_network_still_read_only(self):
        node = Fixture(chain("Unknown blockchain", "generic"))
        offer = WalletBridge(node.source_id, node.detection, node).offer(True)
        self.assertTrue(offer.read_allowed)
        self.assertFalse(offer.spend_allowed)
    def test_ambiguous_network_still_read_only(self):
        node = Fixture(chain("Unknown blockchain", "ambiguous"))
        offer = WalletBridge(node.source_id, node.detection, node).offer(True)
        self.assertFalse(offer.spend_allowed)
    def test_node_only(self):
        self.node.capabilities = WalletCapabilities(False, False)
        self.assertEqual(self.bridge.offer(True).mode, "node_only")
        self.assertEqual(self.node.calls, ["capabilities"])
    def test_no_loaded_wallet(self):
        self.node.loaded = []
        self.assertEqual(self.bridge.offer(True).mode, "no_loaded_wallet")
    def test_multiple_wallets_require_explicit_choice(self):
        self.node.loaded = ["one", "two"]
        self.assertEqual(self.bridge.offer(True).candidates, ("one", "two"))
        self.error(404, lambda: self.bridge.select(None, True))
        self.assertEqual(self.bridge.select("two", True).wallet_id, "two")
    def test_unauthorized_selection(self):
        self.error(403, lambda: self.bridge.select("test-wallet"))
    def test_source_switch(self):
        session = self.bridge.select("test-wallet", True)
        self.node.source_id = "daemon-two"
        self.error(409, lambda: self.bridge.validate(session, True))
    def test_chain_switch_same_genesis(self):
        session = self.bridge.select("test-wallet", True)
        self.node.detection = chain(network="main")
        self.error(409, lambda: self.bridge.validate(session, True))
    def test_selected_wallet_removed(self):
        session = self.bridge.select("test-wallet", True)
        self.node.loaded = []
        self.error(409, lambda: self.bridge.validate(session, True))
    def test_session_cannot_cross_source(self):
        self.error(409, lambda: self.bridge.validate(Session("other", chain(), "test-wallet"), True))
    def test_access_revocation(self):
        session = self.bridge.select("test-wallet", True)
        self.error(403, lambda: self.bridge.validate(session, False))
    def test_valid_session(self):
        session = self.bridge.select("test-wallet", True)
        self.assertTrue(self.bridge.validate(session, True))
    def test_duplicate_wallet_ids_rejected(self):
        self.node.loaded = ["one", "one"]
        self.error(503, lambda: self.bridge.offer(True))
