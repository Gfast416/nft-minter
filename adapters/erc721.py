"""ERC-721 mint adapter (EVM: Ethereum, Base, Polygon, Arbitrum, dll).

Untuk contract yang ABI-nya gak verified (kayak proxy), bot akan COBA
beberapa signature mint umum sampe salah satu callable.
"""
from adapters.base import Adapter
from web3 import Web3
from eth_account import Account
from eth_utils.crypto import keccak


# Signature mint umum (name + args) — bot coba satu-satu
MINT_ATTEMPTS = [
    ("mint(address)",            ["address"]),
    ("mint()",                   []),
    ("safeMint(address,uint256)",["address", "uint256"]),
    ("safeMint(address)",        ["address"]),
    ("publicMint(address)",      ["address"]),
    ("mintTo(address)",          ["address"]),
    ("claim()",                  []),
    ("mint(uint256)",            ["uint256"]),
]

# minimal ERC-721 ABI buat cek totalSupply + balance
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
        self.view = self.w3.eth.contract(address=Web3.to_checksum_address(self.target), abi=VIEW_ABI)

    def _pick_mint_fn(self):
        """Coba tiap signature, balikin (fn_name, inputs) yg pertama callable."""
        for name, inputs in MINT_ATTEMPTS:
            try:
                # build dummy args
                args = []
                for t in inputs:
                    if t == "address":
                        args.append(self.acct.address)
                    elif t == "uint256":
                        args.append(1)
                # estimate gas untuk cek callable (gak kirim)
                fn_sig = name.split("(")[0]
                sel = keccak(text=name)[:4].hex()
                # call static buat cek revert/ok
                self.w3.eth.call({
                    "to": Web3.to_checksum_address(self.target),
                    "data": sel + b"".hex() if False else sel,
                })
                return name, inputs, args
            except Exception:
                continue
        return None, None, None

    def build_tx(self):
        name, inputs, args = self._pick_mint_fn()
        if not name:
            raise RuntimeError("Gak ada fungsi mint yg callable di contract ini")
        # rebuild ABI dinamis
        abi = [{
            "inputs": [{"type": t} for t in inputs],
            "name": name.split("(")[0],
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        }]
        contract = self.w3.eth.contract(address=Web3.to_checksum_address(self.target), abi=abi)
        fn = getattr(contract.functions, name.split("(")[0])(*args)
        nonce = self.w3.eth.get_transaction_count(self.acct.address)
        return fn.build_transaction({
            "from": self.acct.address,
            "nonce": nonce,
            "gas": 300000,
            "gasPrice": self.w3.eth.gas_price + self.priority,
        })

    def send(self, tx):
        signed = self.acct.sign_transaction(tx)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
        rcpt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return tx_hash.hex() + f" (block {rcpt['blockNumber']})"

    def _watch(self):
        print(f"[*] Watch: cek totalSupply tiap 3s...")
        import time
        while True:
            try:
                sup = self.view.functions.totalSupply().call()
                if sup and sup > 0:
                    print(f"[*] Supply naik ke {sup}, mint kemungkinan live!")
                    break
            except Exception:
                pass
            time.sleep(3)
        self._instant()
