"""
DEX Client for Solana
Interact with Raydium, Jupiter, and other DEXs
"""

import asyncio
import aiohttp
import base58
import json
import logging
from typing import Optional, Dict, List, Tuple
from solana.rpc.api import Client
from solana.rpc.async_api import AsyncClient
from solana.transaction import Transaction
from solana.rpc.commitment import Confirmed
from solders.pubkey import Pubkey
from solders.keypair import Keypair
from solders.instruction import Instruction
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DEXClient:
    def __init__(self, rpc_url: str, private_key: Optional[str] = None):
        """
        Initialize DEX client
        
        Args:
            rpc_url: Solana RPC URL
            private_key: Private key in base58 format (optional)
        """
        self.rpc_url = rpc_url
        self.client = AsyncClient(rpc_url)
        self.keypair: Optional[Keypair] = None
        
        if private_key:
            self.keypair = Keypair.from_base58_string(private_key)
        
        # Program IDs
        self.RAYDIUM_PROGRAM_ID = Pubkey.from_string("675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8")
        self.JUPITER_AGGREGATOR = "https://quote-api.jup.ag/v6"
        self.WSOL_MINT = Pubkey.from_string("So11111111111111111111111111111111111111112")
    
    async def get_balance(self, pubkey: str) -> float:
        """
        Get SOL balance for a public key
        
        Args:
            pubkey: Public key to check
            
        Returns:
            Balance in SOL
        """
        try:
            response = await self.client.get_balance(Pubkey.from_string(pubkey))
            return response.value / 1e9  # Convert lamports to SOL
        except Exception as e:
            logger.error(f"Error getting balance: {e}")
            return 0.0
    
    async def get_token_balance(self, pubkey: str, token_mint: str) -> float:
        """
        Get token balance for a public key
        
        Args:
            pubkey: Public key to check
            token_mint: Token mint address
            
        Returns:
            Token balance
        """
        try:
            # Find associated token account
            from solders.pubkey import Pubkey
            ATA_PROGRAM_ID = Pubkey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
            
            # Derive ATA
            derived_ata = self._derive_ata(Pubkey.from_string(pubkey), Pubkey.from_string(token_mint))
            
            response = await self.client.get_token_account_balance(derived_ata)
            if response.value:
                return float(response.value.ui_amount or 0)
            return 0.0
        except Exception as e:
            logger.error(f"Error getting token balance: {e}")
            return 0.0
    
    def _derive_ata(self, owner: Pubkey, mint: Pubkey) -> Pubkey:
        """Derive Associated Token Account"""
        from solders.pubkey import Pubkey
        TOKEN_PROGRAM_ID = Pubkey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
        ATA_PROGRAM_ID = Pubkey.from_string("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
        
        derived_ata, _ = Pubkey.find_program_address(
            [bytes(owner), bytes(TOKEN_PROGRAM_ID), bytes(mint)],
            ATA_PROGRAM_ID
        )
        return derived_ata
    
    async def get_jupiter_quote(self, input_mint: str, output_mint: str, amount: int, slippage_bps: int = 50) -> Dict:
        """
        Get swap quote from Jupiter Aggregator
        
        Args:
            input_mint: Input token mint
            output_mint: Output token mint
            amount: Amount in smallest units
            slippage_bps: Slippage in basis points (50 = 0.5%)
            
        Returns:
            Quote dictionary
        """
        try:
            url = f"{self.JUPITER_AGGREGATOR}/quote"
            params = {
                "inputMint": input_mint,
                "outputMint": output_mint,
                "amount": amount,
                "slippageBps": slippage_bps
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        quote_data = await response.json()
                        logger.info(f"Jupiter quote received: {quote_data}")
                        return quote_data
                    else:
                        logger.error(f"Jupiter quote failed: {response.status}")
                        return {}
        except Exception as e:
            logger.error(f"Error getting Jupiter quote: {e}")
            return {}
    
    async def swap_via_jupiter(self, input_mint: str, output_mint: str, amount: int, slippage_bps: int = 50) -> Optional[str]:
        """
        Execute swap via Jupiter Aggregator
        
        Args:
            input_mint: Input token mint
            output_mint: Output token mint
            amount: Amount in smallest units
            slippage_bps: Slippage in basis points
            
        Returns:
            Transaction signature if successful
        """
        if not self.keypair:
            logger.error("No keypair available")
            return None
        
        try:
            # Get quote
            quote_data = await self.get_jupiter_quote(input_mint, output_mint, amount, slippage_bps)
            
            if not quote_data:
                logger.error("Failed to get quote")
                return None
            
            # Get swap transaction
            url = f"{self.JUPITER_AGGREGATOR}/swap-instructions"
            payload = {
                "quoteResponse": quote_data,
                "userPublicKey": str(self.keypair.pubkey()),
                "wrapAndUnwrapSol": True
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        swap_data = await response.json()
                        
                        # Deserialize and sign transaction
                        from base64 import b64decode
                        swap_transaction = b64decode(swap_data['swapTransaction'])
                        
                        # Create transaction from serialized data
                        tx = Transaction.deserialize(swap_transaction)
                        
                        # Sign and send
                        tx.sign(self.keypair)
                        
                        result = await self.client.send_transaction(tx, opts={"skip_preflight": False})
                        signature = result.value
                        
                        logger.info(f"Swap transaction sent: {signature}")
                        return signature
                    else:
                        logger.error(f"Jupiter swap failed: {response.status}")
                        return None
        except Exception as e:
            logger.error(f"Error executing swap: {e}")
            return None
    
    async def buy_token(self, token_mint: str, amount_sol: float, slippage_bps: int = 50) -> Optional[str]:
        """
        Buy token with SOL
        
        Args:
            token_mint: Token mint address
            amount_sol: Amount of SOL to spend
            slippage_bps: Slippage in basis points
            
        Returns:
            Transaction signature
        """
        amount_lamports = int(amount_sol * 1e9)
        return await self.swap_via_jupiter(
            str(self.WSOL_MINT),
            token_mint,
            amount_lamports,
            slippage_bps
        )
    
    async def sell_token(self, token_mint: str, amount_tokens: int, slippage_bps: int = 50) -> Optional[str]:
        """
        Sell token for SOL
        
        Args:
            token_mint: Token mint address
            amount_tokens: Amount of tokens to sell (in smallest units)
            slippage_bps: Slippage in basis points
            
        Returns:
            Transaction signature
        """
        return await self.swap_via_jupiter(
            token_mint,
            str(self.WSOL_MINT),
            amount_tokens,
            slippage_bps
        )
    
    async def get_token_price(self, token_mint: str) -> float:
        """
        Get token price in USD
        
        Args:
            token_mint: Token mint address
            
        Returns:
            Price in USD
        """
        try:
            # Use Jupiter price API
            url = "https://price.jup.ag/v4/price"
            params = {"ids": token_mint}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if 'data' in data and token_mint in data['data']:
                            return data['data'][token_mint]['price']
            return 0.0
        except Exception as e:
            logger.error(f"Error getting token price: {e}")
            return 0.0
    
    async def wait_for_confirmation(self, signature: str, timeout: int = 60) -> bool:
        """
        Wait for transaction confirmation
        
        Args:
            signature: Transaction signature
            timeout: Timeout in seconds
            
        Returns:
            True if confirmed
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                response = await self.client.get_signature_statuses([signature])
                status = response.value[0]
                
                if status:
                    if status.err:
                        logger.error(f"Transaction failed: {status.err}")
                        return False
                    
                    if status.confirmation_status == Confirmed:
                        logger.info(f"Transaction confirmed: {signature}")
                        return True
                
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Error checking confirmation: {e}")
                await asyncio.sleep(2)
        
        logger.warning(f"Transaction confirmation timeout: {signature}")
        return False
    
    async def close(self):
        """Close the client connection"""
        await self.client.close()


# Example usage
if __name__ == "__main__":
    async def main():
        rpc_url = "https://api.mainnet-beta.solana.com"
        private_key = "YOUR_PRIVATE_KEY_HERE"  # Replace with actual key
        
        dex_client = DEXClient(rpc_url, private_key)
        
        # Check balance
        balance = await dex_client.get_balance(str(dex_client.keypair.pubkey()))
        print(f"SOL Balance: {balance}")
        
        # Get token price
        token_mint = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC
        price = await dex_client.get_token_price(token_mint)
        print(f"USDC Price: ${price}")
        
        await dex_client.close()
    
    asyncio.run(main())
