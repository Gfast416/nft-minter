"""Solana Candy Machine V2 mint adapter (Magic Eden / LaunchMyNFT / dll).

CMv2 mint = call `mint_v2` instruction (Metaplex). Butuh exact accounts:
  - candy_machine, candy_machine_creator, payer, wallet, mint,
    mint_authority, collection, collection_mint, collection_authority,
    collection_freeze, token_metadata, token_program, system_program,
    rent, clock, recent_slots, instruction_sysvar, ATA payer.

Template di bawah siap struct; ISI accounts + discriminator sebelum send.
"""
import os
import asyncio
from adapters.base import Adapter
from solana.rpc.async_api import AsyncClient
from solders.keypair import Keypair
from solders.transaction import Transaction
from base58 import b58decode


class CandyMachineV2(Adapter):
    ASYNC = True

    def _kp(self):
        pk = self.pk.strip()
        secret = list(b58decode(pk)) if not pk.startswith("[") else __import__("json").loads(pk)
        return Keypair.from_bytes(bytes(secret))

    async def run(self):
        kp = self._kp()
        client = AsyncClient(self.rpc)
        print(f"[*] CMv2 target: {self.target}")
        print(f"[*] Payer: {kp.pubkey()}")

        if self.mode == "watch":
            print("[*] Watch: cek CM account live...")
            # override: poll get_account_info(self.target) sampe exists
            # lalu delay + instant

        await self._instant(kp, client)
        await client.close()

    async def _instant(self, kp, client):
        blockhash = (await client.get_latest_blockhash()).value.blockhash
        # solders Transaction perlu message; placeholder tanpa ix (struktur)
        tx = Transaction()
        # TODO: tx.add(mint_v2_ix)  <- ISI instruction CMv2 + accounts
        print(f"[!] TODO: build mint_v2 instruction untuk {self.target}")
        print(f"[!] Accounts: candy_machine, mint, wallet, collection, ...")
        print(f"[OK] Structure ready (tx template). Isi ix sebelum send.")
