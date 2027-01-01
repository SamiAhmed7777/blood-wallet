# Triangles Blood Wallet for Windows

**Development preview — read-only, not a replacement for Classic or TRI7 yet.**
This project is part of Blood Wallet, not a new consensus implementation. It
uses a native Blood core for mainnet snapshot checking and exact six-decimal
TRI formatting; a Python/Tk desktop host handles loopback RPC and UI.
The core is deliberately offline and no code in this package opens a wallet file.

The existing Classic daemon is the only wallet engine supported here.
Classic's existing wallet file retains its keys, transaction metadata, labels,
and encryption; the preview does not import, copy, unlock, create, encrypt,
convert or modify wallet.dat. The frontend receives only amounts, heights,
tip hashes and transaction counts. It has no send, receive address creation,
staking, key export, backup or password-management RPC. Classic itself may
write to its loaded wallet and may stake depending on its own configuration;
the frontend does not control that. Never start two wallet engines on the
same wallet database.

## Build and launch on Windows (not yet independently verified)

Install the official Blood 0.0.27 compiler (b574eb11), its supported Windows
native toolchain (Clang 16+ or as documented by the compiler), and Python 3.11+
with Tk. From this directory in PowerShell:

    blood check
    blood lint
    blood test --engine vm
    blood test --engine native
    blood build --release tri_windows_wallet.main -o tri-wallet-core.exe
    python -m unittest discover -s tests -v
    python tests/native_acceptance.py ./tri-wallet-core.exe
    python app.py --core ./tri-wallet-core.exe

The default mode is explicitly simulated. It requires an actual compiled
Blood executable. The host does not implement a fallback validator, and stale
display values are cleared before every refresh. No installer is available yet.

For developer-only isolated acceptance (never your everyday wallet), first
set up a disposable Classic test wallet with synthetic keys, on an isolated
mainnet-format data directory with no peers, staking disabled, and RPC bound
only to loopback with temporary credentials. Main/test share the genesis hash,
so this first preview deliberately accepts only the mainnet discriminator.
Use the supported Classic version below; do not supply real-wallet
credentials. Open the GUI with:

    python app.py --core ./tri-wallet-core.exe --isolated-preview

Enter the isolated local RPC port and temporary credentials at runtime.
Credentials are not saved or passed to the Blood process; the password box
is cleared on refresh. No remote endpoint, redirect, or arbitrary RPC method
is allowed. This is only an observation of the local daemon, not independent
chain validation, authenticated wallet selection or atomic state proof.
A separate real Classic acceptance test is required before use with funds.

## Wallet.dat compatibility and migration plan

Reviewed Classic source at commit
51595421e86dfb6421879b15807154b7e5b29998:
[`src/init.cpp`](https://github.com/SamiAhmed7777/triangles_v5/blob/51595421e86dfb6421879b15807154b7e5b29998/src/init.cpp)
recognizes Berkeley DB and SQLite wallet databases and has a migration hook.
[`src/rpcwallet.cpp`](https://github.com/SamiAhmed7777/triangles_v5/blob/51595421e86dfb6421879b15807154b7e5b29998/src/rpcwallet.cpp)
defines getwalletinfo and backupwallet; [`src/rpcblockchain.cpp`](https://github.com/SamiAhmed7777/triangles_v5/blob/51595421e86dfb6421879b15807154b7e5b29998/src/rpcblockchain.cpp)
defines getblockchaininfo and getblockhash. Classic `src/main.h` pins identical
main/test genesis hashes and `src/util.h` sets COIN=1000000.

Do not upload wallet.dat, private keys or passphrases. Keep your original
wallet on your computer. The eventual migration workflow should verify a
Classic-created backup, close the source engine cleanly, restore into a separate
data directory with no overwrite, and compare addresses, labels, history,
encryption state and balances using synthetic wallets first. Test encrypted and
unencrypted Berkeley DB and SQLite, wrong password, corrupt backup, restart,
rescan, rollback, and no-loss controls. Do not use raw file copies of a running
wallet or assume a filename proves its format. Do not use a real wallet until
the acceptance gates below and a security review are complete.

## Completion gates

- [x] Source-reviewed read-only Classic RPC whitelist, exact decimal host
  conversion and mainnet identity checks.
- [x] 13 Python host unit tests with mocked transport/core; syntax compile.
- [ ] Blood check, lint, VM/native tests and 13 native process vectors on
  pinned 0.0.27 (not run; compiler unavailable in initial workspace).
- [ ] Real Windows executable build + responsive keyboard and screen-reader
  tests (Tk GUI authored, not yet run).
- [ ] Isolated Classic wallet acceptance and independent wallet.dat format,
  backup/restore/restart evidence.
- [ ] Receive and history details, encryption/unlock with explicit user
  control, fee review, test-only send/reorg and restart recovery.
- [ ] Independent consensus, transaction and wallet safety review, including
  Classic/TRI7 chain agreement. Preserve consensus and keep real funds out
  of test environments.
- [ ] Reproducible no-charge Windows installer and user migration guide.
- [ ] Long-term standalone Blood wallet engine, only after consensus and
  exact database compatibility are fully established.

Do not market this draft as a usable replacement or publish a production
binary. Build on the existing Blood Wallet SDK and TRI conformance tooling;
do not fork consensus or duplicate generic components.
