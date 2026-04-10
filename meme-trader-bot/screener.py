"""
Screener Module
Analyze and find potential meme coins from multiple sources
"""

import asyncio
import aiohttp
import logging
from typing import Optional, Dict, List, Tuple
from datetime import datetime, timedelta
import time
from dataclasses import dataclass
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TokenSignal:
    """Represents a trading signal for a token"""
    mint_address: str
    symbol: str
    name: str
    price_usd: float
    price_change_1m: float
    price_change_5m: float
    volume_24h: float
    liquidity_usd: float
    pair_age_minutes: int
    holder_count: int
    top_10_holder_percent: float
    score: float
    timestamp: datetime
    dexscreener_url: str
    reasons: List[str]


class ScreenerStrategy(Enum):
    """Trading strategies"""
    MOMENTUM = "momentum"
    VOLUME_SPIKE = "volume_spike"
    NEW_PAIR = "new_pair"
    WHALE_ACTIVITY = "whale_activity"


class Screener:
    def __init__(self):
        """Initialize screener with API endpoints"""
        self.dexscreener_base = "https://api.dexscreener.com/latest"
        self.birdeye_base = "https://public-api.birdeye.so/defi"
        self.geckoterminal_base = "https://api.geckoterminal.com/api/v2"
        
        # Filters
        self.min_liquidity_usd = 50000
        self.min_volume_24h = 100000
        self.max_pair_age_minutes = 30
        self.min_price_change_1m = 5.0
        self.max_top_10_holders = 50.0
        
        # Cache
        self.token_cache: Dict[str, TokenSignal] = {}
        self.signal_history: List[TokenSignal] = []
    
    async def scan_dexscreener(self, chain: str = "solana") -> List[Dict]:
        """
        Scan DexScreener for new and trending pairs
        
        Args:
            chain: Blockchain to scan (solana, ethereum, etc.)
            
        Returns:
            List of pair data
        """
        try:
            url = f"{self.dexscreener_base}/dex/pairs/{chain}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('pairs', [])
                    else:
                        logger.error(f"DexScreener API error: {response.status}")
                        return []
        except Exception as e:
            logger.error(f"Error scanning DexScreener: {e}")
            return []
    
    async def get_token_info_dexscreener(self, token_address: str) -> Optional[Dict]:
        """
        Get token info from DexScreener
        
        Args:
            token_address: Token mint address
            
        Returns:
            Token information dictionary
        """
        try:
            url = f"{self.dexscreener_base}/dex/tokens/{token_address}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        pairs = data.get('pairs', [])
                        if pairs:
                            # Return the pair with highest liquidity
                            return max(pairs, key=lambda x: x.get('liquidity', {}).get('usd', 0))
                    else:
                        logger.error(f"DexScreener token info error: {response.status}")
            return None
        except Exception as e:
            logger.error(f"Error getting token info: {e}")
            return None
    
    async def scan_birdeye_new_pairs(self) -> List[Dict]:
        """
        Scan Birdeye for new pairs on Solana
        
        Returns:
            List of new pair data
        """
        try:
            url = f"{self.birdeye_base}/new_pair_list?chain=Solana"
            headers = {"X-API-KEY": "YOUR_BIRDEYE_API_KEY"}  # Replace with actual key
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('data', {}).get('items', [])
                    else:
                        logger.error(f"Birdeye API error: {response.status}")
                        return []
        except Exception as e:
            logger.error(f"Error scanning Birdeye: {e}")
            return []
    
    async def analyze_token(self, pair_data: Dict) -> Optional[TokenSignal]:
        """
        Analyze a token pair and generate signal
        
        Args:
            pair_data: Pair data from DexScreener
            
        Returns:
            TokenSignal if meets criteria, None otherwise
        """
        try:
            # Extract basic info
            base_token = pair_data.get('baseToken', {})
            quote_token = pair_data.get('quoteToken', {})
            
            # Only analyze tokens paired with SOL or USDC
            if quote_token.get('symbol') not in ['SOL', 'WSOL', 'USDC']:
                return None
            
            mint_address = base_token.get('address')
            symbol = base_token.get('symbol', 'UNKNOWN')
            name = base_token.get('name', 'Unknown Token')
            
            # Price data
            price_usd = pair_data.get('priceUsd', 0)
            price_change_1m = pair_data.get('priceChange', {}).get('m1', 0)
            price_change_5m = pair_data.get('priceChange', {}).get('m5', 0)
            price_change_1h = pair_data.get('priceChange', {}).get('h1', 0)
            
            # Volume and liquidity
            volume_24h = pair_data.get('volume', {}).get('h24', 0)
            liquidity_usd = pair_data.get('liquidity', {}).get('usd', 0)
            
            # Pair age
            pair_created_at = pair_data.get('pairCreatedAt', 0)
            if pair_created_at:
                pair_age_minutes = (time.time() * 1000 - pair_created_at) / 60000
            else:
                pair_age_minutes = 999999
            
            # Holder data (if available)
            info = pair_data.get('info', {})
            holder_count = info.get('holderCount', 0)
            
            # Calculate top 10 holder percentage (mock - would need actual on-chain data)
            top_10_holder_percent = 30.0  # Default value
            
            # Scoring algorithm
            score = 0.0
            reasons = []
            
            # Liquidity score (max 20 points)
            if liquidity_usd >= self.min_liquidity_usd:
                liquidity_score = min(20, (liquidity_usd / 1000000) * 20)
                score += liquidity_score
                reasons.append(f"Liquidity: ${liquidity_usd:,.0f}")
            
            # Volume score (max 20 points)
            if volume_24h >= self.min_volume_24h:
                volume_score = min(20, (volume_24h / 5000000) * 20)
                score += volume_score
                reasons.append(f"Volume 24h: ${volume_24h:,.0f}")
            
            # Price momentum score (max 30 points)
            if price_change_1m > self.min_price_change_1m:
                momentum_score = min(30, price_change_1m * 2)
                score += momentum_score
                reasons.append(f"Price +{price_change_1m:.1f}% (1m)")
            
            # New pair bonus (max 20 points)
            if pair_age_minutes <= self.max_pair_age_minutes:
                new_pair_score = max(0, 20 - (pair_age_minutes / self.max_pair_age_minutes) * 20)
                score += new_pair_score
                reasons.append(f"New pair ({pair_age_minutes:.0f} min)")
            
            # Holder distribution penalty
            if top_10_holder_percent > self.max_top_10_holders:
                score -= (top_10_holder_percent - self.max_top_10_holders) * 0.5
                reasons.append(f"High concentration: {top_10_holder_percent:.1f}%")
            
            # Only return signal if score is above threshold
            if score < 30:
                return None
            
            # Create signal
            signal = TokenSignal(
                mint_address=mint_address,
                symbol=symbol,
                name=name,
                price_usd=price_usd,
                price_change_1m=price_change_1m,
                price_change_5m=price_change_5m,
                volume_24h=volume_24h,
                liquidity_usd=liquidity_usd,
                pair_age_minutes=int(pair_age_minutes),
                holder_count=holder_count,
                top_10_holder_percent=top_10_holder_percent,
                score=score,
                timestamp=datetime.utcnow(),
                dexscreener_url=pair_data.get('url', ''),
                reasons=reasons
            )
            
            logger.info(f"Signal generated: {symbol} (Score: {score:.1f})")
            return signal
            
        except Exception as e:
            logger.error(f"Error analyzing token: {e}")
            return None
    
    async def run_screener(self, strategy: ScreenerStrategy = ScreenerStrategy.MOMENTUM) -> List[TokenSignal]:
        """
        Run full screener and return top signals
        
        Args:
            strategy: Trading strategy to use
            
        Returns:
            List of TokenSignals sorted by score
        """
        logger.info(f"Running screener with strategy: {strategy.value}")
        
        signals = []
        
        # Scan DexScreener
        pairs = await self.scan_dexscreener()
        logger.info(f"Found {len(pairs)} pairs on DexScreener")
        
        # Analyze each pair
        tasks = []
        for pair in pairs[:50]:  # Limit to top 50 pairs
            task = self.analyze_token(pair)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, TokenSignal):
                signals.append(result)
            elif isinstance(result, Exception):
                logger.error(f"Analysis error: {result}")
        
        # Sort by score
        signals.sort(key=lambda x: x.score, reverse=True)
        
        # Update cache
        for signal in signals:
            self.token_cache[signal.mint_address] = signal
            self.signal_history.append(signal)
        
        logger.info(f"Generated {len(signals)} signals")
        return signals
    
    def get_signal_summary(self, signal: TokenSignal) -> str:
        """
        Get formatted summary of a signal
        
        Args:
            signal: TokenSignal object
            
        Returns:
            Formatted string summary
        """
        summary = f"""
🚀 **NEW SIGNAL** 🚀

**Token:** {signal.name} ({signal.symbol})
**Mint:** `{signal.mint_address}`

💰 **Price:** ${signal.price_usd:.8f}
📈 **1m Change:** +{signal.price_change_1m:.1f}%
📊 **5m Change:** +{signal.price_change_5m:.1f}%

💧 **Liquidity:** ${signal.liquidity_usd:,.0f}
📊 **Volume 24h:** ${signal.volume_24h:,.0f}
⏰ **Pair Age:** {signal.pair_age_minutes} minutes
👥 **Holders:** {signal.holder_count}

⭐ **Score:** {signal.score:.1f}/100

**Reasons:**
{chr(10).join('• ' + r for r in signal.reasons)}

🔗 **DexScreener:** {signal.dexscreener_url}
"""
        return summary
    
    async def monitor_signals(self, callback=None, interval: int = 5):
        """
        Continuously monitor for new signals
        
        Args:
            callback: Async function to call when new signal found
            interval: Check interval in seconds
        """
        logger.info(f"Starting signal monitor (interval: {interval}s)")
        
        last_signals = set()
        
        while True:
            try:
                signals = await self.run_screener()
                
                # Find new signals
                current_signals = {s.mint_address for s in signals[:10]}
                new_signals = current_signals - last_signals
                
                if new_signals and callback:
                    for signal in signals:
                        if signal.mint_address in new_signals:
                            await callback(signal)
                
                last_signals = current_signals
                
                await asyncio.sleep(interval)
                
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                await asyncio.sleep(interval)


# Example usage
if __name__ == "__main__":
    async def main():
        screener = Screener()
        
        # Run one-time scan
        print("Running screener...")
        signals = await screener.run_screener()
        
        print(f"\nFound {len(signals)} signals:\n")
        
        for i, signal in enumerate(signals[:10], 1):
            print(f"{i}. {signal.symbol} - Score: {signal.score:.1f}")
            print(f"   Price: ${signal.price_usd:.8f} | 1m: +{signal.price_change_1m:.1f}%")
            print(f"   Liquidity: ${signal.liquidity_usd:,.0f} | Age: {signal.pair_age_minutes}min\n")
    
    asyncio.run(main())
