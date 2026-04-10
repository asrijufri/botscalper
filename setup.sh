#!/bin/bash

# ============================================
# Crypto Analysis Bot - Setup & Installation
# ============================================

echo "🚀 Crypto Analysis Telegram Bot - Setup Script"
echo "=============================================="
echo ""

# Check PHP version
echo "📋 Checking PHP version..."
php -v | head -n 1

if ! command -v php &> /dev/null; then
    echo "❌ PHP is not installed. Please install PHP first."
    exit 1
fi

# Create config file if not exists
if [ ! -f "config.php" ]; then
    echo ""
    echo "⚙️  Creating config.php from template..."
    cp config.example.php config.php
    echo "✅ config.php created!"
    echo ""
    echo "⚠️  IMPORTANT: Edit config.php with your Telegram credentials:"
    echo "   - TELEGRAM_BOT_TOKEN (get from @BotFather)"
    echo "   - TELEGRAM_CHAT_ID (your Telegram chat ID)"
    echo ""
    read -p "Press Enter after editing config.php..."
fi

# Set proper permissions
echo ""
echo "🔐 Setting file permissions..."
chmod 755 crypto_bot.php
chmod 644 config.php
touch crypto_bot.log
chmod 644 crypto_bot.log

# Test the bot
echo ""
echo "🧪 Testing bot configuration..."
php -l crypto_bot.php

if [ $? -eq 0 ]; then
    echo "✅ PHP syntax check passed!"
else
    echo "❌ PHP syntax error detected!"
    exit 1
fi

# Show cron job setup
echo ""
echo "📅 Setting up automated analysis (Cron Job)..."
echo ""
echo "To run analysis automatically every hour, add this to your crontab:"
echo ""
echo "0 * * * * cd $(pwd) && php crypto_bot.php >> crypto_bot.log 2>&1"
echo ""
echo "Or for every 30 minutes:"
echo "*/30 * * * * cd $(pwd) && php crypto_bot.php >> crypto_bot.log 2>&1"
echo ""
read -p "Do you want to add this to crontab now? (y/n): " add_cron

if [ "$add_cron" = "y" ] || [ "$add_cron" = "Y" ]; then
    (crontab -l 2>/dev/null; echo "0 * * * * cd $(pwd) && php crypto_bot.php >> crypto_bot.log 2>&1") | crontab -
    echo "✅ Cron job added!"
    crontab -l
fi

# Manual test run option
echo ""
read -p "Do you want to run a test analysis now? (y/n): " run_test

if [ "$run_test" = "y" ] || [ "$run_test" = "Y" ]; then
    echo ""
    echo "🔄 Running test analysis..."
    echo "This may take 1-2 minutes..."
    php crypto_bot.php
fi

echo ""
echo "=============================================="
echo "✅ Setup Complete!"
echo "=============================================="
echo ""
echo "Next Steps:"
echo "1. Make sure you edited config.php with correct credentials"
echo "2. Get your Telegram Bot Token from @BotFather"
echo "3. Get your Chat ID from @userinfobot"
echo "4. Run 'php crypto_bot.php' to test manually"
echo "5. Set up cron job for automated analysis"
echo ""
echo "Telegram Commands:"
echo "  /start - Start the bot"
echo "  /analyze - Run full market analysis"
echo "  /top10 - Show top 10 trading signals"
echo "  /help - Show help message"
echo ""
echo "Happy Trading! 📈"
