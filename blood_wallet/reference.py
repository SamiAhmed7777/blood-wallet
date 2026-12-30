"""Offline wallet selection and read-only permission contract.

No RPC transport, key storage, wallet mutation or transaction signing.
"""
from dataclasses import dataclass
from blood_crypto_sdk.core import Detection, ExplorerError

@dataclass(frozen=True)
class WalletCapabilities:
    list_wallets: bool
    read_wallet: bool
    receive: bool = False
    send: bool = False

@dataclass(frozen=True)
class Session:
    source_id: str
    chain: Detection
    wallet_id: str

@dataclass(frozen=True)
class Offer:
    mode: str
    candidates: tuple = ()
    read_allowed: bool = False
    spend_allowed: bool = False

class WalletBridge:
    def __init__(self, source_id, detection, backend):
        self.source_id = source_id
        self.detection = detection
        self.backend = backend

    def _check_source(self):
        if (self.backend.source_id != self.source_id
                or self.backend.detection != self.detection):
            raise ExplorerError(409, "daemon or chain changed; reconnect")

    def offer(self, authorized=False):
        self._check_source()
        if not authorized:
            return Offer("authorization_required")
        caps = self.backend.wallet_capabilities()
        if not isinstance(caps, WalletCapabilities):
            raise ExplorerError(503, "invalid capability response")
        if not caps.list_wallets or not caps.read_wallet:
            return Offer("node_only")
        names = self.backend.wallet_ids()
        if (not isinstance(names, (tuple, list)) or len(names) > 100
            or any(not isinstance(x, str) or not x or len(x) > 256 for x in names)
            or len(set(names)) != len(names)):
            raise ExplorerError(503, "invalid wallet list")
        self._check_source()
        if not names:
            return Offer("no_loaded_wallet")
        # The entire prototype is read-only. Advertised send/receive are
        # intentionally not authorization and cannot enable mutation.
        return Offer("daemon_read_only", tuple(names), True, False)

    def select(self, wallet_id, authorized=False):
        offer = self.offer(authorized)
        if not offer.read_allowed:
            raise ExplorerError(403, "wallet access not authorized or available")
        if wallet_id not in offer.candidates:
            raise ExplorerError(404, "wallet unavailable")
        self._check_source()
        return Session(self.source_id, self.detection, wallet_id)

    def validate(self, session, authorized=False):
        if not authorized:
            raise ExplorerError(403, "wallet authorization required")
        self._check_source()
        if (not isinstance(session, Session) or session.source_id != self.source_id
                or session.chain != self.detection):
            raise ExplorerError(409, "wallet session belongs to another source")
        offer = self.offer(authorized)
        if not offer.read_allowed or session.wallet_id not in offer.candidates:
            raise ExplorerError(409, "wallet is no longer available")
        return True
