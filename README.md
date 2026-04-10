# Meme Coin Trading Bot - Telegram Integration

## Struktur Proyek

```
/workspace/
├── meme-trader-bot/          # Bot utama
│   ├── bot.py               # Telegram bot handler
│   ├── trading_engine.py    # Engine trading
│   ├── screener.py          # Analisis coin potensial
│   ├── wallet_manager.py    # Generate & manage wallet Solana
│   ├── dex_client.py        # Koneksi ke DEX (Raydium, Jupiter)
│   └── config.py            # Konfigurasi
├── config/                  # File konfigurasi
├── logs/                    # Log file
└── requirements.txt         # Dependencies
```

## Fitur Utama

### 1. **Telegram Bot Commands**
- `/start` - Mulai bot
- `/balance` - Cek saldo wallet
- `/generate` - Generate wallet Solana baru
- `/deposit` - Dapatkan alamat deposit
- `/withdraw <address> <amount>` - Withdraw SOL/SPL tokens
- `/scan` - Scan coin potensial
- `/trade <symbol> <amount>` - Execute trade
- `/positions` - Lihat posisi aktif
- `/settings` - Atur parameter trading
- `/help` - Bantuan

### 2. **Screener & Analisis**
- Real-time monitoring dari:
  - DexScreener API
  - Birdeye API
  - GeckoTerminal API
- Filter coin dengan kriteria:
  - Volume > $100K dalam 5 menit
  - Liquidity > $50K
  - Price change > 10% dalam 1 menit
  - New pairs (< 30 menit)
  - Holder distribution analysis
  - Social sentiment tracking

### 3. **Trading Engine**
- Time frame: 1-30 detik
- Auto buy/sell berdasarkan signal
- Stop-loss & take-profit otomatis
- Position sizing management
- Slippage protection
- MEV protection

### 4. **Wallet Management**
- Generate wallet Solana baru
- Import existing wallet
- Multi-wallet support
- Secure key storage (encrypted)
- Transaction history

### 5. **Security Features**
- Encrypted private keys
- Whitelist addresses
- Maximum trade limits
- Two-factor authentication option
- Transaction confirmation

## Instalasi di CyberPanel

### Prerequisites
- Python 3.9+
- Node.js (optional untuk frontend)
- PostgreSQL/MySQL database
- SSL certificate (auto dari CyberPanel)

### Langkah Instalasi

1. **Setup Environment**
```bash
cd /workspace/meme-trader-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. **Konfigurasi Environment Variables**
Buat file `.env` di root folder:
```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ADMIN_ID=your_telegram_id
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
HELIUS_API_KEY=your_helius_key
BIRDEYE_API_KEY=your_birdeye_key
DATABASE_URL=postgresql://user:pass@localhost/dbname
ENCRYPTION_KEY=your_encryption_key
```

3. **Setup Database**
```bash
psql -U username -c "CREATE DATABASE meme_trader;"
```

4. **Deploy sebagai Systemd Service**
```bash
sudo nano /etc/systemd/system/meme-trader.service
```

Content service:
```ini
[Unit]
Description=Meme Trader Bot
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/workspace/meme-trader-bot
Environment="PATH=/workspace/meme-trader-bot/venv/bin"
ExecStart=/workspace/meme-trader-bot/venv/bin/python bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

5. **Enable & Start Service**
```bash
sudo systemctl daemon-reload
sudo systemctl enable meme-trader
sudo systemctl start meme-trader
sudo systemctl status meme-trader
```

6. **Setup Nginx di CyberPanel**
- Login ke CyberPanel
- Buat website baru
- Point ke directory `/workspace/meme-trader-bot`
- Enable SSL
- Setup reverse proxy jika perlu

## API Endpoints yang Digunakan

### DexScreener
- `GET https://api.dexscreener.com/latest/dex/pairs/solana`
- `GET https://api.dexscreener.com/latest/dex/tokens/{tokenAddress}`

### Birdeye
- `GET https://public-api.birdeye.so/defi/token_price?address={address}`
- `GET https://public-api.birdeye.so/defi/new_pair_list?chain=Solana`

### Helius (RPC Enhanced)
- WebSocket untuk real-time transaction monitoring
- Token metadata API

### Jupiter Aggregator
- `GET https://quote-api.jup.ag/v6/quote`
- `POST https://quote-api.jup.ag/v6/swap`

## Warning & Risk Disclaimer

⚠️ **PENTING**: Trading meme coin memiliki risiko sangat tinggi:
- Volatilitas ekstrem (bisa rugi 100%)
- Banyak scam/rug pull
- Liquiditas bisa hilang tiba-tiba
- Hanya gunakan uang yang siap hilang
- Bot ini adalah tool, bukan jaminan profit
- Selalu lakukan DYOR (Do Your Own Research)

## Next Steps

Saya akan membuat file-file kode lengkap untuk:
1. Telegram bot handler
2. Trading engine dengan strategi 1-30 detik
3. Screener dengan multiple data sources
4. Wallet manager untuk Solana
5. Database models
6. Configuration files

Apakah Anda ingin saya lanjutkan membuat semua file kode tersebut?
