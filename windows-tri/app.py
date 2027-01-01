"""Windows desktop preview. The native Blood executable formats and gates each snapshot."""
import argparse
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk
from wallet_host import LocalClassic, WalletError, demo, evaluate, observe

class Window:
    def __init__(self, root, core, isolated):
        self.root, self.core, self.isolated = root, core, isolated
        self.results = queue.Queue()
        root.title("Triangles • Blood Wallet — read-only preview")
        root.geometry("820x640")
        root.minsize(680, 520)
        style = ttk.Style(root)
        style.configure("TLabel", font=("Segoe UI", 12))
        style.configure("TButton", font=("Segoe UI", 12), padding=8)
        style.configure("Heading.TLabel", font=("Segoe UI", 23, "bold"))
        frame = ttk.Frame(root, padding=24)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text="Triangles Blood Wallet", style="Heading.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(frame, text="Read-only development preview • No sending or staking controls", wraplength=650).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 15))
        mode = "Isolated local Classic RPC" if isolated else "Demonstration • Simulated data only"
        ttk.Label(frame, text=mode).grid(row=2, column=0, columnspan=2, sticky="w")
        self.status = tk.StringVar(value="Refresh to validate a snapshot using Blood.")
        self.values = [tk.StringVar(value="—") for _ in range(7)]
        row = 3
        self.inputs = []
        if isolated:
            for label, default, mask in (("Local RPC port", "", ""), ("RPC username", "", ""), ("RPC password", "", "•")):
                ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4)
                entry = ttk.Entry(frame, show=mask, font=("Segoe UI", 12))
                entry.insert(0, default)
                entry.grid(row=row, column=1, sticky="ew", pady=4)
                self.inputs.append(entry)
                row += 1
        self.refresh = ttk.Button(frame, text="Refresh wallet (Alt+R)", command=self.start, underline=0)
        self.refresh.grid(row=row, column=0, columnspan=2, sticky="w", pady=12)
        root.bind("<Alt-r>", lambda _: self.start())
        row += 1
        for label, index in (("Confirmed balance (TRI)", 2), ("Unconfirmed (TRI)", 3),
                             ("Immature (TRI)", 4), ("Staked (TRI)", 5),
                             ("Wallet transaction count", 6), ("Reported chain height", 0),
                             ("Reported tip hash", 1)):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="nw", pady=4)
            ttk.Label(frame, textvariable=self.values[index], wraplength=470).grid(row=row, column=1, sticky="nw", padx=(16, 0), pady=4)
            row += 1
        ttk.Separator(frame).grid(row=row, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Label(frame, textvariable=self.status, wraplength=650).grid(row=row+1, column=0, columnspan=2, sticky="w")
        self.refresh.focus_set()

    def start(self):
        if self.refresh.instate(["disabled"]):
            return
        for value in self.values:
            value.set("—")
        self.refresh.state(["disabled"])
        self.status.set("Validating snapshot…")
        client = None
        try:
            if self.isolated:
                port, username, password = (e.get() for e in self.inputs)
                self.inputs[2].delete(0, "end")
                if not port.isascii() or not port.isdecimal() or len(port) > 5:
                    raise WalletError("Enter a valid isolated local RPC port.")
                client = LocalClassic(int(port), username, password)
        except WalletError as error:
            self.finish(None, str(error))
            return
        def work():
            try:
                snapshot = observe(client.read) if client else demo()
                rows = evaluate(self.core, snapshot)
                self.results.put((rows, None))
            except WalletError as error:
                self.results.put((None, str(error)))
            except Exception:
                self.results.put((None, "Preview failed. No wallet values are available."))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(100, self.poll)

    def poll(self):
        try:
            rows, error = self.results.get_nowait()
        except queue.Empty:
            self.root.after(100, self.poll)
            return
        self.finish(rows, error)

    def finish(self, rows, error):
        if error:
            self.status.set(error)
        else:
            for field, value in zip(self.values, rows):
                field.set(value)
            self.status.set("Classic-reported snapshot; not verified chain state." if self.isolated else "Simulated snapshot validated by the Blood core. Not a real balance.")
        self.refresh.state(["!disabled"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", required=True, type=Path, help="Locally built trusted Blood executable")
    parser.add_argument("--isolated-preview", action="store_true", help="Opt in to read-only RPC on an isolated test copy, not a personal wallet")
    args = parser.parse_args()
    window = tk.Tk()
    Window(window, args.core, args.isolated_preview)
    window.mainloop()

if __name__ == "__main__":
    main()
