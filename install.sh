#!/bin/bash

# Meme Trader Bot Installation Script for CyberPanel
# Run this script as root or with sudo

set -e

echo "🚀 Meme Trader Bot Installation Script"
echo "======================================"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}Please run as root (use sudo)${NC}"
    exit 1
fi

# Update system packages
echo -e "${YELLOW}Updating system packages...${NC}"
apt update && apt upgrade -y

# Install Python and dependencies
echo -e "${YELLOW}Installing Python and dependencies...${NC}"
apt install -y python3 python3-pip python3-venv python3-dev

# Install Node.js (optional, for future web interface)
echo -e "${YELLOW}Installing Node.js...${NC}"
curl -fsSL https://deb.nodesource.com/setup_18.x | bash -
apt install -y nodejs

# Install PostgreSQL
echo -e "${YELLOW}Installing PostgreSQL...${NC}"
apt install -y postgresql postgresql-contrib

# Install Redis
echo -e "${YELLOW}Installing Redis...${NC}"
apt install -y redis-server

# Create project directory
echo -e "${YELLOW}Setting up project directory...${NC}"
cd /workspace

# Create virtual environment
echo -e "${YELLOW}Creating Python virtual environment...${NC}"
cd /workspace/meme-trader-bot
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo -e "${YELLOW}Installing Python dependencies...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

# Setup database
echo -e "${YELLOW}Setting up PostgreSQL database...${NC}"
sudo -u postgres psql -c "CREATE DATABASE meme_trader;" || true
sudo -u postgres psql -c "CREATE USER meme_trader_user WITH PASSWORD 'change_this_password';" || true
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE meme_trader TO meme_trader_user;" || true

# Create logs directory with proper permissions
echo -e "${YELLOW}Setting up logging...${NC}"
mkdir -p /workspace/logs
chmod 755 /workspace/logs
touch /workspace/logs/trading_bot.log
chmod 644 /workspace/logs/trading_bot.log

# Create .env file
echo -e "${YELLOW}Creating environment file...${NC}"
if [ ! -f /workspace/.env ]; then
    cp /workspace/.env.example /workspace/.env
    echo -e "${RED}IMPORTANT: Edit /workspace/.env with your actual credentials!${NC}"
fi

# Generate encryption key
echo -e "${YELLOW}Generating encryption key...${NC}"
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
echo "ENCRYPTION_KEY=$ENCRYPTION_KEY" >> /workspace/.env

# Setup systemd service
echo -e "${YELLOW}Setting up systemd service...${NC}"
cp /workspace/meme-trader.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable meme-trader

# Set proper permissions
echo -e "${YELLOW}Setting permissions...${NC}"
chown -R www-data:www-data /workspace
chmod +x /workspace/meme-trader-bot/bot.py

# Firewall configuration (if UFW is enabled)
if ufw status | grep -q "Status: active"; then
    echo -e "${YELLOW}Configuring firewall...${NC}"
    ufw allow 22/tcp  # SSH
    ufw allow 80/tcp  # HTTP
    ufw allow 443/tcp # HTTPS
fi

# Final instructions
echo ""
echo -e "${GREEN}=============================================${NC}"
echo -e "${GREEN}Installation Complete! ✅${NC}"
echo -e "${GREEN}=============================================${NC}"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Edit /workspace/.env with your credentials:"
echo "   - TELEGRAM_BOT_TOKEN (get from @BotFather)"
echo "   - TELEGRAM_ADMIN_ID (your Telegram user ID)"
echo "   - SOLANA_RPC_URL (or use Helius for better performance)"
echo "   - BIRDEYE_API_KEY (get from birdeye.so)"
echo ""
echo "2. Start the bot:"
echo "   sudo systemctl start meme-trader"
echo ""
echo "3. Check status:"
echo "   sudo systemctl status meme-trader"
echo ""
echo "4. View logs:"
echo "   sudo journalctl -u meme-trader -f"
echo "   or"
echo "   tail -f /workspace/logs/trading_bot.log"
echo ""
echo -e "${RED}⚠️  SECURITY REMINDER:${NC}"
echo "- Keep your private keys secure"
echo "- Never share your .env file"
echo "- Use a dedicated wallet for trading"
echo "- Start with small amounts to test"
echo ""
echo -e "${YELLOW}For more information, see README.md${NC}"
