# nft-minter

Auto mint-sniper (ikutan mint, bukan bikin). Modular: 1 adapter per platform.

## Platform yang didukung

| MINT_TYPE | Chain | Status |
|-----------|-------|--------|
| `candy_machine_v2` | Solana | structure (isi mint_v2 ix) |
| `erc721` | EVM (ETH/Base/Polygon/Arb) | jadi (auto-detect mint sig) |
| `erc1155` | EVM multi-token | jadi |
| `robinhood` | Robinhood Chain (EVM L2) | jadi (subclass erc721) |

Tambah platform = buat `adapters/<nama>.py` turun dari `Adapter`, daftarkan
di `ADAPTERS` (minter.py).

## Setup

```bash
pip install -r requirements.txt
cp config.env.example config.env
# isi RPC_URL, PRIVATE_KEY, WALLET, MINT_TARGET, MINT_TYPE
python3 minter.py
```

## Config (config.env)

| Var | Arti |
|-----|------|
| `CHAIN` | `solana` / `evm` |
| `RPC_URL` | endpoint node (paid disarankan) |
| `PRIVATE_KEY` | wallet lu (base58 / hex) |
| `WALLET` | alamat tujuan |
| `MINT_TARGET` | CMv2 ID / contract address |
| `MINT_TYPE` | pilih di tabel atas |
| `MODE` | `watch` (pantau) / `instant` (langsung) |
| `SNIPE_DELAY` | delay detik setelah target live |
| `MAX_RETRY` | retry kalau tx gagal |
| `PRIORITY_FEE` | tip ekstra biar prioritas |
| `TOKEN_ID` / `AMOUNT` | khusus ERC1155 |

## Note

Mint tx butuh template exact per collection (IDL / ABI). Solana CMv2 perlu
instruction `mint_v2` + accounts — isi di `candy_machine_v2.py` sebelum `send`.
