"""Local, read-only Triangles Classic adapter; no wallet file or key access."""
from dataclasses import dataclass
from decimal import Decimal
import base64
import http.client
import json
import re
import subprocess
from pathlib import Path

GENESIS = "7e7a6e4dd5fe895106fca912dfbacaeaf2a89e76c6a588df8ff96e0e18b96021"
MAX = 2**63 - 1
MAX_COUNT = 2**31 - 1
MAX_BODY = 256 * 1024
BALANCE_FIELDS = ("balance", "unconfirmed_balance", "immature_balance", "stake")

class WalletError(Exception):
    """Only public, non-sensitive messages are displayed."""

def atomic(value):
    if type(value) is int:
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite():
        raise WalletError("Missing or invalid monetary amount.")
    sign, digits, exponent = value.as_tuple()
    if sign and value != 0:
        raise WalletError("Negative wallet balance.")
    if len(digits) > 30 or abs(exponent) > 30:
        raise WalletError("Unsupported monetary amount.")
    coefficient = int("".join(map(str, digits)))
    power = exponent + 6
    if power >= 0:
        result = coefficient * 10**power
    else:
        result, remainder = divmod(coefficient, 10**(-power))
        if remainder:
            raise WalletError("Amount is not an exact microTRI value.")
    if not 0 <= result <= MAX:
        raise WalletError("Monetary amount outside supported range.")
    return result

def count(value):
    if type(value) is not int or not 0 <= value <= MAX_COUNT:
        raise WalletError("Invalid height or wallet transaction count.")
    return value

def block_hash(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise WalletError("Invalid block identity.")
    return value

def exact_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise WalletError("Duplicate RPC response field.")
        result[key] = value
    return result

class LocalClassic:
    """Fixed loopback address, no redirect, proxy, method guessing or writes."""
    def __init__(self, port, username, password):
        if type(port) is not int or not 1 <= port <= 65535:
            raise WalletError("Invalid local RPC port.")
        if not username or not password or ":" in username:
            raise WalletError("Enter the isolated Classic RPC credentials.")
        self.port = port
        self.auth = base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
        self.sequence = 0

    def read(self, method, params=()):
        allowed = {("getblockchaininfo", ()), ("getwalletinfo", ()), ("getblockhash", (0,))}
        if (method, params) not in allowed:
            raise WalletError("RPC method not permitted by this preview.")
        self.sequence += 1
        request = json.dumps({"method": method, "params": list(params), "id": self.sequence})
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=4)
        try:
            conn.request("POST", "/", body=request, headers={
                "Content-Type": "application/json",
                "Authorization": "Basic " + self.auth,
                "Connection": "close",
            })
            response = conn.getresponse()
            if response.status != 200:
                raise WalletError("Classic RPC refused the request.")
            raw = response.read(MAX_BODY + 1)
            if len(raw) > MAX_BODY:
                raise WalletError("RPC response exceeds the preview limit.")
            data = json.loads(raw, parse_float=Decimal, object_pairs_hook=exact_object)
            if (not isinstance(data, dict) or type(data.get("id")) is not int
                    or data["id"] != self.sequence or "error" not in data
                    or data["error"] is not None or "result" not in data):
                raise WalletError("Invalid or unsuccessful Classic RPC response.")
            return data["result"]
        except WalletError:
            raise
        except (OSError, ValueError, http.client.HTTPException):
            raise WalletError("Local Classic RPC unavailable or invalid.") from None
        finally:
            conn.close()

@dataclass(frozen=True)
class Snapshot:
    height: int
    tip: str
    balances: tuple
    transactions: int

    def wire(self):
        return " ".join(map(str, ("main", GENESIS, self.height, self.tip,
                                  *self.balances, self.transactions))).encode("ascii")

def observe(read):
    def chain():
        info = read("getblockchaininfo")
        if not isinstance(info, dict) or info.get("chain") != "main":
            raise WalletError("Expected Triangles mainnet; testnet is not accepted.")
        if read("getblockhash", (0,)) != GENESIS:
            raise WalletError("Wrong Triangles genesis.")
        height = count(info.get("blocks"))
        tip = block_hash(info.get("bestblockhash"))
        return height, tip
    def wallet():
        info = read("getwalletinfo")
        if not isinstance(info, dict):
            raise WalletError("Classic wallet not available.")
        return tuple(atomic(info.get(name)) for name in BALANCE_FIELDS), count(info.get("txcount"))
    # A defensive consistency check, not proof of atomic state or chain validity.
    a = chain()
    w = wallet()
    w2 = wallet()
    b = chain()
    if a != b or w != w2:
        raise WalletError("Chain or wallet changed during refresh. Try again.")
    return Snapshot(*a, *w)

def demo():
    return Snapshot(2200000, "1" * 64, (1234567, 12, 0, 2500000), 7)

def evaluate(core, snapshot):
    try:
        path = Path(core).resolve(strict=True)
        if not path.is_file():
            raise WalletError("Select the locally built Blood core executable.")
        run = subprocess.run([str(path)], input=snapshot.wire(), capture_output=True,
                             timeout=5, check=True)
        if len(run.stdout) > 1024:
            raise WalletError("Unexpected Blood core output.")
        lines = run.stdout.decode("ascii").splitlines()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        raise WalletError("Blood core could not validate the snapshot.") from None
    if (len(lines) != 8 or lines[0] != "OK" or lines[1] != str(snapshot.height)
            or lines[2] != snapshot.tip or lines[7] != str(snapshot.transactions)):
        raise WalletError("Blood core refused the snapshot.")
    # Verify the native component returned precisely the observed atomic values.
    for value, rendered in zip(snapshot.balances, lines[3:7]):
        whole, fractional = divmod(value, 1000000)
        if rendered != f"{whole}.{fractional:06d}":
            raise WalletError("Blood core returned an inconsistent amount.")
    return lines[1:]
