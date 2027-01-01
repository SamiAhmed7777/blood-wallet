import sys
from pathlib import Path
from decimal import Decimal
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wallet_host as w

CHAIN = {"chain": "main", "blocks": 100, "bestblockhash": "a" * 64}
WALLET = dict(balance=Decimal("123.456789"), unconfirmed_balance=Decimal("0.000001"), immature_balance=0, stake=5, txcount=3)

def rpc(method, params=()):
    if method == "getblockchaininfo": return dict(CHAIN)
    if method == "getblockhash": return w.GENESIS
    if method == "getwalletinfo": return dict(WALLET)
    raise AssertionError(method)

class HostTests(unittest.TestCase):
    def test_exact_scale(self):
        for inp, out in [("0", 0), ("0.000001", 1), ("1.2345670", 1234567), ("9223372036854.775807", w.MAX)]:
            self.assertEqual(w.atomic(Decimal(inp)), out)
    def test_invalid_amount(self):
        for value in [None, True, 1.2, "1", Decimal("NaN"), Decimal("-1"), Decimal("0.0000001"), Decimal("1e999999"), Decimal("9223372036854.775808")]:
            with self.subTest(value=value), self.assertRaises(w.WalletError): w.atomic(value)
    def test_successful_observation(self):
        snap = w.observe(rpc)
        self.assertEqual(snap, w.Snapshot(100, "a"*64, (123456789, 1, 0, 5000000), 3))
        self.assertEqual(len(snap.wire().split()), 9)
    def test_network_collision_rejected(self):
        def different(m,p=()):
            return dict(CHAIN,chain="test") if m=="getblockchaininfo" else rpc(m,p)
        with self.assertRaises(w.WalletError): w.observe(different)
    def test_genesis_rejected(self):
        with self.assertRaises(w.WalletError):
            w.observe(lambda m,p=(): "b"*64 if m=="getblockhash" else rpc(m,p))
    def test_changed_chain(self):
        n=0
        def changing(m,p=()):
            nonlocal n
            if m=="getblockchaininfo":
                n+=1
                return dict(CHAIN, blocks=100+n)
            return rpc(m,p)
        with self.assertRaises(w.WalletError): w.observe(changing)
    def test_wallet_changes(self):
        n=0
        def changing(m,p=()):
            nonlocal n
            if m=="getwalletinfo":
                n+=1
                return dict(WALLET, txcount=n)
            return rpc(m,p)
        with self.assertRaises(w.WalletError): w.observe(changing)
    def test_missing_amount_not_zero(self):
        with self.assertRaises(w.WalletError):
            w.observe(lambda m,p=(): dict(WALLET, balance=None) if m=="getwalletinfo" else rpc(m,p))
    def test_no_write_methods(self):
        local=w.LocalClassic(12345,"fixture","fixture")
        for name in ["sendtoaddress","walletpassphrase","getnewaddress","backupwallet","dumpprivkey"]:
            with patch("http.client.HTTPConnection") as con, self.assertRaises(w.WalletError):
                local.read(name)
            con.assert_not_called()
    def test_no_redirect_or_remote(self):
        local=w.LocalClassic(12345,"fixture","fixture")
        with patch("http.client.HTTPConnection") as con:
            con.return_value.getresponse.return_value.status=302
            with self.assertRaises(w.WalletError): local.read("getwalletinfo")
            con.assert_called_once_with("127.0.0.1",12345,timeout=4)
    def test_rpc_exact_decimal(self):
        client=w.LocalClassic(12345,"fixture","fixture")
        with patch("http.client.HTTPConnection") as con:
            response=con.return_value.getresponse.return_value
            response.status=200
            response.read.return_value=b'{"id":1,"error":null,"result":{"balance":0.000001}}'
            self.assertEqual(client.read("getwalletinfo")["balance"],Decimal("0.000001"))
    def test_rpc_invalid_envelopes(self):
        for body in [b'{"id":2,"error":null,"result":0}',b'{"id":true,"error":null,"result":0}', b'{"id":1,"error":null,"result":0,"result":1}',b'{"id":1,"result":0}', b'x'*(w.MAX_BODY+1)]:
            client=w.LocalClassic(12345,"fixture","fixture")
            with patch("http.client.HTTPConnection") as con:
                response=con.return_value.getresponse.return_value
                response.status=200
                response.read.return_value=body
                with self.assertRaises(w.WalletError): client.read("getwalletinfo")
    def test_core_result_gated(self):
        snap=w.Snapshot(1,"a"*64,(1,0,1234567,0),3)
        path=Path(__file__)
        valid=b"OK\n1\n"+b"a"*64+b"\n0.000001\n0.000000\n1.234567\n0.000000\n3\n"
        with patch("subprocess.run") as cmd:
            cmd.return_value.stdout=valid
            self.assertEqual(w.evaluate(path,snap)[2],"0.000001")
            self.assertEqual(cmd.call_args.kwargs["input"],snap.wire())
            cmd.return_value.stdout=valid.replace(b"1.234567",b"1.234568")
            with self.assertRaises(w.WalletError): w.evaluate(path,snap)
            cmd.return_value.stdout=b"ERR\n"
            with self.assertRaises(w.WalletError): w.evaluate(path,snap)

if __name__=="__main__": unittest.main()
