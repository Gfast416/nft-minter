"""ERC-721 mint adapter (EVM: Ethereum, Base, Polygon, Arbitrum, Robinhood, dll).

- Auto-detect signature mint (untuk contract gak verified)
- Support bayar mint (MINT_PRICE di env, wei) — otomatis inject value kalau fn payable
- Watch mode pantau totalSupply / claim sig sampe live
"""
from adapters.base import Adapter
from web3 import Web3
from eth_account import Account
from eth_utils.crypto import keccak
import os


# Signature mint umum — bot coba satu-satu
MINT_ATTEMPTS = [
    ("mint(address)",             ["address"]),
    ("mint()",                    []),
    ("safeMint(address,uint256)", ["address", "uint256"]),
    ("safeMint(address)",         ["address"]),
    ("publicMint(address)",       ["address"]),
    ("mintTo(address)",           ["address"]),
    ("claim()",                   []),
    ("mint(uint256)",             ["uint256"]),
    ("claim(address)",            ["address"]),
    ("mint(uint256,address)",     ["uint256", "address"]),
]

VIEW_ABI = [
    {"inputs": [], "name": "totalSupply", "outputs": [{"type": "uint256"}], "stateMutability": "view", "type": "function"},
    {"inputs": [{"name": "owner", "type": "address"}], "name": "balanceOf", "outputs": [{"type": "uint256"}], "stateMutability": "view", "type": "function"},
]


class ERC721Adapter(Adapter):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.w3 = Web3(Web3.HTTPProvider(self.rpc))
        if not self.w3.is_connected():
            raise RuntimeError(f"RPC gak connect: {self.rpc}")
        self.acct = Account.from_key(self.pk)
        self.view = self.w3.eth.contract(
            address=Web3.to_checksum_address(self.target), abi=VIEW_ABI
        )
        self.token_id = int(os.getenv("TOKEN_ID", "0"))
        self.qty = int(os.getenv("AMOUNT", "1"))

    def _args_for(self, inputs):
        args = []
        for t in inputs:
            if t == "address":
                args.append(self.acct.address)
            elif t == "uint256":
                args.append(self.token_id if self.token_id else 1)
        return args

    def _callable(self, name):
        """Cek signature callable via eth_call (static)."""
        try:
            sel = keccak(text=name)[:4].hex()
            self.w3.eth.call({"to": Web3.to_checksum_address(self.target), "data": "0x" + sel})
            return True
        except Exception:
            return False

    def _pick_mint_fn(self):
        for name, inputs in MINT_ATTEMPTS:
            if self._callable(name):
                return name, inputs, self._args_for(inputs)
        return None, None, None

    def _tx_params(self):
        p = {
            "from": self.acct.address,
            "nonce": self.w3.eth.get_transaction_count(self.acct.address),
            "gas": 350000,
            "gasPrice": self.w3.eth.gas_price + self.priority,
        }
        # inject value kalau mint berbayar
        if self.mint_price > 0:
            p["value"] = self.mint_price * self.qty
        return p

    def build_tx(self):
        name, inputs, args = self._pick_mint_fn()
        if not name:
            raise RuntimeError("Gak ada fungsi mint yg callable di contract ini")
        abi = [{
            "inputs": [{"type": t} for t in inputs],
            "name": name.split("(")[0],
            "outputs": [],
            "stateMutability": "payable" if self.mint_price > 0 else "nonpayable",
            "type": "function",
        }]
        contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(self.target), abi=abi
        )
        fn = getattr(contract.functions, name.split("(")[0])(*args)
        return fn.build_transaction(self._tx_params())

    def send(self, tx):
        signed = self.acct.sign_transaction(tx)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
        rcpt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        paid = f" + {self.mint_price*self.qty/1e18:.6f} ETH" if self.mint_price > 0 else ""
        return tx_hash.hex() + f" (block {rcpt['blockNumber']}){paid}"

    def _is_live(self):
        # live kalau totalSupply > 0 ATAU ada mint sig callable
        try:
            sup = self.view.functions.totalSupply().call()
            if sup and sup > 0:
                return True
        except Exception:
            pass
        return any(self._callable(n) for n, _ in MINT_ATTEMPTS)

    def _watch(self):
        import time
        print(f"[*] Watch: nunggu mint live (totalSupply / mint sig)...")
        check_count = 0
        while not self._is_live():
            check_count += 1
            if check_count % 20 == 0:  # Log every 20 checks (60 seconds)
                print(f"[*] Still watching... ({check_count} checks)")
            time.sleep(3)
        print(f"[*] MINT LIVE! kirim tx...")
        self._instant()
