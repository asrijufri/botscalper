# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
TELEGRAM_ADMIN_ID = 123456789  # Ganti dengan Telegram ID Anda

# Solana Configuration
SOLANA_RPC_URL = "https://api.mainnet-beta.solana.com"
SOLANA_WS_URL = "wss://api.mainnet-beta.solana.com"
HELIUS_API_KEY = "YOUR_HELIUS_API_KEY"
BIRDEYE_API_KEY = "YOUR_BIRDEYE_API_KEY"

# Trading Configuration
MAX_TRADE_AMOUNT_SOL = 1.0  # Maximum trade amount in SOL
MIN_LIQUIDITY_USD = 50000  # Minimum liquidity in USD
MIN_VOLUME_24H_USD = 100000  # Minimum 24h volume in USD
SLIPPAGE_PERCENT = 5.0  # Default slippage percentage
STOP_LOSS_PERCENT = 10.0  # Default stop loss percentage
TAKE_PROFIT_PERCENT = 20.0  # Default take profit percentage

# Time Frame (in seconds)
TRADE_TIMEFRAME_MIN = 1
TRADE_TIMEFRAME_MAX = 30

# Security
ENCRYPTION_KEY = "YOUR_ENCRYPTION_KEY_HERE"  # 32 bytes key
WHITELIST_ADDRESSES = []  # List of whitelisted withdrawal addresses
MAX_WITHDRAWAL_PER_DAY = 5.0  # Maximum withdrawal per day in SOL

# Database
DATABASE_URL = "postgresql://user:password@localhost/meme_trader"

# Redis Cache
REDIS_URL = "redis://localhost:6379/0"

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = "/workspace/logs/trading_bot.log"

# Screener Settings
SCREENER_INTERVAL_SECONDS = 5  # How often to run screener
MAX_PAIRS_TO_TRACK = 50  # Maximum pairs to track simultaneously
NEW_PAIR_AGE_MAX_MINUTES = 30  # Only track pairs newer than this

# Risk Management
MAX_POSITIONS = 5  # Maximum concurrent positions
POSITION_SIZE_PERCENT = 20.0  # Percentage of portfolio per position
DAILY_LOSS_LIMIT_PERCENT = 10.0  # Stop trading if daily loss exceeds this
