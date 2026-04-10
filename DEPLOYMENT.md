# Meme Coin Trading Bot - Deployment Guide for CyberPanel

## 📋 Prerequisites

Before deploying, you need to obtain the following:

### 1. Telegram Bot Token
1. Open Telegram and search for `@BotFather`
2. Send `/newbot` command
3. Follow instructions to create your bot
4. Save the bot token (looks like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 2. Your Telegram User ID
1. Search for `@userinfobot` on Telegram
2. Start the bot and it will show your user ID
3. Save this number (e.g., `123456789`)

### 3. API Keys (Optional but Recommended)
- **Helius API Key**: Get from https://helius.dev (better RPC performance)
- **Birdeye API Key**: Get from https://birdeye.so (for token data)

## 🚀 Installation Steps

### Step 1: Access Your Server
```bash
ssh root@your-server-ip
```

### Step 2: Navigate to Workspace
```bash
cd /workspace
```

### Step 3: Run Installation Script
```bash
chmod +x install.sh
sudo ./install.sh
```

The script will:
- Install Python, PostgreSQL, Redis
- Create virtual environment
- Install all dependencies
- Setup database
- Configure systemd service
- Generate encryption key

### Step 4: Configure Environment Variables
```bash
nano /workspace/.env
```

Update these values:
```env
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_ADMIN_ID=123456789
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
HELIUS_API_KEY=your_helius_key_here
BIRDEYE_API_KEY=your_birdeye_key_here
```

Save and exit (Ctrl+X, Y, Enter)

### Step 5: Start the Bot
```bash
sudo systemctl start meme-trader
sudo systemctl enable meme-trader
```

### Step 6: Check Status
```bash
sudo systemctl status meme-trader
```

You should see "active (running)"

### Step 7: View Logs
```bash
sudo journalctl -u meme-trader -f
```

Or:
```bash
tail -f /workspace/logs/trading_bot.log
```

## 🤖 Using the Bot

### Start Conversation
1. Open Telegram
2. Search for your bot by name
3. Click "Start" or send `/start`

### Available Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/help` | Show all commands |
| `/generate` | Create new Solana wallet |
| `/deposit` | Get deposit address |
| `/balance` | Check wallet balance |
| `/scan` | Find potential coins |
| `/trade <symbol> <amount>` | Buy token |
| `/positions` | View open positions |
| `/auto on/off` | Toggle auto-trading |
| `/settings` | View trading settings |
| `/history` | View trade history |
| `/withdraw <address> <amount>` | Withdraw SOL |
| `/export` | Export wallet data |

### Quick Start Guide

1. **Generate Wallet**
   ```
   /generate
   ```
   ⚠️ SAVE YOUR PRIVATE KEY SECURELY!

2. **Deposit SOL**
   ```
   /deposit
   ```
   Send SOL to the displayed address

3. **Check Balance**
   ```
   /balance
   ```

4. **Find Coins**
   ```
   /scan
   ```

5. **Trade**
   ```
   /trade PEPE 0.5
   ```

6. **Enable Auto-Trading** (Optional)
   ```
   /auto on
   ```

## 🔧 Configuration

### Adjust Trading Settings

Edit `/workspace/config/config.py`:

```python
# Risk Management
MAX_TRADE_AMOUNT_SOL = 1.0      # Max per trade
MIN_LIQUIDITY_USD = 50000       # Min liquidity
STOP_LOSS_PERCENT = 10.0        # Stop loss %
TAKE_PROFIT_PERCENT = 20.0      # Take profit %

# Time Frame (1-30 seconds)
TRADE_TIMEFRAME_MIN = 1
TRADE_TIMEFRAME_MAX = 30

# Position Limits
MAX_POSITIONS = 5               # Max concurrent positions
POSITION_SIZE_PERCENT = 20.0    # Portfolio % per position
```

### Update Bot Settings via Telegram
```
/settings
```

## 📊 Monitoring

### Check Bot Status
```bash
sudo systemctl status meme-trader
```

### View Real-time Logs
```bash
sudo journalctl -u meme-trader -f
```

### Check Application Logs
```bash
tail -f /workspace/logs/trading_bot.log
```

### Restart Bot
```bash
sudo systemctl restart meme-trader
```

### Stop Bot
```bash
sudo systemctl stop meme-trader
```

## 🔒 Security Best Practices

1. **Private Keys**
   - Never share your private key
   - Store backup in secure location
   - Use encrypted storage

2. **Environment File**
   - Keep `.env` file private
   - Set proper permissions: `chmod 600 /workspace/.env`
   - Never commit to git

3. **Wallet Security**
   - Use dedicated trading wallet
   - Don't store large amounts
   - Enable withdrawal whitelist

4. **Server Security**
   - Keep system updated
   - Use SSH keys instead of passwords
   - Configure firewall (UFW)
   - Regular backups

## 🛠 Troubleshooting

### Bot Not Starting
```bash
# Check logs
sudo journalctl -u meme-trader -n 50

# Test manually
cd /workspace/meme-trader-bot
source venv/bin/activate
python bot.py
```

### Import Errors
```bash
# Reinstall dependencies
source venv/bin/activate
pip install -r requirements.txt --force-reinstall
```

### Database Connection Error
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Restart PostgreSQL
sudo systemctl restart postgresql
```

### High Latency Issues
- Use Helius RPC instead of public RPC
- Consider upgrading server resources
- Check network connectivity

## 📈 Performance Optimization

### 1. Use Premium RPC
Sign up for Helius or QuickNode for faster RPC calls:
```env
SOLANA_RPC_URL=https://mainnet.helius-rpc.com/?api-key=YOUR_KEY
```

### 2. Enable Redis Caching
```bash
sudo systemctl enable redis
sudo systemctl start redis
```

### 3. Adjust Scan Interval
In config:
```python
SCREENER_INTERVAL_SECONDS = 5  # Reduce for faster scanning
```

### 4. Database Optimization
```sql
-- Add indexes for faster queries
CREATE INDEX idx_positions_mint ON positions(mint_address);
CREATE INDEX idx_trades_date ON trades(created_at);
```

## 💰 Cost Estimates

### Monthly Operating Costs
- **VPS/CyberPanel**: $10-50/month
- **RPC Provider (optional)**: $0-100/month
- **API Keys (optional)**: $0-50/month

### Trading Costs
- **Solana Gas Fees**: ~$0.00025 per transaction
- **DEX Fees**: 0.3% per trade (Raydium/Jupiter)

## ⚠️ Risk Disclaimer

**IMPORTANT**: Trading meme coins involves significant risk:

- 📉 **High Volatility**: Prices can drop 90%+ in minutes
- 🎭 **Scam Risk**: Many tokens are rug pulls
- 💸 **Loss of Funds**: You can lose your entire investment
- 🤖 **Bot Limitations**: No guarantee of profits

**Only trade with money you can afford to lose!**

## 📞 Support

For issues or questions:
1. Check logs first
2. Review this documentation
3. Check GitHub issues (if applicable)

## 🔄 Updates

To update the bot:
```bash
cd /workspace
git pull
sudo systemctl restart meme-trader
```

## 📝 Backup

### Backup Wallet
```bash
# Export wallet data
/telegram: /export

# Or manually backup
cp -r /workspace/config/wallets /backup/location
```

### Backup Database
```bash
pg_dump -U meme_trader_user meme_trader > backup.sql
```

### Full System Backup
```bash
tar -czf backup_$(date +%Y%m%d).tar.gz /workspace
```

---

**Good luck trading! 🚀**

Remember: DYOR (Do Your Own Research) and never invest more than you can afford to lose.
