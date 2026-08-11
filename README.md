# nft-minter

Auto mint-sniper (ikutan mint, bukan bikin). **EVM-only** (Ethereum, Base, Polygon,
Arbitrum, Robinhood Chain, dll). Modular: 1 adapter per platform.

## Platform yang didukung

| MINT_TYPE | Chain | Note |
|-----------|-------|------|
| `erc721` | EVM standar | auto-detect mint sig, support bayar mint (`MINT_PRICE`) |
| `erc1155` | EVM multi-token | sama, + `TOKEN_ID`/`AMOUNT` |
| `robinhood` | Robinhood Chain (EVM L2, chainId 4663) | subclass erc721 |
| `copium` | thirdweb claim (Copium/COPIUM) | watch sampe claim live |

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
| `RPC_URL` | endpoint node (PAID disarankan buat snipe) |
| `PRIVATE_KEY` | wallet lu (hex) |
| `WALLET` | alamat tujuan |
| `MINT_TARGET` | NFT contract address |
| `MINT_TYPE` | pilih di tabel atas |
| `MODE` | `watch` (pantau) / `instant` (langsung) |
| `SNIPE_DELAY` | delay detik setelah live |
| `MAX_RETRY` | retry kalau tx gagal |
| `PRIORITY_FEE` | tip ekstra biar prioritas |
| `MINT_PRICE` | wei, 0 = free mint (isi kalau mint berbayar) |
| `TOKEN_ID` / `AMOUNT` | khusus ERC1155 / thirdweb |

## Note

- `erc721` auto-coba 10 signature mint umum (mint/safeMint/claim/dll) sampe callable
- Kalau mint butuh bayar, isi `MINT_PRICE` (wei) → bot inject `value` otomatis
- Solana gak didukung (fokus EVM)
