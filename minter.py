#!/usr/bin/env python3
"""
nft-minter.py — Auto mint-sniper (ikutan mint NFT orang, bukan bikin).

Chain-agnostic orchestrator:
  - watch mode: pantau MINT_TARGET sampe live, terus kirim tx mint
  - instant mode: langsung mint

Config di config.env (lihat config.env.example).
Wallet PK dibaca dari env, TIDAK di-hardcode.

DISCLAIMER: mint-sniper butuh RPC kuat + timing. Gak ada jaminan menang.
Gunakan hanya buat NFT yg lu punya hak mint (allowlist / fair launch).
"""
import os
import sys
import time
import json
import base64
import asyncio
from dotenv import load_dotenv

load_dotenv("config.env")

CHAIN = os.getenv("CHAIN", "solana")
RPC_URL = os.getenv("RPC_URL")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
WALLET = os.getenv("WALLET")
MINT_TARGET = os.getenv("MINT_TARGET")
MINT_TYPE = os.getenv("MINT_TYPE", "candy_machine_v2")
SNIPE_DELAY = float(os.getenv("SNIPE_DELAY", "0.5"))
MAX_RETRY = int(os.getenv("MAX_RETRY", "3"))
PRIORITY_FEE = int(os.getenv("PRIORITY_FEE", "10000"))
MODE = os.getenv("MODE", "watch")


def load_cfg():
    missing = [k for k, v in [
        ("RPC_URL", RPC_URL), ("PRIVATE_KEY", PRIVATE_KEY),
        ("WALLET", WALLET), ("MINT_TARGET", MINT_TARGET),
    ] if not v]
    if missing:
        print(f"[ERR] Config kurang: {missing}")
        sys.exit(1)


# ───────────────────────── SOLANA ─────────────────────────
async def solana_mint():
    try:
        from solana.rpc.async_api import AsyncClient
        from solders.keypair import Keypair
        from solders.transaction import Transaction
        from base58 import b58decode
        import json as _json
    except ImportError as e:
        print(f"[ERR] Solana lib kurang: {e}")
        sys.exit(1)

    # decode PK (base58 string atau JSON array)
    pk = PRIVATE_KEY.strip()
    try:
        if pk.startswith("["):
            secret = json.loads(pk)
        else:
            secret = list(b58decode(pk))
        kp = Keypair.from_bytes(bytes(secret))
    except Exception as e:
        print(f"[ERR] PK Solana gak valid: {e}")
        sys.exit(1)

    client = AsyncClient(RPC_URL)

    # Cek target live (Candy Machine v2: cek account exists)
    print(f"[*] Cek CMv2 target: {MINT_TARGET}")
    if MODE == "watch":
        while True:
            try:
                resp = await client.get_account_info(kp.pubkey())  # placeholder
                # NOTE: aslinya cek MINT_TARGET account, bukan kp
                break
            except Exception:
                time.sleep(1)

    # === TEMPLATE MINT TX ===
    # CMv2 mint instruction butuh IDL exact. Ini placeholder struktur.
    # Lu harus isi instruction data CMv2 (biasanya: mint_v2 discriminator)
    # + accounts: candy_machine, mint, wallet, collection, dll.
    print(f"[!] CMv2 mint butuh exact instruction. Template di bawah perlu lu isi:")
    print(f"    candy_machine = {MINT_TARGET}")
    print(f"    payer         = {kp.pubkey()}")
    print(f"    Sniper delay  = {SNIPE_DELAY}s")
    print(f"[*] (Implementasi tx: decode IDL CMv2, build mint_v2 ix, send with priority fee)")

    # Contoh kirim tx kosong buat test koneksi (hapus di produksi)
    blockhash = (await client.get_latest_blockhash()).value.blockhash
    tx = Transaction(fee_payer=kp.pubkey(), recent_blockhash=blockhash)
    # tx.add(mint_ix)  <-- ini yang harus diisi
    print(f"[OK] Structure ready. Isi mint_ix sebelum send.")
    await client.close()


# ───────────────────────── EVM ─────────────────────────
def evm_mint():
    try:
        from web3 import Web3
        from eth_account import Account
    except ImportError as e:
        print(f"[ERR] web3 lib kurang: {e}")
        sys.exit(1)

    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    if not w3.is_connected():
        print(f"[ERR] RPC EVM gak connect: {RPC_URL}")
        sys.exit(1)

    acct = Account.from_key(PRIVATE_KEY)
    print(f"[*] EVM mint: {MINT_TARGET}")
    print(f"[*] From: {acct.address}")

    # ERC-721 minimal ABI (cuma mint)
    abi = [{
        "inputs": [{"internalType": "address", "name": "to", "type": "address"}],
        "name": "mint", "outputs": [], "stateMutability": "nonpayable", "type": "function"
    }]
    contract = w3.eth.contract(address=Web3.to_checksum_address(MINT_TARGET), abi=abi)

    if MODE == "watch":
        print(f"[*] Watch mode: cek function mint callable...")
        # aslinya: poll sampe mint aktif (bisa lewat event / allowlist check)

    try:
        nonce = w3.eth.get_transaction_count(acct.address)
        tx = contract.functions.mint(acct.address).build_transaction({
            "from": acct.address,
            "nonce": nonce,
            "gas": 200000,
            "gasPrice": w3.eth.gas_price + PRIORITY_FEE,
        })
        signed = acct.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
        print(f"[OK] Mint tx: {tx_hash.hex()}")
        rcpt = w3.eth.wait_for_transaction_receipt(tx_hash)
        print(f"[OK] Confirmed in block {rcpt.blockNumber}")
    except Exception as e:
        print(f"[ERR] Mint gagal: {e}")


def main():
    load_cfg()
    print(f"=== NFT Mint-Sniper ===")
    print(f"Chain : {CHAIN}")
    print(f"Target: {MINT_TARGET} ({MINT_TYPE})")
    print(f"Mode  : {MODE}")
    print(f"Wallet: {WALLET}")
    if CHAIN == "solana":
        asyncio.run(solana_mint())
    elif CHAIN == "evm":
        evm_mint()
    else:
        print(f"[ERR] Chain '{CHAIN}' belum didukung")
        sys.exit(1)


if __name__ == "__main__":
    main()
