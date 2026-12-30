import unittest
from blood_crypto_sdk.core import Evidence, ExplorerError, Detection
from blood_crypto_sdk.profiles import CoinProfile
from blood_wallet.activation import ActivationSet
from blood_wallet.reference import WalletBridge, WalletCapabilities

def profile(i,ticker,genesis,status="approved"):
    return CoinProfile(i,ticker,ticker,Evidence(genesis,"main","utxo-rpc"),8,status,{"primary":"#123456","accent":"#abcdef","logo":"fixture.png","rights":"fixture"})

class Fixture:
    def __init__(self,evidence):
        self.source_id="daemon"
        self.detection=Detection("EX","recognized",evidence)
    def wallet_capabilities(self): return WalletCapabilities(True,True)
    def wallet_ids(self): return ["test-wallet"]

class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.a=profile("a-main","AA","a"*64)
        self.b=profile("b-main","BB","b"*64)
        self.c=profile("c-main","CC","c"*64,"candidate")
        self.s=ActivationSet([self.a,self.b,self.c])
    def test_empty_by_default(self): self.assertEqual(self.s.active(),())
    def test_candidate_hidden(self): self.assertEqual({p.id for p in self.s.available()},{"a-main","b-main"})
    def test_explicit_opt_in(self):
        with self.assertRaises(ExplorerError): self.s.activate("a-main")
        self.s.activate("a-main",True)
        self.assertEqual(self.s.active(),(self.a,))
    def test_other_coin_inactive(self):
        self.s.activate("a-main",True)
        with self.assertRaises(ExplorerError): self.s.authorize_chain("b-main",self.b.evidence)
    def test_wrong_chain(self):
        self.s.activate("a-main",True)
        with self.assertRaises(ExplorerError): self.s.authorize_chain("a-main",self.b.evidence)
    def test_single_coin_mode(self):
        s=ActivationSet([self.a,self.b],single_coin="a-main")
        self.assertEqual(s.available(),(self.a,)); self.assertEqual(s.active(),())
        with self.assertRaises(ExplorerError): s.activate("b-main",True)
        s.activate("a-main",True)
        self.assertEqual(s.active(),(self.a,))
    def test_brand_does_not_define_identity(self):
        self.s.activate("a-main",True)
        self.assertEqual(self.s.authorize_chain("a-main",self.a.evidence).brand["primary"],"#123456")
    def test_deactivation_revokes(self):
        self.s.activate("a-main",True); self.s.deactivate("a-main")
        with self.assertRaises(ExplorerError): self.s.authorize_chain("a-main",self.a.evidence)
    def test_session_gated_and_revoked(self):
        node=Fixture(self.a.evidence); bridge=WalletBridge(node.source_id,node.detection,node)
        with self.assertRaises(ExplorerError): self.s.authorize_wallet("a-main",bridge,"test-wallet",True)
        self.s.activate("a-main",True)
        session=self.s.authorize_wallet("a-main",bridge,"test-wallet",True)
        self.assertTrue(self.s.validate_session("a-main",bridge,session))
        self.s.deactivate("a-main")
        with self.assertRaises(ExplorerError): self.s.validate_session("a-main",bridge,session)
