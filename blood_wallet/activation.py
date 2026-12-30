"""Offline opt-in catalog and single-coin brand selection contract."""
from blood_crypto_sdk.core import ExplorerError
from blood_crypto_sdk.profiles import approved_entries

class ActivationSet:
    def __init__(self, profiles, single_coin=None):
        approved_entries(profiles)
        self._catalog={p.id:p for p in profiles if p.status=="approved"}
        if single_coin is not None and single_coin not in self._catalog:
            raise ExplorerError(400,"single-coin profile not approved")
        self._single_coin=single_coin
        self._active=set()

    def available(self):
        return tuple(p for k,p in self._catalog.items()
                     if self._single_coin is None or k==self._single_coin)

    def activate(self, profile_id, explicit=False):
        if explicit is not True or profile_id not in {p.id for p in self.available()}:
            raise ExplorerError(403,"explicit activation of available profile required")
        self._active.add(profile_id)

    def deactivate(self, profile_id):
        self._active.discard(profile_id)

    def active(self):
        return tuple(p for p in self.available() if p.id in self._active)

    def authorize_chain(self, profile_id, evidence):
        profile=self._catalog.get(profile_id)
        if profile_id not in self._active or profile is None or profile.evidence!=evidence:
            raise ExplorerError(403,"inactive or mismatched network")
        return profile

    def authorize_wallet(self, profile_id, bridge, wallet_id, explicit=False):
        # Delegate only after user selected this coin and verified discovery on
        # this exact connection. No automatic wallet loading or spending.
        self.authorize_chain(profile_id,bridge.detection.evidence)
        if bridge.detection.state!="recognized" or explicit is not True:
            raise ExplorerError(403,"recognized network and wallet authorization required")
        return bridge.select(wallet_id,authorized=True)

    def validate_session(self, profile_id, bridge, session):
        self.authorize_chain(profile_id,bridge.detection.evidence)
        return bridge.validate(session,authorized=True)
