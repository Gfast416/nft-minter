"""Base adapter — semua platform turun dari sini."""
import os
import abc


from typing import Any


class Adapter(abc.ABC):
    ASYNC = False  # override True kalau butuh asyncio

    def __init__(self, rpc, pk, wallet, target, delay, retry, priority, mode):
        self.rpc = rpc
        self.pk = pk
        self.wallet = wallet
        self.target = target
        self.delay = delay
        self.retry = retry
        self.priority = priority
        self.mode = mode
        # MINT_PRICE (wei) — kalau mint butuh bayar ETH, isi di env. 0 = free mint
        self.mint_price = int(os.getenv("MINT_PRICE", "0"))

    @abc.abstractmethod
    def build_tx(self) -> Any:
        """Return raw tx / tx params buat di-sign & send."""
        ...

    @abc.abstractmethod
    def send(self, tx) -> Any:
        """Sign + broadcast. Return tx hash / signature."""
        ...

    def run(self):
        if self.mode == "watch":
            self._watch()
        else:
            self._instant()

    def _watch(self):
        print(f"[*] Watch mode: pantau {self.target} sampe live...")
        # override di subclass: cek target live, baru _instant()
        # default: langsung instant (override buat pantau beneran)
        self._instant()

    def _instant(self):
        import time
        time.sleep(self.delay)
        for attempt in range(1, self.retry + 1):
            try:
                tx = self.build_tx()
                h = self.send(tx)
                print(f"[OK] Mint sukses (attempt {attempt}): {h}")
                return h
            except Exception as e:
                print(f"[!] Attempt {attempt} gagal: {e}")
                if attempt == self.retry:
                    print("[ERR] Mint gagal semua attempt.")
                    return None
