"""
Trading Engine
Execute trades based on signals with risk management
"""

import asyncio
import logging
from typing import Optional, Dict, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TradeStatus(Enum):
    """Trade status"""
    PENDING = "pending"
    OPEN = "open"
    CLOSED = "closed"
    STOPPED = "stopped"
    FAILED = "failed"


class TradeType(Enum):
    """Trade type"""
    BUY = "buy"
    SELL = "sell"


@dataclass
class Position:
    """Represents an open trading position"""
    mint_address: str
    symbol: str
    entry_price: float
    current_price: float
    amount_tokens: float
    amount_sol: float
    stop_loss: float
    take_profit: float
    status: TradeStatus
    opened_at: datetime
    closed_at: Optional[datetime] = None
    pnl_percent: float = 0.0
    pnl_sol: float = 0.0
    tx_hash: Optional[str] = None


@dataclass
class TradeConfig:
    """Trading configuration"""
    max_positions: int = 5
    position_size_sol: float = 0.5
    stop_loss_percent: float = 10.0
    take_profit_percent: float = 20.0
    slippage_bps: int = 50
    min_signal_score: float = 50.0
    timeframe_seconds: int = 5
    daily_loss_limit_sol: float = 2.0
    auto_trade: bool = False


class TradingEngine:
    def __init__(self, dex_client, config: TradeConfig = None):
        """
        Initialize trading engine
        
        Args:
            dex_client: DEXClient instance for executing trades
            config: Trading configuration
        """
        self.dex_client = dex_client
        self.config = config or TradeConfig()
        
        # State
        self.positions: Dict[str, Position] = {}
        self.trade_history: List[Position] = []
        self.daily_pnl = 0.0
        self.trades_today = 0
        self.is_running = False
        
        # Statistics
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
    
    async def execute_buy(self, mint_address: str, symbol: str, amount_sol: float) -> Optional[Position]:
        """
        Execute a buy order
        
        Args:
            mint_address: Token mint address
            symbol: Token symbol
            amount_sol: Amount of SOL to spend
            
        Returns:
            Position object if successful
        """
        try:
            logger.info(f"Executing BUY: {symbol} - {amount_sol} SOL")
            
            # Check if we have enough balance
            balance = await self.dex_client.get_balance(str(self.dex_client.keypair.pubkey()))
            if balance < amount_sol:
                logger.error(f"Insufficient balance: {balance} SOL < {amount_sol} SOL")
                return None
            
            # Check position limit
            if len(self.positions) >= self.config.max_positions:
                logger.warning(f"Max positions reached: {len(self.positions)}")
                return None
            
            # Get current price
            price = await self.dex_client.get_token_price(mint_address)
            if price <= 0:
                logger.error("Invalid token price")
                return None
            
            # Calculate stop loss and take profit
            stop_loss = price * (1 - self.config.stop_loss_percent / 100)
            take_profit = price * (1 + self.config.take_profit_percent / 100)
            
            # Execute swap
            tx_hash = await self.dex_client.buy_token(
                mint_address,
                amount_sol,
                self.config.slippage_bps
            )
            
            if not tx_hash:
                logger.error("Swap transaction failed")
                return None
            
            # Wait for confirmation
            confirmed = await self.dex_client.wait_for_confirmation(tx_hash)
            if not confirmed:
                logger.error("Transaction not confirmed")
                return None
            
            # Calculate tokens received (approximate)
            amount_tokens = (amount_sol * 0.97) / price  # Assuming ~3% slippage/fees
            
            # Create position
            position = Position(
                mint_address=mint_address,
                symbol=symbol,
                entry_price=price,
                current_price=price,
                amount_tokens=amount_tokens,
                amount_sol=amount_sol,
                stop_loss=stop_loss,
                take_profit=take_profit,
                status=TradeStatus.OPEN,
                opened_at=datetime.utcnow(),
                tx_hash=tx_hash
            )
            
            # Store position
            self.positions[mint_address] = position
            self.total_trades += 1
            self.trades_today += 1
            
            logger.info(f"BUY executed: {symbol} @ ${price:.8f} | TX: {tx_hash}")
            return position
            
        except Exception as e:
            logger.error(f"Error executing buy: {e}")
            return None
    
    async def execute_sell(self, mint_address: str, reason: str = "") -> Optional[Position]:
        """
        Execute a sell order for a position
        
        Args:
            mint_address: Token mint address
            reason: Reason for selling
            
        Returns:
            Updated Position object if successful
        """
        try:
            if mint_address not in self.positions:
                logger.error(f"No position found for {mint_address}")
                return None
            
            position = self.positions[mint_address]
            
            logger.info(f"Executing SELL: {position.symbol} - Reason: {reason}")
            
            # Get current price
            current_price = await self.dex_client.get_token_price(mint_address)
            if current_price <= 0:
                logger.error("Invalid token price")
                return None
            
            # Calculate tokens to sell (sell 95% to account for rounding)
            tokens_to_sell = int(position.amount_tokens * 0.95 * 1e9)  # Convert to lamports
            
            # Execute swap
            tx_hash = await self.dex_client.sell_token(
                mint_address,
                tokens_to_sell,
                self.config.slippage_bps
            )
            
            if not tx_hash:
                logger.error("Swap transaction failed")
                return None
            
            # Wait for confirmation
            confirmed = await self.dex_client.wait_for_confirmation(tx_hash)
            if not confirmed:
                logger.error("Transaction not confirmed")
                return None
            
            # Update position
            position.current_price = current_price
            position.closed_at = datetime.utcnow()
            position.status = TradeStatus.CLOSED
            position.tx_hash = tx_hash
            
            # Calculate PnL
            position.pnl_percent = ((current_price - position.entry_price) / position.entry_price) * 100
            position.pnl_sol = (position.amount_tokens * current_price) - position.amount_sol
            
            # Update statistics
            if position.pnl_sol > 0:
                self.winning_trades += 1
            else:
                self.losing_trades += 1
            
            self.daily_pnl += position.pnl_sol
            
            # Move to history
            self.trade_history.append(position)
            del self.positions[mint_address]
            
            logger.info(
                f"SELL executed: {position.symbol} | "
                f"PnL: {position.pnl_percent:.2f}% ({position.pnl_sol:.4f} SOL) | "
                f"TX: {tx_hash}"
            )
            
            return position
            
        except Exception as e:
            logger.error(f"Error executing sell: {e}")
            return None
    
    async def check_positions(self):
        """Check all open positions for stop loss / take profit"""
        for mint_address, position in list(self.positions.items()):
            try:
                # Get current price
                current_price = await self.dex_client.get_token_price(mint_address)
                position.current_price = current_price
                
                # Update PnL
                position.pnl_percent = ((current_price - position.entry_price) / position.entry_price) * 100
                position.pnl_sol = (position.amount_tokens * current_price) - position.amount_sol
                
                # Check stop loss
                if current_price <= position.stop_loss:
                    logger.warning(f"Stop loss triggered for {position.symbol}")
                    await self.execute_sell(mint_address, "Stop Loss")
                    continue
                
                # Check take profit
                if current_price >= position.take_profit:
                    logger.info(f"Take profit triggered for {position.symbol}")
                    await self.execute_sell(mint_address, "Take Profit")
                    continue
                
                # Log position status
                logger.debug(
                    f"{position.symbol}: ${current_price:.8f} | "
                    f"PnL: {position.pnl_percent:+.2f}%"
                )
                
            except Exception as e:
                logger.error(f"Error checking position {mint_address}: {e}")
    
    async def process_signal(self, signal):
        """
        Process a trading signal from screener
        
        Args:
            signal: TokenSignal from screener
        """
        if not self.config.auto_trade:
            logger.info(f"Auto-trade disabled. Signal: {signal.symbol} (Score: {signal.score})")
            return
        
        # Check signal score
        if signal.score < self.config.min_signal_score:
            logger.info(f"Signal score too low: {signal.score} < {self.config.min_signal_score}")
            return
        
        # Check if already have position
        if signal.mint_address in self.positions:
            logger.info(f"Already have position in {signal.symbol}")
            return
        
        # Check daily loss limit
        if abs(self.daily_pnl) >= self.config.daily_loss_limit_sol:
            logger.warning(f"Daily loss limit reached: {self.daily_pnl:.2f} SOL")
            return
        
        # Execute buy
        await self.execute_buy(
            signal.mint_address,
            signal.symbol,
            self.config.position_size_sol
        )
    
    async def run_monitoring_loop(self, interval: int = None):
        """
        Run continuous monitoring loop
        
        Args:
            interval: Check interval in seconds
        """
        interval = interval or self.config.timeframe_seconds
        
        logger.info(f"Starting trading monitor (interval: {interval}s)")
        self.is_running = True
        
        while self.is_running:
            try:
                # Check positions
                await self.check_positions()
                
                # Wait for next iteration
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"Monitor loop error: {e}")
                await asyncio.sleep(interval)
    
    def stop(self):
        """Stop the monitoring loop"""
        self.is_running = False
        logger.info("Trading monitor stopped")
    
    def get_portfolio_summary(self) -> Dict:
        """Get portfolio summary"""
        total_value_sol = sum(p.amount_tokens * p.current_price for p in self.positions.values())
        total_invested = sum(p.amount_sol for p in self.positions.values())
        unrealized_pnl = total_value_sol - total_invested
        
        return {
            'open_positions': len(self.positions),
            'total_value_sol': total_value_sol,
            'total_invested_sol': total_invested,
            'unrealized_pnl_sol': unrealized_pnl,
            'unrealized_pnl_percent': (unrealized_pnl / total_invested * 100) if total_invested > 0 else 0,
            'daily_pnl_sol': self.daily_pnl,
            'trades_today': self.trades_today,
            'total_trades': self.total_trades,
            'win_rate': (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        }
    
    def get_position_details(self, mint_address: str) -> Optional[Dict]:
        """Get detailed position information"""
        if mint_address not in self.positions:
            return None
        
        position = self.positions[mint_address]
        return {
            'symbol': position.symbol,
            'entry_price': position.entry_price,
            'current_price': position.current_price,
            'pnl_percent': position.pnl_percent,
            'pnl_sol': position.pnl_sol,
            'stop_loss': position.stop_loss,
            'take_profit': position.take_profit,
            'opened_at': position.opened_at.isoformat(),
            'tx_hash': position.tx_hash
        }


# Example usage
if __name__ == "__main__":
    async def main():
        # This is just a demo - won't work without actual DEX client
        print("Trading Engine initialized")
        print("Configure with actual DEX client to start trading")
    
    asyncio.run(main())
