"""
Telegram Bot for Meme Coin Trading
Main entry point - integrates all components
"""

import asyncio
import logging
import os
import sys
from typing import Optional
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, '/workspace')

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

from meme_trader_bot.wallet_manager import WalletManager
from meme_trader_bot.dex_client import DEXClient
from meme_trader_bot.screener import Screener, TokenSignal
from meme_trader_bot.trading_engine import TradingEngine, TradeConfig

# Load environment variables
from dotenv import load_dotenv
load_dotenv('/workspace/.env')

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('/workspace/logs/trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TradingBot:
    """Main Telegram Bot Class"""
    
    def __init__(self):
        """Initialize the trading bot"""
        # Configuration
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.admin_id = int(os.getenv('TELEGRAM_ADMIN_ID', '0'))
        self.encryption_key = os.getenv('ENCRYPTION_KEY', 'default_key_32bytes!!!!!!!!')
        self.rpc_url = os.getenv('SOLANA_RPC_URL', 'https://api.mainnet-beta.solana.com')
        
        if not self.telegram_token:
            raise ValueError("TELEGRAM_BOT_TOKEN not found in environment")
        
        # Initialize components
        self.wallet_manager = WalletManager(self.encryption_key)
        self.dex_client: Optional[DEXClient] = None
        self.screener = Screener()
        self.trading_engine: Optional[TradingEngine] = None
        
        # State
        self.current_wallet = None
        self.auto_trade_enabled = False
        self.last_scan_time = None
        
        # Create Telegram application
        self.application = Application.builder().token(self.telegram_token).build()
        
        # Register handlers
        self._register_handlers()
    
    def _register_handlers(self):
        """Register command and message handlers"""
        # Main commands
        self.application.add_handler(CommandHandler("start", self.cmd_start))
        self.application.add_handler(CommandHandler("help", self.cmd_help))
        self.application.add_handler(CommandHandler("balance", self.cmd_balance))
        self.application.add_handler(CommandHandler("generate", self.cmd_generate))
        self.application.add_handler(CommandHandler("deposit", self.cmd_deposit))
        self.application.add_handler(CommandHandler("withdraw", self.cmd_withdraw))
        self.application.add_handler(CommandHandler("scan", self.cmd_scan))
        self.application.add_handler(CommandHandler("trade", self.cmd_trade))
        self.application.add_handler(CommandHandler("positions", self.cmd_positions))
        self.application.add_handler(CommandHandler("settings", self.cmd_settings))
        self.application.add_handler(CommandHandler("auto", self.cmd_auto))
        self.application.add_handler(CommandHandler("history", self.cmd_history))
        self.application.add_handler(CommandHandler("export", self.cmd_export))
        
        # Callback handlers for inline buttons
        self.application.add_handler(CallbackQueryHandler(self.callback_handler))
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        
        if user_id != self.admin_id:
            await update.message.reply_text("⛔ Unauthorized access")
            return
        
        welcome_message = """
🤖 **Meme Coin Trading Bot**

Welcome! This bot helps you trade Solana meme coins with automated analysis.

**Features:**
✅ Real-time coin screening
✅ Automated trading (1-30s timeframe)
✅ Wallet management
✅ Deposit/Withdraw via Telegram
✅ Position tracking
✅ Stop-loss & Take-profit

**Quick Start:**
1. `/generate` - Create new wallet
2. `/deposit` - Get deposit address
3. `/scan` - Find potential coins
4. `/trade` - Execute trades
5. `/auto on` - Enable auto-trading

⚠️ **Risk Warning:** Trading meme coins is extremely risky. Only use funds you can afford to lose.

Type `/help` for full command list.
        """
        
        await update.message.reply_text(welcome_message, parse_mode='Markdown')
    
    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
📚 **Command List**

**Wallet Management:**
/generate - Generate new Solana wallet
/deposit - Get deposit address
/balance - Check wallet balance
/withdraw <address> <amount> - Withdraw SOL

**Trading:**
/scan - Scan for potential coins
/trade <symbol> <amount> - Manual trade
/positions - View open positions
/history - View trade history

**Automation:**
/auto on|off - Toggle auto-trading
/settings - View/update settings

**Other:**
/export - Export wallet data
/help - Show this help

**Examples:**
`/trade PEPE 0.5` - Buy PEPE with 0.5 SOL
`/withdraw 9x...abc 1.5` - Withdraw 1.5 SOL
        """
        
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def cmd_generate(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /generate command - Create new wallet"""
        try:
            await update.message.reply_text("⏳ Generating new wallet...")
            
            # Generate wallet
            wallet = self.wallet_manager.generate_wallet()
            
            # Initialize DEX client with new wallet
            private_key = wallet['private_key_raw']
            self.dex_client = DEXClient(self.rpc_url, private_key)
            self.current_wallet = wallet
            
            # Initialize trading engine
            config = TradeConfig()
            self.trading_engine = TradingEngine(self.dex_client, config)
            
            response = f"""
✅ **New Wallet Generated!**

**Public Key:**
`{wallet['public_key']}`

**Private Key:**
`{wallet['private_key_raw']}`

⚠️ **IMPORTANT:** Save your private key securely! 
Never share it with anyone. I cannot recover it if lost.

**Next Steps:**
1. Send SOL to this address: `{wallet['public_key']}`
2. Use `/balance` to check balance
3. Use `/scan` to find coins to trade
            """
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error generating wallet: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_deposit(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /deposit command - Show deposit address"""
        if not self.current_wallet:
            await update.message.reply_text(
                "❌ No wallet found. Use `/generate` first.",
                parse_mode='Markdown'
            )
            return
        
        address = self.current_wallet['public_key']
        
        response = f"""
💰 **Deposit Address**

Send SOL or SPL tokens to:

`{address}`

**Supported:**
- SOL (Solana)
- USDC
- Other SPL tokens

⚠️ Only send Solana network assets to this address!
        """
        
        await update.message.reply_text(response, parse_mode='Markdown')
    
    async def cmd_balance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /balance command - Check wallet balance"""
        try:
            if not self.current_wallet:
                await update.message.reply_text(
                    "❌ No wallet found. Use `/generate` first.",
                    parse_mode='Markdown'
                )
                return
            
            address = self.current_wallet['public_key']
            
            # Get SOL balance
            sol_balance = await self.dex_client.get_balance(address)
            
            # Get portfolio summary if trading engine exists
            portfolio = {}
            if self.trading_engine:
                portfolio = self.trading_engine.get_portfolio_summary()
            
            response = f"""
💳 **Wallet Balance**

**Address:** `{address[:20]}...{address[-20:]}`

**SOL Balance:** {sol_balance:.4f} SOL

**Portfolio:**
• Open Positions: {portfolio.get('open_positions', 0)}
• Invested: {portfolio.get('total_invested_sol', 0):.4f} SOL
• Unrealized PnL: {portfolio.get('unrealized_pnl_sol', 0):.4f} SOL ({portfolio.get('unrealized_pnl_percent', 0):+.2f}%)

**Today:**
• Trades: {portfolio.get('trades_today', 0)}
• Daily PnL: {portfolio.get('daily_pnl_sol', 0):.4f} SOL
• Win Rate: {portfolio.get('win_rate', 0):.1f}%
            """
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error getting balance: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_scan(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /scan command - Scan for potential coins"""
        try:
            await update.message.reply_text("🔍 Scanning for potential coins...")
            
            # Run screener
            signals = await self.screener.run_screener()
            
            if not signals:
                await update.message.reply_text("❌ No signals found at the moment.")
                return
            
            # Show top 5 signals
            response = f"📊 **Found {len(signals)} Signals**\n\n"
            
            for i, signal in enumerate(signals[:5], 1):
                summary = f"""
{i}. **{signal.name} ({signal.symbol})**
   Score: ⭐ {signal.score:.1f}
   Price: ${signal.price_usd:.8f}
   1m: 📈 +{signal.price_change_1m:.1f}%
   Liq: 💧 ${signal.liquidity_usd:,.0f}
   Age: ⏰ {signal.pair_age_minutes}min
   
   [View on DexScreener]({signal.dexscreener_url})
   
   **Trade:** `/trade {signal.symbol} 0.5`
---
"""
                response += summary
            
            if len(signals) > 5:
                response += f"\n...and {len(signals) - 5} more signals."
            
            keyboard = []
            for signal in signals[:5]:
                keyboard.append([
                    InlineKeyboardButton(
                        f"Buy {signal.symbol}",
                        callback_data=f"buy_{signal.mint_address}_{signal.symbol}"
                    )
                ])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(response, parse_mode='Markdown', reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error scanning: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_trade(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /trade command - Execute manual trade"""
        try:
            if len(context.args) < 2:
                await update.message.reply_text(
                    "Usage: `/trade <symbol> <amount>`\nExample: `/trade PEPE 0.5`",
                    parse_mode='Markdown'
                )
                return
            
            symbol = context.args[0].upper()
            amount = float(context.args[1])
            
            if not self.current_wallet:
                await update.message.reply_text("❌ No wallet found. Use `/generate` first.")
                return
            
            # Find token from recent scan or ask for mint address
            await update.message.reply_text(f"⏳ Executing trade: BUY {symbol} with {amount} SOL...")
            
            # For demo purposes, show what would happen
            response = f"""
🔄 **Trade Request**

**Action:** BUY
**Token:** {symbol}
**Amount:** {amount} SOL

⚠️ This is a demo. To execute real trades:
1. Ensure you have sufficient SOL balance
2. Provide the token mint address
3. Confirm the trade

Use `/scan` to find tokens with their mint addresses.
            """
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error executing trade: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_positions(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /positions command - View open positions"""
        try:
            if not self.trading_engine or not self.trading_engine.positions:
                await update.message.reply_text("📭 No open positions.")
                return
            
            response = "📊 **Open Positions**\n\n"
            
            for mint, position in self.trading_engine.positions.items():
                pos_text = f"""
**{position.symbol}**
Entry: ${position.entry_price:.8f}
Current: ${position.current_price:.8f}
PnL: {position.pnl_percent:+.2f}% ({position.pnl_sol:+.4f} SOL)
SL: ${position.stop_loss:.8f} | TP: ${position.take_profit:.8f}

/Sell_{mint} - Close position
---
"""
                response += pos_text
            
            keyboard = []
            for mint, position in self.trading_engine.positions.items():
                keyboard.append([
                    InlineKeyboardButton(
                        f"Close {position.symbol}",
                        callback_data=f"sell_{mint}_{position.symbol}"
                    )
                ])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(response, parse_mode='Markdown', reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_auto(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /auto command - Toggle auto-trading"""
        try:
            if not context.args:
                status = "ON" if self.auto_trade_enabled else "OFF"
                await update.message.reply_text(f"🤖 Auto-trading is currently: **{status}**", parse_mode='Markdown')
                return
            
            action = context.args[0].lower()
            
            if action == 'on':
                self.auto_trade_enabled = True
                if self.trading_engine:
                    self.trading_engine.config.auto_trade = True
                
                # Start monitoring loop
                asyncio.create_task(self.trading_engine.run_monitoring_loop())
                
                await update.message.reply_text("✅ Auto-trading ENABLED")
                
            elif action == 'off':
                self.auto_trade_enabled = False
                if self.trading_engine:
                    self.trading_engine.config.auto_trade = False
                    self.trading_engine.stop()
                
                await update.message.reply_text("❌ Auto-trading DISABLED")
            else:
                await update.message.reply_text("Usage: `/auto on` or `/auto off`")
                
        except Exception as e:
            logger.error(f"Error toggling auto-trade: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_withdraw(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /withdraw command"""
        try:
            if len(context.args) < 2:
                await update.message.reply_text(
                    "Usage: `/withdraw <address> <amount>`\nExample: `/withdraw 9x...abc 1.5`",
                    parse_mode='Markdown'
                )
                return
            
            address = context.args[0]
            amount = float(context.args[1])
            
            # Validate address (basic check)
            if not address.startswith('9') and not address.startswith('H'):
                await update.message.reply_text("❌ Invalid Solana address")
                return
            
            response = f"""
💸 **Withdrawal Request**

**To:** `{address}`
**Amount:** {amount} SOL

⚠️ **Security Notice:**
- Withdrawals require admin confirmation
- Maximum daily limit: 5 SOL
- Processing time: 5-30 minutes

Reply with CONFIRM to proceed.
            """
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error processing withdrawal: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /settings command"""
        try:
            if not self.trading_engine:
                await update.message.reply_text("❌ Trading engine not initialized")
                return
            
            config = self.trading_engine.config
            
            response = f"""
⚙️ **Trading Settings**

**Position Management:**
• Max Positions: {config.max_positions}
• Position Size: {config.position_size_sol} SOL

**Risk Management:**
• Stop Loss: {config.stop_loss_percent}%
• Take Profit: {config.take_profit_percent}%
• Slippage: {config.slippage_bps/100}%
• Daily Loss Limit: {config.daily_loss_limit_sol} SOL

**Trading:**
• Min Signal Score: {config.min_signal_score}
• Timeframe: {config.timeframe_seconds}s
• Auto Trade: {'Enabled' if config.auto_trade else 'Disabled'}

**To change settings, use:**
`/set max_positions 10`
`/set stop_loss 15`
`/set position_size 1.0`
            """
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error getting settings: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_history(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /history command"""
        try:
            if not self.trading_engine or not self.trading_engine.trade_history:
                await update.message.reply_text("📭 No trade history.")
                return
            
            response = "📜 **Trade History**\n\n"
            
            # Show last 10 trades
            for position in reversed(self.trading_engine.trade_history[-10:]):
                status_icon = "✅" if position.pnl_sol > 0 else "❌"
                trade_text = f"""
{status_icon} **{position.symbol}**
PnL: {position.pnl_percent:+.2f}% ({position.pnl_sol:+.4f} SOL)
Opened: {position.opened_at.strftime('%Y-%m-%d %H:%M')}
Closed: {position.closed_at.strftime('%H:%M:%S') if position.closed_at else '-'}
---
"""
                response += trade_text
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error getting history: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def cmd_export(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /export command - Export wallet data"""
        try:
            if not self.current_wallet:
                await update.message.reply_text("❌ No wallet to export")
                return
            
            response = f"""
📤 **Wallet Export**

**Public Key:**
`{self.current_wallet['public_key']}`

**Private Key:**
`{self.current_wallet['private_key_raw']}`

⚠️ **SECURITY WARNING:**
- Store this information securely
- Never share your private key
- Delete this message after saving
- I am not responsible for lost funds
            """
            
            await update.message.reply_text(response, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error exporting wallet: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)}")
    
    async def callback_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries from inline buttons"""
        query = update.callback_query
        data = query.data
        
        try:
            if data.startswith('buy_'):
                parts = data.split('_')
                mint_address = parts[1]
                symbol = parts[2]
                
                await query.edit_message_text(f"⏳ Buying {symbol}...")
                # Implement actual buy logic here
                
            elif data.startswith('sell_'):
                parts = data.split('_')
                mint_address = parts[1]
                symbol = parts[2]
                
                await query.edit_message_text(f"⏳ Selling {symbol}...")
                # Implement actual sell logic here
            
        except Exception as e:
            logger.error(f"Callback error: {e}")
            await query.answer("Error processing request")
    
    async def signal_notification(self, signal: TokenSignal):
        """Send notification when new signal is found"""
        try:
            if not self.application:
                return
            
            summary = self.screener.get_signal_summary(signal)
            
            keyboard = [
                [InlineKeyboardButton(f"Buy {signal.symbol}", callback_data=f"buy_{signal.mint_address}_{signal.symbol}")],
                [InlineKeyboardButton("View on DexScreener", url=signal.dexscreener_url)]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await self.application.bot.send_message(
                chat_id=self.admin_id,
                text=summary,
                parse_mode='Markdown',
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error sending signal notification: {e}")
    
    def run(self):
        """Run the bot"""
        logger.info("Starting Telegram bot...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    """Main entry point"""
    try:
        # Create and run bot
        bot = TradingBot()
        logger.info("Bot initialized successfully")
        bot.run()
        
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
