# 🚀 Crypto Analysis Telegram Bot

Bot Telegram untuk menganalisis pasar kripto dengan berbagai indikator teknikal. Dibuat dengan PHP untuk kompatibilitas dengan CyberPanel.

## ✨ Fitur Utama

- **Analisis Cepat**: Mampu menganalisis 100+ koin dalam waktu kurang dari 1 menit
- **Multi Indikator**: 
  - RSI (Relative Strength Index)
  - MACD (Moving Average Convergence Divergence)
  - EMA (Exponential Moving Average)
  - SMA (Simple Moving Average)
  - Volume Analysis
  - Support & Resistance Levels
  - Trend Detection
- **Sinyal Trading**: Buy/Sell signals dengan confidence score
- **Real-time Data**: Menggunakan data dari CoinGecko dan Binance
- **Auto Pilot**: Dapat dijalankan otomatis dengan cron job
- **Format Detail**: Laporan lengkap dikirim ke Telegram

## 📋 Requirements

- PHP 7.4 atau lebih tinggi
- Extension cURL aktif
- Akses internet
- Telegram Bot Token
- CyberPanel atau hosting dengan PHP support

## 🔧 Instalasi

### 1. Clone atau Upload File

Upload semua file ke server Anda melalui FTP atau file manager di CyberPanel.

### 2. Buat Telegram Bot

1. Buka Telegram dan cari `@BotFather`
2. Kirim perintah `/newbot`
3. Ikuti instruksi untuk membuat bot
4. Simpan **Bot Token** yang diberikan

### 3. Dapatkan Chat ID

1. Buka Telegram dan cari `@userinfobot`
2. Start bot dan ia akan memberikan Chat ID Anda
3. Simpan **Chat ID** tersebut

### 4. Konfigurasi

```bash
# Jalankan setup script
chmod +x setup.sh
./setup.sh
```

Atau manual:

```bash
# Copy file konfigurasi
cp config.example.php config.php

# Edit config.php dengan kredensial Anda
nano config.php
```

Isi konfigurasi dengan:
- `TELEGRAM_BOT_TOKEN`: Token dari @BotFather
- `TELEGRAM_CHAT_ID`: Chat ID dari @userinfobot

### 5. Test Bot

```bash
php crypto_bot.php
```

## 🤖 Commands Telegram

- `/start` - Memulai bot dan melihat menu
- `/analyze` - Menjalankan analisis pasar penuh
- `/top10` - Menampilkan 10 sinyal trading terbaik
- `/help` - Menampilkan bantuan

## ⏰ Automated Analysis (Cron Job)

Untuk menjalankan analisis otomatis setiap jam:

```bash
crontab -e
```

Tambahkan baris berikut:

```
0 * * * * cd /path/to/bot && php crypto_bot.php >> crypto_bot.log 2>&1
```

Untuk setiap 30 menit:

```
*/30 * * * * cd /path/to/bot && php crypto_bot.php >> crypto_bot.log 2>&1
```

## 📊 Indikator yang Digunakan

### RSI (Relative Strength Index)
- **Oversold**: < 30 (potensi buy)
- **Overbought**: > 70 (potensi sell)

### MACD
- **Bullish**: Histogram positif
- **Bearish**: Histogram negatif

### EMA Cross
- **Fast EMA (12)**: Untuk trend jangka pendek
- **Slow EMA (26)**: Untuk trend jangka menengah

### Trend Detection
- STRONG_UPTREND
- UPTREND
- SIDEWAYS
- DOWNTREND
- STRONG_DOWNTREND

### Volume Analysis
- VERY_HIGH (> 2x average)
- HIGH (> 1.5x average)
- ABOVE_AVERAGE (> 1x average)
- AVERAGE
- LOW

## 🎯 Scoring System

Bot menggunakan sistem scoring untuk menentukan sinyal:

| Faktor | Score Range |
|--------|-------------|
| RSI Oversold | +3 |
| RSI Low | +1 |
| RSI Overbought | -3 |
| RSI High | -1 |
| MACD Bullish | +2 |
| MACD Bearish | -2 |
| Strong Uptrend | +4 |
| Uptrend | +2 |
| Strong Downtrend | -4 |
| Downtrend | -2 |
| Volume Spike | +2 |

**Signal Output:**
- **STRONG_BUY**: Score ≥ 6 (Confidence 60-100%)
- **BUY**: Score ≥ 3 (Confidence 50-70%)
- **HOLD**: Score -2 to 3 (Confidence 50%)
- **SELL**: Score ≤ -5 (Confidence 50-70%)
- **STRONG_SELL**: Score < -5 (Confidence 60-100%)

## 📁 Struktur File

```
/workspace/
├── crypto_bot.php      # Main bot file
├── config.php          # Configuration (buat sendiri)
├── config.example.php  # Configuration template
├── setup.sh           # Setup script
├── README.md          # Documentation
└── crypto_bot.log     # Log file (auto-created)
```

## 🔒 Keamanan

- Jangan commit file `config.php` ke Git
- Simpan token bot dengan aman
- Gunakan HTTPS untuk webhook
- Batasi akses ke file log

## ⚠️ Disclaimer

**PENTING**: Bot ini hanya untuk tujuan informasi dan edukasi. 

- Ini **BUKAN** nasihat finansial
- Selalu lakukan riset Anda sendiri (DYOR)
- Trading kripto memiliki risiko tinggi
- Past performance tidak menjamin hasil masa depan
- Gunakan dengan bijak dan bertanggung jawab

## 🛠️ Troubleshooting

### Bot tidak merespon
- Periksa token bot di config.php
- Pastikan server dapat mengakses Telegram API
- Cek log file untuk error

### Analisis lambat
- Kurangi MAX_COINS di config.php
- Tingkatkan timeout jika perlu
- Periksa koneksi internet server

### Error cURL
- Pastikan extension cURL aktif
- Periksa SSL certificate
- Coba set `CURLOPT_SSL_VERIFYPEER` ke false (development only)

## 📝 Customization

Anda dapat menyesuaikan:

- Jumlah koin yang dianalisis (`MAX_COINS`)
- Minimum volume (`MIN_VOLUME_USD`)
- Parameter indikator teknikal
- Confidence threshold
- Interval analisis otomatis

## 🤝 Support

Jika ada pertanyaan atau masalah:
1. Periksa dokumentasi ini
2. Cek log file untuk error details
3. Pastikan kredensial Telegram sudah benar

## 📄 License

Gunakan dengan bijak dan bertanggung jawab.

---

**Happy Trading! 📈🚀**

*Remember: Never invest more than you can afford to lose.*
