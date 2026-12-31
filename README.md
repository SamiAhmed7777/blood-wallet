# Blood Wallet: automatic daemon-driven wallet

Experimental companion package to Blood Explorer and Blood Crypto SDK. A user
provides a daemon RPC endpoint and authorized credentials (if necessary).
No manual cryptocurrency selection: use the explorer's shared discovery
contract, then probe wallet functionality separately. Display identity confidence
and available operations rather than infer signing support from coin ticker.

## Wallet modes

| Mode | How it works |
| --- | --- |
| Daemon-managed | Connect to an existing compatible wallet on the daemon; keys stay in its wallet. |
| Watch-only | Show explicitly observable wallet/address data, without private keys or sending. |
| Local wallet (future) | Use a verified chain-specific adapter for transaction construction, signing and broadcast. Keys stay local. |
| Node-only | When no wallet RPC and no verified local adapter exist, explorer remains available; wallet functionality unavailable. |

Unknown compatible chains can initially show daemon-reported wallet data with
an unverified coin label, but do not enable spending or key generation unless
a verified adapter provides the exact network identity and semantics.
No broad wallet RPC guessing. An account-based chain may need a different
adapter than Bitcoin-style UTXO RPC.

## Setup and capabilities

1. Use the same source binding and automatic chain discovery as Blood Explorer.
2. Probe wallet availability and read capabilities with read-only allowlisted
   methods, separate operator-granted wallet access and separate endpoint
   credentials/scopes wherever possible.
3. If one accessible wallet exists, show it as a candidate; if several exist,
   let the user choose which wallet, not which cryptocurrency. Never load,
   unlock, create, import or change a wallet automatically on attach.
4. Display exact balances, history, and receiving addresses only when the
   daemon supports them. Distinguish unavailable and zero. Represent amounts
   as integer atomic units or exact decimal strings with verified scale.
5. Wallet creation, new receiving address generation, signing and broadcasting
   are individually state-changing requests; require explicit owner action.
   For sending, show destination, amount, fee, selected network and wallet,
   and require reviewed, fresh intent plus explicit confirmation. Reject
   unknown/ambiguous chain identity, wrong-network destinations, stale/reorged
   transactions, changed wallet or reconnect identity, and unverified adapter.
   Never retry uncertain broadcasts automatically.
6. If wallet RPC is disabled or absent, keep Explorer working. Local signing
   support must be explicitly implemented/tested per chain; generic discovery
   is not proof of consensus or transaction-signing compatibility.

## Isolation

Explorer remains strictly read-only. Do not grant the public explorer private
wallet credentials or route wallet calls through it. Wallet service bound to
loopback by default; keep credentials and keys out of logs, exports, browser
storage, public APIs, and URLs. No automatic unlocking, private key export,
seed import or export, balance transfer, spending, or broadcast on connect.
Bind every session to chain evidence, endpoint instance and wallet reference.
Discard sessions on reconnect/identity change; never share cache across wallets.
Set request/response bounds, timeouts, rate limits, and least privilege.

## Acceptance

BTC/LTC use isolated disposable regtest wallets with test coins only; no
historical mainnet downloads. TRI Classic/TRI7 and MAZA use existing approved
isolated fixtures; no consensus changes or live wallets. Start with read-only
capability and balance/history discovery, then receiving and reviewed test
transactions only after native security and interoperability tests. No paid
services, public deployments, or real funds. Never imply tests on a fixture
mean production readiness. Native Blood cryptography remains experimental.

## Current prototype

The Python reference tests model auto-selection of wallet mode, authorization,
wallet selection and source binding, including unknown coins and wallet-disabled
nodes. It does not expose RPC, hold private keys, create wallets, read real
balances or perform signing/broadcast. Native Blood transport and live-daemon tests remain pending; the opt-in
catalog policy now has a separate native implementation below.

Run from repository root:
    python3 -m unittest discover -s wallet -p 'test_*.py' -v

## Standalone repository
This is a separate Git repository. Its Python reference depends on the sibling blood-crypto-sdk checkout. From this repo root, run `PYTHONPATH=../blood-crypto-sdk:. python3 -m unittest discover -s tests -v`. The root native package separately pins the Blood SDK Git revision.

## EVM and account abstraction
Blood Wallet depends on the separate proposed blood-evm adapter for Ethereum
and other EVM networks. EOA contract interaction and actual smart-contract
accounts are separate acceptance milestones. Use read-only contract calls and
simulation before enabling explicit reviewed signing. Account abstraction
requires independently tested ERC-4337 EntryPoint/user operations and ERC-1271
verification; never claim smart-account readiness from ERC-20 reading alone.

## Community coin catalog and single-coin branding

A coin's maintainers submit chain parameters plus an authorized brand kit in
one PR to [Blood Crypto SDK](https://github.com/SamiAhmed7777/blood-crypto-sdk).
After verification and approval, the coin appears as available, not active.
Users explicitly choose their currencies; the default active set is empty.
Single-coin mode shows only the selected coin and its verified brand kit and
prevents activation of other coins until the user deliberately changes mode.
Branding does not determine network identity. No remote brand assets or scripts.

The offline activation contract is tested with fixture profiles in Python and
native Blood. This is not yet a native GUI or a production wallet. Candidate Bitcoin/Litecoin
profiles await branding and interoperability review.

## Related projects
- [blood-crypto-sdk](https://github.com/SamiAhmed7777/blood-crypto-sdk)
- [blood-explorer](https://github.com/SamiAhmed7777/blood-explorer)
- [blood-evm](https://github.com/SamiAhmed7777/blood-evm)

## Founding integrations and optional Lightning

SDK candidate profiles: BTC, ETH, LTC, DOGE, SOL and MAZA. MAZA acceptance
precedes TRI. EVM and Solana must use protocol-specific wallet/signing
adapters, not UTXO wallet RPC wrappers. The shared SDK has a read-only Solana
account/balance reference, and the EVM repository has read-only account and
contract references. These are not operational native wallets yet.

Lightning is separately activated by the user for a verified compatible
base-chain wallet. Start with BTC, LND and Core Lightning. Separate read-only
permissions and credentials from on-chain explorer, no invoice creation or
payments until native test acceptance. No automatic sending or channel actions.

## Native Blood opt-in and branded wallet policy

The root `lib.blood` now implements the first native wallet policy layer using
the pinned SDK discovery matcher. Its catalog receives trusted, review-approved
configuration from the caller; no RPC response or website can approve a coin.
All coins start disabled. Explicit activation is required, single-coin mode
locks availability to a reviewed profile, and authorization checks the full
identity (protocol, network, genesis, checkpoint, chain ID) each time.
Duplicate IDs, ambiguous identities (including collisions with candidates),
and missing/invalid approved brand metadata fail closed. The first brand
format accepts local PNG basenames, two hexadecimal colors and a rights
declaration. Actual asset contents, authorization and provenance still need
maintainer review; no remote asset loading occurs.

`authorize_read` returns the reviewed brand for an active matching coin,
not permission to spend or evidence of full-chain validity. This is an
in-memory library contract, not a GUI or a security boundary against malicious
application code. The host must provide immutable trusted catalog data and
fresh evidence bound to its authorized daemon and wallet session; never use
a daemon-supplied approval status. No real coin is promoted to approved here.

With Blood 0.0.27, resolve the pinned SDK Git dependency:
```sh
blood pkg lock
blood check
blood lint
blood test --engine vm
```
See BLOOD-TEST-RESULTS.txt for the eight wallet VM tests and the 18 SDK tests.
Native executable and live-daemon acceptance remain outstanding.
