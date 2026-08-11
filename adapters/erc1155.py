"""ERC-1155 mint adapter (EVM multi-token)."""
from adapters.base import Adapter
from web3 import Web3
from eth_account import Account


ERC1155_ABI = [{
    "inputs": [
        {"internalType": "address", "name": "to", "type": "address"},
        {"internalType": "uint256", "name": "id", "type": "uint256"},
        {"internalType": "uint256", "name": "amount", "type": "uint256"},
        {"internalType": "bytes", "name": "data", "type": "bytes"}
    ],
    "name": "mint", "outputs": [], "stateMutability": "nonpayable", "type": "function"
}]


class ERC1155Adapter(Adapter):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.token_id = int(os_getenv("TOKEN_ID", "0"))
        self.amount = int(os_getenv("AMOUNT", "1"))
        self.w3 = Web3(Web3.HTTPProvider(self.rpc))
        if not self.w3.is_connected():
            raise RuntimeError(f"RPC gak connect: {self.rpc}")
        self.acct = Account.from_key(self.pk)
        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(self.target), abi=ERC1155_ABI
        )

    def build_tx(self):
        nonce = self.w3.eth.get_transaction_count(self.acct.address)
        return self.contract.functions.mint(
            self.acct.address, self.token_id, self.amount, b""
        ).build_transaction({
            "from": self.acct.address,
            "nonce": nonce,
            "gas": 250000,
            "gasPrice": self.w3.eth.gas_price + self.priority,
        })

    def send(self, tx):
        signed = self.acct.sign_transaction(tx)
        tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
        rcpt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return tx_hash.hex() + f" (block {rcpt['blockNumber']})"


def os_getenv(k, d):
    import os
    return os.getenv(k, d)
