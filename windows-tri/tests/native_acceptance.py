"""Run against a trusted, locally compiled Blood core; no daemon or wallet required."""
import sys
from pathlib import Path
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wallet_host import Snapshot, evaluate, GENESIS

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python tests/native_acceptance.py /path/to/tri-wallet-core.exe")
    core = Path(sys.argv[1]).resolve(strict=True)
    fixtures = [
        Snapshot(0, GENESIS, (0,0,0,0),0),
        Snapshot(100, "a"*64, (1,1234567,0,2500000),3),
        Snapshot(2147483647, "b"*64, (9223372036854775807,1,0,0),2147483647),
    ]
    for data in fixtures:
        evaluate(core, data)
    valid=fixtures[1].wire()
    invalid = [
        b"", valid.replace(b"main ", b"test ",1),
        valid.replace(GENESIS.encode(), b"0"*64,1),
        valid.replace(b" 100 ", b" 0100 ",1),
        valid.replace(b" 100 ", b" 2147483648 ",1),
        valid.replace(b" 1 1234567 ", b" -1 1234567 ",1),
        valid.replace(b" 1 1234567 ", b" 9223372036854775808 1234567 ",1),
        valid+b" extra", valid+b"\n", b"x"*513,
    ]
    for payload in invalid:
        proc=subprocess.run([str(core)],input=payload,capture_output=True,timeout=5)
        # Native program may reject an oversized input through an I/O error.
        if proc.returncode != 0 and payload==b"x"*513:
            continue
        if proc.returncode != 0 or proc.stdout.strip()!=b"ERR":
            raise RuntimeError("native rejection failed")
    print(f"PASS: {len(fixtures)} positive and {len(invalid)} negative native process vectors")

if __name__=="__main__": main()
