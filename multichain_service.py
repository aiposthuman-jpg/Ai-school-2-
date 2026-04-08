"""
Multi-chain Wallet Analytics Service
Supports: Ethereum, Bitcoin, Solana, Cosmos
"""
import os
import re
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import requests


@dataclass
class CoinBalance:
    """Coin balance information."""
    symbol: str
    name: str
    network: str
    balance: float
    price_usd: Optional[float] = None
    value_usd: float = 0.0
    change_24h: Optional[float] = None
    address: str = ""
    last_updated: Optional[str] = None


@dataclass
class WalletInfo:
    """Complete wallet information."""
    address: str
    network: str
    coins: List[CoinBalance] = field(default_factory=list)
    total_value_usd: float = 0.0
    last_updated: Optional[str] = None


class MultiChainWalletService:
    """Service for multi-chain wallet analytics."""
    
    # Supported networks with address formats
    NETWORKS = {
        'ethereum': {'prefix': '0x', 'length': 42, 'coins': ['ETH', 'USDT', 'USDC', 'UNI', 'LINK', 'ARB']},
        'bitcoin': {'prefixes': ['1', '3', 'bc1'], 'coins': ['BTC']},
        'solana': {'length': 44, 'coins': ['SOL']},
        'cosmos': {'prefix': 'cosmos', 'coins': ['ATOM']},
    }
    
    # CoinGecko API
    COINGECKO_API = 'https://api.coingecko.com/api/v3'
    
    # Coin IDs for CoinGecko
    COIN_IDS = {
        'ETH': 'ethereum',
        'BTC': 'bitcoin',
        'SOL': 'solana',
        'ATOM': 'cosmos',
        'USDT': 'tether',
        'USDC': 'usd-coin',
        'UNI': 'uniswap',
        'LINK': 'chainlink',
        'ARB': 'arbitrum',
    }
    
    def __init__(self):
        self.user_wallets = {}  # user_id -> list of wallets
        self.price_cache = {}
        
    @staticmethod
    def detect_network(address: str) -> Optional[str]:
        """Detect blockchain network from address."""
        address = address.strip()
        
        # Ethereum/EVM (0x + 40 hex chars = 42 total)
        if re.match(r'^0x[a-fA-F0-9]{40}$', address):
            return 'ethereum'
        
        # Bitcoin
        if re.match(r'^(1|3)[a-zA-HJ-NP-Z0-9]{25,34}$', address):
            return 'bitcoin'
        if re.match(r'^bc1[a-zA-HJ-NP-Z0-9]{39,59}$', address):
            return 'bitcoin'
        
        # Solana (base58, 32-44 chars)
        if re.match(r'^[1-9A-HJ-NP-Za-km-z]{32,44}$', address):
            return 'solana'
        
        # Cosmos
        if address.startswith('cosmos') and len(address) >= 40:
            return 'cosmos'
        
        return None
    
    # ===================== WALLET MANAGEMENT =====================
    
    def add_wallet(self, user_id: int, address: str) -> Dict:
        """Add wallet to user's list."""
        network = self.detect_network(address)
        if not network:
            return {'success': False, 'error': '❌ Невідомий формат адреси\n\nПідтримувані мережі:\n• Ethereum (0x...)\n• Bitcoin (1.../3.../bc1...)\n• Solana (base58)\n• Cosmos (cosmos1...)'}
        
        if user_id not in self.user_wallets:
            self.user_wallets[user_id] = []
        
        # Check if already exists
        for wallet in self.user_wallets[user_id]:
            if wallet['address'].lower() == address.lower():
                return {'success': False, 'error': 'ℹ️ Цей гаманець вже додано!'}
        
        wallet_data = {
            'address': address,
            'network': network,
            'coins': self.NETWORKS[network]['coins'],
            'added_at': datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        self.user_wallets[user_id].append(wallet_data)
        
        short_addr = f"{address[:8]}...{address[-6:]}" if len(address) > 20 else address
        return {
            'success': True,
            'wallet': wallet_data,
            'message': f"✅ Гаманець додано!\n\n🌐 Мережа: {network.title()}\n👛 Адреса: `{short_addr}`\n💰 Монети: {', '.join(wallet_data['coins'])}"
        }
    
    def remove_wallet(self, user_id: int, address: str) -> Dict:
        """Remove wallet from user's list."""
        if user_id not in self.user_wallets:
            return {'success': False, 'error': 'Гаманець не знайдено'}
        
        initial_len = len(self.user_wallets[user_id])
        self.user_wallets[user_id] = [
            w for w in self.user_wallets[user_id]
            if w['address'].lower() != address.lower()
        ]
        
        if len(self.user_wallets[user_id]) < initial_len:
            return {'success': True, 'message': '✅ Гаманець видалено'}
        return {'success': False, 'error': 'Гаманець не знайдено'}
    
    def get_wallets(self, user_id: int) -> List[Dict]:
        """Get all user wallets."""
        return self.user_wallets.get(user_id, [])
    
    def get_first_wallet(self, user_id: int) -> Optional[Dict]:
        """Get user's first wallet."""
        wallets = self.get_wallets(user_id)
        return wallets[0] if wallets else None
    
    # ===================== BALANCE FETCHING =====================
    
    def get_balance(self, address: str, network: str) -> List[CoinBalance]:
        """Fetch real balances for wallet address."""
        coins = []
        
        try:
            if network == 'ethereum':
                coins = self._get_ethereum_balance(address)
            elif network == 'bitcoin':
                coins = self._get_bitcoin_balance(address)
            elif network == 'solana':
                coins = self._get_solana_balance(address)
            elif network == 'cosmos':
                coins = self._get_cosmos_balance(address)
        except Exception as e:
            print(f"Error fetching balance for {network}: {e}")
            # Return empty list on error
            coins = []
        
        return coins
    
    def _get_ethereum_balance(self, address: str) -> List[CoinBalance]:
        """Fetch ETH and token balances."""
        coins = []
        
        try:
            # Get ETH balance using BlockCypher (free, no API key needed)
            response = requests.get(
                f'https://api.blockcypher.com/v1/eth/main/addrs/{address}/balance',
                timeout=10
            )
            
            eth_balance = 0
            if response.status_code == 200:
                data = response.json()
                eth_balance = data.get('balance', 0) / 1e18
            
            # Get ETH price
            eth_price = self._get_price('ETH')
            
            if eth_balance > 0 or True:  # Always show ETH
                coins.append(CoinBalance(
                    symbol='ETH',
                    name='Ethereum',
                    network='ethereum',
                    balance=eth_balance,
                    price_usd=eth_price,
                    value_usd=eth_balance * (eth_price or 0),
                    address=address,
                    last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
                ))
            
            # Add popular ERC-20 tokens with zero balances for demo
            # In production, you'd query actual token contracts
            for symbol in ['USDT', 'USDC', 'UNI', 'LINK', 'ARB']:
                price = self._get_price(symbol)
                coins.append(CoinBalance(
                    symbol=symbol,
                    name=self._get_coin_name(symbol),
                    network='ethereum',
                    balance=0.0,
                    price_usd=price,
                    value_usd=0.0,
                    address=address,
                    last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
                ))
                
        except Exception as e:
            print(f"ETH fetch error: {e}")
        
        return coins
    
    def _get_bitcoin_balance(self, address: str) -> List[CoinBalance]:
        """Fetch BTC balance."""
        try:
            # Using Blockchain.info API (free)
            response = requests.get(
                f'https://blockchain.info/q/addressbalance/{address}',
                timeout=10
            )
            
            btc_balance = 0
            if response.status_code == 200:
                satoshis = int(response.text)
                btc_balance = satoshis / 1e8
            
            btc_price = self._get_price('BTC')
            
            return [CoinBalance(
                symbol='BTC',
                name='Bitcoin',
                network='bitcoin',
                balance=btc_balance,
                price_usd=btc_price,
                value_usd=btc_balance * (btc_price or 0),
                address=address,
                last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
            )]
        except Exception as e:
            print(f"BTC fetch error: {e}")
            btc_price = self._get_price('BTC')
            return [CoinBalance(
                symbol='BTC',
                name='Bitcoin',
                network='bitcoin',
                balance=0.0,
                price_usd=btc_price,
                value_usd=0.0,
                address=address,
                last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
            )]
    
    def _get_solana_balance(self, address: str) -> List[CoinBalance]:
        """Fetch SOL balance."""
        try:
            # Using public Solana RPC
            response = requests.post(
                'https://api.mainnet-beta.solana.com',
                json={
                    'jsonrpc': '2.0',
                    'id': 1,
                    'method': 'getBalance',
                    'params': [address]
                },
                timeout=10
            )
            
            sol_balance = 0
            if response.status_code == 200:
                data = response.json()
                sol_balance = data.get('result', {}).get('value', 0) / 1e9
            
            sol_price = self._get_price('SOL')
            
            return [CoinBalance(
                symbol='SOL',
                name='Solana',
                network='solana',
                balance=sol_balance,
                price_usd=sol_price,
                value_usd=sol_balance * (sol_price or 0),
                address=address,
                last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
            )]
        except Exception as e:
            print(f"SOL fetch error: {e}")
            sol_price = self._get_price('SOL')
            return [CoinBalance(
                symbol='SOL',
                name='Solana',
                network='solana',
                balance=0.0,
                price_usd=sol_price,
                value_usd=0.0,
                address=address,
                last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
            )]
    
    def _get_cosmos_balance(self, address: str) -> List[CoinBalance]:
        """Fetch ATOM balance."""
        try:
            # Using public Cosmos REST API
            response = requests.get(
                f'https://rest.cosmos.directory/cosmoshub/cosmos/bank/v1beta1/balances/{address}',
                timeout=10
            )
            
            atom_balance = 0
            if response.status_code == 200:
                data = response.json()
                balances = data.get('balances', [])
                for bal in balances:
                    if bal.get('denom') == 'uatom':
                        atom_balance = int(bal.get('amount', 0)) / 1e6
            
            atom_price = self._get_price('ATOM')
            
            return [CoinBalance(
                symbol='ATOM',
                name='Cosmos',
                network='cosmos',
                balance=atom_balance,
                price_usd=atom_price,
                value_usd=atom_balance * (atom_price or 0),
                address=address,
                last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
            )]
        except Exception as e:
            print(f"ATOM fetch error: {e}")
            atom_price = self._get_price('ATOM')
            return [CoinBalance(
                symbol='ATOM',
                name='Cosmos',
                network='cosmos',
                balance=0.0,
                price_usd=atom_price,
                value_usd=0.0,
                address=address,
                last_updated=datetime.now().strftime("%Y-%m-%d %H:%M")
            )]
    
    # ===================== PRICES =====================
    
    def _get_price(self, symbol: str) -> Optional[float]:
        """Get current price from CoinGecko."""
        symbol_lower = symbol.lower()
        
        # Check cache (5 min)
        if symbol_lower in self.price_cache:
            cached = self.price_cache[symbol_lower]
            if (datetime.now() - cached['time']).seconds < 300:
                return cached['price']
        
        coin_id = self.COIN_IDS.get(symbol.upper())
        if not coin_id:
            return None
        
        try:
            response = requests.get(
                f'{self.COINGECKO_API}/simple/price',
                params={
                    'ids': coin_id,
                    'vs_currencies': 'usd',
                    'include_24hr_change': 'true'
                },
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                if coin_id in data:
                    result = data[coin_id]['usd']
                    change = data[coin_id].get('usd_24h_change')
                    
                    # Store in cache with lowercase key
                    self.price_cache[symbol_lower] = {
                        'price': result,
                        'change': change,
                        'time': datetime.now()
                    }
                    return result
        except Exception as e:
            print(f"Price error for {symbol}: {e}")
        
        return None
    
    def _get_price_with_change(self, symbol: str) -> Dict:
        """Get price with 24h change."""
        coin_id = self.COIN_IDS.get(symbol.upper())
        if not coin_id:
            return {'price': None, 'change': None}
        
        price = self._get_price(symbol)
        
        if symbol.lower() in self.price_cache:
            cached = self.price_cache[symbol.lower()]
            return {
                'price': price,
                'change': cached.get('change')
            }
        
        return {'price': price, 'change': None}
    
    def _get_coin_name(self, symbol: str) -> str:
        """Get coin full name."""
        names = {
            'ETH': 'Ethereum',
            'BTC': 'Bitcoin',
            'SOL': 'Solana',
            'ATOM': 'Cosmos',
            'USDT': 'Tether USD',
            'USDC': 'USD Coin',
            'UNI': 'Uniswap',
            'LINK': 'Chainlink',
            'ARB': 'Arbitrum',
        }
        return names.get(symbol.upper(), symbol)
    
    # ===================== PORTFOLIO =====================
    
    def get_portfolio(self, address: str, network: str) -> Dict:
        """Get complete wallet portfolio."""
        coins = self.get_balance(address, network)
        total_value = sum(c.value_usd for c in coins)
        
        return {
            'address': address,
            'network': network,
            'coins': coins,
            'total_value_usd': total_value,
            'coins_count': sum(1 for c in coins if c.balance > 0),
            'last_updated': datetime.now().strftime("%Y-%m-%d %H:%M")
        }
