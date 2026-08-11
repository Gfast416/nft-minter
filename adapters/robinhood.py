"""Robinhood Chain mint adapter (EVM-compatible Arbitrum L2, chainId 4663).

NFT di Robinhood Chain = ERC-721/ERC-1155 standard EVM. Ini subclass
ERC721Adapter dengan RPC + chainId default Robinhood Chain.
Public RPC: https://rpc.mainnet.chain.robinhood.com
Explorer : https://robinhoodchain.blockscout.com
"""
from adapters.erc721 import ERC721Adapter
import os


class RobinhoodAdapter(ERC721Adapter):
    # override RPC default kalau user gak isi
    DEFAULT_RPC = "https://rpc.mainnet.chain.robinhood.com"
    CHAIN_ID = 4663

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        # override w3 dengan chainId Robinhood
        from web3 import Web3
        if not self.w3.eth.chain_id == self.CHAIN_ID:
            print(f"[!] Warning: RPC chain_id={self.w3.eth.chain_id}, expect {self.CHAIN_ID}")
        self.explorer = "https://robinhoodchain.blockscout.com"

    def send(self, tx):
        # override buat inject chainId (some RPC butuh explicit)
        tx["chainId"] = self.CHAIN_ID
        signed = self.acct.sign_transaction(tx)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
        rcpt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return (f"{tx_hash.hex()} (block {rcpt['blockNumber']}) | "
                f"{self.explorer}/tx/{tx_hash.hex()}")
