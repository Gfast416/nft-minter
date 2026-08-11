"""Thirdweb V3 Claimable extension adapter (DropERC721 / DropERC1155).

Copium/COPIUM NFT (0xfE1d...2540) pakai thirdweb modular: mint lewat
`claim()` extension, BUKAN mint() biasa. Claim condition di-set dev lewat
dashboard, chain di-push pas live.

Bot ini:
  - pantau getClaimConditionByTokenId / totalSupply sampe claim live
  - pas live, call claim(tokenId, to, qty) dgn priority fee
"""
from adapters.erc721 import ERC721Adapter
from eth_utils.crypto import keccak


# thirdweb claim extension ABI (DropERC721)
CLAIM_ABI = [
    {
        "inputs": [
            {"internalType": "uint256", "name": "tokenId", "type": "uint256"},
            {"internalType": "address", "name": "to", "type": "address"},
            {"internalType": "uint256", "name": "quantity", "type": "uint256"},
            {"internalType": "uint256", "name": "pricePerToken", "type": "uint256"},
            {"internalType": "address", "name": "currency", "type": "address"},
            {"internalType": "bytes", "name": "data", "type": "bytes"},
        ],
        "name": "claim",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    },
    {
        "inputs": [{"internalType": "uint256", "name": "tokenId", "type": "uint256"}],
        "name": "getClaimConditionByTokenId",
        "outputs": [{"internalType": "tuple", "name": "", "type": "tuple"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "inputs": [],
        "name": "totalSupply",
        "outputs": [{"internalType": "uint256", "name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function",
    },
]

# candidate claim signatures (thirdweb versi beda)
CLAIM_SIGS = [
    "claim(uint256,address,uint256,uint256,address,bytes)",  # full
    "claim(uint256,address,uint256)",                        # simple
    "claim(address,uint256,uint256,uint256,address,bytes)",   # alt
]


class ThirdwebClaimAdapter(ERC721Adapter):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.token_id = int(__import__("os").getenv("TOKEN_ID", "0"))
        self.qty = int(__import__("os").getenv("AMOUNT", "1"))
        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(self.target), abi=CLAIM_ABI
        )

    def _is_live(self):
        # claim live kalau totalSupply > 0 ATAU getClaimConditionByTokenId gak revert
        try:
            sup = self.contract.functions.totalSupply().call()
            if sup and sup > 0:
                return True
        except Exception:
            pass
        for sig in CLAIM_SIGS:
            try:
                sel = keccak(text=sig)[:4].hex()
                self.w3.eth.call({"to": Web3.to_checksum_address(self.target), "data": "0x" + sel})
                return True
            except Exception:
                continue
        return False

    def build_tx(self):
        # coba signature yang pertama callable
        for sig in CLAIM_SIGS:
            try:
                sel = keccak(text=sig)[:4].hex()
                self.w3.eth.call({"to": Web3.to_checksum_address(self.target), "data": "0x" + sel})
                # build tx pakai sig ini
                fn_name = "claim"
                inputs = sig.split("(")[1].rstrip(")").split(",")
                if len(inputs) == 6:
                    return self.contract.functions.claim(
                        self.token_id, self.acct.address, self.qty, 0,
                        "0x0000000000000000000000000000000000000000", b""
                    ).build_transaction(self._tx_params())
                else:
                    return self.contract.functions.claim(
                        self.token_id, self.acct.address, self.qty
                    ).build_transaction(self._tx_params())
            except Exception:
                continue
        raise RuntimeError("Claim signature gak ada yg callable — mint belom live?")

    def _tx_params(self):
        return {
            "from": self.acct.address,
            "nonce": self.w3.eth.get_transaction_count(self.acct.address),
            "gas": 350000,
            "gasPrice": self.w3.eth.gas_price + self.priority,
        }

    def _watch(self):
        import time
        print(f"[*] Watch: nunggu claim condition live (totalSupply / claim sig)...")
        while not self._is_live():
            time.sleep(5)
        print(f"[*] CLAIM LIVE! kirim tx...")
        self._instant()

    def _instant(self):
        import time
        time.sleep(self.delay)
        for attempt in range(1, self.retry + 1):
            try:
                tx = self.build_tx()
                signed = self.acct.sign_transaction(tx)
                h = self.w3.eth.send_raw_transaction(signed.raw_transaction)
                rcpt = self.w3.eth.wait_for_transaction_receipt(h)
                print(f"[OK] Mint sukses: {h.hex()} (block {rcpt['blockNumber']})")
                return h.hex()
            except Exception as e:
                print(f"[!] Attempt {attempt} gagal: {e}")
                if attempt == self.retry:
                    print("[ERR] Mint gagal semua attempt.")


# import Web3 di sini biar error load jelas
from web3 import Web3
