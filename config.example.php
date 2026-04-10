<?php
/**
 * Configuration File for Crypto Analysis Bot
 * 
 * Salin file ini menjadi config.php dan isi dengan kredensial Anda
 */

// Telegram Bot Configuration
define('TELEGRAM_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE'); // Dapatkan dari @BotFather
define('TELEGRAM_CHAT_ID', 'YOUR_CHAT_ID_HERE'); // ID chat Telegram Anda

// Analysis Settings
define('MAX_COINS', 100); // Jumlah koin yang dianalisis (max 250)
define('MIN_VOLUME_USD', 1000000); // Minimum volume trading 24h ($1M)
define('MIN_CONFIDENCE', 55); // Minimum confidence level untuk sinyal (%)

// Technical Indicators Settings
define('RSI_PERIOD', 14);
define('RSI_OVERBOUGHT', 70);
define('RSI_OVERSOLD', 30);
define('EMA_FAST', 12);
define('EMA_SLOW', 26);
define('SMA_PERIOD', 20);
define('MACD_FAST', 12);
define('MACD_SLOW', 26);
define('MACD_SIGNAL', 9);

// API Settings
define('COINGECKO_API_BASE', 'https://api.coingecko.com/api/v3');
define('BINANCE_API_BASE', 'https://api.binance.com/api/v3');

// Timeouts (seconds)
define('API_TIMEOUT', 30);
define('EXECUTION_TIMEOUT', 55); // Max execution time

// Rate Limiting
define('TELEGRAM_MESSAGE_DELAY', 1); // Delay antar pesan (seconds)

// Cron Job Settings
define('AUTO_ANALYSIS_INTERVAL', 3600); // Run every 1 hour (in seconds)

// Logging
define('ENABLE_LOGGING', true);
define('LOG_FILE', __DIR__ . '/crypto_bot.log');

?>
