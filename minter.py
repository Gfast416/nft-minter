#!/usr/bin/env python3
"""nft-minter orchestrator.

Modular: tiap platform = 1 adapter di adapters/.
Tambah platform = tambah file adapter, daftarkan di ADAPTERS.

Mint = ikutan mint (bukan bikin). Wallet PK dari env.
"""
import os
import sys
import asyncio
from dotenv import load_dotenv

load_dotenv("config.env")

from adapters.base import Adapter
from adapters.erc721 import ERC721Adapter
from adapters.erc1155 import ERC1155Adapter
from adapters.robinhood import RobinhoodAdapter
from adapters.copium import ThirdwebClaimAdapter

ADAPTERS = {
    "erc721": ERC721Adapter,
    "erc1155": ERC1155Adapter,
    "robinhood": RobinhoodAdapter,       # Robinhood Chain (EVM L2, chainId 4663)
    "copium": ThirdwebClaimAdapter,      # thirdweb claim extension (Copium/COPIUM)
}


def load_cfg():
    from web3 import Web3
    req = ["RPC_URL", "PRIVATE_KEY", "WALLET", "MINT_TARGET"]
    miss = [k for k in req if not os.getenv(k)]
    if miss:
        print(f"[ERR] Config kurang: {miss}")
        sys.exit(1)
    
    # Validate addresses
    wallet = os.getenv("WALLET")
    target = os.getenv("MINT_TARGET")
    
    if not Web3.is_address(wallet):
        print(f"[ERR] Invalid WALLET address: {wallet}")
        sys.exit(1)
    
    if not Web3.is_address(target):
        print(f"[ERR] Invalid MINT_TARGET address: {target}")
        sys.exit(1)
    
    print(f"[OK] Config valid")


def main():
    load_cfg()
    mtype = os.getenv("MINT_TYPE", "candy_machine_v2")
    cls = ADAPTERS.get(mtype)
    if not cls:
        print(f"[ERR] MINT_TYPE '{mtype}' belum ada adapter. Ada: {list(ADAPTERS)}")
        sys.exit(1)

    print(f"=== NFT Mint-Sniper ===")
    print(f"Platform: {mtype}")
    print(f"Target  : {os.getenv('MINT_TARGET')}")
    print(f"Mode    : {os.getenv('MODE', 'watch')}")
    print(f"Wallet  : {os.getenv('WALLET')}")

    adapter = cls(
        rpc=os.getenv("RPC_URL"),
        pk=os.getenv("PRIVATE_KEY"),
        wallet=os.getenv("WALLET"),
        target=os.getenv("MINT_TARGET"),
        delay=float(os.getenv("SNIPE_DELAY", "0.5")),
        retry=int(os.getenv("MAX_RETRY", "3")),
        priority=int(os.getenv("PRIORITY_FEE", "10000")),
        mode=os.getenv("MODE", "watch"),
    )
    asyncio.run(adapter.run()) if adapter.ASYNC else adapter.run()


if __name__ == "__main__":
    main()
