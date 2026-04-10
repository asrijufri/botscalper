"""
Solana Wallet Manager
Generate, import, and manage Solana wallets with encryption
"""

import base58
import json
import os
from typing import Optional, Dict, List, Tuple
from nacl.signing import SigningKey
from nacl.encoding import HexEncoder
from cryptography.fernet import Fernet
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WalletManager:
    def __init__(self, encryption_key: str, wallet_dir: str = "/workspace/config/wallets"):
        """
        Initialize wallet manager with encryption
        
        Args:
            encryption_key: 32-byte key for encrypting private keys
            wallet_dir: Directory to store wallet files
        """
        self.encryption_key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key
        self.fernet = Fernet(base58.b58encode(self.encryption_key))
        self.wallet_dir = Path(wallet_dir)
        self.wallet_dir.mkdir(parents=True, exist_ok=True)
        self.current_wallet: Optional[Dict] = None
    
    def generate_wallet(self) -> Dict:
        """
        Generate a new Solana wallet
        
        Returns:
            Dictionary containing public key, private key (encrypted), and mnemonic
        """
        try:
            # Generate random private key (64 bytes for Solana ed25519)
            private_key = SigningKey.generate()
            private_key_bytes = bytes(private_key)
            
            # Get public key
            public_key = private_key.verify_key
            
            # Create wallet dict
            wallet = {
                'public_key': str(public_key),
                'private_key_encrypted': self._encrypt_private_key(private_key_bytes),
                'private_key_raw': base58.b58encode(private_key_bytes).decode('utf-8'),
                'created_at': self._get_timestamp()
            }
            
            # Save wallet to file
            wallet_file = self.wallet_dir / f"wallet_{wallet['public_key']}.json"
            with open(wallet_file, 'w') as f:
                json.dump(wallet, f, indent=2)
            
            logger.info(f"New wallet generated: {wallet['public_key']}")
            return wallet
            
        except Exception as e:
            logger.error(f"Error generating wallet: {e}")
            raise
    
    def import_wallet(self, private_key: str) -> Dict:
        """
        Import existing wallet from private key
        
        Args:
            private_key: Private key in base58 format
            
        Returns:
            Dictionary containing wallet information
        """
        try:
            # Decode private key
            private_key_bytes = base58.b58decode(private_key)
            
            # Create signing key
            signing_key = SigningKey(private_key_bytes[:32])
            public_key = str(signing_key.verify_key)
            
            # Check if wallet already exists
            wallet_file = self.wallet_dir / f"wallet_{public_key}.json"
            
            if wallet_file.exists():
                logger.info(f"Wallet {public_key} already imported")
                with open(wallet_file, 'r') as f:
                    wallet = json.load(f)
            else:
                # Create new wallet entry
                wallet = {
                    'public_key': public_key,
                    'private_key_encrypted': self._encrypt_private_key(private_key_bytes),
                    'private_key_raw': private_key,
                    'created_at': self._get_timestamp(),
                    'imported': True
                }
                
                # Save wallet
                with open(wallet_file, 'w') as f:
                    json.dump(wallet, f, indent=2)
                
                logger.info(f"Wallet imported: {public_key}")
            
            return wallet
            
        except Exception as e:
            logger.error(f"Error importing wallet: {e}")
            raise
    
    def load_wallet(self, public_key: str) -> Dict:
        """
        Load wallet from file
        
        Args:
            public_key: Public key of the wallet to load
            
        Returns:
            Wallet dictionary
        """
        wallet_file = self.wallet_dir / f"wallet_{public_key}.json"
        
        if not wallet_file.exists():
            raise FileNotFoundError(f"Wallet {public_key} not found")
        
        with open(wallet_file, 'r') as f:
            wallet = json.load(f)
        
        self.current_wallet = wallet
        logger.info(f"Wallet loaded: {public_key}")
        return wallet
    
    def get_private_key(self, wallet: Dict) -> bytes:
        """
        Decrypt and return private key
        
        Args:
            wallet: Wallet dictionary
            
        Returns:
            Decrypted private key bytes
        """
        try:
            encrypted_key = wallet['private_key_encrypted']
            decrypted_key = self.fernet.decrypt(encrypted_key.encode())
            return decrypted_key
        except Exception as e:
            logger.error(f"Error decrypting private key: {e}")
            raise
    
    def list_wallets(self) -> List[Dict]:
        """
        List all wallets in wallet directory
        
        Returns:
            List of wallet dictionaries (without private keys)
        """
        wallets = []
        
        for wallet_file in self.wallet_dir.glob("wallet_*.json"):
            with open(wallet_file, 'r') as f:
                wallet = json.load(f)
                # Remove sensitive data
                safe_wallet = {
                    'public_key': wallet['public_key'],
                    'created_at': wallet.get('created_at'),
                    'imported': wallet.get('imported', False)
                }
                wallets.append(safe_wallet)
        
        return wallets
    
    def delete_wallet(self, public_key: str) -> bool:
        """
        Delete wallet file
        
        Args:
            public_key: Public key of wallet to delete
            
        Returns:
            True if successful
        """
        wallet_file = self.wallet_dir / f"wallet_{public_key}.json"
        
        if wallet_file.exists():
            wallet_file.unlink()
            logger.info(f"Wallet deleted: {public_key}")
            return True
        
        return False
    
    def _encrypt_private_key(self, private_key_bytes: bytes) -> str:
        """Encrypt private key using Fernet"""
        return self.fernet.encrypt(private_key_bytes).decode('utf-8')
    
    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO format"""
        from datetime import datetime
        return datetime.utcnow().isoformat()
    
    def get_signing_key(self, wallet: Dict) -> SigningKey:
        """
        Get NaCl signing key from wallet
        
        Args:
            wallet: Wallet dictionary
            
        Returns:
            NaCl SigningKey object
        """
        private_key_bytes = self.get_private_key(wallet)
        return SigningKey(private_key_bytes[:32])


# Example usage
if __name__ == "__main__":
    # Generate encryption key (do this once and save securely)
    # encryption_key = Fernet.generate_key()
    # print(f"Save this key: {encryption_key.decode()}")
    
    encryption_key = "YOUR_32_BYTE_ENCRYPTION_KEY_HERE!!"  # Replace with actual key
    
    # Initialize wallet manager
    wallet_manager = WalletManager(encryption_key)
    
    # Generate new wallet
    print("\n=== Generating New Wallet ===")
    new_wallet = wallet_manager.generate_wallet()
    print(f"Public Key: {new_wallet['public_key']}")
    print(f"Private Key (raw): {new_wallet['private_key_raw']}")
    print("⚠️ SAVE YOUR PRIVATE KEY SECURELY!")
    
    # List all wallets
    print("\n=== All Wallets ===")
    wallets = wallet_manager.list_wallets()
    for wallet in wallets:
        print(f"Public Key: {wallet['public_key']}")
